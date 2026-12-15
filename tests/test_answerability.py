"""Tests for answerability.py (no model download: fake search and fake scorer)."""

import pandas as pd
import pytest

from talking_exhibits.answerability import (
    ANSWER,
    REFUSE,
    choose_threshold,
    decide,
    exhibit_scores,
    load_training_pairs,
    pairs_from_exhibit_questions,
    to_gold_decision,
)

PASSAGES = {
    ("lib", "en"): [
        "The library opened in 2009. It has a reading room with 180 seats.",
        "Students may borrow up to five books for two weeks.",
        "A special collection keeps old maps of the town.",
    ],
}


def fake_search(question, exhibit_id, lang, k):
    """Returns the exhibit's passages in a fixed order (like a retriever would)."""
    texts = PASSAGES[(exhibit_id, lang)][:k]
    return pd.DataFrame({"passage_id": range(len(texts)), "text": texts, "score": [3.0, 2.0, 1.0][: len(texts)]})


def questions(*rows):
    cols = ["qid", "exhibit_id", "lang", "question", "label", "answer_text"]
    return pd.DataFrame([dict(zip(cols, r)) for r in rows], columns=cols)


def test_answerable_question_becomes_positive_pair_with_answer_passage():
    q = questions(("q1", "lib", "en", "How many books can I borrow?", "answerable", "up to five books"))
    pairs = pairs_from_exhibit_questions(q, fake_search)
    assert len(pairs) == 1
    assert pairs.iloc[0]["label"] == 1
    assert "five books" in pairs.iloc[0]["context"]


def test_answerable_question_is_skipped_when_retrieval_misses_the_answer():
    q = questions(("q1", "lib", "en", "Who donated it?", "answerable", "the Saric family"))
    assert pairs_from_exhibit_questions(q, fake_search).empty


def test_unanswerable_question_gives_hard_negatives():
    q = questions(("q2", "lib", "en", "How much is membership?", "unanswerable_plausible", ""))
    pairs = pairs_from_exhibit_questions(q, fake_search, k=2)
    assert list(pairs["label"]) == [0, 0]
    assert pairs.iloc[0]["context"] == PASSAGES[("lib", "en")][0]  # the most related passage


def test_training_pairs_use_only_squad_train_and_are_seeded():
    squad = pd.DataFrame({
        "split": ["train", "train", "train", "val"],
        "question": ["a?", "b?", "c?", "d?"],
        "context": ["x", "y", "z", "w"],
        "label": [1, 0, 1, 0],
    })
    own = pd.DataFrame({"question": ["e?"], "context": ["v"], "label": [0], "source": ["exhibit"]})
    first = load_training_pairs(squad, own)
    second = load_training_pairs(squad, own)
    assert len(first) == 4  # 3 SQuAD train + 1 own, the val row is not used
    assert "d?" not in set(first["question"])
    assert first.equals(second)  # same seed, same order
    assert len(load_training_pairs(squad, None)) == 3  # M-zs: SQuAD only


def test_exhibit_score_is_the_max_over_passages():
    q = questions(
        ("q1", "lib", "en", "How many seats?", "answerable", "180 seats"),
        ("q2", "lib", "en", "Who is the director?", "unanswerable_plausible", ""),
    )

    def score_pairs(qs, ps):
        # Pretend the model is sure only for the seats question + first passage.
        return [0.9 if (qq == "How many seats?" and "180" in pp) else 0.2 for qq, pp in zip(qs, ps)]

    assert exhibit_scores(q, fake_search, score_pairs, k=3) == [0.9, 0.2]


def test_decide_and_gold_mapping():
    assert decide([0.9, 0.2], threshold=0.5) == [ANSWER, REFUSE]
    assert [to_gold_decision(x) for x in ["answerable", "out_of_scope"]] == [ANSWER, REFUSE]


def test_choose_threshold_separates_perfectly_separable_scores():
    scores = [0.9, 0.8, 0.3, 0.1]
    gold = ["answerable", "answerable", "unanswerable_plausible", "out_of_scope"]
    t = choose_threshold(scores, gold)
    assert 0.3 < t < 0.8
    assert decide(scores, t) == [ANSWER, ANSWER, REFUSE, REFUSE]


def test_choose_threshold_rejects_empty_input():
    with pytest.raises(ValueError):
        choose_threshold([], [])
