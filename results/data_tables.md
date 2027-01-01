# Dataset analysis (descriptive only)

These are descriptive dataset statistics, not model performance results.

Input questions: `data/questions/questions.csv`

Input exhibit directory: `data/exhibits`

Questions: **300**; distinct question exhibits: **12**; exhibit texts: **12** with **24 language versions**.

## Review status

Rows with a recorded valid source value: **300/300**.

Rows with an independent reviewer recorded: **300/300**.

Recorded metadata counts do not replace validation of labels and answer spans.

## Question class × language

| question_class | bs | en | total |
| --- | --- | --- | --- |
| answerable | 68 | 69 | 137 |
| unanswerable_plausible | 60 | 56 | 116 |
| out_of_scope | 24 | 23 | 47 |
| total | 152 | 148 | 300 |

## Questions per exhibit

| exhibit_id | bs | en | total |
| --- | --- | --- | --- |
| ibu_about_programs | 12 | 13 | 25 |
| ibu_academic_calendar | 13 | 12 | 25 |
| ibu_accreditation | 12 | 13 | 25 |
| ibu_erasmus | 13 | 12 | 25 |
| ibu_feh | 12 | 13 | 25 |
| ibu_fenms | 13 | 12 | 25 |
| ibu_fess | 13 | 12 | 25 |
| ibu_kk_igman_burch | 13 | 12 | 25 |
| ibu_podcast_media | 13 | 12 | 25 |
| ibu_projects | 12 | 13 | 25 |
| ibu_student_life | 13 | 12 | 25 |
| ibu_visitor_faq | 13 | 12 | 25 |

## Question contributors

| author | questions |
| --- | --- |
| kerim | 100 |
| tarik | 100 |
| mirza | 100 |

## Split × label × language

| split | label | bs | en |
| --- | --- | --- | --- |
| test | answerable | 21 | 23 |
| test | out_of_scope | 8 | 8 |
| test | unanswerable_plausible | 20 | 20 |
| train | answerable | 35 | 34 |
| train | out_of_scope | 12 | 12 |
| train | unanswerable_plausible | 30 | 27 |
| val | answerable | 12 | 12 |
| val | out_of_scope | 4 | 3 |
| val | unanswerable_plausible | 10 | 9 |

## Lengths

| group | n | mean | median | sample_sd | min | max |
| --- | --- | --- | --- | --- | --- | --- |
| questions_all | 300 | 7.96 | 8.0 | 2.29 | 4 | 16 |
| questions_bs | 152 | 7.33 | 7.0 | 2.15 | 4 | 14 |
| questions_en | 148 | 8.61 | 8.0 | 2.27 | 4 | 16 |
| exhibit_versions_all | 24 | 375.54 | 364.5 | 48.75 | 316 | 504 |
| exhibit_versions_bs | 12 | 352.5 | 349.0 | 32.79 | 316 | 432 |
| exhibit_versions_en | 12 | 398.58 | 382.0 | 52.3 | 347 | 504 |

Lengths count whitespace-separated words. SD uses n − 1; N/A denotes an undefined statistic.

## Exhibit text lengths

| exhibit_id | lang | words |
| --- | --- | --- |
| ibu_about_programs | bs | 327 |
| ibu_about_programs | en | 353 |
| ibu_academic_calendar | bs | 394 |
| ibu_academic_calendar | en | 504 |
| ibu_accreditation | bs | 324 |
| ibu_accreditation | en | 394 |
| ibu_erasmus | bs | 331 |
| ibu_erasmus | en | 347 |
| ibu_feh | bs | 349 |
| ibu_feh | en | 365 |
| ibu_fenms | bs | 334 |
| ibu_fenms | en | 371 |
| ibu_fess | bs | 358 |
| ibu_fess | en | 385 |
| ibu_kk_igman_burch | bs | 364 |
| ibu_kk_igman_burch | en | 420 |
| ibu_podcast_media | bs | 316 |
| ibu_podcast_media | en | 378 |
| ibu_projects | bs | 352 |
| ibu_projects | en | 379 |
| ibu_student_life | bs | 349 |
| ibu_student_life | en | 385 |
| ibu_visitor_faq | bs | 432 |
| ibu_visitor_faq | en | 502 |

## Question–exhibit lexical overlap

| label | questions | mean_jaccard | median_jaccard | min_jaccard | max_jaccard |
| --- | --- | --- | --- | --- | --- |
| answerable | 137 | 0.03 | 0.0308 | 0.0045 | 0.0706 |
| unanswerable_plausible | 116 | 0.0211 | 0.0209 | 0.0033 | 0.0515 |
| out_of_scope | 47 | 0.009 | 0.0087 | 0.0 | 0.0188 |

Jaccard uses unique lowercase word tokens from the selected exhibit text in the same language. Tokens match Unicode `\w+`; diacritics are retained, without stemming or stopword removal. Similarity is the size of the token intersection divided by the token union, or zero for an empty union.

Mean Jaccard: answerable **0.0300**, plausible **0.0211**, out of scope **0.0090**.

A plausible question can share topic words with the text while requesting an unstated fact. Jaccard measures lexical overlap, not answerability or BM25 performance. These descriptive results do not establish that a retrieval threshold succeeds or fails.

## Bosnian diacritics

Bosnian questions without any č/ć/đ/š/ž character: **89/152 (58.6%)**.

This is **not** a reliable count of deliberately omitted diacritics: many correctly written questions naturally contain none.

The intentional-omission proportion is unknown without explicit authoring annotations.

## Reproduce

Run from the repository root:

```bash
uv run --frozen python scripts/data_analysis.py --questions data/questions/questions.csv --exhibits data/exhibits --out results
```

## Figures

- `figures/questions_by_label_language.png`

- `figures/question_lengths.png`

- `figures/exhibit_lengths.png`

These are descriptive statistics, not model performance results.
