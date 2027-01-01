"""The demo with the trained classifier (system M) in front of the LLM.

    TALKING_EXHIBITS_CLASSIFIER=models/answerability-m \
        uv run uvicorn --app-dir src talking_exhibits.demo.classifier:create_classifier_app --factory

The classifier decides whether one of the retrieved passages answers the
question. Only then does the LLM write the answer from that one passage. The
LLM keeps its own right to refuse, so the demo can refuse a question that M
accepted; the demo is therefore not an exact copy of the evaluated system M.
"""

import json
import os
from pathlib import Path

from talking_exhibits.answerability import predict_proba
from talking_exhibits.demo.app import create_app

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
    return create_app(select_passage=passage_selector(
        lambda questions, passages: predict_proba(model, tokenizer, questions, passages), threshold,
    ))
