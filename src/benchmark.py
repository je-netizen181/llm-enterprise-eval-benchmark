import argparse
import json
import time
from pathlib import Path
from typing import Any

from src.evaluator import evaluate_extraction

MODEL_CONFIGS: dict[str, dict[str, Any]] = {
    "openai/gpt-4o": {"input_per_1m": 2.50, "output_per_1m": 10.00, "base_latency_ms": 680.0, "mock_accuracy": 0.96},
    "openai/gpt-4o-mini": {"input_per_1m": 0.15, "output_per_1m": 0.60, "base_latency_ms": 340.0, "mock_accuracy": 0.87},
    "anthropic/claude-3-7-sonnet-latest": {"input_per_1m": 3.00, "output_per_1m": 15.00, "base_latency_ms": 740.0, "mock_accuracy": 0.97},
    "anthropic/claude-3-5-haiku-latest": {"input_per_1m": 0.80, "output_per_1m": 4.00, "base_latency_ms": 390.0, "mock_accuracy": 0.89},
    "mistral/mistral-large-latest": {"input_per_1m": 2.00, "output_per_1m": 6.00, "base_latency_ms": 590.0, "mock_accuracy": 0.94},
    "mistral/mistral-small-latest": {"input_per_1m": 0.20, "output_per_1m": 0.60, "base_latency_ms": 310.0, "mock_accuracy": 0.86},
}

SYSTEM_PROMPT = (
    "Extract contract fields strictly as JSON: term_months (int), annual_value_usd (float), "
    "termination_notice_days (int), liability_cap_months (float), governing_law (str), complexity_tier ('standard' or 'complex')."
)


def estimate_cost_usd(model: str, prompt_tokens: int, completion_tokens: int, volume: int = 10_000, n_items: int = 1) -> float:
    cfg = MODEL_CONFIGS[model]
    run_cost = (prompt_tokens / 1_000_000) * cfg["input_per_1m"] + (completion_tokens / 1_000_000) * cfg["output_per_1m"]
    return round((run_cost / max(n_items, 1)) * volume, 2)


def _mock_predict(contract: dict[str, Any], model: str) -> tuple[dict[str, Any], int, int, float]:
    cfg = MODEL_CONFIGS[model]
    expected = dict(contract["expected"])
    is_complex = contract.get("difficulty") == "complex"
    predicted = dict(expected)
    if cfg["mock_accuracy"] < 0.90 and is_complex:
        predicted["termination_notice_days"] = max(15, int(expected["termination_notice_days"]) // 2)
    latency_ms = round(cfg["base_latency_ms"] * (1.2 if is_complex else 0.95), 1)
    return predicted, 140 + len(contract["text"]) // 4, 65, latency_ms


def _live_predict(contract: dict[str, Any], model: str) -> tuple[dict[str, Any], int, int, float]:
    import litellm
    start = time.perf_counter()
    res = litellm.completion(
        model=model,
        messages=[{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": contract["text"]}],
        response_format={"type": "json_object"},
        temperature=0,
    )
    ms = round((time.perf_counter() - start) * 1000, 1)
    pred = json.loads(res.choices[0].message.content or "{}")
    usage = getattr(res, "usage", None)
    return pred, getattr(usage, "prompt_tokens", 150) or 150, getattr(usage, "completion_tokens", 70) or 70, ms


def run_benchmark(dataset_path: Path, mock: bool = False, volume: int = 10_000) -> list[dict[str, Any]]:
    contracts = json.loads(dataset_path.read_text(encoding="utf-8"))
    rows: list[dict[str, Any]] = []
    n = len(contracts)
    for model in MODEL_CONFIGS:
        accs, crits, lats, p_sum, c_sum, valid = [], [], [], 0, 0, 0
        for item in contracts:
            pred, p_tok, c_tok, lat = _mock_predict(item, model) if mock else _live_predict(item, model)
            ev = evaluate_extraction(pred, item["expected"])
            if ev["schema_valid"]:
                valid += 1
            accs.append(ev["field_accuracy"])
            crits.append(ev["critical_accuracy"])
            lats.append(lat)
            p_sum += p_tok
            c_sum += c_tok
        rows.append({
            "model": model,
            "schema_pass": round(valid / max(n, 1), 2),
            "field_acc": round(sum(accs) / max(n, 1), 3),
            "critical_acc": round(sum(crits) / max(n, 1), 3),
            "avg_latency_ms": round(sum(lats) / max(n, 1), 1),
            f"cost_{volume}_usd": estimate_cost_usd(model, p_sum, c_sum, volume=volume, n_items=n),
        })
    return rows


def save_reports(rows: list[dict[str, Any]], out_dir: Path, volume: int = 10_000) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "benchmark_summary.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
    ck = f"cost_{volume}_usd"
    lines = [
        "# Enterprise LLM Benchmark Summary",
        "",
        f"| Model | Schema Pass | Field Acc. | Critical Acc. | Avg Latency | Cost / {volume} Contracts |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in rows:
        lines.append(
            f"| `{r['model']}` | {r['schema_pass']*100:.0f}% | {r['field_acc']*100:.1f}% | "
            f"{r['critical_acc']*100:.1f}% | {r['avg_latency_ms']:.0f} ms | ${r[ck]:.2f} |"
        )
    (out_dir / "benchmark_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--mock", action="store_true")
    p.add_argument("--volume", type=int, default=10_000)
    p.add_argument("--dataset", type=Path, default=Path("data/contracts_dataset.json"))
    p.add_argument("--output-dir", type=Path, default=Path("results"))
    args = p.parse_args()
    rows = run_benchmark(args.dataset, mock=args.mock, volume=args.volume)
    save_reports(rows, args.output_dir, volume=args.volume)
    print((args.output_dir / "benchmark_summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()