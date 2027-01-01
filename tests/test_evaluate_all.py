"""Validation and qid alignment checks using temporary test inputs."""

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import evaluate_all as ea


@pytest.fixture
def gold():
    return pd.DataFrame({
        "qid": [f"q{i:04d}" for i in range(1, 7)],
        "label": [
            "answerable", "answerable",
            "unanswerable_plausible", "unanswerable_plausible",
            "out_of_scope", "out_of_scope",
        ],
        "lang": ["bs", "en"] * 3,
        "split": ["val"] * 6,
    })


@pytest.fixture
def predictions(gold):
    return pd.DataFrame({
        "qid": gold.qid,
        "system": ["b1_bm25"] * 6,
        "score": ["0", "1", "2", "3", "4", "5"],
        "pred": ["answer", "refuse", "refuse", "answer", "refuse", "refuse"],
    })


def write_csv(tmp_path, name, frame):
    path = tmp_path / name
    frame.to_csv(path, index=False)
    return path


@pytest.mark.parametrize("with_split", [True, False])
def test_valid_gold_preserves_existing_minimal_format(tmp_path, gold, with_split):
    frame = gold if with_split else gold.drop(columns="split")
    path = write_csv(tmp_path, "val.csv", frame)

    pd.testing.assert_frame_equal(
        ea.read_gold(path), gold[["qid", "label", "lang"]],
    )


@pytest.mark.parametrize("splits", [
    ["train", "train"],
    ["test", "test"],
    ["val", "train"],
    ["val", "test"],
    ["val", ""],
    ["val", "dev"],
    ["val", "VAL"],
    ["val", " val"],
    ["val", "val "],
])
def test_non_validation_split_values_are_rejected(tmp_path, gold, splits):
    frame = gold.iloc[:2].copy()
    frame["split"] = splits
    path = write_csv(tmp_path, "val.csv", frame)

    with pytest.raises(ValueError, match="split.*val"):
        ea.read_gold(path)


@pytest.mark.parametrize("qid", ["q0001", "", " \t"])
def test_duplicate_or_blank_gold_qids_are_rejected(tmp_path, gold, qid):
    gold.loc[1, "qid"] = qid
    path = write_csv(tmp_path, "val.csv", gold)

    with pytest.raises(ValueError, match="qids must be nonempty and unique"):
        ea.read_gold(path)


@pytest.mark.parametrize("column, value", [("label", "unknown"), ("lang", "fr")])
def test_invalid_gold_labels_or_languages_are_rejected(tmp_path, gold, column, value):
    gold.loc[0, column] = value
    path = write_csv(tmp_path, "val.csv", gold)

    with pytest.raises(ValueError, match="Invalid validation labels or languages"):
        ea.read_gold(path)


def test_missing_gold_column_and_empty_gold_are_rejected(tmp_path, gold):
    path = write_csv(tmp_path, "val.csv", gold.drop(columns="label"))
    with pytest.raises(ValueError, match="lacks columns.*label"):
        ea.read_gold(path)

    write_csv(tmp_path, "val.csv", gold.iloc[:0])
    with pytest.raises(ValueError, match="qids must be nonempty and unique"):
        ea.read_gold(path)


@pytest.mark.parametrize("name", ["train.csv", "test.csv"])
def test_non_validation_filename_is_rejected_before_reading(tmp_path, monkeypatch, name):
    def unexpected_read(*args, **kwargs):
        pytest.fail("Non-validation filenames must be rejected before CSV access")

    monkeypatch.setattr(ea.pd, "read_csv", unexpected_read)
    with pytest.raises(ValueError, match="named val.csv"):
        ea.read_gold(tmp_path / name)


def test_missing_input_files_are_reported(tmp_path):
    with pytest.raises(FileNotFoundError, match="Validation CSV not found"):
        ea.read_gold(tmp_path / "val.csv")
    with pytest.raises(FileNotFoundError, match="No prediction files match"):
        ea.read_predictions(str(tmp_path / "val_predictions_*.csv"), {"q0001"})


