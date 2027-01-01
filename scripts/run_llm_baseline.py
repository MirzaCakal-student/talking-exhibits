"""Run B2 on the current validation split with local Ollama.

Usage: uv run python scripts/run_llm_baseline.py
Uses BM25 top 3, 120-word chunks with 30-word overlap, and the existing
B2 prompt and generation settings (temperature 0, seed 3004).
"""

import sys
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from talking_exhibits.data import load_exhibits, load_questions  # noqa: E402
from talking_exhibits.llm_baseline import (  # noqa: E402
    DEFAULT_MODEL,
    NOT_IN_TEXT,
    OllamaError,
    answer_with_retrieval,
    to_prediction,
)
from talking_exhibits.preprocess import chunk_exhibits  # noqa: E402
from talking_exhibits.retrieval import bm25_search, build_bm25_index  # noqa: E402

K = 3
CHUNK_SIZE = 120
OVERLAP = 30


def predict(questions, exhibits, *, answer=answer_with_retrieval):
    """Ask B2 every question and keep its decision and its answer text."""
    passages = chunk_exhibits(exhibits, size=CHUNK_SIZE, overlap=OVERLAP)
    index = build_bm25_index(passages)

    def search(question, exhibit_id, lang, k):
        return bm25_search(question, exhibit_id, lang, index, k=k)

    total = len(questions)
    replies = []
    for position, row in enumerate(questions.itertuples(index=False), start=1):
        print(f"[{position}/{total}] {row.qid} ({row.lang})", flush=True)
        try:
            replies.append(answer(
                row.question, row.exhibit_id, row.lang, search, k=K, model=DEFAULT_MODEL,
            ))
        except (OllamaError, ValueError) as exc:
            # A failed call is not a refusal, so no file is written at all.
            raise ValueError(f"Inference failed for {row.qid}: {exc}") from exc

    return pd.DataFrame({
        "qid": questions["qid"].tolist(),
        "system": "b2",
        "score": "",  # B2 gives no confidence score
        "pred": [to_prediction(reply) for reply in replies],
        "answer": ["" if reply == NOT_IN_TEXT else reply for reply in replies],
    })


def save(predictions, output):
    """Write a temporary file first, so a failed run never damages the old CSV."""
    output.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=output.parent, delete=False) as handle:
        temporary = Path(handle.name)
    try:
        predictions.to_csv(temporary, index=False, encoding="utf-8")
        temporary.replace(output)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    questions = load_questions(ROOT / "data/processed/val.csv")
    if questions.empty or not questions["split"].eq("val").all():
        raise ValueError("val.csv must contain at least one question and only 'val' rows.")
    for field in ("qid", "question", "exhibit_id"):
        if questions[field].str.strip().eq("").any():
            raise ValueError(f"val.csv contains a blank {field}.")

    print(f"B2: {DEFAULT_MODEL}, BM25 top {K}, {len(questions)} validation questions", flush=True)
    predictions = predict(questions, load_exhibits(ROOT / "data/exhibits"))
    output = ROOT / "results/val_predictions_b2.csv"
    save(predictions, output)
    print(f"Wrote {len(predictions)} predictions to {output}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(f"ERROR: {exc}")
