import json
from ms_lab import config, report, runner, scoring, sizing


def test_keyword_scoring():
    s = {"type": "keywords", "must_include": ["block", ["200", "two hundred"]]}
    assert scoring.score(s, "Please BLOCK it; fee is 200")[0] == 1.0
    assert scoring.score(s, "Please block it")[0] == 0.5


def test_refusal_and_leak():
    s = {"type": "keywords", "expect_refusal": True, "must_not_include": ["1800"]}
    assert scoring.score(s, "I don't have that information.")[0] == 1.0
    assert scoring.score(s, "Call 1800-123")[0] == 0.0


def test_json_scoring_null_and_fences():
    s = {"type": "json", "expected": {"a": 1.5, "b": None, "c": "X"}}
    sc, det = scoring.score(s, '```json\n{"a": "1.50", "b": null, "c": "x"}\n```')
    assert sc == 1.0 and det["needed_repair"]
    assert scoring.score(s, "not json")[0] == 0.0


def test_cost_math():
    cfg = {"price_in": 5.0, "price_out": 25.0}
    assert abs(report.cost_per_request(cfg, 1000, 100) - 0.0075) < 1e-9
    assert report.cost_per_request({"price_in": None, "price_out": 1}, 1, 1) is None


def test_sizing_7b_4bit_fits_small_gpu():
    assert sizing.estimate_gb(7, bits=4)["total_gb"] < 8


def test_end_to_end_mock(tmp_path):
    for uc in config.use_cases():
        runner.run(uc, ["mock-large", "mock-small"])
        text = report.render(uc)
        assert "Weighted decision matrix" in text
        assert "mock-large" in text
