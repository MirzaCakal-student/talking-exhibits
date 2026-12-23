"""Fine-tune the answerability classifier (main method M, or the M-zs ablation).

Run on a GPU (Google Colab / Kaggle; see notebooks/train_colab.ipynb):

    uv run python scripts/prepare_squad.py
    uv run python scripts/train_classifier.py --out models/answerability-m
    uv run python scripts/train_classifier.py --no-own --out models/answerability-m-zs

Quick CPU smoke test (checks that everything runs, numbers mean nothing):

    uv run python scripts/train_classifier.py --max-train 64 --max-val 64 \
        --epochs 1 --batch 8 --max-length 128 --out models/smoke

What it does, step by step:
  1. load SQuAD 2.0 pairs (scripts/prepare_squad.py) and, unless --no-own,
     pairs built from OUR train split (data/processed/train.csv): answerable
     question + the retrieved passage with the answer (label 1), refused
     question + its most related passages (label 0);
  2. tokenize each pair as [CLS] question [SEP] passage [SEP];
  3. train XLM-RoBERTa with a 2-class head: AdamW, linear warmup then decay,
     cross-entropy loss, seed 3004;
  4. after each epoch, measure accuracy and F1 on the SQuAD validation pairs;
  5. save the model, tokenizer, settings and metrics to --out.

The validation/test split of our own questions is never used here: the
threshold is chosen later on val (scripts/run_classifier.py).
"""

import argparse
import json
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from talking_exhibits.answerability import (  # noqa: E402
    MODEL_NAME,
    SEED,
    load_training_pairs,
    pairs_from_exhibit_questions,
    predict_proba,
    set_seed,
)
from talking_exhibits.data import load_exhibits, load_questions  # noqa: E402
from talking_exhibits.preprocess import chunk_exhibits  # noqa: E402
from talking_exhibits.retrieval import bm25_search, build_bm25_index  # noqa: E402


def own_pairs(train_csv, exhibits_dir, k):
    """Pairs from our own train split (domain adaptation to exhibit texts)."""
    questions = load_questions(train_csv)
    if (questions["split"].isin(["val", "test"])).any():
        raise SystemExit(f"{train_csv} contains val/test rows; only train is allowed for training.")
    passages = chunk_exhibits(load_exhibits(exhibits_dir))
    index = build_bm25_index(passages)
    search = lambda q, e, lang, kk: bm25_search(q, e, lang, index, kk)  # noqa: E731
    return pairs_from_exhibit_questions(questions, search, k=k)


def evaluate_pairs(model, tokenizer, pairs, args, device):
    """Accuracy and F1 (positive = answerable) at probability 0.5."""
    probs = predict_proba(model, tokenizer, list(pairs["question"]), list(pairs["context"]),
                          max_length=args.max_length, batch_size=args.batch * 2, device=device)
    pred = [1 if p >= 0.5 else 0 for p in probs]
    gold = list(pairs["label"])
    tp = sum(1 for g, p in zip(gold, pred) if g == 1 and p == 1)
    fp = sum(1 for g, p in zip(gold, pred) if g == 0 and p == 1)
    fn = sum(1 for g, p in zip(gold, pred) if g == 1 and p == 0)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {
        "n": len(gold),
        "accuracy": sum(g == p for g, p in zip(gold, pred)) / len(gold),
        "f1_answerable": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
    }


