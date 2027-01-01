
"""Manual examples and boundary tests for evaluation metrics."""

import math
import random

import pytest

from talking_exhibits.evaluate import (
    answer_quality,
    bootstrap_difference_ci,
    exact_match,
    token_f1,
    acceptance_score_metrics,
    bootstrap_ci,
    confusion,
    false_refusal_rate,
    macro_f1,
    refuse_metrics,
)


# Hand-counted example:
# TP = 1, FP = 1, TN = 2, FN = 2.

GOLD = [
    "answerable",
    "unanswerable_plausible",
    "out_of_scope",
    "answerable",
    "unanswerable_plausible",
    "answerable",
]

PRED = [
    "answer",
    "refuse",
    "answer",
    "refuse",
    "answer",
    "answer",
]

LANG = [
    "bs",
    "bs",
    "en",
    "en",
    "bs",
    "en",
]


@pytest.mark.parametrize("scores, expected", [([2, -1], 1.0), ([-1, 2], 0.0)])
def test_refusal_auroc_score_direction(scores, expected):
    result = acceptance_score_metrics(["answerable", "unanswerable_plausible"], scores)
    assert result["refusal_auroc"] == expected


def test_acceptance_score_metrics_group_ties():
    gold = ["answerable", "answerable", "unanswerable_plausible", "out_of_scope"]
    scores = [0.9, 0.5, 0.5, -0.1]
    result = acceptance_score_metrics(gold, scores)
    assert result == {
        "refusal_auroc": 3.5 / 4,
        "risk_coverage": [
            {"threshold": None, "coverage": 0.0, "risk": None},
            {"threshold": 0.9, "coverage": 0.25, "risk": 0.0},
            {"threshold": 0.5, "coverage": 0.75, "risk": 1 / 3},
            {"threshold": -0.1, "coverage": 1.0, "risk": 0.5},
        ],
    }
    assert acceptance_score_metrics(gold[::-1], scores[::-1]) == result


def test_acceptance_score_metrics_with_one_unique_score():
    result = acceptance_score_metrics(["answerable", "out_of_scope"], [0, 0])
    assert result["refusal_auroc"] == 0.5
    assert len(result["risk_coverage"]) == 2
    assert result["risk_coverage"][-1] == {"threshold": 0.0, "coverage": 1.0, "risk": 0.5}


@pytest.mark.parametrize("gold, risk", [
    (["answerable", "answerable"], 0.0),
    (["unanswerable_plausible", "out_of_scope"], 1.0),
])
def test_acceptance_score_metrics_with_one_binary_class(gold, risk):
    result = acceptance_score_metrics(gold, [2, 1])
    assert result["refusal_auroc"] is None
    assert [point["risk"] for point in result["risk_coverage"]] == [None, risk, risk]


@pytest.mark.parametrize("gold, scores, message", [
    ([], [], "nonempty"),
    (["answerable"], [0, 1], "equal lengths"),
    (["unknown"], [0], "gold labels"),
    (["answerable"], [None], "finite numbers"),
    (["answerable"], [True], "finite numbers"),
    (["answerable"], ["0.5"], "finite numbers"),
    (["answerable"], [math.nan], "finite numbers"),
    (["answerable"], [math.inf], "finite numbers"),
])
def test_acceptance_score_metrics_rejects_invalid_input(gold, scores, message):
    with pytest.raises(ValueError, match=message):
        acceptance_score_metrics(gold, scores)


def test_manual_refusal_counts():
    result = refuse_metrics(GOLD, PRED)

    assert (
        result["tp"],
        result["fp"],
        result["tn"],
        result["fn"],
    ) == (1, 1, 2, 2)

    assert result["support"] == 3
    assert result["n"] == 6


def test_manual_refusal_precision_recall_f1():
    result = refuse_metrics(GOLD, PRED)

    assert result["precision"] == pytest.approx(1 / 2)
    assert result["recall"] == pytest.approx(1 / 3)
    assert result["f1"] == pytest.approx(2 / 5)


