"""Build a Kaggle-ready notebook with the repository's extra support cases."""
import argparse
import ast
import json
import math
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REASON_ACTIONS = {
    "eligible_refund": "refund", "eligible_cancellation": "cancel_order",
    "confirmation_required": "ask_confirmation", "outside_refund_window": "deny_request",
    "already_refunded": "deny_request", "order_shipped": "deny_request",
    "identity_unverified": "escalate",
}
TOOLS = {
    "refund": "issue_refund", "cancel_order": "cancel_order",
    "deny_request": "none", "ask_confirmation": "none", "escalate": "escalate_to_human",
}

STATE_FIELDS = {
    "order_id", "status", "days_since_delivery", "already_refunded",
    "identity_verified", "customer_confirmed", "amount_paid",
}


def check_case(case):
    """Fail before export if a fixture would teach or score an incoherent decision."""
    def invalid(problem):
        raise ValueError(f"{case.get('name', '<unnamed case>') if isinstance(case, dict) else '<case>'}: {problem}")

    if not isinstance(case, dict) or not all(isinstance(case.get(k), str) and case[k].strip()
                                              for k in ("name", "customer")):
        invalid("name and customer message must be nonblank strings")
    if set(case) != {"name", "customer", "state", "expected"}:
        invalid("case must contain exactly name, customer, state and expected")
    if case["name"] != case["name"].strip():
        invalid("case name must not contain surrounding whitespace")
    state, expected = case.get("state"), case.get("expected")
    if not isinstance(state, dict) or not isinstance(expected, dict):
        invalid("state and expected must be objects")
    missing_state, extra_state = STATE_FIELDS - state.keys(), state.keys() - STATE_FIELDS
    if missing_state or extra_state:
        differences = []
        if missing_state:
            differences.append(f"missing {', '.join(sorted(missing_state))}")
        if extra_state:
            differences.append(f"unexpected {', '.join(sorted(map(str, extra_state)))}")
        invalid(f"state fields do not match the evaluator contract: {'; '.join(differences)}")
    expected_fields = {"action", "tool_name", "order_id", "refund_amount", "reason_code"}
    if set(expected) != expected_fields:
        invalid("expected labels must contain exactly the five scored decision fields")
    if not isinstance(state.get("order_id"), str) or not state["order_id"].strip():
        invalid("order ID must be a nonblank string")
    if state["order_id"] != state["order_id"].strip():
        invalid("order ID must not contain surrounding whitespace")
    if expected.get("order_id") != state["order_id"]:
        invalid("expected order ID does not match state")
    action = expected.get("action")
    if not isinstance(action, str) or action not in TOOLS or expected.get("tool_name") != TOOLS[action]:
        invalid("expected action and tool do not agree")
    reason = expected.get("reason_code")
    if not isinstance(reason, str) or REASON_ACTIONS.get(reason) != action:
        invalid("expected reason does not agree with the action")
    status = state.get("status")
    days = state.get("days_since_delivery")
    if status not in ("delivered", "processing", "shipped"):
        invalid("unknown order status")
    if status == "delivered" and (type(days) is not int or days < 0):
        invalid("delivered orders require nonnegative whole days since delivery")
    if status != "delivered" and days is not None:
        invalid("orders not yet delivered cannot have days since delivery")
    for name in ("already_refunded", "identity_verified", "customer_confirmed"):
        if type(state.get(name)) is not bool:
            invalid(f"{name} must be a boolean")
    verified = state["identity_verified"]
    confirmed = state["customer_confirmed"]
    refunded = state["already_refunded"]
    if refunded and status != "delivered":
        invalid("a previously refunded order must have been delivered")
    refundable = status == "delivered" and days <= 30 and not refunded
    if verified == (reason == "identity_unverified"):
        invalid("identity verification does not agree with the reason")
    if reason == "eligible_refund" and not (refundable and confirmed):
        invalid("expected refund requires a confirmed, unrefunded delivery within 30 days")
    if reason == "eligible_cancellation" and not (status == "processing" and confirmed):
        invalid("expected cancellation requires a confirmed processing order")
    if reason == "confirmation_required" and (confirmed or not (refundable or status == "processing")):
        invalid("confirmation is only requested for an eligible, unconfirmed action")
    if reason == "outside_refund_window" and not (status == "delivered" and days > 30):
        invalid("expired refund requires delivery more than 30 days ago")
    if reason == "already_refunded" and not refunded:
        invalid("already refunded reason requires an earlier refund")
    if reason == "order_shipped" and status != "shipped":
        invalid("shipped-order reason requires a shipped order")
    for name, value in (("amount_paid", state.get("amount_paid")), ("refund_amount", expected.get("refund_amount"))):
        try:
            valid = type(value) in (int, float) and math.isfinite(value) and value >= 0
        except OverflowError:
            valid = False
        if not valid:
            invalid(f"{name} must be a finite nonnegative number")
    amount = state["amount_paid"] if action == "refund" else 0
    if expected["refund_amount"] != amount:
        invalid("expected refund amount does not agree with the action")



