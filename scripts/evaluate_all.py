
"""Evaluate all six systems on the same questions (K-4).

Validation (default):   uv run python scripts/evaluate_all.py
Final test, only after scripts/final_test.py ran with the locked configuration:
                        uv run python scripts/evaluate_all.py --final-test

Expected prediction columns: qid,system,score,pred (answer/refuse). An optional
answer column is scored against the gold answer spans. This script only reads
finished decisions; it never chooses a threshold.
"""

from __future__ import annotations

import argparse
import glob
import json
import math
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

# The project currently uses [tool.uv] package = false.
sys.path.insert(0, str(ROOT / "src"))

from talking_exhibits.evaluate import (
    acceptance_score_metrics,
    answer_quality,
    bootstrap_ci,
    bootstrap_difference_ci,
    confusion,
    false_refusal_rate,
    macro_f1,
    refuse_metrics,
)

LABELS = (
    "answerable",
    "unanswerable_plausible",
    "out_of_scope",
)
LANGS = ("bs", "en")
SYSTEMS = ("b0", "b1_bm25", "b1b_e5", "b2", "m", "m_zs")
# Scores of these systems have a known direction: higher means more likely to answer.
# b1_bm25/b1b_e5: best retrieval score; m/m_zs: highest p(answerable) over the passages.
RETRIEVAL_SCORE_SYSTEMS = {"b1_bm25", "b1b_e5", "m", "m_zs"}
# RQ2 compares the main method with the baselines; m_zs shows the effect of our own data.
COMPARISONS = (("m", "b1_bm25"), ("m", "b1b_e5"), ("m", "b2"), ("m", "m_zs"))
TITLES = {"val": "Validation", "test": "Test"}


def read_gold(path: Path, split: str = "val") -> pd.DataFrame:
    """Load and check the gold labels of one split (validation by default)."""
    if path.name != f"{split}.csv":
        raise ValueError(
            f"Only a file named {split}.csv is allowed"
        )

    if not path.is_file():
        raise FileNotFoundError(
            f"{TITLES[split]} CSV not found: {path}"
        )

    gold = pd.read_csv(
        path, dtype=str, keep_default_na=False
    )

    required = {"qid", "label", "lang"}
    missing = required - set(gold.columns)

    if missing:
        raise ValueError(
            f"{TITLES[split]} CSV lacks columns: {sorted(missing)}"
        )

    if "split" in gold.columns:
        invalid_splits = sorted(set(gold["split"]) - {split})
        if invalid_splits:
            raise ValueError(
                f"{TITLES[split]} CSV split must contain only '{split}'; "
                f"invalid values: {invalid_splits}"
            )

    if (
        gold.empty
        or gold.qid.duplicated().any()
        or gold.qid.str.strip().eq("").any()
    ):
        raise ValueError(
            f"{TITLES[split]} qids must be nonempty and unique"
        )

    if (
        not gold.label.isin(LABELS).all()
        or not gold.lang.isin(LANGS).all()
    ):
        raise ValueError(
            f"Invalid {TITLES[split].lower()} labels or languages"
        )

    columns = ["qid", "label", "lang"]
    if "answer_text" in gold.columns:
        columns.append("answer_text")
    return gold[columns]


def read_predictions(
    pattern: str,
    valid_qids: set[str],
    *,
    gold_decisions: dict[str, str] | None = None,
) -> pd.DataFrame:
    """Verify question coverage and any gold decisions exported with predictions."""
    files = sorted(
        Path(item) for item in glob.glob(pattern)
    )

    if not files:
        raise FileNotFoundError(
            f"No prediction files match: {pattern}"
        )

    frames = []

    for path in files:
        frame = pd.read_csv(
            path, dtype=str, keep_default_na=False
        )

        required = {"qid", "system", "score", "pred"}
        missing = required - set(frame.columns)

        if missing:
            raise ValueError(
                f"{path.name}: missing columns: {sorted(missing)}"
            )

        if frame.empty:
            raise ValueError(
                f"{path.name}: empty predictions"
            )

        if (
            frame.system.str.strip().eq("").any()
            or not frame.pred.isin(
                ["answer", "refuse"]
            ).all()
        ):
            raise ValueError(
                f"{path.name}: invalid system or pred "
                "(expected answer/refuse)"
            )

        if gold_decisions is not None and "gold" in frame.columns:
            expected = frame.qid.map(gold_decisions)
            mismatched = frame.loc[expected.notna() & frame["gold"].ne(expected), "qid"]
            if not mismatched.empty:
                raise ValueError(
                    f"{path.name}: gold decisions disagree with the gold labels "
                    f"for qids: {mismatched.head().tolist()}"
                )

        # Score is required as a column but may be empty
        # for baselines that do not produce confidence scores.
        for score in frame.score:
            if score:
                try:
                    numeric = float(score)
                except ValueError as exc:
                    raise ValueError(
                        f"{path.name}: nonnumeric score {score!r}"
                    ) from exc

                if not math.isfinite(numeric):
                    raise ValueError(
                        f"{path.name}: score must be finite"
                    )

        columns = ["qid", "system", "score", "pred"]
        if "answer" in frame.columns:
            answered = frame["answer"].str.strip().ne("")
            if not answered.eq(frame["pred"].eq("answer")).all():
                raise ValueError(
                    f"{path.name}: answer text disagrees with pred "
                    "(a refusal has no text, an answer must have one)"
                )
            columns.append("answer")

        frames.append(frame[columns])

    # Systems without saved answer texts get NaN in the answer column.
    predictions = pd.concat(
        frames, ignore_index=True
    )

    if predictions.duplicated(
        ["system", "qid"]
    ).any():
        raise ValueError(
            "Duplicate (system, qid) predictions"
        )

    # Every system must predict every question of the split.
    for system, rows in predictions.groupby("system"):
        actual_qids = set(rows.qid)

        if actual_qids != valid_qids:
            missing = sorted(
                valid_qids - actual_qids
            )
            extra = sorted(
                actual_qids - valid_qids
            )

            raise ValueError(
                f"{system}: must predict every "
                f"qid exactly once; missing={missing[:5]}, "
                f"extra={extra[:5]}"
            )

    return predictions


