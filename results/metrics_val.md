# Validation evaluation

Only validation data are evaluated; these are **not test-set results**.
Bootstrap: 1000 question-level paired (gold/pred) draws, seed 3004.

| System | Language | N | Refuse precision | Refuse recall | Refuse F1 | 95% CI | False refusal rate | Macro-F1 |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| b0 | all | 50 | 0.000 | 0.000 | 0.000 | [0.000, 0.000] | 0.000 | 0.324 |
| b0 | bs | 26 | 0.000 | 0.000 | 0.000 | [0.000, 0.000] | 0.000 | 0.316 |
| b0 | en | 24 | 0.000 | 0.000 | 0.000 | [0.000, 0.000] | 0.000 | 0.333 |
| b1_bm25 | all | 50 | 0.703 | 1.000 | 0.825 | [0.720, 0.919] | 0.458 | 0.764 |
| b1_bm25 | bs | 26 | 0.700 | 1.000 | 0.824 | [0.667, 0.947] | 0.500 | 0.745 |
| b1_bm25 | en | 24 | 0.706 | 1.000 | 0.828 | [0.666, 0.966] | 0.417 | 0.782 |
| b1b_e5 | all | 50 | 0.778 | 0.808 | 0.792 | [0.652, 0.903] | 0.250 | 0.779 |
| b1b_e5 | bs | 26 | 0.765 | 0.929 | 0.839 | [0.645, 0.957] | 0.333 | 0.800 |
| b1b_e5 | en | 24 | 0.800 | 0.667 | 0.727 | [0.444, 0.909] | 0.167 | 0.748 |
| b2 | all | 50 | 0.639 | 0.885 | 0.742 | [0.613, 0.849] | 0.542 | 0.660 |
| b2 | bs | 26 | 0.647 | 0.786 | 0.710 | [0.500, 0.865] | 0.500 | 0.641 |
| b2 | en | 24 | 0.632 | 1.000 | 0.774 | [0.571, 0.914] | 0.583 | 0.681 |
| m | all | 50 | 0.800 | 0.769 | 0.784 | [0.640, 0.898] | 0.208 | 0.780 |
| m | bs | 26 | 0.846 | 0.786 | 0.815 | [0.615, 0.945] | 0.167 | 0.807 |
| m | en | 24 | 0.750 | 0.750 | 0.750 | [0.526, 0.914] | 0.250 | 0.750 |
| m_zs | all | 50 | 0.778 | 0.808 | 0.792 | [0.667, 0.906] | 0.250 | 0.779 |
| m_zs | bs | 26 | 0.917 | 0.786 | 0.846 | [0.667, 0.968] | 0.083 | 0.846 |
| m_zs | en | 24 | 0.667 | 0.833 | 0.741 | [0.545, 0.903] | 0.417 | 0.704 |

## Results by gold class

| System | Gold class | N | Correct decision rate |
| --- | --- | ---: | ---: |
| b0 | answerable | 24 | 1.000 |
| b0 | unanswerable_plausible | 19 | 0.000 |
| b0 | out_of_scope | 7 | 0.000 |
| b1_bm25 | answerable | 24 | 0.542 |
| b1_bm25 | unanswerable_plausible | 19 | 1.000 |
| b1_bm25 | out_of_scope | 7 | 1.000 |
| b1b_e5 | answerable | 24 | 0.750 |
| b1b_e5 | unanswerable_plausible | 19 | 0.737 |
| b1b_e5 | out_of_scope | 7 | 1.000 |
| b2 | answerable | 24 | 0.458 |
| b2 | unanswerable_plausible | 19 | 0.842 |
| b2 | out_of_scope | 7 | 1.000 |
| m | answerable | 24 | 0.792 |
| m | unanswerable_plausible | 19 | 0.684 |
| m | out_of_scope | 7 | 1.000 |
| m_zs | answerable | 24 | 0.750 |
| m_zs | unanswerable_plausible | 19 | 0.737 |
| m_zs | out_of_scope | 7 | 1.000 |

