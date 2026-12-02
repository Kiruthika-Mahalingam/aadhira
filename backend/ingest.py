"""
ingest.py
---------
Standalone script that builds the legal knowledge base vector store.

Run this once (and again any time you add/change documents in dataset/):

    python ingest.py

It reads every .pdf and .txt file from dataset/, chunks the text, embeds
each chunk, and writes a FAISS index + metadata file into vectorstore/.
The FastAPI app only ever *reads* this pre-built index at request time -
embedding happens offline here, not on every chat request.
"""

import sys
from pathlib import Path

from config import settings
from pdf_reader import PDFReader
from rag import LegalVectorStore
from utils.logger import logger
from utils.text_utils import chunk_text


def load_dataset_texts() -> list[tuple[str, str]]:
    """Returns list of (source_filename, raw_text) for every file in dataset/."""
    dataset_path = settings.dataset_path
    if not dataset_path.exists():
        logger.error(f"Dataset directory not found: {dataset_path}")
        sys.exit(1)

    documents = []
    files = sorted(dataset_path.glob("*"))
    if not files:
        logger.error(f"No documents found in {dataset_path}. Add .pdf or .txt files first.")
        sys.exit(1)

    for file_path in files:
        if file_path.suffix.lower() == ".pdf":
            text = PDFReader.extract_text(file_path)
        elif file_path.suffix.lower() in (".txt", ".md"):
            text = file_path.read_text(encoding="utf-8", errors="ignore")
        else:
            continue

        if text.strip():
            documents.append((file_path.name, text))
        else:
            logger.warning(f"No extractable text in {file_path.name}, skipping")

    return documents


def main() -> None:
    logger.info("=== Digital Lawyer: Knowledge Base Ingestion ===")
    documents = load_dataset_texts()
    logger.info(f"Found {len(documents)} source document(s)")

    all_chunks: list[str] = []
    all_sources: list[str] = []

    for filename, text in documents:
        chunks = chunk_text(text, chunk_size=settings.chunk_size, overlap=settings.chunk_overlap)
        logger.info(f"  {filename}: {len(chunks)} chunks")
        all_chunks.extend(chunks)
        all_sources.extend([filename] * len(chunks))

    if not all_chunks:
        logger.error("No chunks produced - aborting.")
        sys.exit(1)

    store = LegalVectorStore()
    store.build_from_chunks(all_chunks, all_sources)
    logger.info(f"Ingestion complete. Total chunks indexed: {len(all_chunks)}")
    logger.info(f"Vector store written to: {settings.vectorstore_path}")


if __name__ == "__main__":
    main()