def test_multiple_systems_allow_shared_qids_and_empty_b0_scores(tmp_path, gold, predictions):
    b0 = predictions.assign(system="b0", score="", pred="answer")
    write_csv(tmp_path, "val_predictions_b0.csv", b0)
    write_csv(
        tmp_path, "val_predictions_b1.csv",
        predictions.assign(threshold="2.5", gold=["answer", "answer"] + ["refuse"] * 4),
    )

    loaded = ea.read_predictions(str(tmp_path / "val_predictions_*.csv"), set(gold.qid))

    assert loaded.columns.tolist() == ["qid", "system", "score", "pred"]
    assert len(loaded) == 12
    assert set(loaded.system) == {"b0", "b1_bm25"}
    assert (loaded.loc[loaded.system == "b0", "score"] == "").all()


@pytest.mark.parametrize("across_files", [False, True])
def test_duplicate_prediction_pairs_are_rejected(tmp_path, gold, predictions, across_files):
    if across_files:
        write_csv(tmp_path, "predictions_a.csv", predictions)
        write_csv(tmp_path, "predictions_b.csv", predictions.iloc[:1])
    else:
        write_csv(tmp_path, "predictions_a.csv", pd.concat([predictions, predictions.iloc[:1]]))

    with pytest.raises(ValueError, match=r"Duplicate \(system, qid\)"):
        ea.read_predictions(str(tmp_path / "predictions_*.csv"), set(gold.qid))


@pytest.mark.parametrize("case, message", [
    ("missing", r"missing=\['q0006'\]"),
    ("unexpected", r"extra=\['q9999'\]"),
    ("whitespace", r"missing=\['q0001'\].*extra=\['q0001 '\]"),
])
def test_prediction_qid_coverage_is_exact(tmp_path, gold, predictions, case, message):
    if case == "missing":
        predictions = predictions.iloc[:-1]
    elif case == "unexpected":
        extra = predictions.iloc[:1].assign(qid="q9999")
        predictions = pd.concat([predictions, extra])
    else:
        predictions.loc[0, "qid"] = "q0001 "
    path = write_csv(tmp_path, "predictions.csv", predictions)

    with pytest.raises(ValueError, match=message):
        ea.read_predictions(str(path), set(gold.qid))


def test_qid_coverage_is_checked_for_each_system(tmp_path, gold, predictions):
    incomplete = predictions.iloc[:-1].assign(system="b0", score="", pred="answer")
    path = write_csv(tmp_path, "predictions.csv", pd.concat([predictions, incomplete]))

    with pytest.raises(ValueError, match=r"b0:.*missing=\['q0006'\]"):
        ea.read_predictions(str(path), set(gold.qid))


@pytest.mark.parametrize("label", ["answerable", "", "REFUSE"])
def test_invalid_prediction_labels_are_rejected(tmp_path, gold, predictions, label):
    predictions.loc[0, "pred"] = label
    path = write_csv(tmp_path, "predictions.csv", predictions)

    with pytest.raises(ValueError, match="expected answer/refuse"):
        ea.read_predictions(str(path), set(gold.qid))


@pytest.mark.parametrize("column, value, message", [
    ("qid", "", "must predict every qid exactly once"),
    ("qid", " \t", "must predict every qid exactly once"),
    ("system", "", "invalid system"),
    ("system", " \t", "invalid system"),
])
def test_blank_prediction_identifiers_are_rejected(tmp_path, gold, predictions, column, value, message):
    if column == "system":
        predictions[column] = value
    else:
        predictions.loc[0, column] = value
    path = write_csv(tmp_path, "predictions.csv", predictions)

    with pytest.raises(ValueError, match=message):
        ea.read_predictions(str(path), set(gold.qid))


@pytest.mark.parametrize("score, message", [
    ("invalid", "nonnumeric score"),
    ("nan", "score must be finite"),
    ("inf", "score must be finite"),
])
def test_invalid_scores_are_rejected(tmp_path, gold, predictions, score, message):
    predictions.loc[0, "score"] = score
    path = write_csv(tmp_path, "predictions.csv", predictions)

    with pytest.raises(ValueError, match=message):
        ea.read_predictions(str(path), set(gold.qid))


def test_missing_prediction_column_and_empty_predictions_are_rejected(tmp_path, gold, predictions):
    path = write_csv(tmp_path, "predictions.csv", predictions.drop(columns="score"))
    with pytest.raises(ValueError, match="missing columns.*score"):
        ea.read_predictions(str(path), set(gold.qid))

    write_csv(tmp_path, "predictions.csv", predictions.iloc[:0])
    with pytest.raises(ValueError, match="empty predictions"):
        ea.read_predictions(str(path), set(gold.qid))


