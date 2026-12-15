"""Main method: an answerability classifier on top of retrieval.

The classifier is a cross-encoder: XLM-RoBERTa reads the question and one
passage TOGETHER ([CLS] question [SEP] passage [SEP]) and outputs the
probability that the passage answers the question. A bi-encoder such as e5
embeds question and passage separately and only compares the two vectors, so
it mostly measures "same topic"; reading both together lets the model check
whether the asked fact is actually there.

Decision for one visitor question:
  1. retrieve the top-k passages of the asked exhibit (BM25 by default);
  2. score every (question, passage) pair with the classifier;
  3. the exhibit-level score is the MAXIMUM over the k passages
     (one passage that answers the question is enough);
  4. refuse when that score is below a threshold chosen on validation data.

This file holds the pieces that do not need a GPU, so they can be unit
tested quickly. Training lives in scripts/train_classifier.py and the
validation run in scripts/run_classifier.py.
"""

import random

import numpy as np
import pandas as pd

from talking_exhibits.evaluate import refuse_metrics

MODEL_NAME = "xlm-roberta-base"
SEED = 3004
ANSWER, REFUSE = "answer", "refuse"


# ------------------------------------------------------------ training pairs


def pairs_from_exhibit_questions(questions, search, k=1):
    """Turn our own labelled questions into (question, passage, label) pairs.

    ``search(question, exhibit_id, lang, k)`` returns a DataFrame with a
    ``text`` column (the top-k passages of that exhibit, best first).

    * answerable question  -> the first retrieved passage that contains the
      gold answer text gets label 1 (if retrieval missed it, the question is
      skipped: we do not want to teach the model a wrong positive);
    * unanswerable_plausible / out_of_scope -> the top-k retrieved passages
      get label 0 (the passages that look most related, i.e. the hard
      negatives the model must learn to refuse).
    """
    rows = []
    for q in questions.itertuples(index=False):
        top = search(q.question, q.exhibit_id, q.lang, max(k, 3))
        if q.label == "answerable":
            answer = " ".join(str(q.answer_text).split())
            hits = [text for text in top["text"] if answer and answer in " ".join(text.split())]
            if hits:
                rows.append({"question": q.question, "context": hits[0], "label": 1, "source": "exhibit"})
        else:
            for text in top["text"].head(k):
                rows.append({"question": q.question, "context": text, "label": 0, "source": "exhibit"})
    return pd.DataFrame(rows, columns=["question", "context", "label", "source"])


def load_training_pairs(squad_pairs, own_pairs=None, max_train=None, seed=SEED):
    """Combine SQuAD 2.0 train pairs with our own pairs; shuffle with the seed.

    ``squad_pairs`` is the table from scripts/prepare_squad.py; only its rows
    with split == "train" are used here. ``own_pairs`` is the output of
    pairs_from_exhibit_questions (None for the M-zs ablation: SQuAD only).
    """
    squad = squad_pairs[squad_pairs["split"] == "train"][["question", "context", "label"]].copy()
    squad["source"] = "squad"
    if max_train is not None:
        squad = squad.sample(min(max_train, len(squad)), random_state=seed)
    parts = [squad]
    if own_pairs is not None and len(own_pairs):
        parts.append(own_pairs[["question", "context", "label", "source"]])
    pairs = pd.concat(parts, ignore_index=True)
    return pairs.sample(frac=1, random_state=seed).reset_index(drop=True)


def set_seed(seed=SEED):
    """Make Python, NumPy and PyTorch random numbers repeatable."""
    import torch

    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


# ---------------------------------------------------------------- inference


def predict_proba(model, tokenizer, questions, contexts, max_length=384, batch_size=16, device="cpu"):
    """Probability of "answerable" for each (question, context) pair."""
    import torch

    if len(questions) != len(contexts):
        raise ValueError("questions and contexts must have the same length")
    model.eval()
    probs = []
    with torch.no_grad():
        for start in range(0, len(questions), batch_size):
            batch = tokenizer(
                list(questions[start : start + batch_size]),
                list(contexts[start : start + batch_size]),
                truncation="only_second",  # cut the passage, never the question
                max_length=max_length,
                padding=True,
                return_tensors="pt",
            ).to(device)
            logits = model(**batch).logits
            probs.extend(torch.softmax(logits, dim=-1)[:, 1].cpu().tolist())
    return probs


def exhibit_scores(questions, search, score_pairs, k=3):
    """Exhibit-level answerability score per question: max over top-k passages.

    ``score_pairs(list_of_questions, list_of_passages)`` returns one
    probability per pair. Returns a list of floats aligned with ``questions``.
    """
    flat_q, flat_p, owner = [], [], []
    for i, q in enumerate(questions.itertuples(index=False)):
        for text in search(q.question, q.exhibit_id, q.lang, k)["text"]:
            flat_q.append(q.question)
            flat_p.append(text)
            owner.append(i)
    probs = score_pairs(flat_q, flat_p) if flat_q else []
    best = [0.0] * len(questions)
    for i, p in zip(owner, probs):
        best[i] = max(best[i], float(p))
    return best


# --------------------------------------------------------------- threshold


def to_gold_decision(label):
    """Three question classes -> two decisions. Only answerable is answered."""
    return ANSWER if label == "answerable" else REFUSE


def decide(scores, threshold):
    """Refuse when the score is below the threshold."""
    return [REFUSE if s < threshold else ANSWER for s in scores]


def choose_threshold(scores, gold_labels):
    """Threshold with the highest refuse-F1 (ties: lowest threshold).

    Candidates are the midpoints between neighbouring distinct scores, plus
    "refuse nothing" and "refuse everything". Use only on validation data.
    """
    if len(scores) != len(gold_labels) or not scores:
        raise ValueError("scores and gold_labels must be nonempty and aligned")
    unique = sorted(set(float(s) for s in scores))
    candidates = [unique[0] - 1e-6]
    candidates += [(a + b) / 2 for a, b in zip(unique, unique[1:])]
    candidates += [unique[-1] + 1e-6]
    best_t, best_f1 = candidates[0], -1.0
    for t in candidates:
        f1 = refuse_metrics(gold_labels, decide(scores, t))["f1"]
        if f1 > best_f1:
            best_t, best_f1 = float(t), f1
    return best_t
