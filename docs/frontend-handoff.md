# Talking Exhibits frontend handoff

The visitor demo is server-rendered FastAPI and Jinja with one stylesheet and a small vanilla
JavaScript file. It loads only the exhibit collection in `data/exhibits/`. Visitor copy, the topic
order, the homepage example and the question starters live in `demo/content.py`. No evaluation
questions are loaded.

## Design

Inspected the [IBU homepage](https://www.ibu.edu.ba/) in a browser on 30 December 2026. No IBU
logo, photograph or other asset is used.

| Observed at IBU | Interpretation in Talking Exhibits |
| --- | --- |
| Navy `#003A6D`, gold `#937947`, near black `#161B25`, greys `#5C5F66` and `#F3F4F4`, white pages | The same base palette. `#87703F` is a darker gold, so white button text reaches 4.5:1 contrast. |
| Oswald, weight 400, for very large headings and Inter for body text | The same two families, served locally from `static/fonts/` (SIL Open Font License, licence files included). |
| Square corners, flat color areas, white blocks overlapping large images | White content blocks overlap the navy banner on the homepage, directory and exhibit pages. |
| Short gold and grey rules under headings | A gold rule marks topic headings and separates the two poster languages. |

The central idea is that the exhibit text is part of the interface. The system returns verbatim
spans, so the page marks each answer, and the passage it came from, inside the exhibit text.

- **Home:** four questions, one from each topic, take turns every seven seconds. Each is typed out
  large and its answer is marked in the exhibit sentence. The line under a topic shows the time left;
  pointing at or focusing the examples pauses it, and there is a pause button. Clicking a question
  asks it in its exhibit. None comes from a test exhibit, and the demo answered all eight on
  2 January 2027. On a phone the cards below become short rows. On wider screens there are 12 compact cards in four topic columns.
  The title leads, one detail quoted from the exhibit text (`DETAILS` in `content.py`) supports it,
  and a visible "Open exhibit" row shows that the whole card is a link.
- **Exhibits:** search over titles and texts, with topic groups and the first sentence of each text.
- **Exhibit page:** question panel first, with the question starters beside it on desktop; folded full text,
  sources, QR code. Loading, answer, refusal and error look and read differently. Only technical
  errors offer a retry.
- **Header and footer:** the header stays in view (on a phone only its navigation row). About is
  linked from the footer and explains the three steps of the system.
- **QR centre and posters:** codes grouped by topic; SVG and ZIP downloads, and one bilingual A4 page per exhibit.

Motion follows one idea: a gold marker sweeps across what matters (answers, buttons, cards, chosen
questions).

- Page changes use cross-document view transitions. The detail on a card grows into the exhibit
  banner. Browsers without support navigate normally.
- Scroll effects are CSS scroll-driven animations. Without support, everything is simply visible.
- While a question is processed, a band of light reads down the exhibit text. No delay is added.
- With `prefers-reduced-motion`, all of this is off. No animation library is used.

`static/ask.js` finds the passage in the paragraphs joined with one space, then the answer inside
that passage. If the answer cannot be located, it is still displayed, without marking.

## Behaviour that did not change

Routes, the POST endpoint, the `{status, message}` response, optional `?evidence=true`, BM25
retrieval, B2 and the datasets are unchanged. The frontend sends `?evidence=true`. On answers,
the server returns a supporting passage that contains the answer and was available to the model.
Refusals are successful, deliberate outcomes. Service failures keep their error status.

For XLM-R, provide the trained checkpoint, tokenizer, versioned label mapping, inference
preprocessing and a validation-calibrated acceptance threshold. Register an adapter via
`create_app(select_passage=...)`. The adapter receives the question and scoped retrieved
passages. Return one exact input passage when approved, `None` for deliberate refusal, and
raise on technical failures.

Added on 2 January 2027: when the adapter approves a passage but the language model refuses,
does not quote the passage exactly or is offline, the endpoint returns
`{"status": "passage", "message": <approved passage>}` and the page shows that passage with a
note that no exact answer was picked out. Without an adapter nothing changes. `passage` is a
demo status only; the evaluated systems and their answer/refuse decisions are not affected.

The classifier demo also passes `phrase=write_answer` (`demo/phrasing.py`). Qwen then writes one
short sentence from the approved passage instead of an exact quote, and the response adds
`source`, the sentence of the exhibit text that matches the answer best. A lexical check drops
sentences with numbers or longer words that are not in the passage; the page then shows the
passage. The check does not catch a wrong combination of words that are all in the passage, so
the source is always shown. These sentences are not evaluated. The exhibit page now puts the
question first and keeps the full text collapsed.

After a refusal the page calls `POST /exhibits/{id}/{lang}/elsewhere`, which scores the retrieved
passages of the other exhibits with the same classifier and threshold, and links to at most two.

## QA on 30 December 2026

- `uv run pytest -q`: 237 passed. `git diff --check`: clean.
- 9 pages in both languages at 320, 390, 768, 1024 and 1440 px (90 combinations): no horizontal
  overflow and no clipped text in the cards. A script found no text below WCAG AA contrast at 390 and 1440 px.
  This is not a full accessibility audit, and no screen reader was used.
- In a real browser: search, question starters, Enter to submit, empty question, answer, refusal,
  network failure and unavailable model. In Chrome, the page transition ran in both directions,
  and no animation ran with reduced motion. Safari and Firefox were not tested.
- Chrome printed the poster view as 12 A4 pages. QR codes were not scanned with a phone.
- With `qwen2.5:1.5b`, the model still refuses many answerable starters, especially in English,
  and sometimes answers wrongly. For example, it answered 36 to the Bosnian question about the
  number of ongoing projects, while the text says eight. These manual probes are not an evaluation.