def test_shuffled_predictions_preserve_alignment_and_seeded_report(tmp_path, gold, predictions):
    gold_path = write_csv(tmp_path, "val.csv", gold)
    predictions = predictions.assign(score=["8", "-2", "2", "3", "1", "-4"])
    shuffled = predictions.iloc[[4, 1, 5, 0, 3, 2]]
    pred_path = write_csv(tmp_path, "predictions.csv", shuffled)
    loaded_gold = ea.read_gold(gold_path)
    loaded_pred = ea.read_predictions(str(pred_path), set(loaded_gold.qid))

    report = ea.calculate(loaded_gold, loaded_pred, bootstrap=100, seed=3004)
    assert report == ea.calculate(loaded_gold, predictions, bootstrap=100, seed=3004)
    assert report == ea.calculate(loaded_gold, loaded_pred, bootstrap=100, seed=3004)
    assert report["seed"] == 3004
    assert report["dataset"] == "validation"
    system = report["systems"]["b1_bm25"]
    overall = system["overall"]
    assert (overall["tp"], overall["fp"], overall["tn"], overall["fn"]) == (3, 1, 1, 1)
    assert overall["n"] == 6
    assert overall["precision"] == overall["recall"] == overall["f1"] == 0.75
    assert overall["false_refusal_rate"] == 0.5
    assert overall["macro_f1"] == 0.625
    assert system["by_language"]["bs"]["f1"] == 1
    assert system["by_language"]["en"]["f1"] == 0.5
    assert overall["refusal_auroc"] == 5 / 8
    assert system["by_language"]["bs"]["refusal_auroc"] == 1.0
    assert system["by_language"]["en"]["refusal_auroc"] == 0.5
    assert overall["risk_coverage"][3] == {"threshold": 2.0, "coverage": 0.5, "risk": 2 / 3}
    assert system["by_gold_class"]["out_of_scope"]["correct_decision_rate"] == 1
    assert overall["confusion"] == {
        "answerable": {"answer": 1, "refuse": 1},
        "unanswerable_plausible": {"answer": 1, "refuse": 1},
        "out_of_scope": {"answer": 0, "refuse": 2},
    }
    for stats in [overall, *system["by_language"].values()]:
        low, high = stats["refuse_f1_ci95"]
        assert 0 <= low <= high <= 1
    json.dumps(report, allow_nan=False)


def test_report_preserves_na_when_no_answerable_questions_exist(gold, predictions):
    report = ea.calculate(gold.iloc[4:5], predictions.iloc[4:5], bootstrap=10, seed=3004)
    system = report["systems"]["b1_bm25"]
    assert system["overall"]["false_refusal_rate"] is None
    assert set(system["by_language"]) == {"bs"}
    assert set(system["by_gold_class"]) == {"out_of_scope"}
    assert system["overall"]["refuse_f1_ci95"] == [1, 1]
    assert system["overall"]["refusal_auroc"] is None
    assert system["overall"]["risk_coverage"][-1]["risk"] == 1.0
    markdown = ea.render_markdown(report)
    assert markdown.startswith("# Validation evaluation\n")
    assert "| b1_bm25 | all | 1 | 1.000 | 1.000 | 1.000 | [1.000, 1.000] | N/A |" in markdown
    assert "## Three-class gold × binary prediction confusion" in markdown
    assert "| b1_bm25 | all | N/A | 2 |" in markdown


@pytest.mark.parametrize("system, score", [("b0", ""), ("b2", ""), ("other", "0.5")])
def test_unsupported_systems_keep_decision_metrics_only(gold, predictions, system, score):
    report = ea.calculate(gold, predictions.assign(system=system, score=score), bootstrap=10, seed=3004)
    result = report["systems"][system]
    for stats in (result["overall"], *result["by_language"].values()):
        assert stats["f1"] > 0
        assert stats["refusal_auroc"] is None
        assert stats["risk_coverage"] is None


