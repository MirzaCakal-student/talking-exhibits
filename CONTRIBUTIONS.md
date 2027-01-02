# Contributions

Each member commits their own work from their own GitHub account. Update this file whenever you finish a piece of work.

## Planned responsibilities

| Member | Main responsibility | Also contributes |
| --- | --- | --- |
| Mirza Čakal | Answerability classifier (fine-tuning, calibration), retrieval pipeline | Question writing, paper: Methodology |
| Tarik Hadrović | Exhibit texts and sources, question set, test set labelling and checks | BM25 baseline, paper: Dataset, Literature Review |
| Kerim Hodžić | Evaluation scripts, LLM baseline, error analysis, web demo with QR codes | Question writing, paper: Results, slides |

## Log

| Date | Member | Work done |
| --- | --- | --- |
| 25.10.2026 | Mirza Čakal | Proposal draft, repository setup (README, CONTRIBUTIONS.md, docs/AI_LOG.md) |
| 25.10.2026 | Tarik Hadrović | Proposal review; discussed project setup and division of work with Mirza Čakal (Discord) |
| 25.10.2026 | Kerim Hodžić | Reviewed the project proposal, discussed the planned evaluation approach, and confirmed responsibilities for the LLM baseline, error analysis, and web demo |
| 25.10.2026 | Tarik Hadrović | Added GitHub usernames to README, added own entry to docs/AI_LOG.md |
| 12–14.11.2026 | Tarik Hadrović | Added the question set template, the question validator (scripts/validate_questions.py) with 16 pytest tests, and pytest with uv.lock to the project |
| 16.11.2026 | Kerim Hodžić | Added annotation guidelines (docs/annotation_guidelines.md), implemented evaluation metrics (src/talking_exhibits/evaluate.py), added 20 unit tests (tests/test_metrics.py), verified all 36 project tests passed, and updated personal project documentation |
| 16.11.2026 | Kerim Hodžić | Implemented data analysis and baseline evaluation scripts (scripts/data_analysis.py and scripts/evaluate_all.py), verified syntax and successful output generation using temporary test data; actual dataset analysis and baseline results pending |
| 16.11.2026 | Tarik Hadrović | Exhibit list (T-1): chose 12 IBU exhibits with the team split (4 per member), sources and writing rules in data/exhibits/README.md, linked from HANDOFF.md |
| 18.11.2026 | Tarik Hadrović | Data tools: answer_start filler, exhibit-level split (T-6), Cohen's kappa (T-5), 14 tests; exhibit decision in HANDOFF |
| 19.11.2026 | Tarik Hadrović | Exhibit texts for the academic calendar, visitor FAQ, KK Igman Burch and student life (BS and EN, 8 files in data/exhibits/); removed the rule against AI-drafted texts as agreed by the team |
| 22.11.2026 | Tarik Hadrović | Question set for my 4 exhibits: 100 questions (q0101–q0200) in Bosnian and English across the three classes, drafted with Claude Code; answer positions filled with fill_answer_starts.py |
| 22.11.2026 | Tarik Hadrović | Paper: Dataset section (T-7) and half of the Literature Review (T-8) in 02 Paper, 7 sources in Zotero |
| 22.11.2026 | Kerim Hodžić | Resolved the PR #8 question dataset merge conflict, preserving all 200 questions, 11 columns, and 93 exact answer spans. Committed and pushed the resolution as `af3effc`; PR #8 remained open for review. |
| 16–22.11.2026 | Kerim Hodžić | Prepared four bilingual IBU exhibit drafts (eight JSON files) and 100 questions (`q0001–q0100`) across the three answerability classes. Reviewed the AI-assisted questions and recorded their provenance as `llm_checked`. |
| 19–22.11.2026 | Kerim Hodžić | Expanded dataset analysis to 200 draft questions and 16 language-specific exhibit texts. Generated updated statistics, a Markdown summary, and three figures showing question distribution and text lengths. |
| 19–22.11.2026 | Kerim Hodžić | Extended the evaluation pipeline with refusal AUROC, risk–coverage analysis, language-specific results, confidence intervals, and prediction alignment by question ID. Added automated tests for the evaluation functionality. |
| 22.11.2026 | Kerim Hodžić | Implemented the B2 prompted LLM baseline using local Ollama and Qwen2.5 1.5B. Tested real Bosnian and English questions, verified passage-grounded answers and refusals, and improved the prompt to require explicit textual support. |
| 22.11.2026 | Kerim Hodžić | Implemented error-analysis export and a bilingual FastAPI demonstration with exhibit-specific QR codes. Verified local routing, exhibit and language isolation, model error handling, and the complete automated test suite (208 tests passed). |
| 22.11.2026 | Kerim Hodžić | Prepared the Introduction and preliminary Results drafts, updated the question review documentation, and created four M3 check-in slides. Independently reviewed Tarik's 100 questions and documented proposed corrections requiring Tarik's approval. |
| 22.11.2026 | Tarik Hadrović | Reviewed Kerim's PR #8 before merge; kappa sample: script and 50 unlabelled questions (25 per author, seed 3004) for the agreement check (T-5) |
| 22.11.2026 | Tarik Hadrović | Kappa sample labels as the second annotator next to Kerim |
| 12.11.2026 | Mirza Čakal | Aligned TEAM_PLAN.md and HANDOFF.md with the course requirements; per-member task guides in docs/team/ |
| 15.11.2026 | Mirza Čakal | Data loading and validation, preprocessing and sentence-based chunking, own BM25 and multilingual-e5 retrieval, baseline script B0/B1/B1b, 37 tests, README run instructions, uv.lock; reviewed and merged PR #1 |
| 22.11.2026 | Mirza Čakal | Approved the annotation guidelines; reviewed Kerim's questions q0001–q0100; ran baselines B0/B1/B1b on the validation split (results/); my half of the Literature Review in 02 Paper |
| 13.12.2026 | Kerim Hodžić | Completed the B2 prompted LLM baseline with Qwen2.5 1.5B and local Ollama. Configured and executed the validation experiment on 25 questions using BM25 top-3 retrieval, generated B2 predictions, evaluated all four baseline systems, and verified that all 211 project tests passed. |
| 11.12.2026 | Tarik Hadrović | SQuAD 2.0 training pairs for the classifier (T1): prepare_squad.py, 44,000 pairs, 8 tests |
| 15.12.2026 | Mirza Čakal | Answerability classifier code (answerability.py, train_classifier.py, run_classifier.py, Colab notebook, tests); baselines use the shared metrics; four exhibits (FENMS, projects, Erasmus+, accreditation) and 100 questions q0201–q0300 |
| 23.12.2026 | Tarik Hadrović | Reviewed Mirza's 100 questions (q0201–q0300) and merged PR #19; final exhibit-level split on 12 exhibits (6/2/4, 150/50/100 questions, seed 3004), decision in HANDOFF §13 |
| 23.12.2026 | Tarik Hadrović | New kappa sample for human-only annotation (51 questions, --exclude option); updated Dataset section with the final dataset |git add docs/AI_LOG.md CONTRIBUTIONS.md
| 30.12.2026 | Kerim Hodžić | Led the AI-assisted redesign of the bilingual web demo, including defining design requirements, selecting the IBU-inspired visual direction, reviewing the implementation, evaluating usability, and refining the visual hierarchy through iterative feedback. Claude Code significantly assisted with implementation and testing (see docs/AI_LOG.md). |
| 31.12.2026 | Mirza Čakal | Training runs of the answerability classifier (M and the M-zs ablation) on Colab; thresholds chosen on the validation split; Methodology section in 02 Paper|
| 02.01.2027 | Mirza Čakal | Guard for the single final test run of M and M-zs (19 tests); tested the web demo, reported wrong refusals and directed its redesign; implementation with Claude Code|
