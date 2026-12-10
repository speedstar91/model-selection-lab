# M2 Lab: Model Selection Exercise

**Module:** M2 Foundation models and model selection (L1 KNOW) · **Time:** ~45 min in class
**Goal:** choose a model for three different use cases and **defend each choice on cost, latency and risk, using evidence you generated**.

## Setup (10 min, do before class)
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                   # add only the keys you will use
python -m pytest -q                                    # 6 tests should pass
python -m ms_lab list
```
No API key? The three `mock-*` models run fully offline so you can rehearse the workflow. **Mock results are simulated: never quote them as real findings.**
Optional local open-weight models: install [Ollama](https://ollama.com), then `ollama pull llama3.2:3b`.

## The three use cases
| ID | Use case | What dominates |
|---|---|---|
| `uc1_support_assistant` | Customer-facing bank FAQ assistant | latency, groundedness, data residency |
| `uc2_document_extraction` | Overnight extraction of 500k invoices/month | cost per document, valid JSON, no hallucinated values |
| `uc3_code_review_agent` | Code review over large repos, proprietary code | context window, reasoning, confidentiality |

## Workflow
1. **Fill the facts.** In `config/models.yaml` look up and enter today's `price_in`, `price_out` and `context_window` for every model you test (`null` means you have not done it). Prices change; do not use numbers from slides or memory.
2. **Shortlist** 3 to 4 models per use case. Include at least one small model and one open-weight or self-hosted option, and say why you excluded the others.
3. **Run:** `python -m ms_lab run --uc uc1_support_assistant --models claude-haiku claude-sonnet qwen-7b-local`
   Add `--repeats 3` to see non-determinism.
4. **Set your decision inputs** in `selection/<uc>.yaml`: change the weights to fit the use case and score `compliance_fit` (0 disqualifies).
5. **Report:** `python -m ms_lab report --uc uc1_support_assistant` writes `reports/<uc>_report.md`.
6. **Sanity-check the matrix.** Open `results/*.jsonl` and read the failed outputs. Is a low score a model problem or a scorer problem?
7. **Write your defence** using `deliverable_template.md` (one page per use case) and present your pick in 3 minutes.

## Useful commands
```bash
python -m ms_lab sizing --params-b 7 --bits 4 --context 8192   # GPU memory for an open-weight model
python demos/quick_compare.py "Explain RAG in two lines" claude-haiku claude-sonnet
python demos/token_demo.py                                      # tokens by script: English vs Hindi vs Telugu
```

## What good looks like
- Every claim has a number from your runs or a pricing page, with the date.
- You name **what you gave up** (e.g. "chose cheaper model, accepted 8% lower extraction accuracy").
- You state which decision is **reversible** and what it would take to switch.
- You can explain a result that surprised you.

## Troubleshooting
| Symptom | Cause and fix |
|---|---|
| `quality=0.00 errors=N` | Every call failed. Open `results/<uc>__<model>.jsonl` and read the `error` field |
| `environment variable ANTHROPIC_API_KEY is not set` | Copy `.env.example` to `.env` and add the key |
| `cannot reach http://localhost:11434` | Ollama is not running, or the model is not pulled (`ollama pull qwen2.5:7b`) |
| `HTTP 404 ... model` | Wrong model name in `config/models.yaml` |
| Corporate proxy or TLS errors | Set `HTTPS_PROXY`, or use the `mock-*` models and a teammate's results |
Provider code uses only the Python standard library, so nothing compiled needs installing or approving.

## Known limits of this lab (read these)
- Samples are tiny (5 to 8 per use case): treat results as signals, not proof. M12 and M21 cover proper evaluation sets.
- Scoring is deterministic keyword/JSON matching. It can punish a correct answer phrased unexpectedly. Check failures by hand.
- Latency is total wall-clock for one non-streaming call from your network. **Stretch:** add streaming to `ms_lab/providers.py` and report time-to-first-token separately.
- UC3's quality samples are small snippets, while its real requirement is ~150k tokens of context. `context_fit` is computed from the requirement, not measured.

## Layout
```
config/      models.yaml (candidates + prices), use_cases.yaml (scenarios, volumes, budgets)
data/        evaluation samples per use case (JSONL)
ms_lab/      runner, providers (plain-HTTPS clients + offline mock), scoring, report, sizing
selection/   your weights and compliance scores
results/     raw outputs (generated)      reports/  scorecards (generated)
