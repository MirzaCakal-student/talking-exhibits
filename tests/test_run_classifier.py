"""The guard of the final test run of M and M-zs. Uses made-up files, never the real test set."""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import run_classifier as runner

TEST_CSV = "data/processed/test.csv"
REPORT = "results/val_classifier_m.json"
LOCKED = (TEST_CSV, "scripts/run_classifier.py", REPORT)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def edit_lock(root, **changes):
    path = root / "results/config_lock.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), **changes}))


@pytest.fixture
def project(tmp_path):
    """A small project with an approved lock and a fake trained model."""
    for folder in ("data/processed", "data/exhibits", "results", "scripts", "models/m"):
        (tmp_path / folder).mkdir(parents=True)
    (tmp_path / "models/m/model.safetensors").write_bytes(b"weights")
    (tmp_path / TEST_CSV).write_bytes(b"qid,split\nq1,test\n")
    (tmp_path / "scripts/run_classifier.py").write_bytes(b"code\n")
    (tmp_path / REPORT).write_text(json.dumps({"threshold": 0.7, "model_sha256": sha(b"weights")}))
    (tmp_path / "results/config_lock.json").write_text(json.dumps({
        "k": 3, "thresholds": {"m": 0.7, "m_zs": 0.5}, "approved_by": ["kerim", "mirza", "tarik"],
        "sha256": {path: sha((tmp_path / path).read_bytes()) for path in LOCKED},
    }))
    return tmp_path


def check(root, **changes):
    values = {
        "model": str(root / "models/m"), "system": "m", "threshold": 0.7, "k": 3, "max_length": 384,
        "questions": str(root / TEST_CSV), "exhibits": str(root / "data/exhibits"), "out": str(root / "results"),
    }
    runner.check_final_test(argparse.Namespace(**{**values, **changes}), root)


def test_approved_and_unchanged_configuration_passes(project):
    check(project)


def test_needs_a_lock(project):
    (project / "results/config_lock.json").unlink()
    with pytest.raises(SystemExit, match="no results/config_lock.json"):
        check(project)


def test_every_member_has_to_approve(project):
    edit_lock(project, approved_by=["kerim", "mirza"])
    with pytest.raises(SystemExit, match="not approved by: tarik"):
        check(project)


@pytest.mark.parametrize("name", ["test_predictions_m.csv", "test_classifier_m.json"])
def test_never_overwrites_test_results(project, name):
    (project / "results" / name).write_text("first run")
    with pytest.raises(SystemExit, match="runs only once"):
        check(project)
    assert (project / "results" / name).read_text() == "first run"


def test_other_system_can_still_run(project):
    (project / "results/test_predictions_m_zs.csv").write_text("other system")
    check(project)


@pytest.mark.parametrize("changes, message", [
    ({"threshold": 0.71}, "not the locked value 0.7"),
    ({"system": "m2"}, "must be m or m_zs"),
    ({"k": 5}, "--k"),
    ({"max_length": 128}, "--max-length"),
    ({"questions": "other.csv"}, "--questions"),
    ({"exhibits": "other"}, "--exhibits"),
    ({"out": "elsewhere"}, "--out"),
])
def test_settings_have_to_match_the_lock(project, changes, message):
    with pytest.raises(SystemExit, match=message):
        check(project, **changes)


def test_changed_or_missing_locked_file_stops_the_run(project):
    (project / TEST_CSV).write_bytes(b"qid,split\nq2,test\n")
    with pytest.raises(SystemExit, match="Changed after the lock: data/processed/test.csv"):
        check(project)
    (project / TEST_CSV).unlink()
    with pytest.raises(SystemExit, match="Changed after the lock"):
        check(project)


def test_lock_has_to_cover_the_needed_files(project):
    edit_lock(project, sha256={})
    with pytest.raises(SystemExit, match="Not covered by the lock"):
        check(project)


@pytest.mark.parametrize("locked, on_disk", [(b"a\nb\n", b"a\r\nb\r\n"), (b"a\r\nb\r\n", b"a\nb\n")])
def test_line_endings_do_not_break_the_lock(tmp_path, locked, on_disk):
    path = tmp_path / "file.csv"
    path.write_bytes(on_disk)
    assert runner.matches_hash(path, sha(locked))
    assert not runner.matches_hash(path, sha(b"a\nc\n"))


def test_other_model_weights_stop_the_run(project):
    (project / "models/m/model.safetensors").write_bytes(b"other weights")
    with pytest.raises(SystemExit, match="not the model"):
        check(project)


def test_command_stops_before_loading_anything(monkeypatch):
    """Without a threshold the script ends before it reads questions or a model."""
    monkeypatch.setattr(sys, "argv", ["run_classifier.py", "--model", "missing", "--final-test"])
    monkeypatch.setattr(runner, "load_questions", lambda path: pytest.fail("questions were read"))
    with pytest.raises(SystemExit, match="--threshold"):
        runner.main()
