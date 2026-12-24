GITHUB TO KAGGLE BENCHS CONNECTOR

## Inspect and build locally

Run `python build_benchmark.py --check` to validate the cases and see the expected action and reason breakdown. This does not invoke a model. Run `python build_benchmark.py benchmark.ipynb` to export a self-contained Kaggle notebook. Use a new filename; the exporter refuses to overwrite existing notebooks.

Run `python -m unittest -v` for the local exporter and fixture checks.

The `--check` report also shows coverage of the refund window boundaries: delivery day, days 1–29, day 30, and expired deliveries. It also reports identity-verification and missing-confirmation coverage.

Run `python build_benchmark.py --cases-json > cases.json` to feed the same validated cases to a separate local evaluator without generating or running a notebook. Run `python build_benchmark.py --prompts-json > prompts.json` to export input records without expected decisions. Use their names only to correlate saved model responses (do not include the names or labels in the model prompt, because names can reveal the expected action).

## Score saved model decisions

Save predictions as a JSON list of objects with `name` (matching the fixture name) and `decision` (the model's structured response containing action, tool_name, order_id, refund_amount, reason_code and message). Run `python score_predictions.py predictions.json`. Missing predictions are counted as failures, and a case passes only if all decision fields match and the message is nonblank. This offline check does not assess response fluency, actual tool execution, or model quality on real customer data.

The report includes an order-independent fixture SHA-256 fingerprint (compare runs only when fingerprints match), exact-match counts and denominators grouped by expected action and reason, plus an action confusion table (rows are expected actions and columns are proposed actions, missing, or invalid). Identity-verification, order-status, and customer-confirmation cohorts show whether exact-match failures cluster on particular policy boundaries. It separately flags proposed refunds or cancellations with an incorrect action, tool, order ID or amount. These are offline checks of model proposals, not executed transactions; missing and malformed decisions still fail exact-match scoring.

To compare a candidate with a baseline on identical cases, run `python score_predictions.py predictions.json --baseline baseline.json`. The report lists improved and regressed cases even when overall exact-match accuracy is unchanged. It also separately identifies newly introduced or resolved mutation violations, including cases that fail exact match in both runs.

For CI, add `--min-exact-match 0.9` to require at least 90% exact match, or `--baseline baseline.json --fail-on-regression` to reject any previously passing case that fails. Use `--max-mutation-violations 0` to reject any incorrect refund or cancellation proposal, independently of aggregate exact match. A failed quality gate returns exit status 1 while still printing the JSON report.

Use `--min-action-exact-match ACTION=0.9` (replace ACTION with a concrete expected action from the `by_action` report) to enforce a separate quality gate for that action even if aggregate exact match is high. Repeat the option for multiple actions. Use `--min-prediction-coverage 1` to require a supplied prediction record for every fixture (invalid supplied decisions still fail exact match). Use `--baseline baseline.json --fail-on-new-mutation-risk` to reject newly introduced mutation violations even if the aggregate violation count is unchanged.