@pytest.mark.parametrize("missing_score", ["", float("nan")])
def test_partial_scores_only_allow_complete_language_subset(gold, predictions, missing_score):
    frame = predictions.assign(system="b1b_e5", score=[0.5, missing_score, 0.1, 0.0, -0.2, 0.1])
    report = ea.calculate(gold, frame, bootstrap=10, seed=3004)
    result = report["systems"]["b1b_e5"]
    for stats in (result["overall"], result["by_language"]["en"]):
        assert stats["refusal_auroc"] is None
        assert stats["risk_coverage"] is None
    assert result["by_language"]["bs"]["refusal_auroc"] == 1.0
    assert len(result["by_language"]["bs"]["risk_coverage"]) == 4


def test_calculate_can_accept_existing_decision_only_frames(gold, predictions):
    report = ea.calculate(gold, predictions.drop(columns="score"), bootstrap=10, seed=3004)
    overall = report["systems"]["b1_bm25"]["overall"]
    assert overall["f1"] == 0.75
    assert overall["refusal_auroc"] is None
    assert overall["risk_coverage"] is None


@pytest.mark.parametrize("split", ["train", "test"])
def test_cli_rejects_wrong_split_before_loading_predictions(tmp_path, gold, monkeypatch, capsys, split):
    path = write_csv(tmp_path, "val.csv", gold.assign(split=split))
    out = tmp_path / "output"
    monkeypatch.setattr(sys, "argv", ["evaluate_all.py", "--gold", str(path), "--out", str(out)])

    def unexpected_predictions(*args):
        pytest.fail("Invalid gold splits must fail before prediction loading")

    monkeypatch.setattr(ea, "read_predictions", unexpected_predictions)
    with pytest.raises(SystemExit) as error:
        ea.main()

    assert error.value.code == 1
    assert "ERROR:" in capsys.readouterr().err
    assert not out.exists()


def test_cli_reports_missing_predictions_without_writing_outputs(tmp_path, gold, predictions, monkeypatch, capsys):
    gold_path = write_csv(tmp_path, "val.csv", gold)
    pred_path = write_csv(tmp_path, "predictions.csv", predictions.iloc[:-1])
    out = tmp_path / "output"
    monkeypatch.setattr(sys, "argv", [
        "evaluate_all.py", "--gold", str(gold_path),
        "--predictions", str(pred_path), "--out", str(out),
    ])

    with pytest.raises(SystemExit) as error:
        ea.main()

    assert error.value.code == 1
    assert "missing=['q0006']" in capsys.readouterr().err
    assert not out.exists()


@pytest.mark.parametrize("stale_gold", [False, True])
def test_cli_checks_prediction_gold_by_qid(tmp_path, gold, predictions, monkeypatch, capsys, stale_gold):
    gold_path = write_csv(tmp_path, "val.csv", gold)
    frame = predictions.assign(gold=["answer", "answer", "refuse", "refuse", "refuse", "refuse"])
    if stale_gold:
        frame.loc[0, "gold"] = "refuse"
    pred_path = write_csv(tmp_path, "predictions.csv", frame.iloc[::-1])
    out = tmp_path / "output"
    monkeypatch.setattr(sys, "argv", [
        "evaluate_all.py", "--gold", str(gold_path),
        "--predictions", str(pred_path), "--out", str(out), "--bootstrap", "10", "--allow-missing",
    ])

    if stale_gold:
        with pytest.raises(SystemExit) as error:
            ea.main()
        assert error.value.code == 1
        assert "predictions.csv: gold decisions disagree with the gold labels for qids: ['q0001']" in capsys.readouterr().err
        assert not out.exists()
    else:
        ea.main()
        report = json.loads((out / "metrics_val.json").read_text(encoding="utf-8"))
        overall = report["systems"]["b1_bm25"]["overall"]
        assert overall["n"] == len(gold)
        assert overall["refusal_auroc"] == 0
        assert overall["risk_coverage"][-1]["risk"] == 4 / 6
        markdown = (out / "metrics_val.md").read_text(encoding="utf-8")
        assert "| b1_bm25 | all | 0.000 | 7 |" in markdown


@pytest.mark.parametrize("system", ["m", "m_zs"])
def test_classifier_probabilities_get_score_metrics(gold, predictions, system):
    frame = predictions.assign(system=system, score=["0.9", "0.8", "0.7", "0.3", "0.2", "0.1"])
    report = ea.calculate(gold, frame, bootstrap=10, seed=3004)
    overall = report["systems"][system]["overall"]
    assert overall["refusal_auroc"] == 1.0  # both answerable questions have the highest scores
    assert overall["risk_coverage"][2] == {"threshold": 0.8, "coverage": 2 / 6, "risk": 0.0}


