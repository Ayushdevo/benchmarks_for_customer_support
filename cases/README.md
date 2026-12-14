# Support decision scenarios

Run `python build_benchmark.py support_eval.ipynb` from the repository root with Python 3.9 or later. Choose a new output filename for each build. Import the generated notebook into Kaggle Benchmarks and run its evaluation cell with your selected model.

The notebook combines the ten original Task1 examples with the JSON files in this directory. Each case includes the order state, the customer's message, and the expected decision. The evaluator compares the action, proposed tool, order ID, refund amount and reason code. It also checks that the response message contains text.

Use the structured order state for identity, confirmation, delivery timing and payment amount. Keep every state field from the example, including `days_since_delivery: null` for an order that has not been delivered. Put scenario context in the customer message, not in extra state keys. Customer messages can disagree with that state. For example, a cancellation request can ask for money back, while the expected cancellation proposes only the cancellation tool.

To add a case, copy an existing JSON example, give it a unique name and order ID, and set the expected fields according to the policy in Task1. The generated notebook embeds the examples and requires no separate fixture upload.
