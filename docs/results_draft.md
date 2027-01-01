# Results

> Draft. All numbers below are **validation** results from [`metrics_val.md`](../results/metrics_val.md). No system has been run on the held-out test questions. The final paper reports the single test run made with the locked configuration.

## Dataset

The question set contains 300 questions about 12 bilingual exhibits: 137 answerable, 116 plausible but unanswerable and 47 out of scope, with 152 questions in Bosnian and 148 in English. Exhibits, not single questions, are assigned to splits, so no exhibit text appears in more than one split: 150 questions are used for training, 50 for validation and 100 for testing. Mean lexical overlap (Jaccard) between a question and its exhibit text is 0.030 for answerable, 0.021 for plausible and 0.009 for out-of-scope questions. The ranges of the classes overlap, so shared words alone do not show that a text contains the requested fact. Full tables are in the [dataset analysis](../results/data_tables.md).

## Comparison of systems on validation data

Six systems answered the same 50 validation questions (24 answerable, 19 plausible, 7 out of scope) from two exhibits. The positive class is *refuse*.

| System | Refuse precision | Refuse recall | Refuse F1 [95% CI] | False refusal rate | Macro-F1 | AUROC |
| --- | ---: | ---: | --- | ---: | ---: | ---: |
| B0 always answer | 0.000 | 0.000 | 0.000 | 0.000 | 0.324 | – |
| B1 BM25 + threshold | 0.703 | 1.000 | 0.825 [0.720, 0.919] | 0.458 | 0.764 | 0.858 |
| B1b e5 + threshold | 0.778 | 0.808 | 0.792 [0.652, 0.903] | 0.250 | 0.779 | 0.835 |
| B2 prompted LLM | 0.639 | 0.885 | 0.742 [0.613, 0.849] | 0.542 | 0.660 | – |
| M-zs (SQuAD 2.0 only) | 0.778 | 0.808 | 0.792 [0.667, 0.906] | 0.250 | 0.779 | 0.830 |
| M (SQuAD 2.0 + our training questions) | 0.800 | 0.769 | 0.784 [0.640, 0.898] | 0.208 | 0.780 | 0.838 |

![Refuse-F1 and false refusal rate](../results/figures/val_systems.png)

**RQ1.** All systems except B0 refused all seven out-of-scope questions. The difficult class is the plausible one: M refused 13 of 19 such questions and wrongly answered six.

**RQ2.** The validation data do not show that the trained classifier is better than a retrieval threshold. B1 has the highest refuse F1, but it reaches it by refusing 11 of 24 answerable questions. M has the lowest false refusal rate of the systems that can refuse. The paired difference in refuse F1 between M and B1 is −0.041 (95% CI [−0.183, 0.087]), and the intervals against B1b, B2 and M-zs also contain zero. The only paired interval that excludes zero is the false refusal rate of M against B2 (−0.333, [−0.611, −0.042]). Training on our own questions did not produce a measurable gain over M-zs on this set.

Refuse F1 needs a reference point: a system that refuses everything would score 0.684 here, because 26 of 50 questions are unanswerable. It is therefore always reported together with the false refusal rate.

**RQ3.** There is no consistent language effect. Refuse F1 of M is 0.815 for Bosnian and 0.750 for English, while for B2 it is 0.710 and 0.774. With 26 Bosnian and 24 English questions the intervals overlap widely.

![Refuse-F1 by language](../results/figures/val_languages.png)

### Coverage and risk

The curves order questions by the score of each system and show which share of the accepted questions should have been refused. BM25 accepts the first 26% of questions without an error, while M and e5 accept the first 14%. When every question is accepted, all curves meet at 0.52, the share of unanswerable questions.

![Risk–coverage curves](../results/figures/val_risk_coverage.png)

### Retrieval and answer text

The gold answer was inside the top three passages for every answerable validation question (recall@3 = 1.000 for BM25 and e5). Wrong refusals on this set are therefore decision errors, not retrieval errors. B2 is the only evaluated system that writes an answer. It answered 11 of 24 answerable questions, with a token F1 [5] of 0.304 on those 11 and 0.139 over all 24, where a refused question counts as zero. Exact match is 0.083 over all 24. The model is Qwen2.5 1.5B [6] with temperature 0.

## Limitations of these numbers

- Thresholds of B1, B1b, M and M-zs were chosen on the same 50 questions that are reported here, so these results are optimistic. Only the test run is an unbiased estimate.
- The validation questions come from two exhibits. The bootstrap resamples questions, not exhibits, and can understate the uncertainty.
- The B2 prompt was written while the exhibits `ibu_feh` and `ibu_podcast_media` were used for manual checks. Both are in the test split now. The prompt has not been changed since, but B2 may have a small advantage on these exhibits.
- Independent human agreement has not been measured. The first agreement sample (50 questions, Cohen's kappa 1.000) was labelled with AI assistance. For the second sample (51 questions), one annotator reviewed AI recommendations, approving 50 and correcting one. Five questions had been labelled before the recommendations were shown, and three of those labels were changed afterwards. Kappa on this sample therefore describes agreement with AI-assisted labels.
- Twelve questions of the second agreement sample belong to the test split. The annotator and the AI assistant read them before the configuration was locked. No system was run on them and nothing was changed because of them, but the test set is not completely unseen by the authors.

## Input for the Discussion section

The comparison shows why one number is not enough for this task. BM25 and M are close in refuse F1 but behave differently for a visitor: BM25 protects against every unsupported answer and withholds almost half of the available ones, while M answers more and accepts some questions whose topic matches but whose fact is missing. Which behaviour is better depends on the cost of a wrong answer. A guide for orientation can tolerate more refusals than a guide for entertainment.

Two retrieval errors have a measured cause. Adding the missing diacritics to one Bosnian question raises its e5 score from 0.8252 to 0.8345, above the threshold of 0.8293. Using the word form found in the text instead of the genitive raises the BM25 score of another question from 9.88 to 14.23, above the threshold of 12.73. Both point to spelling and inflection as weaknesses of score thresholds for Bosnian. These are single examples, not estimates of how often the problem occurs.

## To be added after the locked test run

Final comparison on 100 test questions, results by class and language, and the error analysis.

## References used in this section

Numbering continues from the [Introduction](introduction.md).

[5] P. Rajpurkar, J. Zhang, K. Lopyrev, and P. Liang, “SQuAD: 100,000+ Questions for Machine Comprehension of Text,” arXiv preprint arXiv:1606.05250, 2016. [Online]. Available: [arXiv](https://arxiv.org/abs/1606.05250).

[6] Qwen et al., “Qwen2.5 Technical Report,” arXiv preprint arXiv:2412.15115, 2024. [Online]. Available: [arXiv](https://arxiv.org/abs/2412.15115).
