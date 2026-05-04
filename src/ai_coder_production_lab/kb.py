from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable
from pathlib import Path

from ai_coder_production_lab.domain import KnowledgeChunk, RetrievedSource

_STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "for",
    "from",
    "in",
    "is",
    "it",
    "of",
    "on",
    "or",
    "the",
    "to",
    "with",
}
_TOKEN_PATTERN = re.compile(r"[a-zA-Z0-9_.-]+")
_ERROR_CODE_PATTERN = re.compile(r"\b(?:wscad|err|e)[-_]?\d{3,5}\b", re.IGNORECASE)
_MIN_TOKEN_LENGTH = 3


class KnowledgeBase:
    def __init__(self, chunks: Iterable[KnowledgeChunk], *, min_relevance: float = 0.08) -> None:
        self._chunks = tuple(chunks)
        self._min_relevance = min_relevance

    @classmethod
    def from_path(cls, root: Path, *, min_relevance: float = 0.08) -> KnowledgeBase:
        files = sorted(path for path in root.rglob("*") if path.suffix.lower() in {".md", ".txt"})
        chunks: list[KnowledgeChunk] = []
        for path in files:
            chunks.extend(_chunk_document(root=root, path=path))
        return cls(chunks, min_relevance=min_relevance)

    @property
    def chunks(self) -> tuple[KnowledgeChunk, ...]:
        return self._chunks

    def retrieve(self, query: str, *, top_k: int = 4) -> list[RetrievedSource]:
        query_terms = _terms(query)
        query_error_codes = set(_error_codes(query))
        scored: list[tuple[float, KnowledgeChunk]] = []

        for chunk in self._chunks:
            chunk_terms = _terms(chunk.text)
            overlap = len(query_terms.intersection(chunk_terms))
            lexical_score = overlap / max(len(query_terms), 1)
            exact_code_match = bool(query_error_codes.intersection(_error_codes(chunk.text)))
            error_boost = 0.35 if exact_code_match else 0.0
            score = min(1.0, lexical_score + error_boost)
            if score >= self._min_relevance:
                scored.append((score, chunk))

        scored.sort(key=lambda item: (-item[0], item[1].chunk_id))
        return [
            RetrievedSource(
                document=chunk.document,
                chunk_id=chunk.chunk_id,
                heading=chunk.heading,
                source_path=chunk.source_path,
                relevance_score=round(score, 3),
                snippet=_snippet(chunk.text),
            )
            for score, chunk in scored[:top_k]
        ]


def _chunk_document(root: Path, path: Path) -> list[KnowledgeChunk]:
    text = path.read_text(encoding="utf-8")
    relative = path.relative_to(root).as_posix()
    sections = _markdown_sections(text)
    chunks: list[KnowledgeChunk] = []

    for heading, section_text in sections:
        for part in _split_words(section_text, max_words=180):
            normalized = part.strip()
            if not normalized:
                continue
            checksum = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
            chunks.append(
                KnowledgeChunk(
                    chunk_id=f"{path.stem}:{len(chunks) + 1}:{checksum[:8]}",
                    document=path.name,
                    heading=heading,
                    source_path=relative,
                    checksum=checksum,
                    text=f"{heading}\n{normalized}",
                )
            )
    return chunks


def _markdown_sections(text: str) -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    current_heading = "Document"
    current_lines: list[str] = []

    for line in text.splitlines():
        if line.startswith("#"):
            _append_section(sections, current_heading, current_lines)
            current_heading = line.lstrip("#").strip() or "Untitled"
            current_lines = []
        else:
            current_lines.append(line)

    _append_section(sections, current_heading, current_lines)
    return sections


def _append_section(sections: list[tuple[str, str]], heading: str, lines: list[str]) -> None:
    body = "\n".join(lines).strip()
    if body:
        sections.append((heading, body))


def _split_words(text: str, *, max_words: int) -> list[str]:
    words = text.split()
    if len(words) <= max_words:
        return [text]
    parts: list[str] = []
    for start in range(0, len(words), max_words):
        parts.append(" ".join(words[start : start + max_words]))
    return parts


def _terms(text: str) -> set[str]:
    return {
        token.lower()
        for token in _TOKEN_PATTERN.findall(text)
        if len(token) >= _MIN_TOKEN_LENGTH and token.lower() not in _STOP_WORDS
    }


def _error_codes(text: str) -> list[str]:
    return [code.lower().replace("_", "-") for code in _ERROR_CODE_PATTERN.findall(text)]


def _snippet(text: str, *, max_chars: int = 280) -> str:
    compact = " ".join(text.split())
    if len(compact) <= max_chars:
        return compact
    return f"{compact[: max_chars - 3].rstrip()}..."
