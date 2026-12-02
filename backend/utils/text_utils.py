"""
utils/text_utils.py
--------------------
Text-cleaning and chunking helpers used by the ingestion pipeline (ingest.py)
and by document analysis (Phase 2). Chunking uses a simple sliding window
over whitespace-normalized text with configurable size/overlap, which is
sufficient for legal-clause-level RAG and easy to explain in a viva.
"""

import re
from typing import List


def clean_text(text: str) -> str:
    """Collapse excess whitespace and strip control characters."""
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 120) -> List[str]:
    """
    Split text into overlapping chunks of roughly `chunk_size` characters.

    Overlap preserves context across chunk boundaries so a clause split
    across two chunks doesn't lose meaning during retrieval.
    """
    text = clean_text(text)
    if not text:
        return []

    if chunk_size <= overlap:
        raise ValueError("chunk_size must be greater than overlap")

    chunks = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + chunk_size, text_len)

        # Try to break on a sentence/paragraph boundary near the end for
        # cleaner chunks instead of cutting mid-word.
        if end < text_len:
            boundary = text.rfind(".", start, end)
            if boundary != -1 and boundary > start + (chunk_size // 2):
                end = boundary + 1

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= text_len:
            break
        start = end - overlap

    return chunks


def split_into_clauses(text: str) -> List[str]:
    """
    Best-effort split of a contract's text into individual clauses for
    Phase 2 (document analysis). Looks for numbered clause headers such as
    "1.", "Clause 3", "Section 4:" etc. Falls back to paragraph splitting
    if no numbering pattern is detected.
    """
    text = clean_text(text)
    pattern = re.compile(
        r"(?:^|\n)\s*(?:Clause\s+\d+|Section\s+\d+|Article\s+\d+|\d+\.)\s*",
        re.IGNORECASE,
    )
    matches = list(pattern.finditer(text))

    if len(matches) < 2:
        # No reliable numbering found - fall back to paragraphs.
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
        return paragraphs if paragraphs else [text]

    clauses = []
    for i, match in enumerate(matches):
        start = match.start()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        clause = text[start:end].strip()
        if clause:
            clauses.append(clause)

    return clauses
