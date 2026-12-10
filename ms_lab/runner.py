"""Run every sample of a use case against each model and store raw results as JSONL."""
import json

from . import config
from .providers import complete
from .scoring import score


def run(uc_name, model_names, repeats=1, limit=None):
    uc, all_models = config.use_cases()[uc_name], config.models()
    data = config.samples(uc_name)[:limit]
    (config.ROOT / "results").mkdir(exist_ok=True)
    for name in model_names:
        if name not in all_models:
            raise SystemExit(f"Unknown model '{name}'. Known: {', '.join(all_models)}")
        rows = []
        for s in data:
            user = f"Context:\n{s['context']}\n\nQuestion: {s['prompt']}" if s.get("context") else s["prompt"]
            for rep in range(repeats):
                c = complete(name, all_models[name], uc["system_prompt"], user, s, uc.get("max_output_tokens", 300))
                sc, det = (0.0, {"error": c.error}) if c.error else score(s, c.text)
                rows.append({"sample": s["id"], "repeat": rep, "score": sc, "details": det,
                             "latency_s": round(c.latency_s, 3), "in_tokens": c.in_tokens,
                             "out_tokens": c.out_tokens, "output": c.text, "error": c.error})
        path = config.ROOT / "results" / f"{uc_name}__{name}.jsonl"
        path.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
        q = sum(r["score"] for r in rows) / len(rows)
        errs = sum(1 for r in rows if r["error"])
        print(f"  {name:<18} quality={q:.2f}  errors={errs}  -> {path.relative_to(config.ROOT)}")
