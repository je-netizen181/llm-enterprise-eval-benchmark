# llm-enterprise-eval-benchmark

Multi-provider enterprise LLM benchmark comparing **accuracy**, **critical-clause reliability**, **latency**, and **unit economics** (cost per 10,000 contracts) for B2B contract clause extraction.

## Why This Matters (Business Value)
In enterprise deployments, picking the largest model by default inflates inference costs by **10× to 20×** with diminishing returns on standard documents, while blindly using small models introduces unacceptable risk on **critical clauses** (`termination_notice_days`, `liability_cap_months`).

This benchmark enables **cost-performance arbitrage** and **tiered model routing**:
* **Standard contracts** → route to fast, low-cost models (`gpt-4o-mini`, `mistral-small-latest`) to slash unit costs (~$0.68–$0.78 per 10k contracts).
* **Complex / high-risk contracts** → escalate to frontier models (`claude-3-7-sonnet`, `gpt-4o`, `mistral-large-latest`) to protect legal compliance.

## Quickstart (No API Keys Required)

```bash
pip install -r requirements.txt
PYTHONPATH=. python3 -m pytest -v
PYTHONPATH=. python3 -m src.benchmark --mock

```

Outputs are automatically written to `results/benchmark_summary.json` and `results/benchmark_summary.md`.

## Architecture
* `src/schemas.py` — Deterministic Pydantic output contract (`ContractExtraction`).
* `src/evaluator.py` — Strict schema validation + overall & critical-field accuracy scoring.
* `src/benchmark.py` — Multi-provider runner (`--mock` and live via `litellm`) with latency & unit-economics projections.
* `data/contracts_dataset.json` — Standard and complex B2B contract test cases.
* `tests/test_evaluator.py` — Unit tests for evaluation logic.