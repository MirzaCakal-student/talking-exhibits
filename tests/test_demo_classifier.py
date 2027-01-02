"""The classifier gate for the demo, with a fake scorer instead of XLM-R."""

import json

import pytest

from talking_exhibits.demo import classifier

PASSAGES = ("about the car", "the car weighs 310 kilograms", "about the museum")


def scorer(*scores):
    return lambda questions, passages: list(scores)


def test_best_passage_is_passed_on_when_it_reaches_the_threshold():
    select = classifier.passage_selector(scorer(0.2, 0.9, 0.4), threshold=0.9)
    assert select("How heavy is it?", PASSAGES) == PASSAGES[1]


def test_question_is_refused_when_no_passage_reaches_the_threshold():
    select = classifier.passage_selector(scorer(0.2, 0.89, 0.4), threshold=0.9)
    assert select("How heavy is it?", PASSAGES) is None


def test_every_passage_is_scored_with_the_same_question():
    seen = []

    def score(questions, passages):
        seen.append((questions, passages))
        return [0.1] * len(passages)

    classifier.passage_selector(score, threshold=0.5)("Why?", PASSAGES)
    assert seen == [(["Why?"] * 3, list(PASSAGES))]


def test_finder_ranks_exhibits_by_their_best_passage_and_drops_the_rest():
    find = classifier.exhibit_finder(scorer(0.2, 0.8, 0.95, 0.5, 0.85), threshold=0.8, limit=2)
    assert find("When?", {"a": ["1", "2"], "b": ["3"], "c": ["4"], "d": ["5"]}) == ["b", "d"]
    assert classifier.exhibit_finder(scorer(0.1), threshold=0.8)("When?", {"a": ["1"]}) == []
    assert classifier.exhibit_finder(scorer(), threshold=0.8)("When?", {"a": []}) == []


def test_threshold_comes_from_the_validation_report(tmp_path):
    path = tmp_path / "val_classifier_m.json"
    path.write_text(json.dumps({"split": "val", "k": 3, "threshold": 0.744}), encoding="utf-8")
    assert classifier.read_threshold(path) == 0.744

    path.write_text(json.dumps({"split": "test", "k": 3, "threshold": 0.744}), encoding="utf-8")
    with pytest.raises(ValueError, match="validation"):
        classifier.read_threshold(path)


def test_missing_model_folder_is_explained(tmp_path, monkeypatch):
    monkeypatch.setenv("TALKING_EXHIBITS_CLASSIFIER", str(tmp_path / "missing"))
    with pytest.raises(FileNotFoundError, match="TALKING_EXHIBITS_CLASSIFIER"):
        classifier.create_classifier_app()
