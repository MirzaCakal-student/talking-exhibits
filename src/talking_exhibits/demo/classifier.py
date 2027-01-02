"""The demo with the trained classifier (system M) in front of the LLM.

    TALKING_EXHIBITS_CLASSIFIER=models/answerability-m \
        uv run uvicorn --app-dir src talking_exhibits.demo.classifier:create_classifier_app --factory

The classifier decides whether one of the retrieved passages answers the
question. Only then does the LLM write one short sentence from that passage. If
the sentence is not supported by the passage, or the LLM is offline, the visitor
sees the passage itself. The written sentences are not evaluated in the paper.
"""

import json
import os
from pathlib import Path

from talking_exhibits.answerability import predict_proba
from talking_exhibits.demo.app import create_app
from talking_exhibits.demo.phrasing import write_answer

ROOT = Path(__file__).resolve().parents[3]


def passage_selector(score_pairs, threshold):
    """Build the gate for create_app: the best passage, or None to refuse.

    ``score_pairs(questions, passages)`` returns p(answerable) for each pair.
    The rule is the same as in the evaluation: maximum over the passages,
    refuse when it is below the threshold.
    """

    def select(question, passages):
        scores = score_pairs([question] * len(passages), list(passages))
        best = max(range(len(passages)), key=scores.__getitem__)
        return passages[best] if scores[best] >= threshold else None

    return select


def exhibit_finder(score_pairs, threshold, limit=2):
    """Build the search for other exhibits that may answer a refused question.

    ``find(question, candidates)`` gets the retrieved passages of each exhibit and
    returns the ids whose best passage reaches the threshold, best first.
    """

    def find(question, candidates):
        pairs = [(key, passage) for key, passages in candidates.items() for passage in passages]
        scores = score_pairs([question] * len(pairs), [passage for _, passage in pairs]) if pairs else []
        best = {}
        for (key, _), score in zip(pairs, scores, strict=True):
            best[key] = max(score, best.get(key, 0))
        approved = [key for key in best if best[key] >= threshold]
        return sorted(approved, key=best.__getitem__, reverse=True)[:limit]

    return find


def read_threshold(path):
    """Threshold that run_classifier.py chose on the validation questions."""
    report = json.loads(Path(path).read_text(encoding="utf-8"))
    if report["split"] != "val":
        raise ValueError(f"{path}: the threshold must come from validation data")
    return report["threshold"]


def create_classifier_app():
    """Load the model once at start-up and create the demo with the gate."""
    folder = Path(os.getenv("TALKING_EXHIBITS_CLASSIFIER", ROOT / "models/answerability-m"))
    if not folder.is_dir():
        raise FileNotFoundError(
            f"No classifier in {folder}. Set TALKING_EXHIBITS_CLASSIFIER to the trained model folder."
        )

    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(folder)
    model = AutoModelForSequenceClassification.from_pretrained(folder)
    threshold = read_threshold(ROOT / "results/val_classifier_m.json")

    def score_pairs(questions, passages):
        return predict_proba(model, tokenizer, questions, passages)

    return create_app(
        select_passage=passage_selector(score_pairs, threshold), phrase=write_answer,
        find_exhibits=exhibit_finder(score_pairs, threshold),
    )
