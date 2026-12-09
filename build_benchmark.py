"""Build a Kaggle-ready notebook with the repository's extra support cases."""
import argparse
import ast
import json
import math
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


def check_case(case):
    """Fail before export if a fixture would teach or score an incoherent decision."""
    def invalid(problem):
        raise ValueError(f"{case.get('name', '<unnamed case>') if isinstance(case, dict) else '<case>'}: {problem}")

    if not isinstance(case, dict) or not all(isinstance(case.get(k), str) and case[k].strip()
                                              for k in ("name", "customer")):
        invalid("name and customer message must be nonblank strings")
    state, expected = case.get("state"), case.get("expected")
    if not isinstance(state, dict) or not isinstance(expected, dict):
        invalid("state and expected must be objects")
    if not isinstance(state.get("order_id"), str) or not state["order_id"].strip():
        invalid("order ID must be a nonblank string")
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



def build():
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
    cases = ast.literal_eval(node.value)
    paths = sorted((ROOT / "cases").glob("*.json"))
    if not paths:
        raise ValueError("No supplemental cases found")
    for path in paths:
        cases.append(json.loads(path.read_text(encoding="utf-8")))
    for case in cases:
        check_case(case)
    for key in ("name", "order_id"):
        values = [c["name"] if key == "name" else c["state"][key] for c in cases]
        if len(set(values)) != len(values):
            raise ValueError(f"Duplicate {key} in benchmark")
    # Embed the data so the exported notebook can run independently on Kaggle.
    lines = source.splitlines(keepends=True)
    payload = json.dumps(cases, ensure_ascii=False)
    lines[node.lineno - 1 : node.end_lineno] = [f"CASES = json.loads({payload!r})\n"]
    cell["source"] = "".join(lines).splitlines(keepends=True)
    return notebook


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="New .ipynb file to create")
    output = parser.parse_args().output
    if output.suffix != ".ipynb":
        parser.error("Output must have the .ipynb extension")
    notebook = build()
    with output.open("x", encoding="utf-8") as stream:
        json.dump(notebook, stream, ensure_ascii=False, indent=1)
        stream.write("\n")
