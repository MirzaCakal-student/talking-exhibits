"""Run a trained answerability classifier on our questions (system M or M-zs).

Validation (chooses the threshold on these questions):

    uv run python scripts/run_classifier.py --model models/answerability-m --system m
    uv run python scripts/run_classifier.py --model models/answerability-m-zs --system m_zs

Final test run, once per system, with the exact command that
scripts/final_test.py prints after the team has locked the configuration:

    uv run python scripts/run_classifier.py --model models/answerability-m --system m \
        --questions data/processed/test.csv --threshold <locked> --final-test

It stops unless all members approved results/config_lock.json, the locked files,
settings, threshold and trained model are unchanged, and no test result exists.

Steps:
  1. load exhibits, cut them into passages, build the BM25 index;
  2. for each question, retrieve the top-k passages of ITS exhibit and score
     every (question, passage) pair with the classifier; keep the maximum;
  3. on validation: choose the threshold with the highest refuse-F1;
     on test: use the threshold given with --threshold;
  4. save <split>_predictions_<system>.csv (same columns as the baselines, so
     scripts/evaluate_all.py reads it) and <split>_classifier_<system>.json.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd  # noqa: E402

from talking_exhibits.answerability import (  # noqa: E402
    choose_threshold,
    decide,
    exhibit_scores,
    predict_proba,
    set_seed,
    to_gold_decision,
)
from talking_exhibits.data import load_exhibits, load_questions  # noqa: E402
from talking_exhibits.evaluate import false_refusal_rate, refuse_metrics  # noqa: E402
from talking_exhibits.preprocess import chunk_exhibits  # noqa: E402
from talking_exhibits.retrieval import bm25_search, build_bm25_index  # noqa: E402

MEMBERS = ("kerim", "mirza", "tarik")
K, MAX_LENGTH = 3, 384


# ---------------------------------------------------------- final test guard


def model_hash(folder):
    """SHA-256 of the trained weights, read in blocks because the file is about 1 GB."""
    digest = hashlib.sha256()
    with open(Path(folder) / "model.safetensors", "rb") as f:
        while block := f.read(1 << 22):
            digest.update(block)
    return digest.hexdigest()


def matches_hash(path, expected):
    """Compare a text file with its locked hash, ignoring Windows/Linux line endings.

    Git may store LF but check out CRLF, so the same file can have two hashes.
    """
    if not path.is_file():
        return False
    raw = path.read_bytes()
    lf = raw.replace(b"\r\n", b"\n")
    versions = (raw, lf, lf.replace(b"\n", b"\r\n"))
    return expected in {hashlib.sha256(v).hexdigest() for v in versions}


def check_final_test(args, root=ROOT):
    """Stop before any test question is read if the locked single run is not allowed."""
    results = root / "results"
    lock_path = results / "config_lock.json"
    if not lock_path.exists():
        raise SystemExit("There is no results/config_lock.json. The team has to lock the configuration first.")
    lock = json.loads(lock_path.read_text(encoding="utf-8"))

    missing = sorted(set(MEMBERS) - set(lock["approved_by"]))
    if missing:
        raise SystemExit(f"The configuration is not approved by: {', '.join(missing)}")

    if args.system not in ("m", "m_zs"):
        raise SystemExit("--system must be m or m_zs in the final test.")
    existing = [name for name in (f"test_predictions_{args.system}.csv", f"test_classifier_{args.system}.json")
                if (results / name).exists()]
    if existing:
        raise SystemExit(f"Test results already exist: {', '.join(existing)}. The test runs only once.")

    if args.threshold != lock["thresholds"][args.system]:
        raise SystemExit(f"--threshold is not the locked value {lock['thresholds'][args.system]!r}.")
    wrong = [name for name, value, locked in (
        ("--k", args.k, lock["k"]),
        ("--max-length", args.max_length, MAX_LENGTH),
        ("--questions", Path(args.questions).resolve(), (root / "data/processed/test.csv").resolve()),
        ("--exhibits", Path(args.exhibits).resolve(), (root / "data/exhibits").resolve()),
        ("--out", Path(args.out).resolve(), results.resolve()),
    ) if value != locked]
    if wrong:
        raise SystemExit(f"Not the locked setting: {', '.join(wrong)}")

    report_name = f"results/val_classifier_{args.system}.json"
    needed = ("data/processed/test.csv", "scripts/run_classifier.py", report_name)
    unlocked = [path for path in needed if path not in lock["sha256"]]
    if unlocked:
        raise SystemExit(f"Not covered by the lock: {', '.join(unlocked)}")
    changed = [path for path, expected in lock["sha256"].items() if not matches_hash(root / path, expected)]
    if changed:
        raise SystemExit(f"Changed after the lock: {', '.join(changed)}")

    # The validation report is a locked file, so the model hash in it is locked too.
    report = json.loads((root / report_name).read_text(encoding="utf-8"))
    if report.get("model_sha256") != model_hash(args.model):
        raise SystemExit(f"{args.model} is not the model that was evaluated on validation.")


# --------------------------------------------------------------------- main


def main():
    parser = argparse.ArgumentParser(description="Answerability classifier on our questions.")
    parser.add_argument("--model", required=True, help="folder saved by train_classifier.py")
    parser.add_argument("--system", default="m", help="name in the results, e.g. m or m_zs")
    parser.add_argument("--questions", default=str(ROOT / "data/processed/val.csv"))
    parser.add_argument("--exhibits", default=str(ROOT / "data/exhibits"))
    parser.add_argument("--out", default=str(ROOT / "results"))
    parser.add_argument("--k", type=int, default=K, help="passages scored per question")
    parser.add_argument("--max-length", type=int, default=MAX_LENGTH)
    parser.add_argument("--threshold", type=float, default=None, help="fixed threshold (required on test)")
    parser.add_argument("--final-test", action="store_true", help="allow test rows (locked config only)")
    args = parser.parse_args()
    if args.final_test:
        if args.threshold is None:
            raise SystemExit("--final-test needs the --threshold chosen on validation data.")
        check_final_test(args)

    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    set_seed()
    device = "cuda" if torch.cuda.is_available() else "cpu"

    print("1. Loading data")
    questions = load_questions(args.questions).reset_index(drop=True)
    splits = set(questions["split"])
    if "test" in splits and not args.final_test:
        raise SystemExit("Test rows found. The test set is used once, with --final-test and --threshold.")
    if args.final_test and splits != {"test"}:
        raise SystemExit("The final test needs a file with only test rows.")
    split = "test" if "test" in splits else "val"
    passages = chunk_exhibits(load_exhibits(args.exhibits))
    index = build_bm25_index(passages)
    print(f"  {len(questions)} questions ({split}), {len(passages)} passages, k={args.k}")

    print(f"2. Scoring with {args.model} on {device}")
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForSequenceClassification.from_pretrained(args.model).to(device)
    search = lambda q, e, lang, k: bm25_search(q, e, lang, index, k)  # noqa: E731
    score_pairs = lambda qs, ps: predict_proba(model, tokenizer, qs, ps,  # noqa: E731
                                               max_length=args.max_length, device=device)
    scores = exhibit_scores(questions, search, score_pairs, k=args.k)

    print("3. Threshold")
    gold = list(questions["label"])
    threshold = args.threshold if args.threshold is not None else choose_threshold(scores, gold)
    print(f"  threshold = {threshold:.4f} ({'given' if args.threshold is not None else 'chosen on these val questions'})")
    pred = decide(scores, threshold)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    table = pd.DataFrame({
        "qid": questions["qid"], "system": args.system, "score": scores,
        "threshold": threshold, "pred": pred, "gold": [to_gold_decision(g) for g in gold],
    })
    pred_path = out / f"{split}_predictions_{args.system}.csv"
    table.to_csv(pred_path, index=False, encoding="utf-8")

    report = {"system": args.system, "model": args.model, "model_sha256": model_hash(args.model),
              "split": split, "k": args.k,
              "threshold": threshold, "n": len(questions), "metrics": {}}
    for lang in [None, "bs", "en"]:
        key = lang or "all"
        m = refuse_metrics(gold, pred, language=lang, languages=list(questions["lang"])) if lang \
            else refuse_metrics(gold, pred)
        fr = false_refusal_rate(gold, pred, language=lang, languages=list(questions["lang"])) if lang \
            else false_refusal_rate(gold, pred)
        report["metrics"][key] = {"refuse_precision": m["precision"], "refuse_recall": m["recall"],
                                  "refuse_f1": m["f1"], "false_refusal_rate": fr}
    report_path = out / f"{split}_classifier_{args.system}.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(f"4. Saved {pred_path} and {report_path}")
    for key, m in report["metrics"].items():
        print(f"  {key:<4} refuse P {m['refuse_precision']:.3f}  R {m['refuse_recall']:.3f}  "
              f"F1 {m['refuse_f1']:.3f}  false refusal {m['false_refusal_rate']:.3f}")


if __name__ == "__main__":
    main()
