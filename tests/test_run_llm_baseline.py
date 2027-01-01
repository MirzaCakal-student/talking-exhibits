"""The B2 runner keeps the answer text, so answers can be scored without a second run."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import run_llm_baseline as runner
from talking_exhibits.data import load_exhibits, load_questions
from talking_exhibits.llm_baseline import NOT_IN_TEXT, OllamaError

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def questions():
    return load_questions(FIXTURES / "questions_val.csv").head(3)


@pytest.fixture
def exhibits():
    return load_exhibits(FIXTURES / "exhibits")


def test_predictions_keep_the_answer_and_mark_refusals(questions, exhibits):
    replies = iter(["a quote", NOT_IN_TEXT, "another quote"])
    seen = []

    def answer(question, exhibit_id, lang, search, *, k, model):
        seen.append(len(search(question, exhibit_id, lang, k)))
        return next(replies)

    table = runner.predict(questions, exhibits, answer=answer)

    assert table.columns.tolist() == ["qid", "system", "score", "pred", "answer"]
    assert table.qid.tolist() == questions.qid.tolist()
    assert table.pred.tolist() == ["answer", "refuse", "answer"]
    assert table.answer.tolist() == ["a quote", "", "another quote"]
    assert set(table.system) == {"b2"}
    assert all(1 <= n <= 3 for n in seen)


def test_inference_failure_is_not_recorded_as_a_refusal(questions, exhibits):
    def answer(*args, **kwargs):
        raise OllamaError("server is down")

    with pytest.raises(ValueError, match=f"Inference failed for {questions.qid.iloc[0]}"):
        runner.predict(questions, exhibits, answer=answer)


def test_failed_write_keeps_the_previous_file(tmp_path, monkeypatch):
    output = tmp_path / "val_predictions_b2.csv"
    output.write_text("previous", encoding="utf-8")

    def broken(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(pd.DataFrame, "to_csv", broken)
    with pytest.raises(OSError):
        runner.save(pd.DataFrame({"qid": ["q1"]}), output)
    assert output.read_text(encoding="utf-8") == "previous"
    assert list(tmp_path.iterdir()) == [output]
