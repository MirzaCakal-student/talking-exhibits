# Final test protocol

The held-out test set (100 questions, 4 exhibits) is used for one run with a fixed configuration. This page states what the team approves and what has to be disclosed in the paper.

## What is locked

`scripts/final_test.py --prepare` writes `results/config_lock.json` with:

- seed 3004, chunks of 120 words with an overlap of 30, and the top 3 passages;
- the thresholds of B1, B1b, M and M-zs, chosen on the validation questions;
- the embedding model and the exact version of the B2 language model;
- a SHA-256 hash of every file that can change a decision or a gold label.

The run stops if a hash differs, an approval is missing or test predictions already exist. Gold labels are included in the lock, so corrections from the agreement check have to be finished first.

## Contact with test questions before the lock

1. **Agreement sample.** The second agreement sample (`data/questions/agreement/sample_human.csv`, 51 questions) contains 12 test questions. They were read together with their exhibit texts by the annotator and by the AI assistant that recommended labels (see [annotation guidelines](annotation_guidelines.md), section 8). No system was run on them. Code, prompts, thresholds and models have not been changed because of them.
2. **B2 prompt.** The prompt was written while `ibu_feh` and `ibu_podcast_media` were used for manual checks. Both exhibits are in the test split now. The prompt has not been changed since 22 November 2026.

Both points are reported as limitations. The test set is held out from training and tuning, but it is not completely unseen by the authors.

## Steps

| Step | Who | Command or file |
| --- | --- | --- |
| 1. Agree on the AI-assisted annotation procedure and compute Cohen's kappa | All | `scripts/compute_kappa.py` |
| 2. Resolve disagreements and decide on gold label corrections | All | `data/questions/questions.csv` |
| 3. Check that the test code reproduces the validation decisions | Kerim | `uv run python scripts/final_test.py --rehearse` |
| 4. Write the lock | Kerim | `uv run python scripts/final_test.py --prepare` |
| 5. Approve, each member for themselves | All | `uv run python scripts/final_test.py --approve <name>` |
| 6. Run B0, B1, B1b and B2 once | Kerim | `uv run python scripts/final_test.py` |
| 7. Run M and M-zs once with the printed commands | Mirza | `scripts/run_classifier.py ... --final-test` |
| 8. Evaluate, draw the figures and export the errors | Kerim | `scripts/evaluate_all.py --final-test`, `scripts/plot_results.py --report results/metrics_test.json`, `scripts/analyze_errors.py --final-test` |

If a gold label of a validation question changes in step 2, the validation results and thresholds have to be recomputed before step 4. After step 6 nothing is tuned or repeated, whatever the result is.