def main():
    parser = argparse.ArgumentParser(description="Fine-tune the XLM-R answerability classifier.")
    parser.add_argument("--squad-pairs", default=str(ROOT / "data/processed/squad_pairs.csv"))
    parser.add_argument("--own-train", default=str(ROOT / "data/processed/train.csv"))
    parser.add_argument("--exhibits", default=str(ROOT / "data/exhibits"))
    parser.add_argument("--no-own", action="store_true", help="M-zs ablation: SQuAD 2.0 only")
    parser.add_argument("--own-k", type=int, default=1, help="hard negatives per refused own question")
    parser.add_argument("--model", default=MODEL_NAME)
    parser.add_argument("--out", default=str(ROOT / "models/answerability-m"))
    parser.add_argument("--max-length", type=int, default=384)
    parser.add_argument("--lr", type=float, default=2e-5)
    parser.add_argument("--batch", type=int, default=16)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--warmup", type=float, default=0.1, help="share of steps used for warmup")
    parser.add_argument("--max-train", type=int, default=None, help="use only N SQuAD train pairs")
    parser.add_argument("--max-val", type=int, default=2000, help="SQuAD val pairs for the epoch check")
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()

    import torch
    from torch.utils.data import DataLoader
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_linear_schedule_with_warmup

    set_seed(args.seed)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"1. Device: {device}")

    print("2. Loading training pairs")
    squad = pd.read_csv(args.squad_pairs, encoding="utf-8")
    own = None if args.no_own else own_pairs(args.own_train, args.exhibits, args.own_k)
    train = load_training_pairs(squad, own, max_train=args.max_train, seed=args.seed)
    val = squad[squad["split"] == "val"]
    val = val.sample(min(args.max_val, len(val)), random_state=args.seed)
    print(f"  train pairs: {len(train)} ({train['source'].value_counts().to_dict()}), "
          f"label balance: {train['label'].mean():.3f}")
    print(f"  SQuAD val pairs for the epoch check: {len(val)}")

    print(f"3. Loading {args.model}")
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    model = AutoModelForSequenceClassification.from_pretrained(args.model, num_labels=2).to(device)

    def collate(rows):
        batch = tokenizer([r["question"] for r in rows], [r["context"] for r in rows],
                          truncation="only_second", max_length=args.max_length,
                          padding=True, return_tensors="pt")
        batch["labels"] = torch.tensor([int(r["label"]) for r in rows])
        return batch

    generator = torch.Generator().manual_seed(args.seed)
    loader = DataLoader(train.to_dict("records"), batch_size=args.batch, shuffle=True,
                        collate_fn=collate, generator=generator)
    steps = len(loader) * args.epochs
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr)
    scheduler = get_linear_schedule_with_warmup(optimizer, int(args.warmup * steps), steps)
    use_amp = device == "cuda"  # mixed precision only on GPU
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    print(f"4. Training: {args.epochs} epoch(s), {steps} steps, lr {args.lr}, batch {args.batch}")
    history = []
    for epoch in range(1, args.epochs + 1):
        model.train()
        start, total = time.time(), 0.0
        for step, batch in enumerate(loader, start=1):
            batch = {k: v.to(device) for k, v in batch.items()}
            with torch.autocast(device_type="cuda", enabled=use_amp):
                loss = model(**batch).loss  # cross-entropy over the 2 classes
            optimizer.zero_grad()
            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(optimizer)
            scaler.update()
            scheduler.step()
            total += loss.item()
            if step % 200 == 0 or step == len(loader):
                print(f"  epoch {epoch} step {step}/{len(loader)} loss {total / step:.4f}")
        metrics = evaluate_pairs(model, tokenizer, val, args, device)
        metrics.update(epoch=epoch, train_loss=total / len(loader), minutes=(time.time() - start) / 60)
        history.append(metrics)
        print(f"  epoch {epoch}: SQuAD val accuracy {metrics['accuracy']:.3f}, "
              f"F1(answerable) {metrics['f1_answerable']:.3f}")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out)
    tokenizer.save_pretrained(out)
    config = {k: v for k, v in vars(args).items()}
    config["n_train_pairs"] = len(train)
    config["train_sources"] = train["source"].value_counts().to_dict()
    with open(out / "train_config.json", "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2)
    with open(out / "train_metrics.json", "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2)
    print(f"5. Saved model, tokenizer, train_config.json and train_metrics.json to {out}")


if __name__ == "__main__":
    main()
