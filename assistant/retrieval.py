"""Find the lab-document sections that best match a question.

Two TF-IDF models are combined, because each catches what the other misses:
- word level (stemmed words and word pairs) matches terms such as
  "light curtain" and treats "leave" and "leaving" as the same word;
- character level (pieces of 3 to 5 letters) catches other word forms,
  compound words and small typos.
The score of a section is the average of the two cosine similarities (0 to 1).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np
from nltk.stem.snowball import SnowballStemmer
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .documents import Section, split_sentences

_stem = SnowballStemmer("english").stem


def stemmed_words(text: str) -> list[str]:
    """'Charging the batteries' -> ['charg', 'batteri']"""
    return [_stem(word) for word in re.findall(r"[a-z0-9]+", text.lower()) if word not in ENGLISH_STOP_WORDS]


@dataclass
class Hit:
    section: Section
    score: float


class Retriever:
    def __init__(self, sections: list[Section]):
        self.sections = sections
        corpus = [self._indexed_text(s) for s in sections]
        self.word_model = TfidfVectorizer(tokenizer=stemmed_words, token_pattern=None, lowercase=False,
                                          ngram_range=(1, 2), sublinear_tf=True)
        self.char_model = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
        self.word_matrix = self.word_model.fit_transform(corpus)
        self.char_matrix = self.char_model.fit_transform(corpus)

    @staticmethod
    def _indexed_text(section: Section) -> str:
        # The heading appears twice so that it counts a little more than the body text.
        return f"{section.doc_title}. {section.heading}. {section.heading}. {section.text}"

    def _similarity(self, question: str, texts: list[str] | None = None) -> np.ndarray:
        """Similarity of the question to every section (or to the given texts)."""
        if texts is None:
            word_matrix, char_matrix = self.word_matrix, self.char_matrix
        else:
            word_matrix, char_matrix = self.word_model.transform(texts), self.char_model.transform(texts)
        word = cosine_similarity(self.word_model.transform([question]), word_matrix)[0]
        char = cosine_similarity(self.char_model.transform([question]), char_matrix)[0]
        return 0.5 * word + 0.5 * char

    def search(self, question: str, k: int = 3) -> list[Hit]:
        scores = self._similarity(question)
        best = np.argsort(scores)[::-1][:k]
        return [Hit(self.sections[i], float(scores[i])) for i in best]

    def best_sentences(self, question: str, section: Section, n: int = 2) -> list[str]:
        """The n sentences of a section that match the question best, in their original order."""
        sentences = split_sentences(section.text)
        if not sentences:
            return []
        scores = self._similarity(question, sentences)
        best = sorted(np.argsort(scores)[::-1][:n])
        return [sentences[i] for i in best]