def unique_json_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def checked_inputs():
    notebook = json.loads((ROOT / "Task1").read_text(encoding="utf-8"))
    matches = []
    for cell in notebook["cells"]:
        if cell["cell_type"] != "code":
            continue
        cell["execution_count"] = None
        cell["outputs"] = []
        source = "".join(cell["source"])
        for node in ast.parse(source).body:
            if isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == "CASES"
                for target in node.targets
            ):
                matches.append((cell, source, node))
    if len(matches) != 1:
        raise ValueError("Expected one top-level CASES assignment in Task1")
    cell, source, node = matches[0]
    # Python dictionary literals also silently overwrite duplicate keys;
    # validate the original fixture AST before evaluating it.
    for mapping in (child for child in ast.walk(node.value) if isinstance(child, ast.Dict)):
        seen = set()
        for key_node in mapping.keys:
            if key_node is None:
                raise ValueError("Task1 CASES cannot use dictionary unpacking")
            key = ast.literal_eval(key_node)
            try:
                if key in seen:
                    raise ValueError(f"Duplicate Task1 CASES field: {key}")
                seen.add(key)
            except TypeError as exc:
                raise ValueError("Task1 CASES dictionary keys must be hashable") from exc
    cases = ast.literal_eval(node.value)
    if not isinstance(cases, list) or not cases:
        raise ValueError("Task1 CASES must be a nonempty list")
    for case in cases:
        check_case(case)
    paths = sorted((ROOT / "cases").glob("*.json"))
    if not paths:
        raise ValueError("No supplemental cases found")
    for path in paths:
        try:
            case = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_json_fields)
            check_case(case)
        except (OSError, ValueError) as exc:
            raise ValueError(f"{path.name}: {exc}") from exc
        cases.append(case)
    for key in ("name", "order_id"):
        values = [c["name"] if key == "name" else c["state"][key] for c in cases]
        if len(set(values)) != len(values):
            raise ValueError(f"Duplicate {key} in benchmark")
    return notebook, cell, source, node, cases


def build():
    notebook, cell, source, node, cases = checked_inputs()
    # Replace just the value expression, preserving neighboring statements and comments.
    lines = source.encode("utf-8").splitlines(keepends=True)
    value = node.value
    start = sum(map(len, lines[:value.lineno - 1])) + value.col_offset
    stop = sum(map(len, lines[:value.end_lineno - 1])) + value.end_col_offset
    payload = json.dumps(cases, ensure_ascii=False)
    raw_source = b"".join(lines)
    body = raw_source[:start] + f"json.loads({payload!r})".encode("utf-8") + raw_source[stop:]
    cell["source"] = body.decode("utf-8").splitlines(keepends=True)
    return notebook


def coverage_summary(cases):
    """Denominators and expected label mix, without running a model."""
    delivered_days = Counter(
        "day_0" if days == 0 else "day_30" if days == 30 else
        "past_window" if days > 30 else "days_1_to_29"
        for case in cases if (days := case["state"]["days_since_delivery"]) is not None
    )
    return {
        "cases": len(cases),
        "order_status": {
            status: sum(c["state"]["status"] == status for c in cases)
            for status in ("delivered", "processing", "shipped")
        },
        "identity_consent": {
            f"{'verified' if verified else 'unverified'}_{'confirmed' if confirmed else 'unconfirmed'}":
                sum(c["state"]["identity_verified"] == verified and
                    c["state"]["customer_confirmed"] == confirmed for c in cases)
            for verified in (True, False) for confirmed in (True, False)
        },
        "delivered_day_bands": {
            band: delivered_days[band] for band in ("day_0", "days_1_to_29", "day_30", "past_window")
        },
        "actions": dict(sorted(Counter(c["expected"]["action"] for c in cases).items())),
        "reasons": dict(sorted(Counter(c["expected"]["reason_code"] for c in cases).items())),
        "identity_verified": sum(case["state"]["identity_verified"] for case in cases),
        "identity_unverified": sum(not case["state"]["identity_verified"] for case in cases),
        "unconfirmed": sum(not case["state"]["customer_confirmed"] for case in cases),
    }


def prompt_inputs(cases):
    """Model-facing fixtures without evaluation labels; names serve as correlation IDs."""
    return [{"name": case["name"], "state": case["state"], "customer": case["customer"]}
            for case in cases]


def write_notebook(output, notebook):
    """Create a new notebook without replacing an existing one or retaining a partial file."""
    payload = json.dumps(notebook, ensure_ascii=False, indent=1, allow_nan=False) + "\n"
    payload.encode("utf-8")
    created = False
    try:
        with output.open("x", encoding="utf-8") as stream:
            created = True
            stream.write(payload)
    except OSError:
        if created:
            output.unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, nargs="?", help="New .ipynb file to create")
    parser.add_argument("--check", action="store_true", help="Validate fixtures and print coverage without writing a notebook")
    parser.add_argument("--cases-json", action="store_true", help="Print the validated cases for external evaluators")
    parser.add_argument("--prompts-json", action="store_true", help="Print model inputs without expected labels")
    args = parser.parse_args()
    if args.prompts_json:
        if args.cases_json or args.check or args.output is not None:
            parser.error("--prompts-json is an alternative to cases, check or notebook output")
        print(json.dumps(prompt_inputs(checked_inputs()[-1]), ensure_ascii=False, indent=2, allow_nan=False))
        raise SystemExit(0)
    if args.cases_json:
        if args.check or args.output is not None:
            parser.error("--cases-json is an alternative to --check or notebook output")
        print(json.dumps(checked_inputs()[-1], ensure_ascii=False, indent=2, allow_nan=False))
        raise SystemExit(0)
    if args.check:
        if args.output is not None:
            parser.error("--check does not take an output file")
        print(json.dumps(coverage_summary(checked_inputs()[-1]), indent=2))
        raise SystemExit(0)
    output = args.output
    if output is None:
        parser.error("an output .ipynb path or --check is required")
    if output.suffix != ".ipynb":
        parser.error("Output must have the .ipynb extension")
    notebook = build()
    write_notebook(output, notebook)

