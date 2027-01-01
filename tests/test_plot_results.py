"""The result figures read finished metrics; they never read questions or labels."""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import evaluate_all as ea
import plot_results as plots


@pytest.fixture
def report():
    gold = pd.DataFrame({
        "qid": [f"q{i}" for i in range(4)],
        "label": ["answerable", "answerable", "out_of_scope", "unanswerable_plausible"],
        "lang": ["bs", "en", "bs", "en"],
    })
    frames = [
        pd.DataFrame({
            "qid": gold.qid, "system": system,
            "score": ["0.9", "0.4", "0.1", "0.6"] if system in ea.RETRIEVAL_SCORE_SYSTEMS else "",
            "pred": ["answer", "refuse", "refuse", "answer"],
        })
        for system in ea.SYSTEMS
    ]
    return ea.calculate(gold, pd.concat(frames), bootstrap=10, seed=3004)


def run(monkeypatch, path, out):
    monkeypatch.setattr(sys, "argv", ["plot_results.py", "--report", str(path), "--out", str(out)])
    plots.main()


@pytest.mark.parametrize("dataset, prefix", [("validation", "val"), ("test", "test")])
def test_figures_are_named_after_the_evaluated_split(tmp_path, monkeypatch, report, dataset, prefix):
    path = tmp_path / "metrics.json"
    path.write_text(json.dumps(report | {"dataset": dataset}), encoding="utf-8")
    run(monkeypatch, path, tmp_path / "figures")
    assert sorted(p.name for p in (tmp_path / "figures").iterdir()) == [
        f"{prefix}_languages.png", f"{prefix}_risk_coverage.png", f"{prefix}_systems.png",
    ]


def test_risk_coverage_points_skip_the_undefined_zero_coverage_point(report):
    coverage, risk = plots.curve(report["systems"]["m"]["overall"])
    assert coverage == [0.25, 0.5, 0.75, 1.0]
    assert risk == [0.0, 0.5, pytest.approx(1 / 3), 0.5]


def test_report_without_all_systems_is_rejected(tmp_path, monkeypatch, report):
    del report["systems"]["m"]
    path = tmp_path / "metrics.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    with pytest.raises(SystemExit):
        run(monkeypatch, path, tmp_path / "figures")
    assert not (tmp_path / "figures").exists()