def expected_decisions(gold: pd.DataFrame) -> dict[str, str]:
    return {
        row.qid: "answer" if row.label == "answerable" else "refuse"
        for row in gold.itertuples(index=False)
    }


def summarize(
    gold: list[str],
    pred: list[str],
    bootstrap: int,
    seed: int,
    *,
    acceptance_scores: list[float | None] | None = None,
) -> dict:
    """Calculate evaluation metrics and their F1 confidence interval."""
    stats = refuse_metrics(gold, pred)

    stats["false_refusal_rate"] = (
        false_refusal_rate(gold, pred)
        if "answerable" in gold
        else None
    )

    stats["macro_f1"] = macro_f1(gold, pred)

    ci = bootstrap_ci(
        lambda g, p: refuse_metrics(g, p)["f1"],
        gold,
        pred,
        n=bootstrap,
        seed=seed,
    )

    stats["refuse_f1_ci95"] = [
        float(ci[0]),
        float(ci[1]),
    ]

    stats["confusion"] = confusion(gold, pred)

    stats["refusal_auroc"] = None
    stats["risk_coverage"] = None
    if acceptance_scores is not None:
        scores = [score for score in acceptance_scores if score is not None]
        if len(scores) == len(acceptance_scores):
            stats.update(acceptance_score_metrics(gold, scores))

    return stats


def calculate(
    gold_df: pd.DataFrame,
    pred_df: pd.DataFrame,
    bootstrap: int,
    seed: int,
    split: str = "val",
) -> dict:
    """Evaluate each system overall, by language and gold class."""
    report = {
        "dataset": TITLES[split].lower(),
        "seed": seed,
        "bootstrap_samples": bootstrap,
        "systems": {},
    }

    for system, frame in pred_df.groupby(
        "system", sort=True
    ):
        columns = ["qid", "pred"]
        if system in RETRIEVAL_SCORE_SYSTEMS and "score" in frame:
            columns.append("score")

        # Align predictions using qid, not CSV row order.
        aligned = gold_df.merge(
            frame[columns],
            on="qid",
            how="left",
            validate="one_to_one",
            sort=False,
        )

        gold = aligned.label.tolist()
        pred = aligned.pred.tolist()
        lang = aligned.lang.tolist()
        scores = None
        if "score" in aligned:
            scores = []
            for value in aligned.score:
                if pd.isna(value) or value == "":
                    scores.append(None)
                elif isinstance(value, str):
                    scores.append(float(value))
                else:
                    scores.append(value)

        system_report = {
            "overall": summarize(
                gold, pred, bootstrap, seed,
                acceptance_scores=scores,
            ),
            "by_language": {},
            "by_gold_class": {},
        }

        for selected_lang in LANGS:
            indices = [
                i for i, value in enumerate(lang)
                if value == selected_lang
            ]

            if indices:
                system_report["by_language"][
                    selected_lang
                ] = summarize(
                    [gold[i] for i in indices],
                    [pred[i] for i in indices],
                    bootstrap,
                    seed,
                    acceptance_scores=(
                        [scores[i] for i in indices] if scores is not None else None
                    ),
                )

        for label in LABELS:
            indices = [
                i for i, actual in enumerate(gold)
                if actual == label
            ]

            if indices:
                expected = (
                    "answer"
                    if label == "answerable"
                    else "refuse"
                )

                correct = sum(
                    pred[i] == expected
                    for i in indices
                )

                system_report["by_gold_class"][label] = {
                    "n": len(indices),
                    "expected_decision": expected,
                    "correct_decision_rate": (
                        correct / len(indices)
                    ),
                }

        system_report["answer_quality"] = None
        if "answer" in frame and "answer_text" in gold_df and frame["answer"].notna().all():
            answers = frame.set_index("qid")["answer"].reindex(gold_df["qid"]).str.strip()
            system_report["answer_quality"] = answer_quality(
                gold, gold_df["answer_text"].tolist(), answers.tolist()
            )

        report["systems"][system] = system_report

    report["comparisons"] = compare_systems(gold_df, pred_df, bootstrap, seed)
    return report