def test_manual_false_refusal_rate():
    result = false_refusal_rate(GOLD, PRED)

    assert result == pytest.approx(1 / 3)


def test_manual_macro_f1():
    # Refuse F1 = 2/5.
    # Answer F1 = 4/7.
    # Macro F1 = 17/35.

    result = macro_f1(GOLD, PRED)

    assert result == pytest.approx(17 / 35)


def test_manual_three_by_two_confusion():
    expected = {
        "answerable": {
            "answer": 2,
            "refuse": 1,
        },
        "unanswerable_plausible": {
            "answer": 1,
            "refuse": 1,
        },
        "out_of_scope": {
            "answer": 1,
            "refuse": 0,
        },
    }

    assert confusion(GOLD, PRED) == expected


def test_never_refuse_has_zero_refusal_f1():
    predictions = ["answer"] * len(GOLD)

    result = refuse_metrics(GOLD, predictions)

    assert result["f1"] == 0
    assert result["precision"] == 0
    assert result["recall"] == 0


def test_always_refuse_has_max_false_refusal_rate():
    predictions = ["refuse"] * len(GOLD)

    result = false_refusal_rate(GOLD, predictions)

    assert result == 1


def test_perfect_predictions():
    predictions = [
        "answer" if label == "answerable" else "refuse"
        for label in GOLD
    ]

    assert refuse_metrics(
        GOLD, predictions
    )["f1"] == 1

    assert false_refusal_rate(
        GOLD, predictions
    ) == 0

    assert macro_f1(
        GOLD, predictions
    ) == 1


def test_bosnian_filter():
    result = refuse_metrics(
        GOLD,
        PRED,
        languages=LANG,
        language="bs",
    )

    assert result["n"] == 3
    assert result["f1"] == pytest.approx(2 / 3)


def test_gold_class_filter():
    result = refuse_metrics(
        GOLD,
        PRED,
        gold_class="unanswerable_plausible",
    )

    assert result["support"] == 2
    assert result["recall"] == pytest.approx(1 / 2)

    matrix = confusion(
        GOLD,
        PRED,
        gold_class="out_of_scope",
    )

    assert matrix["out_of_scope"] == {
        "answer": 1,
        "refuse": 0,
    }


def test_combined_filters():
    result = refuse_metrics(
        GOLD,
        PRED,
        languages=LANG,
        language="bs",
        gold_class="unanswerable_plausible",
    )

    assert result["n"] == 2


@pytest.mark.parametrize(
    "gold,pred",
    [
        ([], []),
        (GOLD, PRED[:-1]),
    ],
)
def test_invalid_lengths(gold, pred):
    with pytest.raises(ValueError):
        refuse_metrics(gold, pred)


@pytest.mark.parametrize(
    "gold,pred",
    [
        (["other"], ["answer"]),
        (["answerable"], ["unknown"]),
    ],
)
def test_invalid_labels(gold, pred):
    with pytest.raises(ValueError):
        refuse_metrics(gold, pred)


def test_invalid_filters():
    with pytest.raises(ValueError):
        refuse_metrics(
            GOLD,
            PRED,
            language="bs",
        )

    with pytest.raises(ValueError):
        refuse_metrics(
            GOLD,
            PRED,
            languages=["bs"],
            language="bs",
        )

    with pytest.raises(ValueError):
        refuse_metrics(
            GOLD,
            PRED,
            languages=LANG,
            language="fr",
        )

    with pytest.raises(ValueError):
        refuse_metrics(
            GOLD,
            PRED,
            gold_class="invalid",
        )

    with pytest.raises(ValueError):
        refuse_metrics(
            GOLD,
            PRED,
            languages=LANG,
            language="bs",
            gold_class="out_of_scope",
        )


def test_bootstrap_deterministic_and_bounded():
    def metric(gold, pred):
        return refuse_metrics(gold, pred)["f1"]

    ci1 = bootstrap_ci(
        metric, GOLD, PRED, n=120, seed=3004
    )
    ci2 = bootstrap_ci(
        metric, GOLD, PRED, n=120, seed=3004
    )

    assert ci1 == ci2
    assert 0 <= ci1[0] <= ci1[1] <= 1


