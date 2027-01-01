"""The final test run: locked configuration, three approvals, one run only."""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import final_test as final
from talking_exhibits.data import load_exhibits, load_questions
from talking_exhibits.llm_baseline import NOT_IN_TEXT
from test_retrieval import FakeModel

FIXTURES = Path(__file__).parent / "fixtures"
THRESHOLDS = {"b1_bm25": 2.0, "b1b_e5": 0.9, "m": 0.7, "m_zs": 0.5}


@pytest.fixture
def project(tmp_path, monkeypatch):
    """A small project folder with one locked file and a fake Ollama digest."""
    (tmp_path / "data").mkdir()
    (tmp_path / "data/questions.csv").write_text("first version", encoding="utf-8")
    (tmp_path / "results").mkdir()
    monkeypatch.setattr(final, "ROOT", tmp_path)
    monkeypatch.setattr(final, "LOCKED_FILES", ("data/*.csv",))
    monkeypatch.setattr(final, "ollama_digest", lambda: "digest-1")
    return tmp_path


def lock_with(approved, project):
    lock = final.build_lock(THRESHOLDS)
    lock["approved_by"] = approved
    return lock


def test_new_lock_has_no_approvals(project):
    lock = final.build_lock(THRESHOLDS)
    assert lock["approved_by"] == []
    assert lock["thresholds"] == THRESHOLDS
    assert list(lock["sha256"]) == ["data/questions.csv"]


@pytest.mark.parametrize("approved, missing", [
    ([], "kerim, mirza, tarik"), (["kerim", "mirza"], "tarik"), (["kerim", "mirza", "someone"], "tarik"),
])
def test_every_member_has_to_approve(project, approved, missing):
    with pytest.raises(SystemExit, match=f"not approved by: {missing}"):
        final.check_approvals(lock_with(approved, project))


def test_complete_approval_passes(project):
    final.check_approvals(lock_with(["kerim", "mirza", "tarik"], project))


def test_changed_file_or_model_breaks_the_lock(project, monkeypatch):
    lock = lock_with([], project)
    final.check_unchanged(lock)

    (project / "data/questions.csv").write_text("second version", encoding="utf-8")
    with pytest.raises(SystemExit, match="data/questions.csv"):
        final.check_unchanged(lock)

    (project / "data/questions.csv").write_text("first version", encoding="utf-8")
    monkeypatch.setattr(final, "ollama_digest", lambda: "digest-2")
    with pytest.raises(SystemExit, match="Ollama model"):
        final.check_unchanged(lock)


def test_new_locked_file_breaks_the_lock(project):
    lock = lock_with([], project)
    (project / "data/extra.csv").write_text("new", encoding="utf-8")
    with pytest.raises(SystemExit, match="data/extra.csv"):
        final.check_unchanged(lock)


def test_existing_lock_is_never_overwritten(project, monkeypatch):
    lock_path = project / "results/config_lock.json"
    lock_path.write_text("locked", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["final_test.py", "--prepare"])
    with pytest.raises(SystemExit, match="already exists"):
        final.main()
    assert lock_path.read_text(encoding="utf-8") == "locked"


@pytest.mark.parametrize("approved, earlier_run, message", [
    ([], False, "not approved"), (["kerim", "mirza", "tarik"], True, "runs only once"),
])
def test_test_questions_stay_unread_when_the_run_is_not_allowed(
    project, monkeypatch, approved, earlier_run, message,
):
    (project / "results/config_lock.json").write_text(json.dumps(lock_with(approved, project)), encoding="utf-8")
    if earlier_run:
        (project / "results/test_predictions_b2.csv").write_text("done", encoding="utf-8")
    monkeypatch.setattr(final, "load_questions", lambda *_: pytest.fail("test questions were read"))
    monkeypatch.setattr(sys, "argv", ["final_test.py"])
    with pytest.raises(SystemExit, match=message):
        final.main()


def test_locked_thresholds_are_applied_without_looking_at_labels():
    questions = load_questions(FIXTURES / "questions_val.csv")
    exhibits = load_exhibits(FIXTURES / "exhibits")
    run = lambda frame: final.predict_all(  # noqa: E731
        frame, exhibits, THRESHOLDS, FakeModel(), answer=lambda *_, **__: NOT_IN_TEXT,
    )

    tables, recall = run(questions)
    other_labels, _ = run(questions.assign(label="out_of_scope"))

    assert list(tables) == ["b0", "b1_bm25", "b1b_e5", "b2"]
    for system in ("b1_bm25", "b1b_e5"):
        table = tables[system]
        expected = ["refuse" if score < THRESHOLDS[system] else "answer" for score in table.score]
        assert table.pred.tolist() == expected
        assert set(table.threshold) == {THRESHOLDS[system]}
        assert table.pred.tolist() == other_labels[system].pred.tolist()
        assert 0 <= recall[system]["all"] <= 1
    assert set(tables["b0"].pred) == {"answer"}
    assert set(tables["b2"].pred) == {"refuse"}


def test_rehearsal_reports_changed_decisions(tmp_path):
    table = pd.DataFrame({"qid": ["q1", "q2"], "pred": ["answer", "refuse"]})
    table.to_csv(tmp_path / "val_predictions_b0.csv", index=False)
    assert final.changed_decisions({"b0": table}, tmp_path) == {"b0": []}
    changed = table.assign(pred=["answer", "answer"])
    assert final.changed_decisions({"b0": changed}, tmp_path) == {"b0": ["q2"]}


def approve(monkeypatch, name):
    monkeypatch.setattr(sys, "argv", ["final_test.py", "--approve", name])
    final.main()


def test_each_member_is_added_once_and_nothing_else_changes(project, monkeypatch):
    lock_path = project / "results/config_lock.json"
    lock = lock_with([], project)
    lock_path.write_text(json.dumps(lock), encoding="utf-8")
    for name in ("tarik", "kerim", "tarik"):
        approve(monkeypatch, name)
    assert json.loads(lock_path.read_text(encoding="utf-8")) == lock | {"approved_by": ["kerim", "tarik"]}


def test_approval_needs_a_lock_and_a_team_member(project, monkeypatch):
    with pytest.raises(SystemExit, match="Start with --prepare"):
        approve(monkeypatch, "kerim")
    with pytest.raises(SystemExit):
        approve(monkeypatch, "someone")
