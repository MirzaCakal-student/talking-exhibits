"""Short spoken-style answers for the demo, written from one approved passage.

This is not one of the evaluated systems. B2 returns an exact quote. Here the
classifier has already approved the passage, so the local model may phrase the
answer in its own sentence. ``is_supported`` is a simple lexical check, not a
proof: it catches new numbers and names, but not a wrong combination of words
that are all in the passage. The page therefore always shows the source sentence.
"""

import json
import re
from http.client import HTTPException
from urllib.request import Request, urlopen

from talking_exhibits.llm_baseline import DEFAULT_BASE_URL, DEFAULT_MODEL, DEFAULT_TIMEOUT, OllamaError
from talking_exhibits.preprocess import split_sentences

PROMPTS = {
    "bs": (
        "Ti si vodič u muzeju. Odgovori na pitanje posjetioca jednom kratkom, prirodnom rečenicom na "
        "bosanskom jeziku. Koristi samo podatke iz datog teksta. Brojeve, datume i imena prepiši tačno "
        "kako pišu u tekstu. Ne dodaji ništa drugo.",
        "Tekst:\n{passage}\n\nPitanje: {question}\nOdgovor:",
    ),
    "en": (
        "You are a museum guide. Answer the visitor's question in one short, natural English sentence. "
        "Use only facts from the given text. Copy numbers, dates and names exactly as written. "
        "Add nothing else.",
        "Text:\n{passage}\n\nQuestion: {question}\nAnswer:",
    ),
}
MAX_TOKENS = 120
NUMBER_WORDS = frozenset(
    "dva dvije tri pet šest sedam osam devet deset two three four five six seven eight nine ten".split()
)


def _tokens(text):
    return re.findall(r"\d+|[^\W\d_]+", text.casefold())


def _matches(token, others):
    """Same number, or the same word up to its ending (Bosnian words are inflected)."""
    if token.isdigit() or len(token) < 5:
        return token in others
    stem = token[:max(min(len(token) - 1, 5), len(token) - 3)]
    return any(other.startswith(stem) for other in others)


def is_supported(answer, question, passage):
    """True when every number is in the passage and every longer word is in the passage or question."""
    source = set(_tokens(passage))
    known = source | set(_tokens(question))
    for token in _tokens(answer):
        if token.isdigit() or token in NUMBER_WORDS:
            if token not in source:
                return False
        elif len(token) >= 5 and not _matches(token, known):
            return False
    return "?" not in answer


def source_sentence(answer, question, passage):
    """The passage sentence that shares most with the answer, then with the question."""
    def overlap(text, sentence):
        words = set(_tokens(sentence))
        return sum(_matches(token, words) for token in set(_tokens(text)) if token.isdigit() or len(token) >= 4)

    return max(split_sentences(passage), key=lambda item: (overlap(answer, item), overlap(question, item)))


def write_answer(question, passage, lang, *, model=DEFAULT_MODEL, base_url=DEFAULT_BASE_URL, timeout=DEFAULT_TIMEOUT):
    """One short sentence, or None when the model's sentence is not supported by the passage."""
    system, user = PROMPTS[lang]
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user.format(passage=passage, question=question)},
        ],
        "stream": False,
        "options": {"temperature": 0, "seed": 3004, "num_predict": MAX_TOKENS},
    }
    request = Request(
        f"{base_url.rstrip('/')}/api/chat", data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.load(response)
        answer = " ".join(result["message"]["content"].split())
    except (OSError, HTTPException, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise OllamaError(f"Ollama could not phrase the answer: {exc}") from exc
    if not answer or result.get("done_reason") == "length" or not is_supported(answer, question, passage):
        return None
    return answer
