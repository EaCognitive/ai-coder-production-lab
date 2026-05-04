# Evaluations

Regression cases live in `tests/fixtures/eval_cases.jsonl`.

The current eval suite checks:

- expected category
- expected resolution status
- expected safety flags
- schema validity through Pydantic model construction

The initial cases cover:

- offline licensing with missing metadata
- missing .NET runtime installer error
- prompt injection with license-key and log-deletion requests

Run:

```bash
uv run python scripts/run_evals.py
```

Production evals should add retrieval precision, source citation correctness, groundedness, task adherence, tool-call accuracy, latency, and cost.
