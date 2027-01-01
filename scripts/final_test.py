"""One locked run of B0, B1, B1b and B2 on the held-out test questions.

The test set is used once, after the whole team has approved the configuration:

  1. uv run python scripts/final_test.py --rehearse
     Runs exactly this code on VALIDATION and compares every decision with
     results/val_predictions_*.csv. Nothing is written, test is not read.
  2. uv run python scripts/final_test.py --prepare
     Writes results/config_lock.json: thresholds from validation, k, models and
     a hash of every file that can change a result. Test questions are hashed,
     not shown.
  3. Each member reads docs/final_test_protocol.md, approves for themselves with
     uv run python scripts/final_test.py --approve <name>
     and commits the file.
  4. uv run python scripts/final_test.py
     Stops if an approval is missing, a locked file changed or test results
     already exist. Otherwise writes results/test_predictions_*.csv.

M and M-zs need the trained models, so they run with scripts/run_classifier.py;
step 4 prints the exact commands with the locked thresholds.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from run_baselines import decide, recall_at_k, score_questions  # noqa: E402
from run_llm_baseline import predict as predict_b2  # noqa: E402
from talking_exhibits.answerability import ANSWER, set_seed, to_gold_decision  # noqa: E402
from talking_exhibits.data import load_exhibits, load_questions  # noqa: E402
from talking_exhibits.llm_baseline import (  # noqa: E402
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    answer_with_retrieval,
)
from talking_exhibits.preprocess import chunk_exhibits  # noqa: E402
from talking_exhibits.retrieval import (  # noqa: E402
    E5_MODEL_NAME,
    bm25_search,
    build_bm25_index,
    build_e5_index,
    e5_search,
    load_e5_model,
)

SEED, K, CHUNK_SIZE, OVERLAP = 3004, 3, 120, 30
MEMBERS = ("kerim", "mirza", "tarik")
SYSTEMS = ("b0", "b1_bm25", "b1b_e5", "b2")
# Everything that can change a decision or a gold label.
LOCKED_FILES = (
    "data/exhibits/*.json",
    "data/questions/questions.csv",
    "data/processed/test.csv",
    "results/val_baselines.json",
    "results/val_classifier_*.json",
    "scripts/final_test.py",
    "scripts/run_baselines.py",
    "scripts/run_classifier.py",
    "scripts/run_llm_baseline.py",
    "src/talking_exhibits/*.py",
    "uv.lock",
)


# ---------------------------------------------------------------- the lock


def ollama_digest():
    """Exact version of the local LLM; the name alone could point to a new one."""
    with urlopen(f"{DEFAULT_BASE_URL}/api/tags", timeout=10) as response:
        models = json.load(response)["models"]
    return next((m["digest"] for m in models if m["name"] == DEFAULT_MODEL), None)


def file_hashes():
    paths = sorted(path for pattern in LOCKED_FILES for path in ROOT.glob(pattern))
    return {
        path.relative_to(ROOT).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in paths
    }


def read_thresholds():
    """Thresholds chosen on validation; they are copied, never recomputed."""
    baselines = json.loads((ROOT / "results/val_baselines.json").read_text(encoding="utf-8"))
    thresholds = {s: baselines["systems"][s]["threshold"] for s in ("b1_bm25", "b1b_e5")}
    for system in ("m", "m_zs"):
        report = json.loads((ROOT / f"results/val_classifier_{system}.json").read_text(encoding="utf-8"))
        thresholds[system] = report["threshold"]
    return thresholds


def build_lock(thresholds):
    return {
        "seed": SEED,
        "k": K,
        "chunk_size": CHUNK_SIZE,
        "overlap": OVERLAP,
        "thresholds": thresholds,
        "e5_model": E5_MODEL_NAME,
        "llm": {"model": DEFAULT_MODEL, "digest": ollama_digest()},
        "sha256": file_hashes(),
        "approved_by": [],
    }


def approve(lock_path, name):
    """Add one member to approved_by. Every member runs this only for themselves."""
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    lock["approved_by"] = sorted({*lock["approved_by"], name})
    lock_path.write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    missing = sorted(set(MEMBERS) - set(lock["approved_by"]))
    print(f"Thresholds: {lock['thresholds']}")
    print(f"Approved by: {', '.join(lock['approved_by'])}. Still missing: {', '.join(missing) or 'nobody'}.")


def check_approvals(lock):
    missing = sorted(set(MEMBERS) - set(lock["approved_by"]))
    if missing:
        raise SystemExit(f"The configuration is not approved by: {', '.join(missing)}")


def check_unchanged(lock):
    """Stop if anything that affects the results differs from the locked version."""
    current = build_lock(lock["thresholds"])
    changed = sorted(
        path for path in set(lock["sha256"]) | set(current["sha256"])
        if lock["sha256"].get(path) != current["sha256"].get(path)
    )
    if lock["llm"] != current["llm"]:
        changed.append(f"Ollama model {DEFAULT_MODEL}")
    changed += [key for key in ("seed", "k", "chunk_size", "overlap", "e5_model") if lock[key] != current[key]]
    if changed:
        raise SystemExit(f"Changed after the lock: {', '.join(changed)}")


# ------------------------------------------------------------- predictions


def predict_all(questions, exhibits, thresholds, e5_model, *, answer=answer_with_retrieval):
    """Decisions of the four systems with fixed thresholds, and recall@k.

    Gold labels are used only for the gold column and for recall@k.
    """
    passages = chunk_exhibits(exhibits, size=CHUNK_SIZE, overlap=OVERLAP)
    bm25_index = build_bm25_index(passages)
    e5_index = build_e5_index(passages, e5_model)
    searches = {
        "b1_bm25": lambda q, e, lang, k: bm25_search(q, e, lang, bm25_index, k),
        "b1b_e5": lambda q, e, lang, k: e5_search(q, e, lang, e5_index, k),
    }

    def table(system, scores, threshold, pred):
        return pd.DataFrame({
            "qid": questions["qid"], "system": system, "score": scores, "threshold": threshold,
            "pred": pred, "gold": questions["label"].map(to_gold_decision),
        })

    tables = {"b0": table("b0", np.nan, np.nan, ANSWER)}
    recall = {}
    for system, search in searches.items():
        scores, hits = score_questions(questions, search, K)
        tables[system] = table(system, scores, thresholds[system], decide(scores, thresholds[system]))
        recall[system] = recall_at_k(questions, hits)
    tables["b2"] = predict_b2(questions, exhibits, answer=answer)
    return tables, recall


def changed_decisions(tables, folder):
    """qids whose decision differs from the saved validation predictions."""
    changed = {}
    for system, table in tables.items():
        saved = pd.read_csv(folder / f"val_predictions_{system}.csv", dtype=str, keep_default_na=False)
        saved = saved.set_index("qid")["pred"].reindex(table["qid"]).to_numpy()
        changed[system] = table.loc[table["pred"].to_numpy() != saved, "qid"].tolist()
    return changed


def rehearse():
    questions = load_questions(ROOT / "data/processed/val.csv").reset_index(drop=True)
    tables, _ = predict_all(
        questions, load_exhibits(ROOT / "data/exhibits"), read_thresholds(), load_e5_model(),
    )
    changed = changed_decisions(tables, ROOT / "results")
    for system, qids in changed.items():
        print(f"{system}: {len(questions) - len(qids)}/{len(questions)} decisions match {qids or ''}")
    if any(changed.values()):
        raise SystemExit("The final-test code does not reproduce the validation results.")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--rehearse", action="store_true", help="same code on validation, nothing is saved")
    mode.add_argument("--prepare", action="store_true", help="write the lock file for team approval")
    mode.add_argument("--approve", choices=MEMBERS, help="add your own name to the lock file")
    args = parser.parse_args()
    set_seed(SEED)
    results = ROOT / "results"
    lock_path = results / "config_lock.json"

    if args.rehearse:
        rehearse()
        return

    if args.prepare:
        if lock_path.exists():
            raise SystemExit(f"{lock_path} already exists. Changing a lock is a team decision.")
        lock = build_lock(read_thresholds())
        if lock["llm"]["digest"] is None:
            raise SystemExit(f"{DEFAULT_MODEL} is not installed in Ollama.")
        lock_path.write_text(json.dumps(lock, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote {lock_path}. Every member approves with --approve <name>.")
        return

    if not lock_path.exists():
        raise SystemExit("There is no results/config_lock.json. Start with --prepare.")
    if args.approve:
        approve(lock_path, args.approve)
        return

    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    check_approvals(lock)
    check_unchanged(lock)
    existing = [s for s in SYSTEMS if (results / f"test_predictions_{s}.csv").exists()]
    if existing:
        raise SystemExit(f"Test predictions already exist for {existing}. The test runs only once.")

    questions = load_questions(ROOT / "data/processed/test.csv").reset_index(drop=True)
    if questions.empty or not questions["split"].eq("test").all():
        raise SystemExit("test.csv must contain only test rows.")
    tables, recall = predict_all(
        questions, load_exhibits(ROOT / "data/exhibits"), lock["thresholds"], load_e5_model(),
    )
    # Saved only after all four systems finished, so a crash leaves no partial run.
    for system, table in tables.items():
        table.to_csv(results / f"test_predictions_{system}.csv", index=False, encoding="utf-8")
    report = {"thresholds": lock["thresholds"], f"recall_at_{K}": recall, "n_questions": len(questions)}
    (results / "test_baselines.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"Saved test predictions of {', '.join(tables)}. Still needed, with the trained models:")
    for system, folder in (("m", "answerability-m"), ("m_zs", "answerability-m-zs")):
        print(f"  uv run python scripts/run_classifier.py --model models/{folder} --system {system} "
              f"--questions data/processed/test.csv --threshold {lock['thresholds'][system]!r} --final-test")
    print("Then: uv run python scripts/evaluate_all.py --final-test")


if __name__ == "__main__":
    main()
