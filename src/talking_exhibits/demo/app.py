"""Serve exhibit pages, locally generated QR codes and grounded answers."""

import io
import logging
import os
from collections.abc import Callable
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit
from zipfile import ZIP_DEFLATED, ZipFile

import qrcode
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from qrcode.image.svg import SvgPathFillImage

from talking_exhibits.demo.content import CONTENT, DETAILS, EXAMPLES, SUGGESTIONS, TEAM, TOPICS
from talking_exhibits.demo.phrasing import source_sentence
from talking_exhibits.data import load_exhibits
from talking_exhibits.llm_baseline import (
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    NOT_IN_TEXT,
    OllamaError,
    PassageSelector,
    answer_with_retrieval,
    to_prediction,
)
from talking_exhibits.preprocess import chunk_exhibits, split_sentences
from talking_exhibits.retrieval import bm25_search, build_bm25_index

HERE = Path(__file__).resolve().parent
EXHIBITS_DIR = HERE.parents[2] / "data" / "exhibits"
MAX_QUESTION_LENGTH = 500
ELSEWHERE_PASSAGES = 8
LANGUAGES = {"bs": "Bosanski", "en": "English"}
COPY = {
    "bs": {
        "exhibits": "Izlošci",
        "browse": "Odaberite izložak i postavite pitanje o njegovom tekstu.",
        "missing": "Izložak ili jezička verzija nije dostupna.",
        "question": "Šta želite znati o ovom izlošku?",
        "placeholder": "Upišite svoje pitanje na bosanskom…",
        "submit": "Postavi pitanje",
        "loading": "Tražimo odgovor u tekstu izloška…",
        "empty": "Upišite pitanje prije slanja.",
        "refused": "Vodič nije našao siguran odgovor u ovom izlošku.",
        "unavailable": "Lokalni model trenutno nije dostupan. Pokušajte ponovo kasnije.",
        "error": "Došlo je do greške pri obradi pitanja. Pokušajte ponovo.",
        "answer": "Odgovor",
        "qr": "Otvori na telefonu",
        "qr_alt": "QR kod za ovaj izložak",
        "qr_download": "Preuzmi QR kod",
        "sources": "Izvori",
        "language": "Jezik",
    },
    "en": {
        "exhibits": "Exhibits",
        "browse": "Choose an exhibit and ask a question about its text.",
        "missing": "This exhibit or language version is unavailable.",
        "question": "What would you like to know about this exhibit?",
        "placeholder": "Type your question in English…",
        "submit": "Ask a question",
        "loading": "Looking for an answer in the exhibit text…",
        "empty": "Enter a question before submitting.",
        "refused": "The guide found no reliable answer in this exhibit.",
        "unavailable": "The local model is currently unavailable. Please try again later.",
        "error": "Something went wrong while processing your question. Please try again.",
        "answer": "Answer",
        "qr": "Open on your phone",
        "qr_alt": "QR code for this exhibit",
        "qr_download": "Download QR code",
        "sources": "Sources",
        "language": "Language",
    },
}

logger = logging.getLogger(__name__)


class Question(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_QUESTION_LENGTH)


def group_by_topic(rows, lang):
    """Return (topic name, exhibits) pairs in reading order, skipping empty topics."""
    left = {row.id: row for row in rows}
    groups = [(names[lang], [left.pop(key) for key in ids if key in left]) for names, ids in TOPICS]
    groups.append((CONTENT[lang]["other"], list(left.values())))
    return [(name, group) for name, group in groups if group]


def homepage_examples(entries, lang):
    """Return each example answer inside its sentence, skipping missing exhibits."""
    examples = []
    topic_of = {key: names[lang] for names, ids in TOPICS for key in ids}
    for exhibit_id, question, answer in EXAMPLES[lang]:
        exhibit = entries.get((exhibit_id, lang))
        for paragraph in exhibit.text.split("\n\n") if exhibit else ():
            for sentence in split_sentences(paragraph):
                if answer in sentence:
                    before, _, after = sentence.partition(answer)
                    examples.append({"exhibit": exhibit, "question": question, "topic": topic_of[exhibit_id],
                                     "before": before, "answer": answer, "after": after})
    return examples


