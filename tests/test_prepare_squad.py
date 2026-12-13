import importlib.util
from pathlib import Path

import pandas as pd
import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prepare_squad.py"
spec = importlib.util.spec_from_file_location("prepare_squad", SCRIPT)
ps = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ps)


def _records(prefix, n_articles=5, per_article=40):
    """Fake SQuAD records: every 2nd question is answerable."""
    rows = []
    for a in range(n_articles):
        for q in range(per_article):
            rows.append({
                "id": f"{prefix}{a}_{q}",
                "title": f"{prefix}article{a}",
                "context": f"{prefix} paragraph {a}-{q // 10}",
                "question": f"{prefix} question {a} {q}?",
                "answers": {"text": ["x"] if q % 2 == 0 else [], "answer_start": [0] if q % 2 == 0 else []},
            })
    return rows


def test_counts_sum_to_size():
    for size in (10, 100, 40000, 4001):
        assert sum(ps.counts_for(size).values()) == size


def test_mix_and_labels():
    pairs = ps.build_pairs(ps.to_frame(_records("t")), 100, "train")
    kinds = pairs["kind"].value_counts().to_dict()
    assert kinds == {"answerable": 50, "unanswerable_plausible": 35, "out_of_scope": 15}
    assert (pairs["label"] == (pairs["kind"] == "answerable").astype(int)).all()
    assert set(pairs.columns) == set(ps.COLUMNS)


def test_out_of_scope_uses_another_article():
    df = ps.to_frame(_records("t"))
    pairs = ps.build_pairs(df, 100, "train")
    original_title = df.set_index("qid")["title"]
    oos = pairs[pairs["kind"] == "out_of_scope"]
    assert (oos["title"].values != original_title.loc[oos["qid"]].values).all()


def test_no_question_used_twice():
    pairs = ps.build_pairs(ps.to_frame(_records("t")), 100, "train")
    assert not pairs["qid"].duplicated().any()


def test_same_seed_same_pairs():
    df = ps.to_frame(_records("t"))
    a = ps.build_pairs(df, 60, "train")
    b = ps.build_pairs(df, 60, "train")
    assert a.equals(b)


def test_duplicate_questions_removed():
    rows = _records("t")
    rows.append(dict(rows[0], id="dup", question=rows[0]["question"].upper()))
    assert "dup" not in set(ps.to_frame(rows)["qid"])


def test_overlap_between_train_and_val_is_caught():
    train = ps.build_pairs(ps.to_frame(_records("t")), 40, "train")
    val = ps.build_pairs(ps.to_frame(_records("v")), 20, "val")
    ps.check_no_overlap(pd.concat([train, val]))  # different questions: no error
    leaked = val.copy()
    leaked.loc[0, "question"] = train.loc[0, "question"]
    with pytest.raises(ValueError):
        ps.check_no_overlap(pd.concat([train, leaked]))


def test_too_large_size_raises():
    with pytest.raises(ValueError):
        ps.build_pairs(ps.to_frame(_records("t", n_articles=1, per_article=10)), 100, "train")
