"""Turn search results into an answer that people can check.

The design follows what research on human-AI collaboration says about trust:
show where every statement comes from, say how strong the evidence is, admit
when the documents don't cover a question, and keep safety decisions with people.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from .documents import split_sentences
from .retrieval import Hit, Retriever
from .safety import REFUSAL_TEXT, SAFETY_NOTICE, is_safety_critical, wants_to_defeat_safety

MIN_SCORE = 0.14        # below this a section is not used as an answer (chosen with evaluate.py --scan)
STRONG_SCORE = 0.30     # from this score up, the match is shown as "strong"
RELATIVE_SCORE = 0.6    # extra sources must score at least 60 % of the best one

NOT_FOUND_TEXT = (
    "I couldn't find this in the lab documents, so I won't guess. "
    "Please ask the lab staff, or browse the lab documents."
)


@dataclass
class Source:
    number: int
    id: str
    label: str
    version: str
    updated: str
    score: float
    quotes: list[str]
    text: str
    cited: bool = True


@dataclass
class Answer:
    question: str
    status: str                 # "answered", "not_found" or "refused"
    mode: str                   # "llm", "offline" or "rule"
    text: str
    evidence: str               # "strong", "partial" or "none"
    safety_notice: str | None = None
    note: str | None = None
    sources: list[Source] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


class Assistant:
    def __init__(self, retriever: Retriever, llm=None):
        self.retriever = retriever
        self.llm = llm

    @property
    def mode(self) -> str:
        return "llm" if self.llm else "offline"

    def ask(self, question: str) -> Answer:
        # 1. Safety rule first: never help to defeat a safety device, whatever the documents say.
        if wants_to_defeat_safety(question):
            rule = self.retriever.search("never bypass disable or modify a safety device", k=1)
            return Answer(question, "refused", "rule", REFUSAL_TEXT, "none", sources=self._sources(question, rule))

        # 2. Find the sections that match well enough. No match means no answer.
        hits = self.retriever.search(question, k=3)
        hits = [h for h in hits if h.score >= max(MIN_SCORE, RELATIVE_SCORE * hits[0].score)]
        if not hits:
            return Answer(question, "not_found", self.mode, NOT_FOUND_TEXT, "none")

        sources = self._sources(question, hits)
        evidence = "strong" if hits[0].score >= STRONG_SCORE else "partial"
        notice = SAFETY_NOTICE if is_safety_critical(question, [s.id for s in sources]) else None

        # 3. Write the answer: with the language model if there is one, otherwise by quoting.
        if self.llm:
            try:
                return self._llm_answer(question, sources, evidence, notice)
            except Exception as error:  # no network, wrong key, quota used up ...
                note = (f"The language model was not available ({type(error).__name__}), "
                        "so this answer quotes the documents directly.")
                return Answer(question, "answered", "offline", self._quoted_answer(sources),
                              evidence, notice, note, sources)
        return Answer(question, "answered", "offline", self._quoted_answer(sources), evidence, notice, None, sources)

    def _sources(self, question: str, hits: list[Hit]) -> list[Source]:
        sources = []
        for number, hit in enumerate(hits, start=1):
            quotes = self.retriever.best_sentences(question, hit.section, n=2 if number == 1 else 1)
            sources.append(Source(number, hit.section.id, hit.section.label, hit.section.version,
                                  hit.section.updated, round(hit.score, 2), quotes, hit.section.text))
        return sources

    @staticmethod
    def _quoted_answer(sources: list[Source]) -> str:
        """Offline answer: the whole best-matching section, because half an instruction can be
        unsafe, plus the best sentence from each other matching section."""
        first, others = sources[0], sources[1:]
        lines = [f"From {first.label} [{first.number}]:"]
        lines += [f"• {sentence}" for sentence in split_sentences(first.text)]
        if others:
            lines += ["", "Also related:"]
            lines += [f"• “{quote}” [{s.number}]" for s in others for quote in s.quotes]
        first.quotes = []  # already shown in full in the answer
        return "\n".join(lines)

    def _llm_answer(self, question: str, sources: list[Source], evidence: str, notice: str | None) -> Answer:
        context = "\n\n".join(
            f"[{s.number}] {s.label} (version {s.version}, updated {s.updated})\n{s.text}" for s in sources
        )
        text = self.llm.complete(question, context)
        if text.upper().startswith("NOT_FOUND"):
            return Answer(question, "not_found", "llm", NOT_FOUND_TEXT, "none")
        cited = {int(n) for n in re.findall(r"\[(\d+)\]", text)}
        for source in sources:
            source.cited = source.number in cited
        note = None if cited else "The model gave no citations, so check the sources below carefully."
        return Answer(question, "answered", "llm", text, evidence, notice, note, sources)
