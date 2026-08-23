"""Dependency-free TF-IDF retrieval for a measurable phase 0 baseline."""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
CONTENT_DIR = ROOT / "data" / "demo" / "course-python-fastapi" / "content"


@dataclass(frozen=True)
class Chunk:
    id: str
    document: str
    section: str
    content: str


@dataclass(frozen=True)
class SearchResult:
    chunk: Chunk
    score: float


def tokens(text: str) -> list[str]:
    normalized = text.lower()
    latin = re.findall(r"[a-z0-9_]+", normalized)
    chinese_sequences = re.findall(r"[\u4e00-\u9fff]+", normalized)
    chinese_bigrams = [sequence[index : index + 2] for sequence in chinese_sequences for index in range(len(sequence) - 1)]
    return latin + chinese_bigrams


def load_chunks() -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(CONTENT_DIR.glob("*.md")):
        title = path.stem
        section = "正文"
        buffer: list[str] = []

        def flush() -> None:
            if not buffer:
                return
            content = "\n".join(buffer).strip()
            if content:
                chunk_id = f"{path.stem}#{len(chunks) + 1}"
                chunks.append(Chunk(id=chunk_id, document=path.name, section=section, content=content))
            buffer.clear()

        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("# "):
                title = line[2:].strip()
                continue
            if line.startswith("## "):
                flush()
                section = line[3:].strip()
                continue
            if line.strip():
                buffer.append(line.strip())
        flush()
        if not any(chunk.document == path.name for chunk in chunks):
            raise ValueError(f"document {title} did not produce any chunks")
    return chunks


class TfidfRetriever:
    def __init__(self, chunks: list[Chunk]) -> None:
        if not chunks:
            raise ValueError("retriever requires at least one chunk")
        self.chunks = chunks
        self.term_frequencies = [
            Counter(tokens(f"{chunk.section} {chunk.content}"))
            for chunk in chunks
        ]
        document_frequencies = Counter(term for terms in self.term_frequencies for term in terms)
        count = len(chunks)
        self.idf = {term: math.log((count + 1) / (frequency + 1)) + 1 for term, frequency in document_frequencies.items()}
        self.vectors = [self._vector(terms) for terms in self.term_frequencies]

    def _vector(self, frequencies: Counter[str]) -> dict[str, float]:
        return {term: count * self.idf.get(term, 1.0) for term, count in frequencies.items()}

    @staticmethod
    def _cosine(left: dict[str, float], right: dict[str, float]) -> float:
        shared = left.keys() & right.keys()
        numerator = sum(left[term] * right[term] for term in shared)
        left_norm = math.sqrt(sum(value * value for value in left.values()))
        right_norm = math.sqrt(sum(value * value for value in right.values()))
        if not left_norm or not right_norm:
            return 0.0
        return numerator / (left_norm * right_norm)

    def search(self, query: str, limit: int = 3) -> list[SearchResult]:
        query_vector = self._vector(Counter(tokens(query)))
        ranked = [
            SearchResult(chunk=chunk, score=self._cosine(query_vector, vector))
            for chunk, vector in zip(self.chunks, self.vectors)
        ]
        return sorted(ranked, key=lambda result: result.score, reverse=True)[:limit]
