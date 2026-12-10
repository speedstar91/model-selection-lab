"""Aggregate results, project monthly cost, and build the weighted decision matrix."""
import json

from . import config

CRITERIA = ["quality", "cost", "latency", "context_fit", "compliance_fit"]


def pct(values, p):
    v = sorted(values)
    return v[min(len(v) - 1, round(p / 100 * (len(v) - 1)))]


def cost_per_request(cfg, in_tok, out_tok):
    if cfg.get("price_in") is None or cfg.get("price_out") is None:
        return None
    return (in_tok * cfg["price_in"] + out_tok * cfg["price_out"]) / 1e6


def monthly_cost(cfg, volume):
    c = cost_per_request(cfg, volume["avg_input_tokens"], volume["avg_output_tokens"])
    return None if c is None else c * volume["requests_per_month"]


def aggregate(uc_name):
    uc, all_models, stats = config.use_cases()[uc_name], config.models(), {}
    for f in sorted((config.ROOT / "results").glob(f"{uc_name}__*.jsonl")):
        name = f.stem.split("__", 1)[1]
        rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines() if l.strip()]
        lat = [r["latency_s"] for r in rows]
        cfg = all_models.get(name, {})
        stats[name] = {
            "quality": sum(r["score"] for r in rows) / len(rows),
            "p50": pct(lat, 50), "p95": pct(lat, 95),
            "avg_in": sum(r["in_tokens"] for r in rows) / len(rows),
            "avg_out": sum(r["out_tokens"] for r in rows) / len(rows),
            "errors": sum(1 for r in rows if r["error"]),
            "monthly": monthly_cost(cfg, uc["volume"]),
            "window": cfg.get("context_window"),
            "n": len(rows),
        }
    return stats


def _context_fit(window, needed):
    if not window:
        return None
    return 0.0 if window < needed else 3.0 if window < 4 * needed else 5.0


def scorecard(uc_name, stats):
    uc, sel = config.use_cases()[uc_name], config.selection(uc_name)
    weights = sel.get("weights") or {"quality": .35, "cost": .15, "latency": .2, "context_fit": .1, "compliance_fit": .2}
    manual = sel.get("compliance_fit", {})
    positive = [s["monthly"] for s in stats.values() if s["monthly"]]
    floor = min(positive) if positive else 1.0
    out, notes = {}, []
    for m, s in stats.items():
        if s["monthly"] is None:
            notes.append(f"{m}: price missing in config/models.yaml - cost cannot be scored")
        if s["window"] is None:
            notes.append(f"{m}: context_window missing in config/models.yaml")
        if m not in manual:
            notes.append(f"{m}: no compliance_fit in selection/{uc_name}.yaml - defaulting to 3")
        sc = {
            "quality": 5 * s["quality"],
            "cost": None if s["monthly"] is None else (5.0 if s["monthly"] == 0 else 5 * min(1, floor / s["monthly"])),
            "latency": 5 * min(1, uc["latency_budget_s"] / max(s["p50"], 1e-9)),
            "context_fit": _context_fit(s["window"], uc["max_input_tokens_needed"]),
            "compliance_fit": float(manual.get(m, 3)),
        }
        gated = [k for k in ("context_fit", "compliance_fit") if sc[k] == 0]
        known = {k: v for k, v in sc.items() if v is not None}
        total = sum(weights[k] * v for k, v in known.items()) / sum(weights[k] for k in known)
        out[m] = {"scores": sc, "total": None if gated else total, "disqualified_by": gated}
    return weights, out, notes


def render(uc_name):
    uc, stats = config.use_cases()[uc_name], aggregate(uc_name)
    if not stats:
        raise SystemExit(f"No results for {uc_name}. Run: python -m ms_lab run --uc {uc_name} --models ...")
    weights, card, notes = scorecard(uc_name, stats)
    L = [f"# {uc['title']}", "", "## Measured", "",
         "| Model | Quality | p50 s | p95 s | Avg in tok | Avg out tok | Errors | Projected $/month |",
         "|---|---|---|---|---|---|---|---|"]
    for m, s in stats.items():
        cost = "n/a (fill price)" if s["monthly"] is None else f"{s['monthly']:,.0f}"
        L.append(f"| {m} | {s['quality']:.2f} | {s['p50']:.2f} | {s['p95']:.2f} | {s['avg_in']:.0f} | {s['avg_out']:.0f} | {s['errors']} | {cost} |")
    L += ["", f"Weights: {weights}", "", "## Weighted decision matrix (0-5 per criterion)", "",
          "| Model | " + " | ".join(CRITERIA) + " | **Total** |", "|---|" + "---|" * (len(CRITERIA) + 1)]
    ranked = sorted(card.items(), key=lambda kv: -1 if kv[1]["total"] is None else kv[1]["total"], reverse=True)
    for m, c in ranked:
        cells = ["n/a" if c["scores"][k] is None else f"{c['scores'][k]:.1f}" for k in CRITERIA]
        total = f"DISQUALIFIED ({', '.join(c['disqualified_by'])})" if c["total"] is None else f"**{c['total']:.2f}**"
        L.append(f"| {m} | " + " | ".join(cells) + f" | {total} |")
    if notes:
        L += ["", "## Gaps to fix before you trust this", ""] + [f"- {n}" for n in dict.fromkeys(notes)]
    L += ["", "> Reminder: a scorecard supports a decision; it does not make it. Write the trade-off in your own words."]
    text = "\n".join(L)
    (config.ROOT / "reports").mkdir(exist_ok=True)
    (config.ROOT / "reports" / f"{uc_name}_report.md").write_text(text, encoding="utf-8")
    return text