def create_app(
    exhibits_dir: Path = EXHIBITS_DIR,
    *,
    base_url: str | None = None,
    select_passage: PassageSelector | None = None,
    phrase: Callable[..., str | None] | None = None,
    find_exhibits: Callable[[str, dict[str, list[str]]], list[str]] | None = None,
) -> FastAPI:
    """Load the exhibits once. An optional classifier adapter gates B2 generation.

    When the classifier approves a passage but the language model gives no usable
    quote, the visitor sees the approved passage instead of a refusal.
    With ``phrase`` the approved passage is answered in one short sentence, and the
    response also names the sentence of the exhibit text that it comes from.
    With ``find_exhibits`` a refused question is also tried on the other exhibits.
    """
    if phrase is not None and select_passage is None:
        raise ValueError("phrase needs select_passage, because it does not judge answerability.")
    base_url = (base_url or os.getenv("TALKING_EXHIBITS_BASE_URL", "")).rstrip("/")
    if base_url:
        url = urlsplit(base_url)
        if url.scheme not in {"http", "https"} or not url.hostname or any(
            (url.path, url.query, url.fragment, url.username, url.password)
        ):
            raise ValueError("TALKING_EXHIBITS_BASE_URL must be an HTTP(S) origin, e.g. http://192.168.1.5:8000")

    exhibits = load_exhibits(exhibits_dir)
    entries = {(row.id, row.lang): row for row in exhibits.itertuples(index=False)}
    summaries = {key: split_sentences(row.text)[0] for key, row in entries.items()}
    search_index = build_bm25_index(chunk_exhibits(exhibits))
    model = os.getenv("OLLAMA_MODEL", DEFAULT_MODEL)
    ollama_url = os.getenv("OLLAMA_BASE_URL", DEFAULT_BASE_URL)
    templates = Jinja2Templates(directory=HERE / "templates")
    app = FastAPI(title="Talking Exhibits", docs_url=None, redoc_url=None, openapi_url=None)
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")

    def page(request: Request, lang: str, exhibit=None, status: int = 200, *, screen="home", posters=()):
        language_options = [
            (code, name, app.url_path_for("exhibit", exhibit_id=exhibit.id, lang=code)
             if exhibit else f"{request.url.path if status == 200 else '/'}?lang={code}")
            for code, name in LANGUAGES.items()
            if not exhibit or (exhibit.id, code) in entries
        ]
        localized = sorted((row for row in entries.values() if row.lang == lang), key=lambda row: row.title.casefold())
        return templates.TemplateResponse(
            request=request, name="page.html", status_code=status,
            context={
                "lang": lang, "words": COPY[lang] | CONTENT[lang], "exhibit": exhibit,
                "screen": screen if status == 200 else "missing", "exhibits": localized,
                "topics": group_by_topic(localized, lang), "summaries": summaries,
                "details": {key: detail[lang] for key, detail in DETAILS.items()},
                "examples": homepage_examples(entries, lang) if screen == "home" else (),
                "language_options": language_options, "max_question_length": MAX_QUESTION_LENGTH,
                "suggestions": SUGGESTIONS.get(exhibit.id, {}).get(lang, ()) if exhibit else (),
                "team": TEAM, "posters": posters,
                "has_poster": bool(exhibit and all((exhibit.id, code) in entries for code in LANGUAGES)),
                "bilingual": {key for key, _ in entries if all((key, code) in entries for code in LANGUAGES)},
            },
        )

    @app.get("/", response_class=HTMLResponse)
    def index(request: Request, lang: Literal["bs", "en"] = "bs"):
        return page(request, lang)

    @app.get("/exhibits", response_class=HTMLResponse)
    def directory(request: Request, lang: Literal["bs", "en"] = "bs"):
        return page(request, lang, screen="directory")

    @app.get("/about", response_class=HTMLResponse)
    def about(request: Request, lang: Literal["bs", "en"] = "bs"):
        return page(request, lang, screen="about")

    @app.get("/qr", response_class=HTMLResponse)
    def qr_centre(request: Request, lang: Literal["bs", "en"] = "bs"):
        return page(request, lang, screen="qr")

    def qr_destination(request, exhibit_id, lang):
        destination = request.url_for("exhibit", exhibit_id=exhibit_id, lang=lang)
        return base_url + destination.path if base_url else str(destination)

    def qr_svg(request, exhibit_id, lang):
        return qrcode.make(qr_destination(request, exhibit_id, lang), image_factory=SvgPathFillImage).to_string()

    @app.get("/qr/download.zip")
    def qr_archive(request: Request):
        archive = io.BytesIO()
        with ZipFile(archive, "w", ZIP_DEFLATED) as bundle:
            for exhibit_id, lang in sorted(entries):
                bundle.writestr(f"{exhibit_id}-{lang}.svg", qr_svg(request, exhibit_id, lang))
        return Response(archive.getvalue(), media_type="application/zip", headers={
            "Content-Disposition": 'attachment; filename="talking-exhibits-qr.zip"',
            "Cache-Control": "no-store",
        })

    def poster_rows(request, exhibit_ids):
        for exhibit_id in exhibit_ids:
            if all((exhibit_id, code) in entries for code in LANGUAGES):
                yield [(
                    entries[exhibit_id, code], name, CONTENT[code]["scan"],
                    qr_destination(request, exhibit_id, code),
                ) for code, name in LANGUAGES.items()]

    @app.get("/qr/posters", response_class=HTMLResponse)
    def all_posters(request: Request, lang: Literal["bs", "en"] = "bs"):
        rows = tuple(poster_rows(request, sorted({key for key, _ in entries})))
        return page(request, lang, screen="poster", posters=rows)

    @app.get("/qr/posters/{exhibit_id}", response_class=HTMLResponse)
    def poster(request: Request, exhibit_id: str, lang: Literal["bs", "en"] = "bs"):
        rows = tuple(poster_rows(request, [exhibit_id]))
        return page(request, lang, screen="poster", posters=rows, status=200 if rows else 404)

    @app.get("/exhibits/{exhibit_id}/{lang}", response_class=HTMLResponse)
    def exhibit(request: Request, exhibit_id: str, lang: str):
        entry = entries.get((exhibit_id, lang))
        if entry is None:
            return page(request, lang if lang in COPY else "bs", status=404)
        return page(request, lang, entry, screen="exhibit")

    @app.get("/exhibits/{exhibit_id}/{lang}/qr.svg")
    def qr_code(request: Request, exhibit_id: str, lang: str):
        if (exhibit_id, lang) not in entries:
            raise HTTPException(404, COPY.get(lang, COPY["bs"])["missing"])
        svg = qr_svg(request, exhibit_id, lang)
        return Response(svg, media_type="image/svg+xml", headers={"Cache-Control": "no-store"})

    @app.post("/exhibits/{exhibit_id}/{lang}/ask")
    def ask(exhibit_id: str, lang: str, body: Question, evidence: bool = False):
        words = COPY.get(lang, COPY["bs"])
        if (exhibit_id, lang) not in entries:
            return JSONResponse({"status": "error", "message": words["missing"]}, status_code=404)

        question = body.question.strip()
        if not question:
            return JSONResponse({"status": "error", "message": words["empty"]}, status_code=400)

        passages = []
        approved = None

        def search(query, target, language, k):
            hits = bm25_search(query, target, language, search_index, k=k)
            if evidence:
                prefix = f"{target}_{language}_p"
                passages.extend(hits.loc[hits["passage_id"].str.startswith(prefix, na=False), "text"])
            return hits

        def select(query, candidates):
            nonlocal approved
            approved = select_passage(query, candidates)
            return approved

        def phrase_approved():
            hits = bm25_search(question, exhibit_id, lang, search_index, k=3)
            candidates = tuple(hits["text"])
            if not candidates or select(question, candidates) is None:
                return NOT_IN_TEXT
            if approved not in candidates:
                raise ValueError("The selected passage must come from the exhibit retrieval results.")
            return phrase(question, approved, lang, model=model, base_url=ollama_url) or NOT_IN_TEXT

        try:
            answer = phrase_approved() if phrase is not None else answer_with_retrieval(
                question, exhibit_id, lang, search,
                model=model, base_url=ollama_url, select_passage=select if select_passage is not None else None,
            )
        except OllamaError as exc:
            logger.warning("Ollama inference failed: %s", exc)
            if approved is None:
                return JSONResponse({"status": "error", "message": words["unavailable"]}, status_code=503)
            answer = NOT_IN_TEXT
        except Exception:
            logger.exception("Exhibit question processing failed")
            return JSONResponse({"status": "error", "message": words["error"]}, status_code=500)

        prediction = to_prediction(answer)
        if prediction == "refuse" and approved is not None:
            result = {"status": "passage", "message": approved}
            return {**result, "evidence": approved} if evidence else result
        result = {"status": prediction, "message": answer if prediction == "answer" else words["refused"]}
        if evidence and prediction == "answer" and phrase is not None:
            result |= {"evidence": approved, "source": source_sentence(answer, question, approved)}
        elif evidence and prediction == "answer":
            candidates = (approved,) if approved is not None else passages
            result["evidence"] = next((text for text in candidates if answer in text), None)
        return result

    @app.post("/exhibits/{exhibit_id}/{lang}/elsewhere")
    def elsewhere(exhibit_id: str, lang: str, body: Question):
        """Other exhibits in the same language that may answer the question."""
        question = body.question.strip()
        if find_exhibits is None or not question or (exhibit_id, lang) not in entries:
            return {"exhibits": []}
        # The classifier is slow on a CPU, so it reads only the best BM25 passages of all exhibits.
        hits = [
            (hit.score, key, hit.text)
            for key, code in entries if code == lang and key != exhibit_id
            for hit in bm25_search(question, key, lang, search_index, k=3).itertuples()
        ]
        candidates = {}
        for _, key, text in sorted(hits, reverse=True)[:ELSEWHERE_PASSAGES]:
            candidates.setdefault(key, []).append(text)
        return {"exhibits": [
            {"title": entries[key, lang].title, "url": app.url_path_for("exhibit", exhibit_id=key, lang=lang)}
            for key in find_exhibits(question, candidates)
        ]}

    return app