def test_systems_are_compared_on_the_same_questions(gold, predictions):
    better = predictions.assign(system="m", pred=["answer", "answer"] + ["refuse"] * 4)
    report = ea.calculate(gold, pd.concat([predictions, better]), bootstrap=50, seed=3004)

    (comparison,) = report["comparisons"]
    assert (comparison["system"], comparison["baseline"]) == ("m", "b1_bm25")
    assert comparison["refuse_f1"]["difference"] == 1 - 0.75
    assert comparison["false_refusal_rate"]["difference"] == -0.5
    low, high = comparison["refuse_f1"]["ci95"]
    assert 0 <= low <= high <= 1
    assert "| m − b1_bm25 |" in ea.render_markdown(report)


def test_saved_answers_are_scored_against_gold_spans(tmp_path, gold, predictions):
    gold = gold.assign(answer_text=["eight", "the main hall", "", "", "", ""])
    b2 = predictions.assign(
        system="b2", score="", answer=["Eight", "", "", "a wrong quote", "", ""],
    )
    gold_path = write_csv(tmp_path, "val.csv", gold)
    write_csv(tmp_path, "val_predictions_b1.csv", predictions)
    write_csv(tmp_path, "val_predictions_b2.csv", b2)
    loaded_gold = ea.read_gold(gold_path)
    loaded = ea.read_predictions(str(tmp_path / "val_predictions_*.csv"), set(gold.qid))

    report = ea.calculate(loaded_gold, loaded, bootstrap=10, seed=3004)

    quality = report["systems"]["b2"]["answer_quality"]
    assert (quality["n_answerable"], quality["n_answered"], quality["token_f1"]) == (2, 1, 0.5)
    assert report["systems"]["b1_bm25"]["answer_quality"] is None
    assert "## Answer quality" in ea.render_markdown(report)


@pytest.mark.parametrize("answers", [["", "", "", "x", "", ""], ["x", "y", "", "x", "", ""]])
def test_answer_text_must_agree_with_the_decision(tmp_path, gold, predictions, answers):
    path = write_csv(tmp_path, "b2.csv", predictions.assign(answer=answers))
    with pytest.raises(ValueError, match="answer text disagrees with pred"):
        ea.read_predictions(str(path), set(gold.qid))


def test_cli_requires_all_six_systems(tmp_path, gold, predictions, monkeypatch, capsys):
    gold_path = write_csv(tmp_path, "val.csv", gold)
    pred_path = write_csv(tmp_path, "predictions.csv", predictions)
    out = tmp_path / "output"
    monkeypatch.setattr(sys, "argv", [
        "evaluate_all.py", "--gold", str(gold_path), "--predictions", str(pred_path), "--out", str(out),
    ])
    with pytest.raises(SystemExit) as error:
        ea.main()
    assert error.value.code == 1
    assert "missing systems: ['b0', 'b1b_e5', 'b2', 'm', 'm_zs']" in capsys.readouterr().err
    assert not out.exists()


def test_final_test_reads_only_test_files_and_keeps_validation_reports(tmp_path, gold, predictions, monkeypatch):
    gold_path = write_csv(tmp_path, "test.csv", gold.assign(split="test"))
    write_csv(tmp_path, "test_predictions_b1.csv", predictions)
    (tmp_path / "metrics_val.json").write_text("validation report", encoding="utf-8")
    monkeypatch.setattr(sys, "argv", [
        "evaluate_all.py", "--final-test", "--gold", str(gold_path),
        "--predictions", str(tmp_path / "test_predictions_*.csv"), "--out", str(tmp_path),
        "--bootstrap", "10", "--allow-missing",
    ])
    ea.main()
    assert (tmp_path / "metrics_val.json").read_text(encoding="utf-8") == "validation report"
    assert json.loads((tmp_path / "metrics_test.json").read_text(encoding="utf-8"))["dataset"] == "test"
    assert (tmp_path / "metrics_test.md").read_text(encoding="utf-8").startswith("# Test evaluation\n")


def test_final_test_rejects_validation_rows(tmp_path, gold):
    path = write_csv(tmp_path, "test.csv", gold)
    with pytest.raises(ValueError, match="split must contain only 'test'"):
        ea.read_gold(path, split="test")
