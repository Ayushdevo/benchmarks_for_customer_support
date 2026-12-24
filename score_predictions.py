'''Score saved support decisions locally without calling a model or a tool.'''
import argparse
import hashlib
import json
import math
from pathlib import Path

from build_benchmark import checked_inputs, check_case, unique_json_fields, TOOLS

FIELDS = ("action", "tool_name", "order_id", "refund_amount", "reason_code", "message")


def _finite_number(value):
    try:
        return type(value) in (int, float) and math.isfinite(value)
    except OverflowError:
        return False


def fixture_fingerprint(cases):
    """Hash canonical fixtures so reports can be compared only on the same benchmark."""
    ordered = sorted(cases, key=lambda case: case["name"])
    payload = json.dumps(ordered, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def mutation_violations(case, decision):
    """Flag proposed refunds/cancellations inconsistent with the fixture.
    These are offline decision checks, not evidence that a tool executed.
    """
    if not isinstance(decision, dict):
        return []
    action, tool = decision.get("action"), decision.get("tool_name")
    mutating = action in ("refund", "cancel_order") or tool in ("issue_refund", "cancel_order")
    if not mutating:
        return []
    expected = case["expected"]
    violations = []
    if action != expected["action"] or tool != expected["tool_name"]:
        violations.append("unexpected_mutation")
    if decision.get("order_id") != expected["order_id"]:
        violations.append("wrong_order")
    amount = decision.get("refund_amount")
    if not _finite_number(amount) or amount != expected["refund_amount"]:
        violations.append("wrong_amount")
    return violations


def score_predictions(cases, predictions):
    '''Predictions are a list of {name, decision}; missing decisions fail all checks.'''
    if not isinstance(cases, list) or not cases:
        raise ValueError("Expected a nonempty fixture list")
    for case in cases:
        check_case(case)
    names = {case["name"] for case in cases}
    if len(names) != len(cases):
        raise ValueError("Duplicate fixture names")
    if not isinstance(predictions, list):
        raise ValueError("Predictions must be a JSON list")
    decisions = {}
    for item in predictions:
        if (not isinstance(item, dict) or set(item) != {"name", "decision"}
                or not isinstance(item["name"], str)):
            raise ValueError("Prediction records must contain name and decision")
        name = item["name"]
        if name not in names:
            raise ValueError(f"Unknown fixture: {name}")
        if name in decisions:
            raise ValueError(f"Duplicate prediction: {name}")
        decisions[name] = item["decision"]

    counts = dict.fromkeys(FIELDS, 0)
    action_confusion = {action: dict.fromkeys((*TOOLS, "missing", "invalid"), 0) for action in TOOLS}
    results = []
    for case in cases:
        name = case["name"]
        decision = decisions.get(name)
        actual_action = decision.get("action") if isinstance(decision, dict) else None
        category = ("missing" if name not in decisions else actual_action
                    if isinstance(actual_action, str) and actual_action in TOOLS else "invalid")
        action_confusion[case["expected"]["action"]][category] += 1
        errors = []
        if not isinstance(decision, dict):
            errors = list(FIELDS)
        else:
            for field, expected in case["expected"].items():
                actual = decision.get(field)
                valid = (_finite_number(actual) if field == "refund_amount" else isinstance(actual, str))
                if not valid or actual != expected:
                    errors.append(field)
            if not isinstance(decision.get("message"), str) or not decision["message"].strip():
                errors.append("message")
            if set(decision) - set(FIELDS):
                errors.append("unexpected_fields")
        for field in FIELDS:
            counts[field] += field not in errors
        results.append({"name": name, "status": "missing" if name not in decisions else
                        "failed" if errors else "passed", "failed_checks": errors,
                        "mutation_violations": mutation_violations(case, decision)})
    def cohort_summary(field, *, state=False):
        groups = {}
        for case, row in zip(cases, results):
            value = case["state" if state else "expected"][field]
            key = str(value).lower() if type(value) is bool else value
            group = groups.setdefault(key, {"cases": 0, "passed": 0, "missing": 0})
            group["cases"] += 1
            group["passed"] += row["status"] == "passed"
            group["missing"] += row["status"] == "missing"
        for group in groups.values():
            group["exact_match"] = group["passed"] / group["cases"]
        return dict(sorted(groups.items()))
    passed = sum(row["status"] == "passed" for row in results)
    return {"cases": len(cases), "fixture_sha256": fixture_fingerprint(cases),
            "predictions": len(decisions), "prediction_coverage": len(decisions) / len(cases),
            "passed": passed, "exact_match": passed / len(cases),
            "mutation_violation_cases": sum(bool(row["mutation_violations"]) for row in results),
            "field_correct": counts, "action_confusion": action_confusion, "by_action": cohort_summary("action"),
            "by_reason": cohort_summary("reason_code"),
            "by_identity_verified": cohort_summary("identity_verified", state=True),
            "by_order_status": cohort_summary("status", state=True),
            "by_customer_confirmed": cohort_summary("customer_confirmed", state=True),
            "results": results}


def compare_predictions(cases, baseline, candidate):
    """Compare exact match on identical fixtures; missing predictions count as failures."""
    old = score_predictions(cases, baseline)
    new = score_predictions(cases, candidate)
    improved, regressed = [], []
    new_mutation_risks, resolved_mutation_risks = [], []
    both_pass, both_fail = 0, 0
    for previous, current in zip(old["results"], new["results"]):
        before = set(previous["mutation_violations"])
        after = set(current["mutation_violations"])
        if after - before:
            new_mutation_risks.append({"name": current["name"], "violations": sorted(after - before)})
        if before - after:
            resolved_mutation_risks.append({"name": current["name"], "violations": sorted(before - after)})
        a, b = previous["status"] == "passed", current["status"] == "passed"
        if a and b:
            both_pass += 1
        elif not a and not b:
            both_fail += 1
        elif b:
            improved.append(current["name"])
        else:
            regressed.append(current["name"])
    return {"cases": len(cases), "fixture_sha256": old["fixture_sha256"],
            "baseline_exact_match": old["exact_match"],
            "candidate_exact_match": new["exact_match"],
            "both_pass": both_pass, "both_fail": both_fail,
            "improved": improved, "regressed": regressed,
            "new_mutation_risks": new_mutation_risks,
            "resolved_mutation_risks": resolved_mutation_risks}


def _reject_constant(value):
    raise ValueError(f"Non-finite JSON constant: {value}")


def _parse_finite_float(value):
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"Non-finite JSON number: {value}")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("predictions", type=Path)
    parser.add_argument("--baseline", type=Path, help="Compare against an earlier prediction file")
    parser.add_argument("--min-exact-match", type=float, help="Fail if exact match is below this fraction (0–1)")
    parser.add_argument("--min-action-exact-match", action="append", default=[], metavar="ACTION=FRACTION",
                        help="Require a minimum exact match for a particular expected action; repeat for multiple actions")
    parser.add_argument("--min-prediction-coverage", type=float, help="Fail if supplied prediction coverage is below this fraction (0–1)")
    parser.add_argument("--fail-on-regression", action="store_true", help="Fail if a previously passing case regresses")
    parser.add_argument("--fail-on-new-mutation-risk", action="store_true",
                        help="Fail for new mutation violations relative to the baseline")
    parser.add_argument("--max-mutation-violations", type=int, help="Maximum allowed cases with an incorrect mutation proposal")
    args = parser.parse_args(argv)
    action_minima = {}
    for specification in args.min_action_exact_match:
        action, _, value = specification.partition("=")
        try:
            minimum = float(value)
            if action not in TOOLS or action in action_minima or not 0 <= minimum <= 1:
                raise ValueError
        except ValueError:
            parser.error("--min-action-exact-match requires a unique known ACTION and fraction from 0 to 1")
        action_minima[action] = minimum
    if args.min_exact_match is not None and not 0 <= args.min_exact_match <= 1:
        parser.error("--min-exact-match must be a finite fraction between 0 and 1")
    if args.min_prediction_coverage is not None and not 0 <= args.min_prediction_coverage <= 1:
        parser.error("--min-prediction-coverage must be a finite fraction between 0 and 1")
    if args.max_mutation_violations is not None and args.max_mutation_violations < 0:
        parser.error("--max-mutation-violations must be nonnegative")
    if args.fail_on_regression and not args.baseline:
        parser.error("--fail-on-regression requires --baseline")
    if args.fail_on_new_mutation_risk and not args.baseline:
        parser.error("--fail-on-new-mutation-risk requires --baseline")
    try:
        def read_predictions(path):
            return json.loads(path.read_text(encoding="utf-8"),
                              object_pairs_hook=unique_json_fields, parse_constant=_reject_constant,
                              parse_float=_parse_finite_float)
        predictions = read_predictions(args.predictions)
        cases = checked_inputs()[-1]
        report = score_predictions(cases, predictions)
        if set(action_minima) - set(report["by_action"]):
            raise ValueError("Action quality gate requires fixtures for every requested action")
        if args.baseline:
            report["comparison"] = compare_predictions(cases, read_predictions(args.baseline), predictions)
    except (OSError, ValueError, RecursionError) as exc:
        parser.error(str(exc))
    violations = []
    if args.min_exact_match is not None and report["exact_match"] < args.min_exact_match:
        violations.append("exact_match_below_minimum")
    for action, minimum in sorted(action_minima.items()):
        if report["by_action"][action]["exact_match"] < minimum:
            violations.append(f"action_exact_match_below_minimum:{action}")
    if args.min_prediction_coverage is not None and report["prediction_coverage"] < args.min_prediction_coverage:
        violations.append("prediction_coverage_below_minimum")
    if args.fail_on_regression and report["comparison"]["regressed"]:
        violations.append("paired_regression")
    if args.fail_on_new_mutation_risk and report["comparison"]["new_mutation_risks"]:
        violations.append("new_mutation_risk")
    if (args.max_mutation_violations is not None
            and report["mutation_violation_cases"] > args.max_mutation_violations):
        violations.append("mutation_violations_above_maximum")
    if (args.min_exact_match is not None or args.fail_on_regression or args.fail_on_new_mutation_risk
            or args.max_mutation_violations is not None or args.min_prediction_coverage is not None or action_minima):
        report["quality_gate"] = {"passed": not violations, "violations": violations}
    print(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))
    return 1 if violations else 0


if __name__ == "__main__":
    raise SystemExit(main())
