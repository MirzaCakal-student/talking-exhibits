"""Build (question, context, label) pairs from SQuAD 2.0 for training the answerability classifier.

The classifier (Mirza, M1) reads one pair at a time and predicts whether the context
contains the answer. SQuAD 2.0 gives us both kinds of examples in English:

  * answerable              - the question has an answer span in its paragraph;
  * unanswerable_plausible  - written to look answerable, but the paragraph has no answer
                              (SQuAD 2.0's unanswerable questions, our hardest class);
  * out_of_scope            - an answerable question paired with a paragraph from a
                              DIFFERENT article (an easy negative, like our out_of_scope).

The binary training label is 1 for answerable and 0 for the other two kinds.

No leakage: train pairs come only from SQuAD's train split and val pairs only from
SQuAD's validation split, which uses different Wikipedia articles. A question never
appears in both parts (checked at the end).

Source: Hugging Face "rajpurkar/squad_v2", licence CC BY-SA 4.0.
Output: data/processed/squad_pairs.csv (not in git; rerun this script to get it).
Columns: qid, split, kind, label, question, context, title.

Run:
    uv run python scripts/prepare_squad.py
    uv run python scripts/prepare_squad.py --train-size 40000 --val-size 4000
"""

import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "data" / "processed" / "squad_pairs.csv"
SEED = 3004

# Share of each kind in the output. Answerable is half, so the binary label is balanced.
MIX = {"answerable": 0.50, "unanswerable_plausible": 0.35, "out_of_scope": 0.15}
COLUMNS = ["qid", "split", "kind", "label", "question", "context", "title"]


def to_frame(rows) -> pd.DataFrame:
    """Turn SQuAD records (dicts with id, title, context, question, answers) into a table."""
    df = pd.DataFrame(
        {
            "qid": [r["id"] for r in rows],
            "title": [r["title"] for r in rows],
            "context": [r["context"] for r in rows],
            "question": [r["question"] for r in rows],
            # An empty answer list means SQuAD 2.0 marks the question as unanswerable.
            "has_answer": [len(r["answers"]["text"]) > 0 for r in rows],
        }
    )
    # Keep one copy of each question text, so the same question is never counted twice.
    df["norm"] = df["question"].str.lower().str.split().str.join(" ")
    return df.drop_duplicates("norm").reset_index(drop=True)


def counts_for(size: int) -> dict:
    """How many pairs of each kind for a given total size (sums exactly to size)."""
    n_ans = round(size * MIX["answerable"])
    n_oos = round(size * MIX["out_of_scope"])
    return {"answerable": n_ans, "unanswerable_plausible": size - n_ans - n_oos, "out_of_scope": n_oos}


def build_pairs(df: pd.DataFrame, size: int, split: str, seed: int = SEED) -> pd.DataFrame:
    """Sample `size` pairs from one SQuAD split, in the MIX proportions."""
    want = counts_for(size)
    answerable = df[df["has_answer"]]
    unanswerable = df[~df["has_answer"]]
    if len(answerable) < want["answerable"] + want["out_of_scope"]:
        raise ValueError(f"{split}: not enough answerable questions for size {size}")
    if len(unanswerable) < want["unanswerable_plausible"]:
        raise ValueError(f"{split}: not enough unanswerable questions for size {size}")

    # Draw answerable questions once, then use the first part as answerable pairs and
    # the rest as out_of_scope questions, so no question is used twice.
    drawn = answerable.sample(want["answerable"] + want["out_of_scope"], random_state=seed)
    ans = drawn.iloc[: want["answerable"]].assign(kind="answerable")
    oos = drawn.iloc[want["answerable"]:].copy()
    plaus = unanswerable.sample(want["unanswerable_plausible"], random_state=seed)
    plaus = plaus.assign(kind="unanswerable_plausible")

    # Out_of_scope: give each question a paragraph from a different article.
    paragraphs = df.drop_duplicates("context")[["title", "context"]]
    picked = paragraphs.sample(len(oos), replace=True, random_state=seed + 1).reset_index(drop=True)
    for i in range(len(oos)):
        tries = 0
        while picked.at[i, "title"] == oos.iloc[i]["title"]:
            tries += 1
            if tries > 100:
                raise ValueError(f"{split}: could not find a paragraph from another article")
            picked.iloc[i] = paragraphs.sample(1, random_state=seed + 1 + i * 101 + tries).iloc[0]
    oos = oos.assign(kind="out_of_scope", context=picked["context"].values, title=picked["title"].values)

    pairs = pd.concat([ans, plaus, oos]).sample(frac=1, random_state=seed)
    pairs["label"] = (pairs["kind"] == "answerable").astype(int)
    pairs["split"] = split
    return pairs[COLUMNS].reset_index(drop=True)


def check_no_overlap(pairs: pd.DataFrame) -> None:
    """Stop if the same question text is in both train and val."""
    norm = pairs["question"].str.lower().str.split().str.join(" ")
    train = set(norm[pairs["split"] == "train"])
    val = set(norm[pairs["split"] == "val"])
    shared = train & val
    if shared:
        raise ValueError(f"{len(shared)} question(s) appear in both train and val, e.g. {sorted(shared)[:3]}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--train-size", type=int, default=40000)
    parser.add_argument("--val-size", type=int, default=4000)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()

    from datasets import load_dataset  # imported here so the tests do not need it

    squad = load_dataset("rajpurkar/squad_v2")
    train = build_pairs(to_frame(squad["train"]), args.train_size, "train")
    val = build_pairs(to_frame(squad["validation"]), args.val_size, "val")
    pairs = pd.concat([train, val], ignore_index=True)
    check_no_overlap(pairs)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    pairs.to_csv(args.out, index=False, encoding="utf-8")
    print(f"wrote {len(pairs)} pairs to {args.out}")
    print(pairs.groupby(["split", "kind"]).size().to_string())
    print("\nlabel balance (1 = answerable):")
    print(pairs.groupby("split")["label"].mean().round(3).to_string())


if __name__ == "__main__":
    main()
