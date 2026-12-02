"""
test_unit.py
------------
Unit tests for individual functions and modules in the Aadhira backend.
"""

import unittest
import numpy as np
from datetime import datetime, timedelta
from utils.text_utils import clean_text, chunk_text, split_into_clauses
from embeddings import EmbeddingModel
from rag import LegalVectorStore, RetrievedChunk
from analyzer import DocumentAnalyzer
from ocr import OCRReader
from safemap import norm_state, temporal_decay, CRIME_CATEGORIES
from news import clean_html


class TestTextUtils(unittest.TestCase):

    def test_clean_text(self):
        raw = "Hello   World!\x00\n\n\n\nTest  string."
        cleaned = clean_text(raw)
        self.assertEqual(cleaned, "Hello World!\n\nTest string.")

    def test_clean_text_trailing_whitespace(self):
        raw = "Line 1   \n   Line 2\t\nLine 3"
        cleaned = clean_text(raw)
        self.assertEqual(cleaned, "Line 1\n Line 2\nLine 3")

    def test_chunk_text_basic(self):
        text = "This is sentence one. This is sentence two. This is sentence three. This is sentence four."
        chunks = chunk_text(text, chunk_size=50, overlap=10)
        self.assertTrue(len(chunks) >= 1)
        self.assertTrue(all(isinstance(c, str) for c in chunks))

    def test_chunk_text_invalid_overlap(self):
        with self.assertRaises(ValueError):
            chunk_text("Sample text", chunk_size=50, overlap=100)

    def test_chunk_text_empty(self):
        self.assertEqual(chunk_text(""), [])

    def test_split_into_clauses_numbered(self):
        text = "1. First clause text.\n2. Second clause text.\nSection 3: Third clause text."
        clauses = split_into_clauses(text)
        self.assertEqual(len(clauses), 3)

    def test_split_into_clauses_fallback(self):
        text = "Paragraph one of contract.\n\nParagraph two of contract."
        clauses = split_into_clauses(text)
        self.assertEqual(len(clauses), 2)


class TestEmbeddings(unittest.TestCase):

    def setUp(self):
        self.model = EmbeddingModel()

    def test_embed_texts(self):
        texts = ["Legal contract clause", "Rental agreement"]
        embeddings = self.model.embed_texts(texts)
        self.assertIsInstance(embeddings, np.ndarray)
        self.assertEqual(embeddings.shape[0], 2)
        self.assertEqual(embeddings.shape[1], 384)

    def test_embed_empty_texts(self):
        embeddings = self.model.embed_texts([])
        self.assertEqual(embeddings.shape[0], 0)

    def test_embed_query(self):
        query_vec = self.model.embed_query("What is the penalty for breach?")
        self.assertEqual(query_vec.shape, (1, 384))


class TestVectorStore(unittest.TestCase):

    def setUp(self):
        self.store = LegalVectorStore()

    def test_vector_store_search(self):
        results = self.store.search("landlord deposit refund", top_k=2)
        self.assertIsInstance(results, list)
        if results:
            self.assertIsInstance(results[0], RetrievedChunk)
            self.assertTrue(hasattr(results[0], 'text'))
            self.assertTrue(hasattr(results[0], 'source'))


class TestDocumentAnalyzerHelpers(unittest.TestCase):

    def test_guess_document_type_employment(self):
        text = "This Employment Agreement details the salary, leave, and notice period."
        doc_type = DocumentAnalyzer._guess_document_type(text)
        self.assertEqual(doc_type, "employment")

    def test_guess_document_type_rental(self):
        text = "Rental Agreement specifying rent amount and security deposit."
        doc_type = DocumentAnalyzer._guess_document_type(text)
        self.assertEqual(doc_type, "rental")

    def test_guess_document_type_general(self):
        text = "Generic legal memorandum with random words."
        doc_type = DocumentAnalyzer._guess_document_type(text)
        self.assertEqual(doc_type, "general contract")

    def test_parse_json_response_clean(self):
        raw_json = '{"summary": "Test summary", "risk_level": "Low"}'
        parsed = DocumentAnalyzer._parse_json_response(raw_json)
        self.assertEqual(parsed.get("risk_level"), "Low")

    def test_parse_json_response_markdown_fences(self):
        raw_json = '```json\n{"summary": "Test summary", "risk_level": "High"}\n```'
        parsed = DocumentAnalyzer._parse_json_response(raw_json)
        self.assertEqual(parsed.get("risk_level"), "High")


class TestSafeMapHelpers(unittest.TestCase):

    def test_norm_state(self):
        self.assertEqual(norm_state("tamil nadu"), "Tamil Nadu")
        self.assertEqual(norm_state("DELHI"), "Delhi")
        self.assertEqual(norm_state("Unknown State"), "Unknown State")

    def test_temporal_decay(self):
        now = datetime.utcnow()
        recent = temporal_decay(now, now)
        self.assertAlmostEqual(recent, 1.0, places=2)

        past = now - timedelta(days=10)
        decayed = temporal_decay(past, now)
        self.assertLess(decayed, 1.0)

    def test_crime_categories_dict(self):
        self.assertIn("domestic_violence", CRIME_CATEGORIES)
        self.assertIn("cybercrime", CRIME_CATEGORIES)


class TestNewsHelpers(unittest.TestCase):

    def test_clean_html(self):
        html_input = "<p>Legal update: <b>Supreme Court</b> passed a new ruling.</p>"
        cleaned = clean_html(html_input)
        self.assertEqual(cleaned, "Legal update: Supreme Court passed a new ruling.")


class TestOCRReader(unittest.TestCase):

    def test_ocr_availability(self):
        avail = OCRReader.is_available()
        self.assertIsInstance(avail, bool)


if __name__ == "__main__":
    unittest.main()