def test_bootstrap_constant_metric():
    def metric(gold, pred):
        return 0.25

    result = bootstrap_ci(
        metric, GOLD, PRED, n=30
    )

    assert result == (0.25, 0.25)


def test_bootstrap_rejects_bad_iterations_or_metric():
    with pytest.raises(ValueError):
        bootstrap_ci(
            lambda g, p: 0.5,
            GOLD,
            PRED,
            n=0,
        )

    with pytest.raises(ValueError):
        bootstrap_ci(
            lambda g, p: math.nan,
            GOLD,
            PRED,
            n=20,
        )


def test_bootstrap_does_not_change_global_rng():
    random.seed(5)
    before = random.getstate()

    bootstrap_ci(
        lambda g, p: 0.5,
        GOLD,
        PRED,
        n=10,
    )

    assert random.getstate() == before


# ---------------------------------------------- paired comparison of two systems


def test_difference_ci_is_zero_for_identical_predictions():
    gold = ["answerable", "out_of_scope", "unanswerable_plausible", "answerable"]
    pred = ["answer", "refuse", "answer", "refuse"]
    f1 = lambda g, p: refuse_metrics(g, p)["f1"]  # noqa: E731

    assert bootstrap_difference_ci(f1, gold, pred, pred, n=50) == (0.0, 0.0)


def test_difference_ci_uses_the_same_questions_for_both_systems():
    # A is right and B is wrong on every question, so every draw differs by exactly 1.
    gold = ["answerable", "out_of_scope"] * 5
    right = ["answer", "refuse"] * 5
    wrong = ["refuse", "answer"] * 5
    accuracy = lambda g, p: sum((a != "answerable") == (b == "refuse") for a, b in zip(g, p)) / len(g)  # noqa: E731

    assert bootstrap_difference_ci(accuracy, gold, right, wrong, n=50) == (1.0, 1.0)
    assert bootstrap_difference_ci(accuracy, gold, wrong, right, n=50) == (-1.0, -1.0)


def test_difference_ci_rejects_unaligned_predictions():
    with pytest.raises(ValueError, match="equal lengths"):
        bootstrap_difference_ci(lambda g, p: 0.0, ["answerable"], ["answer"], ["answer", "refuse"])


# ------------------------------------------------- quality of the returned answers


def test_exact_match_ignores_case_and_punctuation_but_keeps_diacritics():
    assert exact_match("U 20.02.1970. godine", "u 20.02.1970 godine")
    assert not exact_match("kuća", "kuca")


def test_manual_token_f1():
    # 2 shared tokens; precision 2/4, recall 2/3 -> F1 = 4/7.
    assert token_f1("in the main building", "the main hall") == pytest.approx(4 / 7)
    assert token_f1("eight", "eight") == 1.0
    assert token_f1("", "eight") == 0.0


def test_token_f1_counts_repeated_tokens_once_per_occurrence():
    # "a" is shared once: precision 1/3, recall 1/1 -> F1 = 1/2.
    assert token_f1("a a a", "a") == pytest.approx(0.5)


def test_answer_quality_scores_refused_answerable_questions_as_zero():
    labels = ["answerable", "answerable", "answerable", "out_of_scope"]
    gold_answers = ["eight", "the main hall", "2008", ""]
    answers = ["Eight.", "in the main building", "", "something"]

    quality = answer_quality(labels, gold_answers, answers)

    assert quality["n_answerable"] == 3
    assert quality["n_answered"] == 2
    assert quality["exact_match"] == pytest.approx(1 / 3)
    assert quality["token_f1"] == pytest.approx((1 + 4 / 7) / 3)
    assert quality["exact_match_answered"] == pytest.approx(1 / 2)
    assert quality["token_f1_answered"] == pytest.approx((1 + 4 / 7) / 2)


def test_answer_quality_without_any_answer_has_no_answered_average():
    quality = answer_quality(["answerable"], ["eight"], [""])
    assert quality["token_f1"] == 0.0
    assert quality["token_f1_answered"] is None
