# Talking Exhibits

**Detecting unanswerable visitor questions in exhibit-grounded question answering for Bosnian and English**

Course project for **IT 3004 Introduction to Natural Language Processing**, International Burch University, 2026/2027.
Topic **#1 Talking exhibits**.

## Team

| Member | GitHub | Email | Main responsibility |
| --- | --- | --- | --- |
| Mirza Čakal | @MirzaCakal-student | mirza.cakal@stu.ibu.edu.ba | Answerability classifier, retrieval pipeline |
| Tarik Hadrović | @Tarik111345 | tarik.hadrovic@stu.ibu.edu.ba | Exhibit texts, question set, test set |
| Kerim Hodžić | @kerim279 | kerim.hodzic@stu.ibu.edu.ba | Evaluation, LLM baseline, error analysis, demo |

## Problem

A visitor scans a QR code beside an exhibit (IBU campus, projects and history) and asks a question.
The system must answer **only from that exhibit's text** and **refuse** when the text does not contain the answer.

**Research question:** How reliably can the system detect questions the exhibit text cannot answer and refuse instead of guessing?

## Planned pipeline

```mermaid
flowchart LR
    Q[Visitor question<br/>QR page per exhibit] --> R[Retrieval<br/>BM25 / multilingual-e5]
    T[(Exhibit texts)] --> C[Chunking] --> R
    R --> A{Answerability<br/>classifier}
    A -- answerable --> G[Answer from passage]
    A -- unanswerable --> X[Refuse]

    classDef own fill:#d4f7d4,stroke:#2e7d32;
    classDef ext fill:#e3e3ff,stroke:#3949ab;
    class C,R,A,X own;
    class G ext;
```

Green = built by the team, blue = external model. Details:

| Component | Own / external |
| --- | --- |
| Chunking, BM25 baseline, retrieval pipeline | Own |
| Answerability classifier (fine-tuned XLM-RoBERTa-base) | Own (fine-tuning), external base weights |
| multilingual-e5 embeddings (`intfloat/multilingual-e5-base`, MIT license) | External model, own retrieval code |
| LLM baseline and answer wording (open model via Ollama) | External |
| Whisper speech-to-text (optional) | External |
| Question set, test set, evaluation | Own |

## Repository structure

```
talking-exhibits/
├── data/
│   ├── exhibits/      # exhibit texts (or build instructions if redistribution is not allowed)
│   ├── questions/     # own labelled question set
│   └── processed/     # generated files (not in git)
├── src/talking_exhibits/
│   ├── data.py        # 1. load and check exhibits and questions
│   ├── preprocess.py  # 2. normalization, sentence splitting, chunking
│   └── retrieval.py   # 3. BM25 (own implementation) and multilingual-e5 retrieval
├── scripts/
│   ├── run_baselines.py      # B0, B1 and B1b baselines
│   ├── run_llm_baseline.py   # B2 prompted LLM baseline
│   └── evaluate_all.py       # comparative system evaluation
├── tests/             # pytest tests (+ fictional fixtures in tests/fixtures/)
├── results/           # saved metrics and figures
├── docs/AI_LOG.md     # every use of AI tools
├── CONTRIBUTIONS.md   # who did what
├── pyproject.toml     # dependencies
└── uv.lock            # exact package versions
```

## Setup

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run pytest
```

Always use `uv run`, so every command uses the package versions from `uv.lock`.

## How to run

### Talking Exhibits web demo

With the local Ollama service running, start the existing FastAPI app from the repository root:

```bash
# First-time model setup (in a separate terminal, with Ollama running):
ollama pull qwen2.5:1.5b

uv run uvicorn talking_exhibits.demo.app:create_app --factory --app-dir src --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/>. The homepage, searchable directory, exhibit text, About page,
QR downloads and posters use the exhibit collection in `data/exhibits/`. They also work with
Ollama offline. Sending a question needs Ollama. The interface supports Bosnian and English,
and the exhibit language selects the retrieval corpus. Set `OLLAMA_MODEL` or `OLLAMA_BASE_URL`
only if your local demo setup differs from the defaults.

For a phone on the same trusted network, bind Uvicorn to `0.0.0.0` and set
`TALKING_EXHIBITS_BASE_URL` to the reachable HTTP(S) origin, such as
`http://192.168.1.5:8000` with your computer's actual LAN address. The QR centre exports
individual SVGs and a ZIP of both languages. Its bilingual poster views print one A4 sheet per
exhibit. Use **Print / Save as PDF** with browser headers and footers disabled. Scan a sample
poster on the intended network before distributing it.

See [frontend handoff](docs/frontend-handoff.md) for the design reference, QA results, optional
evidence response and classifier integration contract.

**Baselines on the validation split** (needs `data/exhibits/` and `data/processed/val.csv`):

```bash
uv run python scripts/run_baselines.py
```

This cuts the exhibits into passages, retrieves the top 3 passages of the asked exhibit for
every question, and compares three systems: **B0** always answers, **B1** refuses when the best
BM25 score is below a threshold, **B1b** does the same with multilingual-e5 cosine similarity.
The threshold is chosen on the validation questions (highest F1 of the class *refuse*).
Output: a table in the terminal, `results/val_baselines.json` and
`results/val_predictions_<system>.csv`. The test split is never read by this script.

The first run downloads the pretrained model `intfloat/multilingual-e5-base` (about 1 GB);
add `--no-e5` to skip it. Passage embeddings are cached in `data/processed/`.

### B2 – Prompted LLM baseline

B2 uses the pretrained Qwen2.5 1.5B language model through
a local Ollama server to determine whether a question can
be answered from the supplied exhibit passages.

Start the Ollama server:

```bash
ollama serve
```

In a separate terminal, download the model if necessary:

```bash
ollama pull qwen2.5:1.5b
```

Run the validation experiment and evaluation:

```bash
uv run python scripts/run_llm_baseline.py
uv run python scripts/evaluate_all.py
```

The experiment requires the exhibit texts and the current
`data/processed/val.csv` file.

Experiment configuration:

| Parameter | Value |
| --- | --- |
| Model | qwen2.5:1.5b |
| Model ID | 65ec06548149 |
| Ollama version | 0.40.16 |
| Retrieval | BM25 |
| Top-k passages | 3 |
| Chunk size | 120 words |
| Chunk overlap | 30 words |
| Temperature | 0 |
| Random seed | 3004 |

B2 retrieves passages from the corresponding exhibit and
language. The model returns an exact textual span or
`NOT_IN_TEXT`, which is mapped to an answer or refuse decision.

Inference failures are not counted as valid refusals.

Output files:

- `results/val_predictions_b2.csv`
- `results/metrics_val.json`
- `results/metrics_val.md`

B2 produces binary decisions without continuous confidence
scores. Therefore, AUROC and risk–coverage results are not
available for this baseline.

The current experiment evaluates validation data only.
The held-out test set remains untouched.

After updating the dataset split, regenerate all baseline
predictions before running the evaluation script.

**Smoke test without the real dataset** (fictional exhibits in `tests/fixtures/`):

```bash
uv run python scripts/run_baselines.py --exhibits tests/fixtures/exhibits --questions tests/fixtures/questions_val.csv --out results/fixture_demo --chunk-size 60 --overlap 15
```

Numbers from the fixtures only show that the code runs; they are not project results.

**Reproducibility:** the random seed is fixed to `3004` in every script, and the baselines are
deterministic (same input, same numbers).

## Status

- [x] M1: team and topic
- [x] M2: proposal and repository
- [ ] M3: data, baseline, first results
- [ ] Final submission