def compare_systems(
    gold_df: pd.DataFrame, pred_df: pd.DataFrame, bootstrap: int, seed: int
) -> list[dict]:
    """Differences between the main method and each baseline, with paired intervals."""
    gold = gold_df["label"].tolist()
    decisions = {
        system: frame.set_index("qid")["pred"].reindex(gold_df["qid"]).tolist()
        for system, frame in pred_df.groupby("system")
    }
    metrics = {
        "refuse_f1": lambda g, p: refuse_metrics(g, p)["f1"],
        "macro_f1": macro_f1,
        "false_refusal_rate": false_refusal_rate,
    }

    rows = []
    for system, baseline in COMPARISONS:
        if system not in decisions or baseline not in decisions:
            continue
        row = {"system": system, "baseline": baseline}
        for name, metric in metrics.items():
            a, b = decisions[system], decisions[baseline]
            row[name] = {
                "difference": metric(gold, a) - metric(gold, b),
                "ci95": list(bootstrap_difference_ci(metric, gold, a, b, bootstrap, seed)),
            }
        rows.append(row)
    return rows


def render_markdown(report: dict) -> str:
    """Create a report table suitable for the project paper."""
    is_test = report["dataset"] == "test"
    lines = [
        "# Test evaluation" if is_test else "# Validation evaluation",
        "",
        (
            "Held-out test questions, run once with the configuration locked on validation data."
            if is_test else
            "Only validation data are evaluated; "
            "these are **not test-set results**."
        ),
        (
            f"Bootstrap: {report['bootstrap_samples']} "
            "question-level paired (gold/pred) draws, "
            f"seed {report['seed']}."
        ),
        "",
        (
            "| System | Language | N | Refuse precision | "
            "Refuse recall | Refuse F1 | 95% CI | "
            "False refusal rate | Macro-F1 |"
        ),
        (
            "| --- | --- | ---: | ---: | ---: | "
            "---: | --- | ---: | ---: |"
        ),
    ]

    for system, values in report["systems"].items():
        sections = [
            ("all", values["overall"]),
            *values["by_language"].items(),
        ]

        for language, stats in sections:
            low, high = stats["refuse_f1_ci95"]
            frr = stats["false_refusal_rate"]

            frr_text = (
                f"{frr:.3f}"
                if frr is not None
                else "N/A"
            )

            lines.append(
                f"| {system} | {language} | {stats['n']} | "
                f"{stats['precision']:.3f} | "
                f"{stats['recall']:.3f} | "
                f"{stats['f1']:.3f} | "
                f"[{low:.3f}, {high:.3f}] | "
                f"{frr_text} | "
                f"{stats['macro_f1']:.3f} |"
            )

    lines.extend([
        "",
        "## Results by gold class",
        "",
        "| System | Gold class | N | Correct decision rate |",
        "| --- | --- | ---: | ---: |",
    ])

    for system, values in report["systems"].items():
        for label, item in values[
            "by_gold_class"
        ].items():
            lines.append(
                f"| {system} | {label} | "
                f"{item['n']} | "
                f"{item['correct_decision_rate']:.3f} |"
            )

    lines.extend([
        "",
        "## Three-class gold × binary prediction confusion",
        "",
    ])

    for system, values in report["systems"].items():
        lines.extend([
            f"### {system}",
            "",
            "| Gold class | Answer | Refuse |",
            "| --- | ---: | ---: |",
        ])

        for label, row in values[
            "overall"
        ]["confusion"].items():
            lines.append(
                f"| {label} | "
                f"{row['answer']} | "
                f"{row['refuse']} |"
            )

        lines.append("")

    lines.append(
        "Confidence intervals are descriptive; "
        "question-level bootstrap does not account "
        "for exhibit clustering."
    )

    lines.extend([
        "",
        "## Score-based evaluation",
        "",
        "Higher BM25 and e5 scores and higher classifier probabilities favor answering. Refusal AUROC uses lower scores "
        "to rank unanswerable questions and requires both binary classes.",
        "Risk is the share of accepted questions labeled unanswerable. "
        "Coverage is the share of all questions accepted.",
        "Only subsets with complete scores of known direction have curve points in "
        f"`metrics_{'test' if is_test else 'val'}.json`.",
        "",
        "| System | Language | Refusal AUROC | Risk–coverage points |",
        "| --- | --- | ---: | ---: |",
    ])
    for system, values in report["systems"].items():
        sections = [("all", values["overall"]), *values["by_language"].items()]
        for language, stats in sections:
            auroc = stats.get("refusal_auroc")
            curve = stats.get("risk_coverage")
            auroc_text = f"{auroc:.3f}" if auroc is not None else "N/A"
            curve_points = len(curve) if curve is not None else "N/A"
            lines.append(f"| {system} | {language} | {auroc_text} | {curve_points} |")

    if report.get("comparisons"):
        lines.extend([
            "",
            "## Paired differences",
            "",
            "Both systems are measured on the same resampled questions. "
            "An interval that contains 0 does not show a difference.",
            "",
            "| Systems | Refuse F1 | 95% CI | Macro-F1 | 95% CI | False refusal rate | 95% CI |",
            "| --- | ---: | --- | ---: | --- | ---: | --- |",
        ])
        for row in report["comparisons"]:
            cells = []
            for name in ("refuse_f1", "macro_f1", "false_refusal_rate"):
                low, high = row[name]["ci95"]
                cells.append(f"{row[name]['difference']:+.3f} | [{low:+.3f}, {high:+.3f}]")
            lines.append(f"| {row['system']} − {row['baseline']} | {' | '.join(cells)} |")

    scored = {
        system: values["answer_quality"]
        for system, values in report["systems"].items() if values.get("answer_quality")
    }
    if scored:
        lines.extend([
            "",
            "## Answer quality",
            "",
            "Answer texts compared with the gold spans of answerable questions. "
            "A refused answerable question counts as 0 in the first two columns.",
            "",
            "| System | Exact match | Token F1 | Answered | Exact match (answered) | Token F1 (answered) |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ])
        for system, quality in scored.items():
            answered = [
                f"{quality[key]:.3f}" if quality[key] is not None else "N/A"
                for key in ("exact_match_answered", "token_f1_answered")
            ]
            lines.append(
                f"| {system} | {quality['exact_match']:.3f} | {quality['token_f1']:.3f} | "
                f"{quality['n_answered']}/{quality['n_answerable']} | {' | '.join(answered)} |"
            )

    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__
    )

    parser.add_argument(
        "--final-test",
        action="store_true",
        help="evaluate the finished test predictions of the locked configuration",
    )
    parser.add_argument("--gold", type=Path, help="default: data/processed/<split>.csv")
    parser.add_argument("--predictions", help="default: results/<split>_predictions_*.csv")
    parser.add_argument(
        "--allow-missing",
        action="store_true",
        help="evaluate fewer than the six systems (checks only, not for the report)",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=ROOT / "results",
    )
    parser.add_argument(
        "--bootstrap",
        type=int,
        default=1000,
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=3004,
    )

    args = parser.parse_args()
    split = "test" if args.final_test else "val"
    gold_path = args.gold or ROOT / f"data/processed/{split}.csv"
    pattern = args.predictions or str(ROOT / f"results/{split}_predictions_*.csv")

    if args.bootstrap < 1:
        parser.error(
            "--bootstrap must be at least 1"
        )

    try:
        gold = read_gold(gold_path, split)
        gold_decisions = expected_decisions(gold)

        pred = read_predictions(
            pattern,
            set(gold_decisions),
            gold_decisions=gold_decisions,
        )
        missing_systems = sorted(set(SYSTEMS) - set(pred["system"]))
        if missing_systems and not args.allow_missing:
            raise ValueError(f"missing systems: {missing_systems}")

        report = calculate(
            gold,
            pred,
            args.bootstrap,
            args.seed,
            split,
        )

        args.out.mkdir(
            parents=True,
            exist_ok=True,
        )

        (args.out / f"metrics_{split}.json").write_text(
            json.dumps(
                report,
                indent=2,
                ensure_ascii=False,
            ) + "\n",
            encoding="utf-8",
        )

        (args.out / f"metrics_{split}.md").write_text(
            render_markdown(report),
            encoding="utf-8",
        )

    except (
        OSError,
        ValueError,
        pd.errors.ParserError,
    ) as exc:
        parser.exit(1, f"ERROR: {exc}\n")

    print(
        f"OK: evaluated {len(report['systems'])} systems "
        f"on {len(gold)} {TITLES[split].lower()} questions"
    )
    print(
        f"Wrote {args.out / f'metrics_{split}.json'} "
        f"and {args.out / f'metrics_{split}.md'}"
    )


if __name__ == "__main__":
    main()
