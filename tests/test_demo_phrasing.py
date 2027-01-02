"""Short answers in the demo: the support check, the source sentence and the endpoint."""

import io
import json
from pathlib import Path
from unittest.mock import Mock
from urllib.error import URLError

import pytest
from fastapi.testclient import TestClient

from talking_exhibits.demo import app as demo
from talking_exhibits.demo import phrasing
from talking_exhibits.llm_baseline import OllamaError

EXHIBITS = Path(__file__).parent / "fixtures" / "exhibits"
ASK = "/exhibits/lipa_solar_car/en/ask?evidence=true"
QUESTION = "How much does the car weigh?"
PASSAGE = "Erasmus+ je program Evropske unije. Organizovan je kroz četiri ključne aktivnosti od 2021. godine."


def reply(monkeypatch, content, **extra):
    body = json.dumps({"message": {"content": content}, **extra}).encode("utf-8")
    transport = Mock(return_value=io.BytesIO(body))
    monkeypatch.setattr(phrasing, "urlopen", transport)
    return transport


@pytest.mark.parametrize("answer, supported", [
    ("Erasmus+ je program Evropske unije.", True),
    ("Program ima četiri ključne aktivnosti.", True),
    ("Program Evropska unija organizuje od 2021.", True),
    ("Erasmus+ ima 7 ključnih aktivnosti.", False),
    ("Erasmus+ ima pet ključnih aktivnosti.", False),
    ("Ministrska kancelarija.", False),
    ("Koliko aktivnosti? četiri", False),
])
def test_support_check_catches_new_numbers_and_words(answer, supported):
    assert phrasing.is_supported(answer, "Koliko aktivnosti ima program?", PASSAGE) is supported


def test_a_number_from_the_question_is_not_support():
    assert not phrasing.is_supported("Program traje od 2019.", "Je li program počeo 2019?", PASSAGE)


def test_source_is_the_sentence_that_shares_most_with_the_answer():
    source = phrasing.source_sentence("Ima četiri aktivnosti.", "Koliko aktivnosti ima program?", PASSAGE)
    assert source == "Organizovan je kroz četiri ključne aktivnosti od 2021. godine."


def test_prompt_uses_the_language_and_only_the_given_passage(monkeypatch):
    transport = reply(monkeypatch, " Program  Evropske unije. ")
    assert phrasing.write_answer("Šta je Erasmus+?", PASSAGE, "bs") == "Program Evropske unije."
    messages = json.loads(transport.call_args.args[0].data)["messages"]
    assert "bosanskom" in messages[0]["content"]
    assert messages[1]["content"] == f"Tekst:\n{PASSAGE}\n\nPitanje: Šta je Erasmus+?\nOdgovor:"


@pytest.mark.parametrize("content, extra", [("", {}), ("Ima 7 aktivnosti.", {}), ("Program", {"done_reason": "length"})])
def test_unusable_sentences_are_dropped(monkeypatch, content, extra):
    reply(monkeypatch, content, **extra)
    assert phrasing.write_answer("Koliko?", PASSAGE, "bs") is None


@pytest.mark.parametrize("transport", [Mock(side_effect=URLError("offline")), Mock(side_effect=lambda *a, **k: io.BytesIO(b"[]"))])
def test_service_failures_raise_ollama_error(monkeypatch, transport):
    monkeypatch.setattr(phrasing, "urlopen", transport)
    with pytest.raises(OllamaError):
        phrasing.write_answer("Koliko?", PASSAGE, "bs")


def weight_passage(question, passages):
    return next(text for text in passages if "310 kilograms" in text)


def ask(phrase, select=weight_passage):
    with TestClient(demo.create_app(EXHIBITS, select_passage=select, phrase=phrase)) as client:
        return client.post(ASK, json={"question": QUESTION})


def test_endpoint_returns_the_sentence_with_its_source():
    result = ask(Mock(return_value="It weighs 310 kilograms.")).json()
    assert (result["status"], result["message"]) == ("answer", "It weighs 310 kilograms.")
    assert "310 kilograms" in result["source"]
    assert result["source"] in result["evidence"]


@pytest.mark.parametrize("phrase", [Mock(return_value=None), Mock(side_effect=OllamaError("offline"))])
def test_endpoint_falls_back_to_the_approved_passage(phrase):
    result = ask(phrase).json()
    assert result["status"] == "passage"
    assert "310 kilograms" in result["message"]


def test_endpoint_does_not_write_an_answer_when_the_classifier_refuses():
    phrase = Mock()
    assert ask(phrase, select=Mock(return_value=None)).json()["status"] == "refuse"
    phrase.assert_not_called()


def test_endpoint_rejects_a_passage_that_was_not_retrieved():
    phrase = Mock()
    assert ask(phrase, select=Mock(return_value="outside context")).status_code == 500
    phrase.assert_not_called()


def test_phrasing_requires_a_classifier():
    with pytest.raises(ValueError, match="select_passage"):
        demo.create_app(EXHIBITS, phrase=Mock())


def test_elsewhere_offers_only_other_exhibits_in_the_same_language():
    find = Mock(side_effect=lambda question, candidates: list(candidates)[:1])
    with TestClient(demo.create_app(find_exhibits=find)) as client:
        reply = client.post("/exhibits/ibu_visitor_faq/bs/elsewhere", json={"question": "Kada počinje nastava?"})
    candidates = find.call_args.args[1]
    assert "ibu_academic_calendar" in candidates and "ibu_visitor_faq" not in candidates
    assert sum(map(len, candidates.values())) == demo.ELSEWHERE_PASSAGES
    [offer] = reply.json()["exhibits"]
    assert offer["url"] == f"/exhibits/{next(iter(candidates))}/bs"
    assert offer["title"]


def test_elsewhere_is_empty_without_a_classifier_or_for_an_unknown_exhibit():
    with TestClient(demo.create_app(EXHIBITS)) as client:
        assert client.post("/exhibits/lipa_solar_car/en/elsewhere", json={"question": "Why?"}).json() == {"exhibits": []}
    find = Mock()
    with TestClient(demo.create_app(EXHIBITS, find_exhibits=find)) as client:
        assert client.post("/exhibits/unknown/en/elsewhere", json={"question": "Why?"}).json() == {"exhibits": []}
    find.assert_not_called()
