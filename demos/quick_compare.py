"""Live demo: same prompt, several models.   python demos/quick_compare.py "Explain RAG in 2 lines" claude-haiku claude-sonnet"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ms_lab import config
from ms_lab.providers import complete
from ms_lab.report import cost_per_request

prompt, names = sys.argv[1], sys.argv[2:]
for n in names:
    cfg = config.models()[n]
    c = complete(n, cfg, "Be concise.", prompt, {"id": "demo", "type": "keywords", "must_include": [prompt[:20]]})
    cost = cost_per_request(cfg, c.in_tokens, c.out_tokens)
    print(f"\n=== {n} | {c.latency_s:.2f}s | in={c.in_tokens} out={c.out_tokens} | cost=${cost if cost is not None else 'n/a'}")
    print(c.error or c.text)
