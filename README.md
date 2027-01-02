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

## Pipeline

```mermaid
flowchart LR
    Q[Visitor question<br/>QR page per exhibit] --> R[Retrieval<br/>BM25 / multilingual-e5]
    T[(Exhibit texts)] --> C[Chunking] --> R
    R -- top 3 passages --> A{Answerability<br/>classifier M}
    A -- below threshold --> X[Refuse]
    A -- best passage --> G[Short answer<br/>Qwen2.5 1.5B]
    G --> V{Support check}
    V -- supported --> S[Answer with its source]
    V -- not supported --> P[Show the passage]

    classDef own fill:#d4f7d4,stroke:#2e7d32;
    classDef ext fill:#e3e3ff,stroke:#3949ab;
    class C,R,A,X,V,S,P own;
    class G ext;
```

Green = built by the team, blue = external model. The evaluation measures the decision to answer or
refuse. The last two steps (short answer and support check) exist only in the web demo. Details:

| Component | Own / external |
| --- | --- |
| Chunking, BM25 baseline, retrieval pipeline | Own |
| Answerability classifier (fine-tuned XLM-RoBERTa-base) | Own (fine-tuning), external base weights |
| multilingual-e5 embeddings (`intfloat/multilingual-e5-base`, MIT license) | External model, own retrieval code |
| LLM baseline and answer wording (`qwen2.5:1.5b` via Ollama) | External model, own prompts and checks |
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
│   ├── retrieval.py   # 3. BM25 (own implementation) and multilingual-e5 retrieval
│   └── answerability.py  # 4. answerability classifier: training pairs, scoring, threshold
├── scripts/
│   ├── run_baselines.py      # B0, B1 and B1b baselines
│   ├── run_llm_baseline.py   # B2 prompted LLM baseline
│   ├── prepare_squad.py      # SQuAD 2.0 pairs for training the classifier
│   ├── train_classifier.py   # fine-tuning of M and M-zs
│   ├── run_classifier.py     # classifier predictions and threshold
│   └── evaluate_all.py       # comparative system evaluation
├── notebooks/         # Colab notebook that runs the training scripts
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

# The full system, with our classifier M (needs models/answerability-m, see "M" below):
TALKING_EXHIBITS_CLASSIFIER=models/answerability-m uv run uvicorn talking_exhibits.demo.classifier:create_classifier_app --factory --app-dir src --host 127.0.0.1 --port 8000
```

In PowerShell, set the variable first: `$env:TALKING_EXHIBITS_CLASSIFIER = "models/answerability-m"`.
Without the trained model, the same pages run with the language model alone:

```bash
uv run uvicorn talking_exhibits.demo.app:create_app --factory --app-dir src --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000/>. The homepage, searchable directory, exhibit text, About page,
QR downloads and posters use the exhibit collection in `data/exhibits/`. They also work with
Ollama offline. With M, a question also works offline: the page then shows the passage that M chose
instead of a written answer. Without M, sending a question needs Ollama. The interface supports Bosnian and English,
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

This script reads validation data only.

After updating the dataset split, regenerate all baseline
predictions before running the evaluation script.

### M – Answerability classifier (main method)

M is a cross-encoder: `xlm-roberta-base`, fine-tuned by us, reads the question and one passage
together and returns the probability that the passage answers the question. BM25 supplies the
top 3 passages of the asked exhibit, the highest of the three probabilities is the score, and
the system refuses when the score is below a threshold chosen on the validation questions.

| System | Training data |
| --- | --- |
| `m` | 40,000 SQuAD 2.0 pairs + 150 pairs from our training split |
| `m_zs` (ablation) | 40,000 SQuAD 2.0 pairs only |

**1. Prepare the data** (`data/processed/` is not in git; the first command downloads SQuAD 2.0):

```bash
uv run python scripts/prepare_squad.py
uv run python scripts/build_dataset.py --no-update-source
```

The second command must print 6 train, 2 validation and 4 test exhibits (150/50/100 questions).

**2. Train** (needs a GPU; about 35 minutes per model on a Tesla T4). The easiest way is to run
[`notebooks/train_colab.ipynb`](notebooks/train_colab.ipynb) on Google Colab, which calls the same scripts:

```bash
uv run python scripts/train_classifier.py --out models/answerability-m
uv run python scripts/train_classifier.py --no-own --out models/answerability-m-zs
```

The trained models (about 1.1 GB each) are not in git. If you train on Colab, unzip them into
`models/`. The settings of each run are saved with the model in `train_config.json`.

| Parameter | Value |
| --- | --- |
| Base model | xlm-roberta-base |
| Maximum input length | 384 tokens |
| Learning rate | 2e-5, warm-up over 10% of steps |
| Batch size / epochs | 16 / 2 |
| Random seed | 3004 |

**3. Choose the threshold on the validation split** (also runs on a CPU):

```bash
uv run python scripts/run_classifier.py --model models/answerability-m --system m
uv run python scripts/run_classifier.py --model models/answerability-m-zs --system m_zs
```

Output files, for `<system>` = `m` or `m_zs`:

- `results/val_predictions_<system>.csv`
- `results/val_classifier_<system>.json` (threshold and metrics)

The script stops if it finds test questions, unless it is started with `--final-test` and a fixed
`--threshold`. That run happens once: the script first checks the approvals, the threshold, the
settings and the hashes of the locked files and of the model, and it never overwrites test results.

**Quick check without a GPU** (about a minute; tests that the training code runs, the numbers mean nothing):

```bash
uv run python scripts/train_classifier.py --no-own --max-train 32 --max-val 32 --epochs 1 --batch 8 --max-length 128 --out models/smoke
```

**Smoke test without the real dataset** (fictional exhibits in `tests/fixtures/`):

```bash
uv run python scripts/run_baselines.py --exhibits tests/fixtures/exhibits --questions tests/fixtures/questions_val.csv --out results/fixture_demo --chunk-size 60 --overlap 15
```

Numbers from the fixtures only show that the code runs; they are not project results.

### Evaluation and final test

```bash
uv run python scripts/evaluate_all.py     # all six systems -> results/metrics_val.json and .md
uv run python scripts/plot_results.py     # figures in results/figures/
uv run python scripts/analyze_errors.py   # wrong decisions for manual review -> results/errors.csv
```

The test set is evaluated once, with a configuration that all three members have approved.
`scripts/final_test.py` refuses to run without the approvals or if a locked file has changed.
The steps and the disclosures are in [docs/final_test_protocol.md](docs/final_test_protocol.md).

**Reproducibility:** the random seed is fixed to `3004` in every script, and the baselines are
deterministic (same input, same numbers). Training on a different GPU can give slightly
different classifier weights, even with the same seed.

## Status

- [x] M1: team and topic
- [x] M2: proposal and repository
- [x] M3: data, baseline, first results
- [ ] Final submission
