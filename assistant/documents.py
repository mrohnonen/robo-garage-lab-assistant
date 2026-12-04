"""Load the lab documents and split them into sections.

Each file in lab_docs/ is a Markdown document with a short header (front
matter between two '---' lines) and level-2 headings ('## ...'). Every heading
starts a new section. A section is the unit the assistant searches, quotes and
links to, so users can always check where an answer comes from.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Section:
    id: str          # for example "industrial-robot-cell#entering-the-cell"
    doc_title: str
    heading: str
    text: str
    version: str
    updated: str

    @property
    def label(self) -> str:
        return f"{self.doc_title} › {self.heading}"


@dataclass
class Document:
    id: str
    title: str
    owner: str
    version: str
    updated: str
    note: str
    sections: list[Section] = field(default_factory=list)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def split_sentences(text: str) -> list[str]:
    """Split a section into sentences. A bullet point counts as one sentence."""
    sentences: list[str] = []
    for line in text.splitlines():
        line = line.strip().lstrip("-*• ").strip()
        if line:
            sentences += [s for s in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"])", line) if s]
    return sentences


def _front_matter(raw: str) -> tuple[dict[str, str], str]:
    """Return the 'key: value' header lines as a dict, and the Markdown body."""
    if not raw.startswith("---"):
        return {}, raw
    _, header, body = raw.split("---", 2)
    meta = {}
    for line in header.strip().splitlines():
        key, _, value = line.partition(":")
        meta[key.strip()] = value.strip()
    return meta, body


def load_documents(folder: str | Path) -> list[Document]:
    documents = []
    for path in sorted(Path(folder).glob("*.md")):
        meta, body = _front_matter(path.read_text(encoding="utf-8"))
        doc = Document(
            id=meta.get("id", path.stem),
            title=meta.get("title", path.stem),
            owner=meta.get("owner", ""),
            version=meta.get("version", ""),
            updated=meta.get("updated", ""),
            note=meta.get("note", ""),
        )
        # With a capture group, re.split returns [before, heading1, text1, heading2, text2, ...].
        parts = re.split(r"^##\s+(.+?)\s*$", body, flags=re.MULTILINE)
        for heading, text in zip(parts[1::2], parts[2::2]):
            doc.sections.append(Section(
                id=f"{doc.id}#{slugify(heading)}",
                doc_title=doc.title,
                heading=heading,
                text=text.strip(),
                version=doc.version,
                updated=doc.updated,
            ))
        documents.append(doc)
    return documents
