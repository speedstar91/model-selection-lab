"""Loading configuration and datasets."""
import json
import os
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_env():
    """Minimal .env reader (no dependency). Existing environment variables win."""
    f = ROOT / ".env"
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                if v.strip():
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def _yaml(rel):
    return yaml.safe_load((ROOT / rel).read_text(encoding="utf-8"))


def models():
    return _yaml("config/models.yaml")["models"]


def use_cases():
    return _yaml("config/use_cases.yaml")


def selection(uc):
    path = ROOT / "selection" / f"{uc}.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8")) if path.exists() else {}


def samples(uc):
    path = ROOT / use_cases()[uc]["data"]
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]

load_env()
