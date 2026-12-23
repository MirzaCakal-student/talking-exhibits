"""Run a trained answerability classifier on our questions (system M or M-zs).

Validation (chooses the threshold on these questions):

    uv run python scripts/run_classifier.py --model models/answerability-m --system m
    uv run python scripts/run_classifier.py --model models/answerability-m-zs --system m_zs

Final test run, ONLY after the configuration is locked (threshold from val):

    uv run python scripts/run_classifier.py --model models/answerability-m --system m \
        --questions data/processed/test.csv --threshold 0.62 --final-test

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


def main():
    parser = argparse.ArgumentParser(description="Answerability classifier on our questions.")
    parser.add_argument("--model", required=True, help="folder saved by train_classifier.py")
    parser.add_argument("--system", default="m", help="name in the results, e.g. m or m_zs")
    parser.add_argument("--questions", default=str(ROOT / "data/processed/val.csv"))
    parser.add_argument("--exhibits", default=str(ROOT / "data/exhibits"))
    parser.add_argument("--out", default=str(ROOT / "results"))
    parser.add_argument("--k", type=int, default=3, help="passages scored per question")
    parser.add_argument("--max-length", type=int, default=384)
    parser.add_argument("--threshold", type=float, default=None, help="fixed threshold (required on test)")
    parser.add_argument("--final-test", action="store_true", help="allow test rows (locked config only)")
    args = parser.parse_args()

    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    set_seed()
    device = "cuda" if torch.cuda.is_available() else "cpu"

    print("1. Loading data")
    questions = load_questions(args.questions).reset_index(drop=True)
    splits = set(questions["split"])
    if "test" in splits and not args.final_test:
        raise SystemExit("Test rows found. The test set is used once, with --final-test and --threshold.")
    if args.final_test and args.threshold is None:
        raise SystemExit("--final-test needs the --threshold chosen on validation data.")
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

    report = {"system": args.system, "model": args.model, "split": split, "k": args.k,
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
