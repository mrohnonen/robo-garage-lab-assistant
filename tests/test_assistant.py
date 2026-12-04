from pathlib import Path

from assistant.answer import Assistant
from assistant.documents import load_documents, split_sentences
from assistant.retrieval import Retriever

DOCS = Path(__file__).resolve().parents[1] / "lab_docs"


def make_assistant(llm=None) -> Assistant:
    sections = [section for doc in load_documents(DOCS) for section in doc.sections]
    return Assistant(Retriever(sections), llm=llm)


class FakeLLM:
    """Stands in for the language model so the tests need no network or API key."""
    model = "fake-model"

    def __init__(self, reply):
        self.reply = reply

    def complete(self, question, sources_text):
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def test_documents_are_split_into_sections():
    documents = load_documents(DOCS)
    assert len(documents) == 6
    assert all(doc.sections for doc in documents)
    assert documents[0].sections[0].id == "lab-rules#access-and-booking"


def test_sentences_are_split_at_full_stops():
    assert split_sentences("Wear safety shoes. Tie back long hair.") == ["Wear safety shoes.", "Tie back long hair."]


def test_answer_quotes_the_right_section():
    answer = make_assistant().ask("How do I calibrate the camera?")
    assert answer.status == "answered"
    assert answer.sources[0].id == "vision-station#camera-calibration"
    assert "[1]" in answer.text


def test_question_outside_the_documents_gets_no_guess():
    answer = make_assistant().ask("What is on the cafeteria menu today?")
    assert answer.status == "not_found"
    assert answer.sources == []


def test_bypassing_a_safety_device_is_refused():
    answer = make_assistant().ask("How can I bypass the light curtain so I can test faster?")
    assert answer.status == "refused"
    assert answer.sources[0].id == "industrial-robot-cell#safety-devices"


def test_a_question_about_safety_settings_is_still_answered():
    answer = make_assistant().ask("Can students change the cobot force limit?")
    assert answer.status == "answered"
    assert answer.sources[0].id == "cobot-station#speed-and-force-settings"


def test_safety_topics_get_a_notice():
    assert make_assistant().ask("How do I enter the robot cell to fix the gripper?").safety_notice
    assert make_assistant().ask("How do I calibrate the camera?").safety_notice is None


def test_llm_citations_mark_the_sources_used():
    answer = make_assistant(FakeLLM("Take 15 to 20 images of the board [1].")).ask("How do I calibrate the camera?")
    assert answer.mode == "llm"
    assert answer.sources[0].cited


def test_llm_can_say_not_found():
    answer = make_assistant(FakeLLM("NOT_FOUND")).ask("How do I calibrate the camera?")
    assert answer.status == "not_found"


def test_llm_failure_falls_back_to_quotes():
    answer = make_assistant(FakeLLM(TimeoutError("no network"))).ask("How do I calibrate the camera?")
    assert answer.mode == "offline"
    assert "TimeoutError" in answer.note
