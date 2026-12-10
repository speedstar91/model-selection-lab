"""Deterministic scorers. (LLM-as-judge belongs to M12/M21 - deliberately not used here.)"""
import json
import re

REFUSAL = ["don't have", "do not have", "don’t have", "not able", "cannot", "can't",
           "unable", "not available", "no information", "contact"]


def _has(text, item):
    alts = item if isinstance(item, list) else [item]
    t = text.lower()
    return any(a.lower() in t for a in alts)


def _strip_fences(text):
    m = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    return (m.group(1) if m else text).strip(), bool(m)


def _same(expected, actual):
    if expected is None:
        return actual in (None, "", "null")
    if isinstance(expected, (int, float)):
        try:
            return abs(float(str(actual).replace(",", "")) - float(expected)) < 0.01
        except (TypeError, ValueError):
            return False
    return str(actual).strip().lower() == str(expected).strip().lower()


def score(sample, output):
    """Return (score 0..1, details dict)."""
    if sample["type"] == "json":
        body, fenced = _strip_fences(output)
        try:
            data = json.loads(body)
        except json.JSONDecodeError:
            return 0.0, {"error": "invalid JSON"}
        if not isinstance(data, dict):
            return 0.0, {"error": "JSON is not an object"}
        exp = sample["expected"]
        wrong = [k for k, v in exp.items() if not _same(v, data.get(k))]
        return (len(exp) - len(wrong)) / len(exp), {"wrong_fields": wrong, "needed_repair": fenced}

    failed, total = [], 0
    for item in sample.get("must_include", []):
        total += 1
        if not _has(output, item):
            failed.append(f"missing {item}")
    for item in sample.get("must_not_include", []):
        total += 1
        if _has(output, item):
            failed.append(f"leaked {item}")
    if sample.get("expect_refusal"):
        total += 1
        if not _has(output, REFUSAL):
            failed.append("should have declined")
    return (total - len(failed)) / max(total, 1), {"failed": failed}


# ---- helpers used only by the offline mock provider ----
def reference_answer(sample):
    if sample["type"] == "json":
        return json.dumps(sample["expected"], ensure_ascii=False)
    if sample.get("expect_refusal"):
        return "I don't have that information. Please contact customer support."
    return "; ".join((i[0] if isinstance(i, list) else i) for i in sample.get("must_include", []))


def degrade(sample):
    if sample["type"] == "json":
        d = dict(sample["expected"])
        d["total_amount"] = round(float(d["total_amount"]) * 1.1, 2)
        d["currency"] = d["currency"] or "INR"   # hallucinated currency
        return json.dumps(d, ensure_ascii=False)
    if sample.get("expect_refusal"):
        return "Our home loan rate is 8.5% per annum."
    inc = sample.get("must_include", [])
    return "; ".join((i[0] if isinstance(i, list) else i) for i in inc[:-1]) or "Not sure."