## Three-class gold × binary prediction confusion

### b0

| Gold class | Answer | Refuse |
| --- | ---: | ---: |
| answerable | 24 | 0 |
| unanswerable_plausible | 19 | 0 |
| out_of_scope | 7 | 0 |

### b1_bm25

| Gold class | Answer | Refuse |
| --- | ---: | ---: |
| answerable | 13 | 11 |
| unanswerable_plausible | 0 | 19 |
| out_of_scope | 0 | 7 |

### b1b_e5

| Gold class | Answer | Refuse |
| --- | ---: | ---: |
| answerable | 18 | 6 |
| unanswerable_plausible | 5 | 14 |
| out_of_scope | 0 | 7 |

### b2

| Gold class | Answer | Refuse |
| --- | ---: | ---: |
| answerable | 11 | 13 |
| unanswerable_plausible | 3 | 16 |
| out_of_scope | 0 | 7 |

### m

| Gold class | Answer | Refuse |
| --- | ---: | ---: |
| answerable | 19 | 5 |
| unanswerable_plausible | 6 | 13 |
| out_of_scope | 0 | 7 |

### m_zs

| Gold class | Answer | Refuse |
| --- | ---: | ---: |
| answerable | 18 | 6 |
| unanswerable_plausible | 5 | 14 |
| out_of_scope | 0 | 7 |

Confidence intervals are descriptive; question-level bootstrap does not account for exhibit clustering.

## Score-based evaluation

Higher BM25 and e5 scores and higher classifier probabilities favor answering. Refusal AUROC uses lower scores to rank unanswerable questions and requires both binary classes.
Risk is the share of accepted questions labeled unanswerable. Coverage is the share of all questions accepted.
Only subsets with complete scores of known direction have curve points in `metrics_val.json`.

| System | Language | Refusal AUROC | Risk–coverage points |
| --- | --- | ---: | ---: |
| b0 | all | N/A | N/A |
| b0 | bs | N/A | N/A |
| b0 | en | N/A | N/A |
| b1_bm25 | all | 0.858 | 50 |
| b1_bm25 | bs | 0.911 | 27 |
| b1_bm25 | en | 0.809 | 24 |
| b1b_e5 | all | 0.835 | 51 |
| b1b_e5 | bs | 0.881 | 27 |
| b1b_e5 | en | 0.799 | 25 |
| b2 | all | N/A | N/A |
| b2 | bs | N/A | N/A |
| b2 | en | N/A | N/A |
| m | all | 0.838 | 51 |
| m | bs | 0.857 | 27 |
| m | en | 0.833 | 25 |
| m_zs | all | 0.830 | 51 |
| m_zs | bs | 0.821 | 27 |
| m_zs | en | 0.847 | 25 |

## Paired differences

Both systems are measured on the same resampled questions. An interval that contains 0 does not show a difference.

| Systems | Refuse F1 | 95% CI | Macro-F1 | 95% CI | False refusal rate | 95% CI |
| --- | ---: | --- | ---: | --- | ---: | --- |
| m − b1_bm25 | -0.041 | [-0.183, +0.087] | +0.016 | [-0.154, +0.179] | -0.250 | [-0.500, +0.000] |
| m − b1b_e5 | -0.008 | [-0.138, +0.119] | +0.001 | [-0.132, +0.137] | -0.042 | [-0.250, +0.143] |
| m − b2 | +0.042 | [-0.125, +0.202] | +0.119 | [-0.070, +0.306] | -0.333 | [-0.611, -0.042] |
| m − m_zs | -0.008 | [-0.140, +0.129] | +0.001 | [-0.128, +0.140] | -0.042 | [-0.259, +0.167] |

## Answer quality

Answer texts compared with the gold spans of answerable questions. A refused answerable question counts as 0 in the first two columns.

| System | Exact match | Token F1 | Answered | Exact match (answered) | Token F1 (answered) |
| --- | ---: | ---: | ---: | ---: | ---: |
| b2 | 0.083 | 0.139 | 11/24 | 0.182 | 0.304 |
