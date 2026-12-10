"""One function to call any model. Pure standard library (urllib): nothing compiled, so it
runs on locked-down laptops. Protocols: anthropic (Messages API), openai_compat (OpenAI-style
/chat/completions: OpenAI, Ollama, vLLM, Groq, Together ...) and an offline mock."""
import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass

from . import scoring


@dataclass
class Completion:
    text: str
    in_tokens: int
    out_tokens: int
    latency_s: float
    error: str | None = None


def _post(url, headers, body, timeout=120):
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"content-type": "application/json", **headers})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"HTTP {e.code}: {e.read().decode(errors='replace')[:300]}") from None
    except urllib.error.URLError as e:
        raise RuntimeError(f"cannot reach {url}: {e.reason}") from None


def _key(cfg):
    env = cfg.get("api_key_env")
    if not env:
        return None
    k = os.environ.get(env)
    if not k:
        raise RuntimeError(f"environment variable {env} is not set (add it to .env)")
    return k


def _anthropic(cfg, system, user, max_tokens):
    body = {"model": cfg["model"], "max_tokens": max_tokens, "system": system,
            "messages": [{"role": "user", "content": user}]}
    if cfg.get("temperature", 0) is not None:
        body["temperature"] = cfg.get("temperature", 0)
    r = _post(cfg.get("base_url", "https://api.anthropic.com") + "/v1/messages",
              {"x-api-key": _key(cfg), "anthropic-version": "2023-06-01"}, body)
    text = "".join(b.get("text", "") for b in r.get("content", []) if b.get("type") == "text")
    u = r.get("usage", {})
    return text, u.get("input_tokens", 0), u.get("output_tokens", 0)


def _openai_compat(cfg, system, user, max_tokens):
    body = {"model": cfg["model"], "max_tokens": max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    if cfg.get("temperature", 0) is not None:
        body["temperature"] = cfg.get("temperature", 0)
    key = _key(cfg)
    r = _post(cfg["base_url"].rstrip("/") + "/chat/completions", {"authorization": f"Bearer {key}"} if key else {}, body)
    text = r["choices"][0]["message"].get("content") or ""
    u = r.get("usage") or {}
    return text, u.get("prompt_tokens") or (len(system) + len(user)) // 4, u.get("completion_tokens") or max(1, len(text) // 4)


def complete(name, cfg, system, user, sample, max_tokens=300):
    if cfg["provider"] == "mock":
        return _mock(name, cfg, system, user, sample)
    fn = {"anthropic": _anthropic, "openai_compat": _openai_compat}.get(cfg["provider"])
    if fn is None:
        return Completion("", 0, 0, 0.0, error=f"unknown provider '{cfg['provider']}' (use anthropic, openai_compat or mock)")
    t0 = time.perf_counter()
    try:
        text, i, o = fn(cfg, system, user, max_tokens)
    except Exception as e:  # keep the run going; the error is recorded and scored 0
        return Completion("", 0, 0, time.perf_counter() - t0, error=str(e))
    return Completion(text, i, o, time.perf_counter() - t0)


def _mock(name, cfg, system, user, sample):
    h = int(hashlib.md5(f"{name}:{sample['id']}".encode()).hexdigest(), 16) % 100
    text = scoring.degrade(sample) if h < cfg.get("mock_error_rate", 0) * 100 else scoring.reference_answer(sample)
    in_tok, out_tok = (len(system) + len(user)) // 4, max(1, len(text) // 4)
    return Completion(text, in_tok, out_tok, cfg.get("mock_ttft", 0.4) + out_tok / cfg.get("mock_tps", 80))
