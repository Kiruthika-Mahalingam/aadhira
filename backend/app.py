# # # # # # # # """
# # # # # # # # app.py
# # # # # # # # ------
# # # # # # # # FastAPI entry point. Wires together every backend module into HTTP
# # # # # # # # endpoints consumed by the React frontend.

# # # # # # # # Endpoints:
# # # # # # # #   GET  /api/health                       - liveness check
# # # # # # # #   POST /api/chat                         - Phase 1: RAG chatbot
# # # # # # # #   POST /api/analyze-document             - Phase 2 + 3: upload PDF, get clause
# # # # # # # #                                             analysis + risk score
# # # # # # # #   POST /api/recommend-law                - Phase 4: law recommendation
# # # # # # # #   POST /api/generate-report              - Phase 5: PDF report download

# # # # # # # # Run with:
# # # # # # # #     uvicorn app:app --reload --host 127.0.0.1 --port 8000
# # # # # # # # """

# # # # # # # # from dataclasses import asdict
# # # # # # # # from typing import Optional

# # # # # # # # from fastapi import FastAPI, File, HTTPException, UploadFile
# # # # # # # # from fastapi.middleware.cors import CORSMiddleware
# # # # # # # # from fastapi.responses import Response
# # # # # # # # from pydantic import BaseModel

# # # # # # # # from analyzer import DocumentAnalyzer, DocumentAnalysisResult
# # # # # # # # from chatbot import LegalChatbot
# # # # # # # # from config import settings
# # # # # # # # from law_recommender import LawRecommender, LawRecommendation
# # # # # # # # from pdf_reader import PDFReader
# # # # # # # # from rag import get_vector_store
# # # # # # # # from report import ReportGenerator
# # # # # # # # from utils.logger import logger

# # # # # # # # app = FastAPI(
# # # # # # # #     title="Digital Lawyer API",
# # # # # # # #     description="RAG-powered AI Legal Assistant backend",
# # # # # # # #     version="1.0.0",
# # # # # # # # )

# # # # # # # # # Allow the local Vite dev server (and any other origin during development)
# # # # # # # # # to call this API. Tighten this list before any real deployment.
# # # # # # # # app.add_middleware(
# # # # # # # #     CORSMiddleware,
# # # # # # # #     allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
# # # # # # # #     allow_credentials=True,
# # # # # # # #     allow_methods=["*"],
# # # # # # # #     allow_headers=["*"],
# # # # # # # # )

# # # # # # # # # Lazily-initialized singletons - loaded on first use so `uvicorn app:app`
# # # # # # # # # starts instantly even before the vector store / Gemini key are ready.
# # # # # # # # _vector_store = None
# # # # # # # # _chatbot: Optional[LegalChatbot] = None
# # # # # # # # _analyzer: Optional[DocumentAnalyzer] = None
# # # # # # # # _recommender: Optional[LawRecommender] = None
# # # # # # # # _report_generator = ReportGenerator()

# # # # # # # # # In-memory cache of the last analysis per session, so /generate-report can
# # # # # # # # # reuse it without re-uploading the document. Fine for a single-user demo;
# # # # # # # # # swap for a real DB/session store for multi-user deployment.
# # # # # # # # _last_analysis: dict[str, DocumentAnalysisResult] = {}
# # # # # # # # _last_recommendation: dict[str, LawRecommendation] = {}


# # # # # # # # def get_chatbot() -> LegalChatbot:
# # # # # # # #     global _chatbot
# # # # # # # #     if _chatbot is None:
# # # # # # # #         _chatbot = LegalChatbot(get_vector_store())
# # # # # # # #     return _chatbot


# # # # # # # # def get_analyzer() -> DocumentAnalyzer:
# # # # # # # #     global _analyzer
# # # # # # # #     if _analyzer is None:
# # # # # # # #         _analyzer = DocumentAnalyzer()
# # # # # # # #     return _analyzer


# # # # # # # # def get_recommender() -> LawRecommender:
# # # # # # # #     global _recommender
# # # # # # # #     if _recommender is None:
# # # # # # # #         _recommender = LawRecommender(get_vector_store())
# # # # # # # #     return _recommender


# # # # # # # # # --------------------------------------------------------------------- #
# # # # # # # # # Request / response schemas
# # # # # # # # # --------------------------------------------------------------------- #
# # # # # # # # class ChatRequest(BaseModel):
# # # # # # # #     question: str
# # # # # # # #     session_id: str = "default"


# # # # # # # # class LawRecommendRequest(BaseModel):
# # # # # # # #     situation: str
# # # # # # # #     session_id: str = "default"


# # # # # # # # class ReportRequest(BaseModel):
# # # # # # # #     session_id: str = "default"
# # # # # # # #     document_name: str = "Uploaded Document"


# # # # # # # # # --------------------------------------------------------------------- #
# # # # # # # # # Routes
# # # # # # # # # --------------------------------------------------------------------- #
# # # # # # # # @app.get("/api/health")
# # # # # # # # def health_check():
# # # # # # # #     store = get_vector_store()
# # # # # # # #     return {
# # # # # # # #         "status": "ok",
# # # # # # # #         "vector_store_loaded": store.index is not None,
# # # # # # # #         "chunks_indexed": len(store.metadata),
# # # # # # # #         "gemini_model": settings.gemini_model,
# # # # # # # #     }


# # # # # # # # @app.post("/api/chat")
# # # # # # # # def chat(request: ChatRequest):
# # # # # # # #     """Phase 1: Answer a legal question using RAG over the knowledge base."""
# # # # # # # #     if not request.question.strip():
# # # # # # # #         raise HTTPException(status_code=400, detail="Question must not be empty")

# # # # # # # #     try:
# # # # # # # #         result = get_chatbot().ask(request.question)
# # # # # # # #     except Exception as exc:
# # # # # # # #         logger.exception("Chat request failed")
# # # # # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc

# # # # # # # #     return {
# # # # # # # #         "answer": result.answer,
# # # # # # # #         "sources": result.sources,
# # # # # # # #         "confidence": result.confidence,
# # # # # # # #     }


# # # # # # # # @app.post("/api/analyze-document")
# # # # # # # # async def analyze_document(session_id: str = "default", file: UploadFile = File(...)):
# # # # # # # #     """Phase 2 + 3: Upload a contract PDF and get clause-level analysis + risk score."""
# # # # # # # #     if not file.filename.lower().endswith(".pdf"):
# # # # # # # #         raise HTTPException(status_code=400, detail="Only PDF files are supported")

# # # # # # # #     try:
# # # # # # # #         file_bytes = await file.read()
# # # # # # # #         text = PDFReader.extract_text_from_bytes(file_bytes, filename=file.filename)
# # # # # # # #         if not text.strip():
# # # # # # # #             raise HTTPException(
# # # # # # # #                 status_code=422,
# # # # # # # #                 detail="No extractable text found in this PDF (it may be a scanned "
# # # # # # # #                        "image - OCR support is a future extension, see ocr.py).",
# # # # # # # #             )

# # # # # # # #         result = get_analyzer().analyze(text)
# # # # # # # #         _last_analysis[session_id] = result
# # # # # # # #     except HTTPException:
# # # # # # # #         raise
# # # # # # # #     except Exception as exc:
# # # # # # # #         logger.exception("Document analysis failed")
# # # # # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc

# # # # # # # #     return {
# # # # # # # #         "document_type_guess": result.document_type_guess,
# # # # # # # #         "overall_summary": result.overall_summary,
# # # # # # # #         "risk_score": result.risk_score,
# # # # # # # #         "risk_level": result.risk_level,
# # # # # # # #         "missing_clauses": result.missing_clauses,
# # # # # # # #         "clauses": [asdict(c) for c in result.clauses],
# # # # # # # #     }


# # # # # # # # @app.post("/api/recommend-law")
# # # # # # # # def recommend_law(request: LawRecommendRequest):
# # # # # # # #     """Phase 4: Recommend applicable laws / remedies for a described situation."""
# # # # # # # #     if not request.situation.strip():
# # # # # # # #         raise HTTPException(status_code=400, detail="Situation must not be empty")

# # # # # # # #     try:
# # # # # # # #         result = get_recommender().recommend(request.situation)
# # # # # # # #         _last_recommendation[request.session_id] = result
# # # # # # # #     except Exception as exc:
# # # # # # # #         logger.exception("Law recommendation failed")
# # # # # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc

# # # # # # # #     return asdict(result)


# # # # # # # # @app.post("/api/generate-report")
# # # # # # # # def generate_report(request: ReportRequest):
# # # # # # # #     """Phase 5: Generate a downloadable PDF report from the last analysis (+ recommendation)."""
# # # # # # # #     analysis = _last_analysis.get(request.session_id)
# # # # # # # #     if analysis is None:
# # # # # # # #         raise HTTPException(
# # # # # # # #             status_code=404,
# # # # # # # #             detail="No document analysis found for this session. Call "
# # # # # # # #                    "/api/analyze-document first.",
# # # # # # # #         )
# # # # # # # #     recommendation = _last_recommendation.get(request.session_id)

# # # # # # # #     try:
# # # # # # # #         pdf_bytes = _report_generator.generate(
# # # # # # # #             analysis, recommendation, document_name=request.document_name
# # # # # # # #         )
# # # # # # # #     except Exception as exc:
# # # # # # # #         logger.exception("Report generation failed")
# # # # # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc

# # # # # # # #     return Response(
# # # # # # # #         content=pdf_bytes,
# # # # # # # #         media_type="application/pdf",
# # # # # # # #         headers={"Content-Disposition": 'attachment; filename="legal_report.pdf"'},
# # # # # # # #     )


# # # # # # # # if __name__ == "__main__":
# # # # # # # #     import uvicorn

# # # # # # # #     uvicorn.run("app:app", host=settings.host, port=settings.port, reload=True)




# # # # # # # """
# # # # # # # app.py
# # # # # # # ------
# # # # # # # FastAPI entry point. Wires together every backend module into HTTP
# # # # # # # endpoints consumed by the React frontend.

# # # # # # # Endpoints:
# # # # # # #   GET  /api/health                       - liveness check
# # # # # # #   POST /api/chat                         - Phase 1: RAG chatbot
# # # # # # #   POST /api/analyze-document             - Phase 2 + 3: upload PDF, get clause
# # # # # # #                                             analysis + risk score
# # # # # # #   POST /api/recommend-law                - Phase 4: law recommendation
# # # # # # #   POST /api/generate-report              - Phase 5: PDF report download
# # # # # # #   GET  /api/safemap/geojson              - SafeMap: crime heatmap GeoJSON
# # # # # # #   GET  /api/safemap/pins                 - SafeMap: live community report pins
# # # # # # #   GET  /api/safemap/categories           - SafeMap: available crime categories
# # # # # # #   POST /api/safemap/report               - SafeMap: submit anonymous report

# # # # # # # Run with:
# # # # # # #     uvicorn app:app --reload --host 127.0.0.1 --port 8000
# # # # # # # """

# # # # # # # from dataclasses import asdict
# # # # # # # from datetime import datetime
# # # # # # # from typing import Optional

# # # # # # # from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
# # # # # # # from fastapi.middleware.cors import CORSMiddleware
# # # # # # # from fastapi.responses import Response
# # # # # # # from pydantic import BaseModel
# # # # # # # from sqlalchemy.orm import Session

# # # # # # # from analyzer import DocumentAnalyzer, DocumentAnalysisResult
# # # # # # # from chatbot import LegalChatbot
# # # # # # # from config import settings
# # # # # # # from law_recommender import LawRecommender, LawRecommendation
# # # # # # # from pdf_reader import PDFReader
# # # # # # # from rag import get_vector_store
# # # # # # # from report import ReportGenerator
# # # # # # # from safemap import (
# # # # # # #     init_db, get_db, build_safemap_geojson,
# # # # # # #     get_live_pins, check_k_anonymity,
# # # # # # #     CRIME_CATEGORIES, IncidentReport
# # # # # # # )
# # # # # # # from utils.logger import logger

# # # # # # # app = FastAPI(
# # # # # # #     title="Digital Lawyer API",
# # # # # # #     description="RAG-powered AI Legal Assistant backend",
# # # # # # #     version="1.0.0",
# # # # # # # )

# # # # # # # # Initialise SafeMap database tables on startup
# # # # # # # init_db()

# # # # # # # # Allow the local Vite dev server to call this API.
# # # # # # # app.add_middleware(
# # # # # # #     CORSMiddleware,
# # # # # # #     allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
# # # # # # #     allow_credentials=True,
# # # # # # #     allow_methods=["*"],
# # # # # # #     allow_headers=["*"],
# # # # # # # )

# # # # # # # # Lazily-initialized singletons
# # # # # # # _vector_store = None
# # # # # # # _chatbot: Optional[LegalChatbot] = None
# # # # # # # _analyzer: Optional[DocumentAnalyzer] = None
# # # # # # # _recommender: Optional[LawRecommender] = None
# # # # # # # _report_generator = ReportGenerator()

# # # # # # # _last_analysis: dict[str, DocumentAnalysisResult] = {}
# # # # # # # _last_recommendation: dict[str, LawRecommendation] = {}


# # # # # # # def get_chatbot() -> LegalChatbot:
# # # # # # #     global _chatbot
# # # # # # #     if _chatbot is None:
# # # # # # #         _chatbot = LegalChatbot(get_vector_store())
# # # # # # #     return _chatbot


# # # # # # # def get_analyzer() -> DocumentAnalyzer:
# # # # # # #     global _analyzer
# # # # # # #     if _analyzer is None:
# # # # # # #         _analyzer = DocumentAnalyzer()
# # # # # # #     return _analyzer


# # # # # # # def get_recommender() -> LawRecommender:
# # # # # # #     global _recommender
# # # # # # #     if _recommender is None:
# # # # # # #         _recommender = LawRecommender(get_vector_store())
# # # # # # #     return _recommender


# # # # # # # # ─────────────────────────────────────────────────────────────────────────────
# # # # # # # # Request / response schemas
# # # # # # # # ─────────────────────────────────────────────────────────────────────────────

# # # # # # # class ChatRequest(BaseModel):
# # # # # # #     question: str
# # # # # # #     session_id: str = "default"


# # # # # # # class LawRecommendRequest(BaseModel):
# # # # # # #     situation: str
# # # # # # #     session_id: str = "default"


# # # # # # # class ReportRequest(BaseModel):
# # # # # # #     session_id: str = "default"
# # # # # # #     document_name: str = "Uploaded Document"


# # # # # # # class IncidentReportRequest(BaseModel):
# # # # # # #     incident_type: str
# # # # # # #     state: str
# # # # # # #     city: str
# # # # # # #     lat: float = None
# # # # # # #     lng: float = None


# # # # # # # # ─────────────────────────────────────────────────────────────────────────────
# # # # # # # # Existing routes (unchanged)
# # # # # # # # ─────────────────────────────────────────────────────────────────────────────

# # # # # # # @app.get("/api/health")
# # # # # # # def health_check():
# # # # # # #     store = get_vector_store()
# # # # # # #     return {
# # # # # # #         "status": "ok",
# # # # # # #         "vector_store_loaded": store.index is not None,
# # # # # # #         "chunks_indexed": len(store.metadata),
# # # # # # #         "gemini_model": settings.gemini_model,
# # # # # # #     }


# # # # # # # @app.post("/api/chat")
# # # # # # # def chat(request: ChatRequest):
# # # # # # #     """Phase 1: Answer a legal question using RAG over the knowledge base."""
# # # # # # #     if not request.question.strip():
# # # # # # #         raise HTTPException(status_code=400, detail="Question must not be empty")
# # # # # # #     try:
# # # # # # #         result = get_chatbot().ask(request.question)
# # # # # # #     except Exception as exc:
# # # # # # #         logger.exception("Chat request failed")
# # # # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # # # # #     return {
# # # # # # #         "answer": result.answer,
# # # # # # #         "sources": result.sources,
# # # # # # #         "confidence": result.confidence,
# # # # # # #     }


# # # # # # # @app.post("/api/analyze-document")
# # # # # # # async def analyze_document(session_id: str = "default", file: UploadFile = File(...)):
# # # # # # #     """Phase 2 + 3: Upload a contract PDF and get clause-level analysis + risk score."""
# # # # # # #     if not file.filename.lower().endswith(".pdf"):
# # # # # # #         raise HTTPException(status_code=400, detail="Only PDF files are supported")
# # # # # # #     try:
# # # # # # #         file_bytes = await file.read()
# # # # # # #         text = PDFReader.extract_text_from_bytes(file_bytes, filename=file.filename)
# # # # # # #         if not text.strip():
# # # # # # #             raise HTTPException(
# # # # # # #                 status_code=422,
# # # # # # #                 detail="No extractable text found in this PDF.",
# # # # # # #             )
# # # # # # #         result = get_analyzer().analyze(text)
# # # # # # #         _last_analysis[session_id] = result
# # # # # # #     except HTTPException:
# # # # # # #         raise
# # # # # # #     except Exception as exc:
# # # # # # #         logger.exception("Document analysis failed")
# # # # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # # # # #     return {
# # # # # # #         "document_type_guess": result.document_type_guess,
# # # # # # #         "overall_summary": result.overall_summary,
# # # # # # #         "risk_score": result.risk_score,
# # # # # # #         "risk_level": result.risk_level,
# # # # # # #         "missing_clauses": result.missing_clauses,
# # # # # # #         "clauses": [asdict(c) for c in result.clauses],
# # # # # # #     }


# # # # # # # @app.post("/api/recommend-law")
# # # # # # # def recommend_law(request: LawRecommendRequest):
# # # # # # #     """Phase 4: Recommend applicable laws / remedies for a described situation."""
# # # # # # #     if not request.situation.strip():
# # # # # # #         raise HTTPException(status_code=400, detail="Situation must not be empty")
# # # # # # #     try:
# # # # # # #         result = get_recommender().recommend(request.situation)
# # # # # # #         _last_recommendation[request.session_id] = result
# # # # # # #     except Exception as exc:
# # # # # # #         logger.exception("Law recommendation failed")
# # # # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # # # # #     return asdict(result)


# # # # # # # @app.post("/api/generate-report")
# # # # # # # def generate_report(request: ReportRequest):
# # # # # # #     """Phase 5: Generate a downloadable PDF report from the last analysis."""
# # # # # # #     analysis = _last_analysis.get(request.session_id)
# # # # # # #     if analysis is None:
# # # # # # #         raise HTTPException(
# # # # # # #             status_code=404,
# # # # # # #             detail="No document analysis found for this session. "
# # # # # # #                    "Call /api/analyze-document first.",
# # # # # # #         )
# # # # # # #     recommendation = _last_recommendation.get(request.session_id)
# # # # # # #     try:
# # # # # # #         pdf_bytes = _report_generator.generate(
# # # # # # #             analysis, recommendation, document_name=request.document_name
# # # # # # #         )
# # # # # # #     except Exception as exc:
# # # # # # #         logger.exception("Report generation failed")
# # # # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # # # # #     return Response(
# # # # # # #         content=pdf_bytes,
# # # # # # #         media_type="application/pdf",
# # # # # # #         headers={"Content-Disposition": 'attachment; filename="legal_report.pdf"'},
# # # # # # #     )


# # # # # # # # ─────────────────────────────────────────────────────────────────────────────
# # # # # # # # SafeMap routes (new)
# # # # # # # # ─────────────────────────────────────────────────────────────────────────────

# # # # # # # @app.get("/api/safemap/categories")
# # # # # # # def safemap_categories():
# # # # # # #     """Return available crime categories for the map filter."""
# # # # # # #     return {
# # # # # # #         "categories": [
# # # # # # #             {"key": k, "label": v}
# # # # # # #             for k, v in CRIME_CATEGORIES.items()
# # # # # # #         ]
# # # # # # #     }


# # # # # # # @app.get("/api/safemap/geojson")
# # # # # # # def safemap_geojson(
# # # # # # #     category: str = "domestic_violence",
# # # # # # #     year: int = 2023,
# # # # # # #     db: Session = Depends(get_db),
# # # # # # # ):
# # # # # # #     """
# # # # # # #     Return GeoJSON FeatureCollection with fused crime scores per state.
# # # # # # #     category: domestic_violence | rape | kidnapping | dowry |
# # # # # # #               assault | cybercrime | stalking | harassment
# # # # # # #     year:     2019 | 2020 | 2021 | 2022 | 2023
# # # # # # #     """
# # # # # # #     if category not in CRIME_CATEGORIES:
# # # # # # #         raise HTTPException(
# # # # # # #             status_code=400,
# # # # # # #             detail=f"Invalid category. Choose from: {list(CRIME_CATEGORIES.keys())}",
# # # # # # #         )
# # # # # # #     geojson = build_safemap_geojson(category=category, year=year, db=db)
# # # # # # #     return geojson


# # # # # # # @app.get("/api/safemap/pins")
# # # # # # # def safemap_pins(
# # # # # # #     category: str = None,
# # # # # # #     db: Session = Depends(get_db),
# # # # # # # ):
# # # # # # #     """Return visible community report pins."""
# # # # # # #     pins = get_live_pins(db, category)
# # # # # # #     return {"pins": pins, "total": len(pins)}


# # # # # # # @app.post("/api/safemap/report")
# # # # # # # def submit_incident_report(
# # # # # # #     request: IncidentReportRequest,
# # # # # # #     db: Session = Depends(get_db),
# # # # # # # ):
# # # # # # #     """
# # # # # # #     Accept an anonymous incident report.
# # # # # # #     k-anonymity enforced: report only visible on map when
# # # # # # #     at least 2 reports of same type exist in same state within 24 hours.
# # # # # # #     No PII stored — only type, state, city, and hour-rounded timestamp.
# # # # # # #     """
# # # # # # #     # Accept both category keys and full labels
# # # # # # #     if request.incident_type in CRIME_CATEGORIES:
# # # # # # #         incident_type = CRIME_CATEGORIES[request.incident_type]
# # # # # # #     elif request.incident_type in CRIME_CATEGORIES.values():
# # # # # # #         incident_type = request.incident_type
# # # # # # #     else:
# # # # # # #         raise HTTPException(
# # # # # # #             status_code=400,
# # # # # # #             detail=f"Unknown incident type: {request.incident_type}",
# # # # # # #         )

# # # # # # #     # Round timestamp to nearest hour for privacy
# # # # # # #     now = datetime.utcnow()
# # # # # # #     rounded_ts = now.replace(minute=0, second=0, microsecond=0)

# # # # # # #     report = IncidentReport(
# # # # # # #         incident_type=incident_type,
# # # # # # #         state=request.state.strip(),
# # # # # # #         city=request.city.strip(),
# # # # # # #         lat=request.lat,
# # # # # # #         lng=request.lng,
# # # # # # #         timestamp=rounded_ts,
# # # # # # #         is_visible=False,
# # # # # # #     )
# # # # # # #     db.add(report)
# # # # # # #     db.commit()
# # # # # # #     db.refresh(report)

# # # # # # #     # k-anonymity check — mark visible if threshold met
# # # # # # #     passes = check_k_anonymity(db, incident_type, request.state.strip())
# # # # # # #     if passes:
# # # # # # #         from sqlalchemy import text as sql_text
# # # # # # #         db.execute(
# # # # # # #             sql_text(
# # # # # # #                 "UPDATE incident_reports SET is_visible = true "
# # # # # # #                 "WHERE incident_type = :itype AND state = :state"
# # # # # # #             ),
# # # # # # #             {"itype": incident_type, "state": request.state.strip()},
# # # # # # #         )
# # # # # # #         db.commit()

# # # # # # #     return {
# # # # # # #         "stored": True,
# # # # # # #         "visible_on_map": passes,
# # # # # # #         "message": (
# # # # # # #             "Your report has been recorded and will appear on the map."
# # # # # # #             if passes
# # # # # # #             else "Your report has been recorded anonymously. "
# # # # # # #                  "It will appear on the map once enough reports exist in your area."
# # # # # # #         ),
# # # # # # #     }


# # # # # # # if __name__ == "__main__":
# # # # # # #     import uvicorn
# # # # # # #     uvicorn.run("app:app", host=settings.host, port=settings.port, reload=True)





# # # # # # """
# # # # # # app.py
# # # # # # ------
# # # # # # FastAPI entry point. Wires together every backend module into HTTP
# # # # # # endpoints consumed by the React frontend.

# # # # # # Endpoints:
# # # # # #   GET  /api/health                       - liveness check
# # # # # #   POST /api/chat                         - Phase 1: RAG chatbot (now with
# # # # # #                                             general-knowledge fallback,
# # # # # #                                             per-session memory, and
# # # # # #                                             complaint-intent detection)
# # # # # #   GET  /api/chat/history/{session_id}    - view/clear a session's memory
# # # # # #   DELETE /api/chat/history/{session_id}
# # # # # #   POST /api/analyze-document             - Phase 2 + 3: upload PDF, get clause
# # # # # #                                             analysis + risk score
# # # # # #   POST /api/recommend-law                - Phase 4: law recommendation
# # # # # #   POST /api/generate-report              - Phase 5: PDF report download
# # # # # #   POST /api/draft-complaint              - draft a formal complaint (JSON preview)
# # # # # #   POST /api/generate-complaint-pdf       - render the drafted complaint as PDF
# # # # # #   GET  /api/safemap/geojson              - SafeMap: crime heatmap GeoJSON
# # # # # #   GET  /api/safemap/pins                 - SafeMap: live community report pins
# # # # # #   GET  /api/safemap/categories           - SafeMap: available crime categories
# # # # # #   POST /api/safemap/report               - SafeMap: submit anonymous report

# # # # # # Run with:
# # # # # #     uvicorn app:app --reload --host 127.0.0.1 --port 8000
# # # # # # """

# # # # # # from dataclasses import asdict
# # # # # # from datetime import datetime
# # # # # # from typing import Optional

# # # # # # from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
# # # # # # from fastapi.middleware.cors import CORSMiddleware
# # # # # # from fastapi.responses import Response
# # # # # # from pydantic import BaseModel
# # # # # # from sqlalchemy.orm import Session

# # # # # # from analyzer import DocumentAnalyzer, DocumentAnalysisResult
# # # # # # from chatbot import LegalChatbot
# # # # # # from complaint_generator import ComplaintGenerator, ComplaintDraft
# # # # # # from config import settings
# # # # # # from law_recommender import LawRecommender, LawRecommendation
# # # # # # from pdf_reader import PDFReader
# # # # # # from rag import get_vector_store
# # # # # # from report import ReportGenerator
# # # # # # from safemap import (
# # # # # #     init_db, get_db, build_safemap_geojson,
# # # # # #     get_live_pins, check_k_anonymity,
# # # # # #     CRIME_CATEGORIES, IncidentReport
# # # # # # )
# # # # # # from utils.logger import logger

# # # # # # app = FastAPI(
# # # # # #     title="Digital Lawyer API",
# # # # # #     description="RAG-powered AI Legal Assistant backend",
# # # # # #     version="1.0.0",
# # # # # # )

# # # # # # # Initialise SafeMap database tables on startup
# # # # # # init_db()

# # # # # # # Allow the local Vite dev server to call this API.
# # # # # # app.add_middleware(
# # # # # #     CORSMiddleware,
# # # # # #     allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
# # # # # #     allow_credentials=True,
# # # # # #     allow_methods=["*"],
# # # # # #     allow_headers=["*"],
# # # # # # )

# # # # # # # Lazily-initialized singletons
# # # # # # _vector_store = None
# # # # # # _chatbot: Optional[LegalChatbot] = None
# # # # # # _analyzer: Optional[DocumentAnalyzer] = None
# # # # # # _recommender: Optional[LawRecommender] = None
# # # # # # _report_generator = ReportGenerator()
# # # # # # _complaint_generator = ComplaintGenerator()

# # # # # # _last_analysis: dict[str, DocumentAnalysisResult] = {}
# # # # # # _last_recommendation: dict[str, LawRecommendation] = {}
# # # # # # _last_complaint_draft: dict[str, ComplaintDraft] = {}


# # # # # # def get_chatbot() -> LegalChatbot:
# # # # # #     global _chatbot
# # # # # #     if _chatbot is None:
# # # # # #         _chatbot = LegalChatbot(get_vector_store())
# # # # # #     return _chatbot


# # # # # # def get_analyzer() -> DocumentAnalyzer:
# # # # # #     global _analyzer
# # # # # #     if _analyzer is None:
# # # # # #         _analyzer = DocumentAnalyzer()
# # # # # #     return _analyzer


# # # # # # def get_recommender() -> LawRecommender:
# # # # # #     global _recommender
# # # # # #     if _recommender is None:
# # # # # #         _recommender = LawRecommender(get_vector_store())
# # # # # #     return _recommender


# # # # # # # ─────────────────────────────────────────────────────────────────────────────
# # # # # # # Request / response schemas
# # # # # # # ─────────────────────────────────────────────────────────────────────────────

# # # # # # class ChatRequest(BaseModel):
# # # # # #     question: str
# # # # # #     session_id: str = "default"


# # # # # # class LawRecommendRequest(BaseModel):
# # # # # #     situation: str
# # # # # #     session_id: str = "default"


# # # # # # class ReportRequest(BaseModel):
# # # # # #     session_id: str = "default"
# # # # # #     document_name: str = "Uploaded Document"


# # # # # # class IncidentReportRequest(BaseModel):
# # # # # #     incident_type: str
# # # # # #     state: str
# # # # # #     city: str
# # # # # #     lat: float = None
# # # # # #     lng: float = None


# # # # # # class DraftComplaintRequest(BaseModel):
# # # # # #     session_id: str = "default"
# # # # # #     incident_type: str
# # # # # #     location: str = ""
# # # # # #     additional_details: dict = {}
# # # # # #     # If true, pull the recent conversation for this session in as context
# # # # # #     # so the draft reflects what the user already told the chatbot.
# # # # # #     use_conversation_context: bool = True


# # # # # # class GenerateComplaintPdfRequest(BaseModel):
# # # # # #     session_id: str = "default"
# # # # # #     complainant_name: str = "Complainant"


# # # # # # # ─────────────────────────────────────────────────────────────────────────────
# # # # # # # Existing routes (unchanged)
# # # # # # # ─────────────────────────────────────────────────────────────────────────────

# # # # # # @app.get("/api/health")
# # # # # # def health_check():
# # # # # #     store = get_vector_store()
# # # # # #     return {
# # # # # #         "status": "ok",
# # # # # #         "vector_store_loaded": store.index is not None,
# # # # # #         "chunks_indexed": len(store.metadata),
# # # # # #         "gemini_model": settings.gemini_model,
# # # # # #     }


# # # # # # @app.post("/api/chat")
# # # # # # def chat(request: ChatRequest):
# # # # # #     """
# # # # # #     Phase 1: Answer a legal question using RAG over the knowledge base,
# # # # # #     falling back to Gemini's general legal knowledge when the knowledge
# # # # # #     base has nothing relevant, and staying aware of the session's
# # # # # #     conversation history so follow-up questions keep their context.
# # # # # #     """
# # # # # #     if not request.question.strip():
# # # # # #         raise HTTPException(status_code=400, detail="Question must not be empty")
# # # # # #     try:
# # # # # #         result = get_chatbot().ask(request.question, session_id=request.session_id)
# # # # # #     except Exception as exc:
# # # # # #         logger.exception("Chat request failed")
# # # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # # # #     return {
# # # # # #         "answer": result.answer,
# # # # # #         "sources": result.sources,
# # # # # #         "confidence": result.confidence,
# # # # # #         "used_fallback": result.used_fallback,
# # # # # #         "complaint_intent": result.complaint_intent,
# # # # # #     }


# # # # # # @app.get("/api/chat/history/{session_id}")
# # # # # # def get_chat_history(session_id: str):
# # # # # #     """Return the rolling conversation memory for a session (debug / UI use)."""
# # # # # #     history = get_chatbot().memory.get(session_id)
# # # # # #     return {"session_id": session_id, "history": history}


# # # # # # @app.delete("/api/chat/history/{session_id}")
# # # # # # def clear_chat_history(session_id: str):
# # # # # #     """Reset a session's conversation memory (e.g. user starts a new topic)."""
# # # # # #     get_chatbot().memory.clear(session_id)
# # # # # #     return {"session_id": session_id, "cleared": True}


# # # # # # @app.post("/api/analyze-document")
# # # # # # async def analyze_document(session_id: str = "default", file: UploadFile = File(...)):
# # # # # #     """Phase 2 + 3: Upload a contract PDF and get clause-level analysis + risk score."""
# # # # # #     if not file.filename.lower().endswith(".pdf"):
# # # # # #         raise HTTPException(status_code=400, detail="Only PDF files are supported")
# # # # # #     try:
# # # # # #         file_bytes = await file.read()
# # # # # #         text = PDFReader.extract_text_from_bytes(file_bytes, filename=file.filename)
# # # # # #         if not text.strip():
# # # # # #             raise HTTPException(
# # # # # #                 status_code=422,
# # # # # #                 detail="No extractable text found in this PDF.",
# # # # # #             )
# # # # # #         result = get_analyzer().analyze(text)
# # # # # #         _last_analysis[session_id] = result
# # # # # #     except HTTPException:
# # # # # #         raise
# # # # # #     except Exception as exc:
# # # # # #         logger.exception("Document analysis failed")
# # # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # # # #     return {
# # # # # #         "document_type_guess": result.document_type_guess,
# # # # # #         "overall_summary": result.overall_summary,
# # # # # #         "risk_score": result.risk_score,
# # # # # #         "risk_level": result.risk_level,
# # # # # #         "missing_clauses": result.missing_clauses,
# # # # # #         "clauses": [asdict(c) for c in result.clauses],
# # # # # #     }


# # # # # # @app.post("/api/recommend-law")
# # # # # # def recommend_law(request: LawRecommendRequest):
# # # # # #     """Phase 4: Recommend applicable laws / remedies for a described situation."""
# # # # # #     if not request.situation.strip():
# # # # # #         raise HTTPException(status_code=400, detail="Situation must not be empty")
# # # # # #     try:
# # # # # #         result = get_recommender().recommend(request.situation)
# # # # # #         _last_recommendation[request.session_id] = result
# # # # # #     except Exception as exc:
# # # # # #         logger.exception("Law recommendation failed")
# # # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # # # #     return asdict(result)


# # # # # # @app.post("/api/generate-report")
# # # # # # def generate_report(request: ReportRequest):
# # # # # #     """Phase 5: Generate a downloadable PDF report from the last analysis."""
# # # # # #     analysis = _last_analysis.get(request.session_id)
# # # # # #     if analysis is None:
# # # # # #         raise HTTPException(
# # # # # #             status_code=404,
# # # # # #             detail="No document analysis found for this session. "
# # # # # #                    "Call /api/analyze-document first.",
# # # # # #         )
# # # # # #     recommendation = _last_recommendation.get(request.session_id)
# # # # # #     try:
# # # # # #         pdf_bytes = _report_generator.generate(
# # # # # #             analysis, recommendation, document_name=request.document_name
# # # # # #         )
# # # # # #     except Exception as exc:
# # # # # #         logger.exception("Report generation failed")
# # # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # # # #     return Response(
# # # # # #         content=pdf_bytes,
# # # # # #         media_type="application/pdf",
# # # # # #         headers={"Content-Disposition": 'attachment; filename="legal_report.pdf"'},
# # # # # #     )


# # # # # # # ─────────────────────────────────────────────────────────────────────────────
# # # # # # # Complaint drafting routes (new)
# # # # # # # ─────────────────────────────────────────────────────────────────────────────

# # # # # # @app.post("/api/draft-complaint")
# # # # # # def draft_complaint(request: DraftComplaintRequest):
# # # # # #     """
# # # # # #     Draft a formal complaint from the incident type/location/details given,
# # # # # #     optionally pulling in the session's chat history for extra context.
# # # # # #     Returns a JSON preview the frontend can show and let the user edit
# # # # # #     before generating the final PDF.
# # # # # #     """
# # # # # #     conversation_context = ""
# # # # # #     if request.use_conversation_context:
# # # # # #         conversation_context = get_chatbot().memory.as_prompt_block(request.session_id)

# # # # # #     try:
# # # # # #         draft = _complaint_generator.draft(
# # # # # #             incident_type=request.incident_type,
# # # # # #             location=request.location,
# # # # # #             additional_details=request.additional_details,
# # # # # #             conversation_context=conversation_context,
# # # # # #         )
# # # # # #         _last_complaint_draft[request.session_id] = draft
# # # # # #     except Exception as exc:
# # # # # #         logger.exception("Complaint drafting failed")
# # # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc

# # # # # #     return asdict(draft)


# # # # # # @app.post("/api/generate-complaint-pdf")
# # # # # # def generate_complaint_pdf(request: GenerateComplaintPdfRequest):
# # # # # #     """Render the last drafted complaint for this session as a downloadable PDF."""
# # # # # #     draft = _last_complaint_draft.get(request.session_id)
# # # # # #     if draft is None:
# # # # # #         raise HTTPException(
# # # # # #             status_code=404,
# # # # # #             detail="No complaint draft found for this session. "
# # # # # #                    "Call /api/draft-complaint first.",
# # # # # #         )
# # # # # #     try:
# # # # # #         pdf_bytes = _complaint_generator.render_pdf(draft, complainant_name=request.complainant_name)
# # # # # #     except Exception as exc:
# # # # # #         logger.exception("Complaint PDF generation failed")
# # # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # # # #     return Response(
# # # # # #         content=pdf_bytes,
# # # # # #         media_type="application/pdf",
# # # # # #         headers={"Content-Disposition": 'attachment; filename="complaint.pdf"'},
# # # # # #     )


# # # # # # # ─────────────────────────────────────────────────────────────────────────────
# # # # # # # SafeMap routes (unchanged)
# # # # # # # ─────────────────────────────────────────────────────────────────────────────

# # # # # # @app.get("/api/safemap/categories")
# # # # # # def safemap_categories():
# # # # # #     """Return available crime categories for the map filter."""
# # # # # #     return {
# # # # # #         "categories": [
# # # # # #             {"key": k, "label": v}
# # # # # #             for k, v in CRIME_CATEGORIES.items()
# # # # # #         ]
# # # # # #     }


# # # # # # @app.get("/api/safemap/geojson")
# # # # # # def safemap_geojson(
# # # # # #     category: str = "domestic_violence",
# # # # # #     year: int = 2023,
# # # # # #     db: Session = Depends(get_db),
# # # # # # ):
# # # # # #     """
# # # # # #     Return GeoJSON FeatureCollection with fused crime scores per state.
# # # # # #     category: domestic_violence | rape | kidnapping | dowry |
# # # # # #               assault | cybercrime | stalking | harassment
# # # # # #     year:     2019 | 2020 | 2021 | 2022 | 2023
# # # # # #     """
# # # # # #     if category not in CRIME_CATEGORIES:
# # # # # #         raise HTTPException(
# # # # # #             status_code=400,
# # # # # #             detail=f"Invalid category. Choose from: {list(CRIME_CATEGORIES.keys())}",
# # # # # #         )
# # # # # #     geojson = build_safemap_geojson(category=category, year=year, db=db)
# # # # # #     return geojson


# # # # # # @app.get("/api/safemap/pins")
# # # # # # def safemap_pins(
# # # # # #     category: str = None,
# # # # # #     db: Session = Depends(get_db),
# # # # # # ):
# # # # # #     """Return visible community report pins."""
# # # # # #     pins = get_live_pins(db, category)
# # # # # #     return {"pins": pins, "total": len(pins)}


# # # # # # @app.post("/api/safemap/report")
# # # # # # def submit_incident_report(
# # # # # #     request: IncidentReportRequest,
# # # # # #     db: Session = Depends(get_db),
# # # # # # ):
# # # # # #     """
# # # # # #     Accept an anonymous incident report.
# # # # # #     k-anonymity enforced: report only visible on map when
# # # # # #     at least 2 reports of same type exist in same state within 24 hours.
# # # # # #     No PII stored — only type, state, city, and hour-rounded timestamp.
# # # # # #     """
# # # # # #     # Accept both category keys and full labels
# # # # # #     if request.incident_type in CRIME_CATEGORIES:
# # # # # #         incident_type = CRIME_CATEGORIES[request.incident_type]
# # # # # #     elif request.incident_type in CRIME_CATEGORIES.values():
# # # # # #         incident_type = request.incident_type
# # # # # #     else:
# # # # # #         raise HTTPException(
# # # # # #             status_code=400,
# # # # # #             detail=f"Unknown incident type: {request.incident_type}",
# # # # # #         )

# # # # # #     # Round timestamp to nearest hour for privacy
# # # # # #     now = datetime.utcnow()
# # # # # #     rounded_ts = now.replace(minute=0, second=0, microsecond=0)

# # # # # #     report = IncidentReport(
# # # # # #         incident_type=incident_type,
# # # # # #         state=request.state.strip(),
# # # # # #         city=request.city.strip(),
# # # # # #         lat=request.lat,
# # # # # #         lng=request.lng,
# # # # # #         timestamp=rounded_ts,
# # # # # #         is_visible=False,
# # # # # #     )
# # # # # #     db.add(report)
# # # # # #     db.commit()
# # # # # #     db.refresh(report)

# # # # # #     # k-anonymity check — mark visible if threshold met
# # # # # #     passes = check_k_anonymity(db, incident_type, request.state.strip())
# # # # # #     if passes:
# # # # # #         from sqlalchemy import text as sql_text
# # # # # #         db.execute(
# # # # # #             sql_text(
# # # # # #                 "UPDATE incident_reports SET is_visible = true "
# # # # # #                 "WHERE incident_type = :itype AND state = :state"
# # # # # #             ),
# # # # # #             {"itype": incident_type, "state": request.state.strip()},
# # # # # #         )
# # # # # #         db.commit()

# # # # # #     return {
# # # # # #         "stored": True,
# # # # # #         "visible_on_map": passes,
# # # # # #         "message": (
# # # # # #             "Your report has been recorded and will appear on the map."
# # # # # #             if passes
# # # # # #             else "Your report has been recorded anonymously. "
# # # # # #                  "It will appear on the map once enough reports exist in your area."
# # # # # #         ),
# # # # # #     }


# # # # # # if __name__ == "__main__":
# # # # # #     import uvicorn
# # # # # #     uvicorn.run("app:app", host=settings.host, port=settings.port, reload=True)




# # # # # """
# # # # # app.py
# # # # # ------
# # # # # FastAPI entry point. Wires together every backend module into HTTP
# # # # # endpoints consumed by the React frontend.

# # # # # Endpoints:
# # # # #   GET  /api/health                       - liveness check
# # # # #   POST /api/chat                         - Phase 1: RAG chatbot (now with
# # # # #                                             general-knowledge fallback,
# # # # #                                             per-session memory, and
# # # # #                                             complaint-intent detection)
# # # # #   GET  /api/chat/history/{session_id}    - view/clear a session's memory
# # # # #   DELETE /api/chat/history/{session_id}
# # # # #   POST /api/analyze-document             - Phase 2 + 3: upload PDF, get clause
# # # # #                                             analysis + risk score
# # # # #   POST /api/recommend-law                - Phase 4: law recommendation
# # # # #   POST /api/generate-report              - Phase 5: PDF report download
# # # # #   POST /api/draft-complaint              - draft a formal complaint (JSON preview)
# # # # #   POST /api/generate-complaint-pdf       - render the drafted complaint as PDF
# # # # #   GET  /api/safemap/geojson              - SafeMap: crime heatmap GeoJSON
# # # # #   GET  /api/safemap/pins                 - SafeMap: live community report pins
# # # # #   GET  /api/safemap/categories           - SafeMap: available crime categories
# # # # #   POST /api/safemap/report               - SafeMap: submit anonymous report

# # # # # Run with:
# # # # #     uvicorn app:app --reload --host 127.0.0.1 --port 8000
# # # # # """

# # # # # from dataclasses import asdict
# # # # # from datetime import datetime
# # # # # from typing import Optional

# # # # # from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
# # # # # from fastapi.middleware.cors import CORSMiddleware
# # # # # from fastapi.responses import Response
# # # # # from pydantic import BaseModel
# # # # # from sqlalchemy.orm import Session

# # # # # from analyzer import DocumentAnalyzer, DocumentAnalysisResult
# # # # # from chatbot import LegalChatbot
# # # # # from complaint_generator import ComplaintGenerator, ComplaintDraft
# # # # # from config import settings
# # # # # from law_recommender import LawRecommender, LawRecommendation
# # # # # from pdf_reader import PDFReader
# # # # # from rag import get_vector_store
# # # # # from report import ReportGenerator
# # # # # from safemap import (
# # # # #     init_db, get_db, build_safemap_geojson,
# # # # #     get_live_pins, check_k_anonymity,
# # # # #     CRIME_CATEGORIES, IncidentReport
# # # # # )
# # # # # from utils.logger import logger

# # # # # app = FastAPI(
# # # # #     title="Digital Lawyer API",
# # # # #     description="RAG-powered AI Legal Assistant backend",
# # # # #     version="1.0.0",
# # # # # )

# # # # # # Initialise SafeMap database tables on startup
# # # # # init_db()

# # # # # # Allow the local Vite dev server to call this API.
# # # # # app.add_middleware(
# # # # #     CORSMiddleware,
# # # # #     allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
# # # # #     allow_credentials=True,
# # # # #     allow_methods=["*"],
# # # # #     allow_headers=["*"],
# # # # # )

# # # # # # Lazily-initialized singletons
# # # # # _vector_store = None
# # # # # _chatbot: Optional[LegalChatbot] = None
# # # # # _analyzer: Optional[DocumentAnalyzer] = None
# # # # # _recommender: Optional[LawRecommender] = None
# # # # # _report_generator = ReportGenerator()
# # # # # _complaint_generator = ComplaintGenerator()

# # # # # _last_analysis: dict[str, DocumentAnalysisResult] = {}
# # # # # _last_recommendation: dict[str, LawRecommendation] = {}
# # # # # _last_complaint_draft: dict[str, ComplaintDraft] = {}


# # # # # def get_chatbot() -> LegalChatbot:
# # # # #     global _chatbot
# # # # #     if _chatbot is None:
# # # # #         _chatbot = LegalChatbot(get_vector_store())
# # # # #     return _chatbot


# # # # # def get_analyzer() -> DocumentAnalyzer:
# # # # #     global _analyzer
# # # # #     if _analyzer is None:
# # # # #         _analyzer = DocumentAnalyzer()
# # # # #     return _analyzer


# # # # # def get_recommender() -> LawRecommender:
# # # # #     global _recommender
# # # # #     if _recommender is None:
# # # # #         _recommender = LawRecommender(get_vector_store())
# # # # #     return _recommender


# # # # # # ─────────────────────────────────────────────────────────────────────────────
# # # # # # Request / response schemas
# # # # # # ─────────────────────────────────────────────────────────────────────────────

# # # # # class ChatRequest(BaseModel):
# # # # #     question: str
# # # # #     session_id: str = "default"


# # # # # class LawRecommendRequest(BaseModel):
# # # # #     situation: str
# # # # #     session_id: str = "default"


# # # # # class ReportRequest(BaseModel):
# # # # #     session_id: str = "default"
# # # # #     document_name: str = "Uploaded Document"


# # # # # class IncidentReportRequest(BaseModel):
# # # # #     incident_type: str
# # # # #     state: str
# # # # #     city: str
# # # # #     lat: float = None
# # # # #     lng: float = None


# # # # # class DraftComplaintRequest(BaseModel):
# # # # #     session_id: str = "default"
# # # # #     incident_type: str
# # # # #     location: str = ""
# # # # #     additional_details: dict = {}
# # # # #     # If true, pull the recent conversation for this session in as context
# # # # #     # so the draft reflects what the user already told the chatbot.
# # # # #     use_conversation_context: bool = True


# # # # # class GenerateComplaintPdfRequest(BaseModel):
# # # # #     session_id: str = "default"
# # # # #     complainant_name: str = "Complainant"


# # # # # # ─────────────────────────────────────────────────────────────────────────────
# # # # # # Existing routes (unchanged)
# # # # # # ─────────────────────────────────────────────────────────────────────────────

# # # # # @app.get("/api/health")
# # # # # def health_check():
# # # # #     store = get_vector_store()
# # # # #     return {
# # # # #         "status": "ok",
# # # # #         "vector_store_loaded": store.index is not None,
# # # # #         "chunks_indexed": len(store.metadata),
# # # # #         "gemini_model": settings.gemini_model,
# # # # #     }


# # # # # @app.post("/api/chat")
# # # # # def chat(request: ChatRequest):
# # # # #     """
# # # # #     Phase 1: Answer a legal question using RAG over the knowledge base,
# # # # #     falling back to Gemini's general legal knowledge when the knowledge
# # # # #     base has nothing relevant, and staying aware of the session's
# # # # #     conversation history so follow-up questions keep their context.

# # # # #     If the conversation has reached the point where the user confirms
# # # # #     they want a complaint generated (e.g. "generate it", "draft it"),
# # # # #     this also auto-drafts the complaint from the conversation so far and
# # # # #     returns a `complaint_draft` block - the frontend just needs to offer
# # # # #     a "Download PDF" button that calls /api/generate-complaint-pdf with
# # # # #     the same session_id, no separate form required.
# # # # #     """
# # # # #     if not request.question.strip():
# # # # #         raise HTTPException(status_code=400, detail="Question must not be empty")
# # # # #     try:
# # # # #         result = get_chatbot().ask(request.question, session_id=request.session_id)
# # # # #     except Exception as exc:
# # # # #         logger.exception("Chat request failed")
# # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc

# # # # #     response = {
# # # # #         "answer": result.answer,
# # # # #         "sources": result.sources,
# # # # #         "confidence": result.confidence,
# # # # #         "used_fallback": result.used_fallback,
# # # # #         "complaint_intent": result.complaint_intent,
# # # # #         "complaint_ready": result.complaint_ready,
# # # # #         "complaint_draft": None,
# # # # #     }

# # # # #     if result.complaint_ready:
# # # # #         try:
# # # # #             conversation_context = get_chatbot().memory.as_prompt_block(request.session_id)
# # # # #             draft = _complaint_generator.draft(
# # # # #                 incident_type="",  # inferred from conversation_context
# # # # #                 location="",
# # # # #                 additional_details={},
# # # # #                 conversation_context=conversation_context,
# # # # #             )
# # # # #             _last_complaint_draft[request.session_id] = draft
# # # # #             response["complaint_draft"] = asdict(draft)
# # # # #         except Exception:
# # # # #             # Don't fail the whole chat turn just because auto-drafting
# # # # #             # failed - the user still gets their chat answer and can retry
# # # # #             # via /api/draft-complaint directly.
# # # # #             logger.exception("Auto-drafting complaint from chat failed")

# # # # #     return response


# # # # # @app.get("/api/chat/history/{session_id}")
# # # # # def get_chat_history(session_id: str):
# # # # #     """Return the rolling conversation memory for a session (debug / UI use)."""
# # # # #     history = get_chatbot().memory.get(session_id)
# # # # #     return {"session_id": session_id, "history": history}


# # # # # @app.delete("/api/chat/history/{session_id}")
# # # # # def clear_chat_history(session_id: str):
# # # # #     """Reset a session's conversation memory (e.g. user starts a new topic)."""
# # # # #     get_chatbot().memory.clear(session_id)
# # # # #     return {"session_id": session_id, "cleared": True}


# # # # # @app.post("/api/analyze-document")
# # # # # async def analyze_document(session_id: str = "default", file: UploadFile = File(...)):
# # # # #     """Phase 2 + 3: Upload a contract PDF and get clause-level analysis + risk score."""
# # # # #     if not file.filename.lower().endswith(".pdf"):
# # # # #         raise HTTPException(status_code=400, detail="Only PDF files are supported")
# # # # #     try:
# # # # #         file_bytes = await file.read()
# # # # #         text = PDFReader.extract_text_from_bytes(file_bytes, filename=file.filename)
# # # # #         if not text.strip():
# # # # #             raise HTTPException(
# # # # #                 status_code=422,
# # # # #                 detail="No extractable text found in this PDF.",
# # # # #             )
# # # # #         result = get_analyzer().analyze(text)
# # # # #         _last_analysis[session_id] = result
# # # # #     except HTTPException:
# # # # #         raise
# # # # #     except Exception as exc:
# # # # #         logger.exception("Document analysis failed")
# # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # # #     return {
# # # # #         "document_type_guess": result.document_type_guess,
# # # # #         "overall_summary": result.overall_summary,
# # # # #         "risk_score": result.risk_score,
# # # # #         "risk_level": result.risk_level,
# # # # #         "missing_clauses": result.missing_clauses,
# # # # #         "clauses": [asdict(c) for c in result.clauses],
# # # # #     }


# # # # # @app.post("/api/recommend-law")
# # # # # def recommend_law(request: LawRecommendRequest):
# # # # #     """Phase 4: Recommend applicable laws / remedies for a described situation."""
# # # # #     if not request.situation.strip():
# # # # #         raise HTTPException(status_code=400, detail="Situation must not be empty")
# # # # #     try:
# # # # #         result = get_recommender().recommend(request.situation)
# # # # #         _last_recommendation[request.session_id] = result
# # # # #     except Exception as exc:
# # # # #         logger.exception("Law recommendation failed")
# # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # # #     return asdict(result)


# # # # # @app.post("/api/generate-report")
# # # # # def generate_report(request: ReportRequest):
# # # # #     """Phase 5: Generate a downloadable PDF report from the last analysis."""
# # # # #     analysis = _last_analysis.get(request.session_id)
# # # # #     if analysis is None:
# # # # #         raise HTTPException(
# # # # #             status_code=404,
# # # # #             detail="No document analysis found for this session. "
# # # # #                    "Call /api/analyze-document first.",
# # # # #         )
# # # # #     recommendation = _last_recommendation.get(request.session_id)
# # # # #     try:
# # # # #         pdf_bytes = _report_generator.generate(
# # # # #             analysis, recommendation, document_name=request.document_name
# # # # #         )
# # # # #     except Exception as exc:
# # # # #         logger.exception("Report generation failed")
# # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # # #     return Response(
# # # # #         content=pdf_bytes,
# # # # #         media_type="application/pdf",
# # # # #         headers={"Content-Disposition": 'attachment; filename="legal_report.pdf"'},
# # # # #     )


# # # # # # ─────────────────────────────────────────────────────────────────────────────
# # # # # # Complaint drafting routes (new)
# # # # # # ─────────────────────────────────────────────────────────────────────────────

# # # # # @app.post("/api/draft-complaint")
# # # # # def draft_complaint(request: DraftComplaintRequest):
# # # # #     """
# # # # #     Draft a formal complaint from the incident type/location/details given,
# # # # #     optionally pulling in the session's chat history for extra context.
# # # # #     Returns a JSON preview the frontend can show and let the user edit
# # # # #     before generating the final PDF.
# # # # #     """
# # # # #     conversation_context = ""
# # # # #     if request.use_conversation_context:
# # # # #         conversation_context = get_chatbot().memory.as_prompt_block(request.session_id)

# # # # #     try:
# # # # #         draft = _complaint_generator.draft(
# # # # #             incident_type=request.incident_type,
# # # # #             location=request.location,
# # # # #             additional_details=request.additional_details,
# # # # #             conversation_context=conversation_context,
# # # # #         )
# # # # #         _last_complaint_draft[request.session_id] = draft
# # # # #     except Exception as exc:
# # # # #         logger.exception("Complaint drafting failed")
# # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc

# # # # #     return asdict(draft)


# # # # # @app.post("/api/generate-complaint-pdf")
# # # # # def generate_complaint_pdf(request: GenerateComplaintPdfRequest):
# # # # #     """Render the last drafted complaint for this session as a downloadable PDF."""
# # # # #     draft = _last_complaint_draft.get(request.session_id)
# # # # #     if draft is None:
# # # # #         raise HTTPException(
# # # # #             status_code=404,
# # # # #             detail="No complaint draft found for this session. "
# # # # #                    "Call /api/draft-complaint first.",
# # # # #         )
# # # # #     try:
# # # # #         pdf_bytes = _complaint_generator.render_pdf(draft, complainant_name=request.complainant_name)
# # # # #     except Exception as exc:
# # # # #         logger.exception("Complaint PDF generation failed")
# # # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # # #     return Response(
# # # # #         content=pdf_bytes,
# # # # #         media_type="application/pdf",
# # # # #         headers={"Content-Disposition": 'attachment; filename="complaint.pdf"'},
# # # # #     )


# # # # # # ─────────────────────────────────────────────────────────────────────────────
# # # # # # SafeMap routes (unchanged)
# # # # # # ─────────────────────────────────────────────────────────────────────────────

# # # # # @app.get("/api/safemap/categories")
# # # # # def safemap_categories():
# # # # #     """Return available crime categories for the map filter."""
# # # # #     return {
# # # # #         "categories": [
# # # # #             {"key": k, "label": v}
# # # # #             for k, v in CRIME_CATEGORIES.items()
# # # # #         ]
# # # # #     }


# # # # # @app.get("/api/safemap/geojson")
# # # # # def safemap_geojson(
# # # # #     category: str = "domestic_violence",
# # # # #     year: int = 2023,
# # # # #     db: Session = Depends(get_db),
# # # # # ):
# # # # #     """
# # # # #     Return GeoJSON FeatureCollection with fused crime scores per state.
# # # # #     category: domestic_violence | rape | kidnapping | dowry |
# # # # #               assault | cybercrime | stalking | harassment
# # # # #     year:     2019 | 2020 | 2021 | 2022 | 2023
# # # # #     """
# # # # #     if category not in CRIME_CATEGORIES:
# # # # #         raise HTTPException(
# # # # #             status_code=400,
# # # # #             detail=f"Invalid category. Choose from: {list(CRIME_CATEGORIES.keys())}",
# # # # #         )
# # # # #     geojson = build_safemap_geojson(category=category, year=year, db=db)
# # # # #     return geojson


# # # # # @app.get("/api/safemap/pins")
# # # # # def safemap_pins(
# # # # #     category: str = None,
# # # # #     db: Session = Depends(get_db),
# # # # # ):
# # # # #     """Return visible community report pins."""
# # # # #     pins = get_live_pins(db, category)
# # # # #     return {"pins": pins, "total": len(pins)}


# # # # # @app.post("/api/safemap/report")
# # # # # def submit_incident_report(
# # # # #     request: IncidentReportRequest,
# # # # #     db: Session = Depends(get_db),
# # # # # ):
# # # # #     """
# # # # #     Accept an anonymous incident report.
# # # # #     k-anonymity enforced: report only visible on map when
# # # # #     at least 2 reports of same type exist in same state within 24 hours.
# # # # #     No PII stored — only type, state, city, and hour-rounded timestamp.
# # # # #     """
# # # # #     # Accept both category keys and full labels
# # # # #     if request.incident_type in CRIME_CATEGORIES:
# # # # #         incident_type = CRIME_CATEGORIES[request.incident_type]
# # # # #     elif request.incident_type in CRIME_CATEGORIES.values():
# # # # #         incident_type = request.incident_type
# # # # #     else:
# # # # #         raise HTTPException(
# # # # #             status_code=400,
# # # # #             detail=f"Unknown incident type: {request.incident_type}",
# # # # #         )

# # # # #     # Round timestamp to nearest hour for privacy
# # # # #     now = datetime.utcnow()
# # # # #     rounded_ts = now.replace(minute=0, second=0, microsecond=0)

# # # # #     report = IncidentReport(
# # # # #         incident_type=incident_type,
# # # # #         state=request.state.strip(),
# # # # #         city=request.city.strip(),
# # # # #         lat=request.lat,
# # # # #         lng=request.lng,
# # # # #         timestamp=rounded_ts,
# # # # #         is_visible=False,
# # # # #     )
# # # # #     db.add(report)
# # # # #     db.commit()
# # # # #     db.refresh(report)

# # # # #     # k-anonymity check — mark visible if threshold met
# # # # #     passes = check_k_anonymity(db, incident_type, request.state.strip())
# # # # #     if passes:
# # # # #         from sqlalchemy import text as sql_text
# # # # #         db.execute(
# # # # #             sql_text(
# # # # #                 "UPDATE incident_reports SET is_visible = true "
# # # # #                 "WHERE incident_type = :itype AND state = :state"
# # # # #             ),
# # # # #             {"itype": incident_type, "state": request.state.strip()},
# # # # #         )
# # # # #         db.commit()

# # # # #     return {
# # # # #         "stored": True,
# # # # #         "visible_on_map": passes,
# # # # #         "message": (
# # # # #             "Your report has been recorded and will appear on the map."
# # # # #             if passes
# # # # #             else "Your report has been recorded anonymously. "
# # # # #                  "It will appear on the map once enough reports exist in your area."
# # # # #         ),
# # # # #     }


# # # # # if __name__ == "__main__":
# # # # #     import uvicorn
# # # # #     uvicorn.run("app:app", host=settings.host, port=settings.port, reload=True)



# # # # """
# # # # app.py
# # # # ------
# # # # FastAPI entry point. Wires together every backend module into HTTP
# # # # endpoints consumed by the React frontend.

# # # # Endpoints:
# # # #   GET  /api/health                       - liveness check
# # # #   POST /api/chat                         - Phase 1: RAG chatbot (now with
# # # #                                             general-knowledge fallback,
# # # #                                             per-session memory, and
# # # #                                             complaint-intent detection)
# # # #   GET  /api/chat/history/{session_id}    - view/clear a session's memory
# # # #   DELETE /api/chat/history/{session_id}
# # # #   POST /api/analyze-document             - Phase 2 + 3: upload PDF, get clause
# # # #                                             analysis + risk score
# # # #   POST /api/recommend-law                - Phase 4: law recommendation
# # # #   POST /api/generate-report              - Phase 5: PDF report download
# # # #   POST /api/draft-complaint              - draft a formal complaint (JSON preview)
# # # #   POST /api/generate-complaint-pdf       - render the drafted complaint as PDF
# # # #   GET  /api/safemap/geojson              - SafeMap: crime heatmap GeoJSON
# # # #   GET  /api/safemap/pins                 - SafeMap: live community report pins
# # # #   GET  /api/safemap/categories           - SafeMap: available crime categories
# # # #   POST /api/safemap/report               - SafeMap: submit anonymous report

# # # # Run with:
# # # #     uvicorn app:app --reload --host 127.0.0.1 --port 8000
# # # # """

# # # # from dataclasses import asdict
# # # # from datetime import datetime
# # # # from typing import Optional

# # # # from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
# # # # from fastapi.middleware.cors import CORSMiddleware
# # # # from fastapi.responses import Response
# # # # from pydantic import BaseModel
# # # # from sqlalchemy.orm import Session

# # # # from analyzer import DocumentAnalyzer, DocumentAnalysisResult
# # # # from chatbot import LegalChatbot
# # # # from complaint_generator import ComplaintGenerator, ComplaintDraft
# # # # from config import settings
# # # # from law_recommender import LawRecommender, LawRecommendation
# # # # from pdf_reader import PDFReader
# # # # from rag import get_vector_store
# # # # from report import ReportGenerator
# # # # from safemap import (
# # # #     init_db, get_db, build_safemap_geojson,
# # # #     get_live_pins, check_k_anonymity,
# # # #     CRIME_CATEGORIES, IncidentReport
# # # # )
# # # # from utils.logger import logger

# # # # app = FastAPI(
# # # #     title="Digital Lawyer API",
# # # #     description="RAG-powered AI Legal Assistant backend",
# # # #     version="1.0.0",
# # # # )

# # # # # Initialise SafeMap database tables on startup
# # # # init_db()

# # # # # Allow the local Vite dev server to call this API.
# # # # app.add_middleware(
# # # #     CORSMiddleware,
# # # #     allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
# # # #     allow_credentials=True,
# # # #     allow_methods=["*"],
# # # #     allow_headers=["*"],
# # # # )

# # # # # Lazily-initialized singletons
# # # # _vector_store = None
# # # # _chatbot: Optional[LegalChatbot] = None
# # # # _analyzer: Optional[DocumentAnalyzer] = None
# # # # _recommender: Optional[LawRecommender] = None
# # # # _report_generator = ReportGenerator()
# # # # _complaint_generator = ComplaintGenerator()

# # # # _last_analysis: dict[str, DocumentAnalysisResult] = {}
# # # # _last_recommendation: dict[str, LawRecommendation] = {}
# # # # _last_complaint_draft: dict[str, ComplaintDraft] = {}


# # # # def get_chatbot() -> LegalChatbot:
# # # #     global _chatbot
# # # #     if _chatbot is None:
# # # #         _chatbot = LegalChatbot(get_vector_store())
# # # #     return _chatbot


# # # # def get_analyzer() -> DocumentAnalyzer:
# # # #     global _analyzer
# # # #     if _analyzer is None:
# # # #         _analyzer = DocumentAnalyzer()
# # # #     return _analyzer


# # # # def get_recommender() -> LawRecommender:
# # # #     global _recommender
# # # #     if _recommender is None:
# # # #         _recommender = LawRecommender(get_vector_store())
# # # #     return _recommender


# # # # # ─────────────────────────────────────────────────────────────────────────────
# # # # # Request / response schemas
# # # # # ─────────────────────────────────────────────────────────────────────────────

# # # # class ChatRequest(BaseModel):
# # # #     question: str
# # # #     session_id: str = "default"


# # # # class LawRecommendRequest(BaseModel):
# # # #     situation: str
# # # #     session_id: str = "default"


# # # # class ReportRequest(BaseModel):
# # # #     session_id: str = "default"
# # # #     document_name: str = "Uploaded Document"


# # # # class IncidentReportRequest(BaseModel):
# # # #     incident_type: str
# # # #     state: str
# # # #     city: str
# # # #     lat: float = None
# # # #     lng: float = None


# # # # class DraftComplaintRequest(BaseModel):
# # # #     session_id: str = "default"
# # # #     incident_type: str
# # # #     location: str = ""
# # # #     additional_details: dict = {}
# # # #     # If true, pull the recent conversation for this session in as context
# # # #     # so the draft reflects what the user already told the chatbot.
# # # #     use_conversation_context: bool = True


# # # # class GenerateComplaintPdfRequest(BaseModel):
# # # #     session_id: str = "default"
# # # #     complainant_name: str = "Complainant"


# # # # # ─────────────────────────────────────────────────────────────────────────────
# # # # # Existing routes (unchanged)
# # # # # ─────────────────────────────────────────────────────────────────────────────

# # # # @app.get("/api/health")
# # # # def health_check():
# # # #     store = get_vector_store()
# # # #     return {
# # # #         "status": "ok",
# # # #         "vector_store_loaded": store.index is not None,
# # # #         "chunks_indexed": len(store.metadata),
# # # #         "gemini_model": settings.gemini_model,
# # # #     }


# # # # @app.post("/api/chat")
# # # # def chat(request: ChatRequest):
# # # #     """
# # # #     Phase 1: Answer a legal question using RAG over the knowledge base,
# # # #     falling back to Gemini's general legal knowledge when the knowledge
# # # #     base has nothing relevant, and staying aware of the session's
# # # #     conversation history so follow-up questions keep their context.

# # # #     If the conversation has reached the point where the user confirms
# # # #     they want a complaint generated (e.g. "generate it", "draft it"),
# # # #     this also auto-drafts the complaint from the conversation so far and
# # # #     returns a `complaint_draft` block - the frontend just needs to offer
# # # #     a "Download PDF" button that calls /api/generate-complaint-pdf with
# # # #     the same session_id, no separate form required.
# # # #     """
# # # #     if not request.question.strip():
# # # #         raise HTTPException(status_code=400, detail="Question must not be empty")
# # # #     try:
# # # #         result = get_chatbot().ask(request.question, session_id=request.session_id)
# # # #     except Exception as exc:
# # # #         logger.exception("Chat request failed")
# # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc

# # # #     response = {
# # # #         "answer": result.answer,
# # # #         "sources": result.sources,
# # # #         "confidence": result.confidence,
# # # #         "used_fallback": result.used_fallback,
# # # #         "complaint_intent": result.complaint_intent,
# # # #         "complaint_ready": result.complaint_ready,
# # # #         "complaint_draft": None,
# # # #     }

# # # #     if result.complaint_ready:
# # # #         try:
# # # #             conversation_context = get_chatbot().memory.as_prompt_block(request.session_id)
# # # #             draft = _complaint_generator.draft(
# # # #                 incident_type="",  # inferred from conversation_context
# # # #                 location="",
# # # #                 additional_details={},
# # # #                 conversation_context=conversation_context,
# # # #             )
# # # #             _last_complaint_draft[request.session_id] = draft
# # # #             response["complaint_draft"] = asdict(draft)
# # # #             # Deterministic, always-correct note appended after the model's
# # # #             # own text - don't rely on the model to get this exactly right.
# # # #             download_url = f"/api/generate-complaint-pdf?session_id={request.session_id}"
# # # #             response["answer"] += (
# # # #                 f"\n\nYour complaint draft is ready. Download the PDF here: {download_url}"
# # # #             )
# # # #             response["complaint_pdf_url"] = download_url
# # # #         except Exception:
# # # #             # Don't fail the whole chat turn just because auto-drafting
# # # #             # failed - the user still gets their chat answer and can retry
# # # #             # via /api/draft-complaint directly.
# # # #             logger.exception("Auto-drafting complaint from chat failed")

# # # #     return response


# # # # @app.get("/api/chat/history/{session_id}")
# # # # def get_chat_history(session_id: str):
# # # #     """Return the rolling conversation memory for a session (debug / UI use)."""
# # # #     history = get_chatbot().memory.get(session_id)
# # # #     return {"session_id": session_id, "history": history}


# # # # @app.delete("/api/chat/history/{session_id}")
# # # # def clear_chat_history(session_id: str):
# # # #     """Reset a session's conversation memory (e.g. user starts a new topic)."""
# # # #     get_chatbot().memory.clear(session_id)
# # # #     return {"session_id": session_id, "cleared": True}


# # # # @app.post("/api/analyze-document")
# # # # async def analyze_document(session_id: str = "default", file: UploadFile = File(...)):
# # # #     """Phase 2 + 3: Upload a contract PDF and get clause-level analysis + risk score."""
# # # #     if not file.filename.lower().endswith(".pdf"):
# # # #         raise HTTPException(status_code=400, detail="Only PDF files are supported")
# # # #     try:
# # # #         file_bytes = await file.read()
# # # #         text = PDFReader.extract_text_from_bytes(file_bytes, filename=file.filename)
# # # #         if not text.strip():
# # # #             raise HTTPException(
# # # #                 status_code=422,
# # # #                 detail="No extractable text found in this PDF.",
# # # #             )
# # # #         result = get_analyzer().analyze(text)
# # # #         _last_analysis[session_id] = result
# # # #     except HTTPException:
# # # #         raise
# # # #     except Exception as exc:
# # # #         logger.exception("Document analysis failed")
# # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # #     return {
# # # #         "document_type_guess": result.document_type_guess,
# # # #         "overall_summary": result.overall_summary,
# # # #         "risk_score": result.risk_score,
# # # #         "risk_level": result.risk_level,
# # # #         "missing_clauses": result.missing_clauses,
# # # #         "clauses": [asdict(c) for c in result.clauses],
# # # #     }


# # # # @app.post("/api/recommend-law")
# # # # def recommend_law(request: LawRecommendRequest):
# # # #     """Phase 4: Recommend applicable laws / remedies for a described situation."""
# # # #     if not request.situation.strip():
# # # #         raise HTTPException(status_code=400, detail="Situation must not be empty")
# # # #     try:
# # # #         result = get_recommender().recommend(request.situation)
# # # #         _last_recommendation[request.session_id] = result
# # # #     except Exception as exc:
# # # #         logger.exception("Law recommendation failed")
# # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # #     return asdict(result)


# # # # @app.post("/api/generate-report")
# # # # def generate_report(request: ReportRequest):
# # # #     """Phase 5: Generate a downloadable PDF report from the last analysis."""
# # # #     analysis = _last_analysis.get(request.session_id)
# # # #     if analysis is None:
# # # #         raise HTTPException(
# # # #             status_code=404,
# # # #             detail="No document analysis found for this session. "
# # # #                    "Call /api/analyze-document first.",
# # # #         )
# # # #     recommendation = _last_recommendation.get(request.session_id)
# # # #     try:
# # # #         pdf_bytes = _report_generator.generate(
# # # #             analysis, recommendation, document_name=request.document_name
# # # #         )
# # # #     except Exception as exc:
# # # #         logger.exception("Report generation failed")
# # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # #     return Response(
# # # #         content=pdf_bytes,
# # # #         media_type="application/pdf",
# # # #         headers={"Content-Disposition": 'attachment; filename="legal_report.pdf"'},
# # # #     )


# # # # # ─────────────────────────────────────────────────────────────────────────────
# # # # # Complaint drafting routes (new)
# # # # # ─────────────────────────────────────────────────────────────────────────────

# # # # @app.post("/api/draft-complaint")
# # # # def draft_complaint(request: DraftComplaintRequest):
# # # #     """
# # # #     Draft a formal complaint from the incident type/location/details given,
# # # #     optionally pulling in the session's chat history for extra context.
# # # #     Returns a JSON preview the frontend can show and let the user edit
# # # #     before generating the final PDF.
# # # #     """
# # # #     conversation_context = ""
# # # #     if request.use_conversation_context:
# # # #         conversation_context = get_chatbot().memory.as_prompt_block(request.session_id)

# # # #     try:
# # # #         draft = _complaint_generator.draft(
# # # #             incident_type=request.incident_type,
# # # #             location=request.location,
# # # #             additional_details=request.additional_details,
# # # #             conversation_context=conversation_context,
# # # #         )
# # # #         _last_complaint_draft[request.session_id] = draft
# # # #     except Exception as exc:
# # # #         logger.exception("Complaint drafting failed")
# # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc

# # # #     return asdict(draft)


# # # # @app.get("/api/generate-complaint-pdf")
# # # # def generate_complaint_pdf_get(session_id: str = "default", complainant_name: str = "Complainant"):
# # # #     """
# # # #     GET version of the same operation as the POST endpoint below - exists
# # # #     so the download link returned in /api/chat (and pasted into a browser
# # # #     or an <a href> tag) works directly, since POST endpoints can't be
# # # #     opened as a plain link.
# # # #     """
# # # #     return generate_complaint_pdf(
# # # #         GenerateComplaintPdfRequest(session_id=session_id, complainant_name=complainant_name)
# # # #     )


# # # # @app.post("/api/generate-complaint-pdf")
# # # # def generate_complaint_pdf(request: GenerateComplaintPdfRequest):
# # # #     """Render the last drafted complaint for this session as a downloadable PDF."""
# # # #     draft = _last_complaint_draft.get(request.session_id)
# # # #     if draft is None:
# # # #         raise HTTPException(
# # # #             status_code=404,
# # # #             detail="No complaint draft found for this session. "
# # # #                    "Call /api/draft-complaint first.",
# # # #         )
# # # #     try:
# # # #         pdf_bytes = _complaint_generator.render_pdf(draft, complainant_name=request.complainant_name)
# # # #     except Exception as exc:
# # # #         logger.exception("Complaint PDF generation failed")
# # # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # # #     return Response(
# # # #         content=pdf_bytes,
# # # #         media_type="application/pdf",
# # # #         headers={"Content-Disposition": 'attachment; filename="complaint.pdf"'},
# # # #     )


# # # # # ─────────────────────────────────────────────────────────────────────────────
# # # # # SafeMap routes (unchanged)
# # # # # ─────────────────────────────────────────────────────────────────────────────

# # # # @app.get("/api/safemap/categories")
# # # # def safemap_categories():
# # # #     """Return available crime categories for the map filter."""
# # # #     return {
# # # #         "categories": [
# # # #             {"key": k, "label": v}
# # # #             for k, v in CRIME_CATEGORIES.items()
# # # #         ]
# # # #     }


# # # # @app.get("/api/safemap/geojson")
# # # # def safemap_geojson(
# # # #     category: str = "domestic_violence",
# # # #     year: int = 2023,
# # # #     db: Session = Depends(get_db),
# # # # ):
# # # #     """
# # # #     Return GeoJSON FeatureCollection with fused crime scores per state.
# # # #     category: domestic_violence | rape | kidnapping | dowry |
# # # #               assault | cybercrime | stalking | harassment
# # # #     year:     2019 | 2020 | 2021 | 2022 | 2023
# # # #     """
# # # #     if category not in CRIME_CATEGORIES:
# # # #         raise HTTPException(
# # # #             status_code=400,
# # # #             detail=f"Invalid category. Choose from: {list(CRIME_CATEGORIES.keys())}",
# # # #         )
# # # #     geojson = build_safemap_geojson(category=category, year=year, db=db)
# # # #     return geojson


# # # # @app.get("/api/safemap/pins")
# # # # def safemap_pins(
# # # #     category: str = None,
# # # #     db: Session = Depends(get_db),
# # # # ):
# # # #     """Return visible community report pins."""
# # # #     pins = get_live_pins(db, category)
# # # #     return {"pins": pins, "total": len(pins)}


# # # # @app.post("/api/safemap/report")
# # # # def submit_incident_report(
# # # #     request: IncidentReportRequest,
# # # #     db: Session = Depends(get_db),
# # # # ):
# # # #     """
# # # #     Accept an anonymous incident report.
# # # #     k-anonymity enforced: report only visible on map when
# # # #     at least 2 reports of same type exist in same state within 24 hours.
# # # #     No PII stored — only type, state, city, and hour-rounded timestamp.
# # # #     """
# # # #     # Accept both category keys and full labels
# # # #     if request.incident_type in CRIME_CATEGORIES:
# # # #         incident_type = CRIME_CATEGORIES[request.incident_type]
# # # #     elif request.incident_type in CRIME_CATEGORIES.values():
# # # #         incident_type = request.incident_type
# # # #     else:
# # # #         raise HTTPException(
# # # #             status_code=400,
# # # #             detail=f"Unknown incident type: {request.incident_type}",
# # # #         )

# # # #     # Round timestamp to nearest hour for privacy
# # # #     now = datetime.utcnow()
# # # #     rounded_ts = now.replace(minute=0, second=0, microsecond=0)

# # # #     report = IncidentReport(
# # # #         incident_type=incident_type,
# # # #         state=request.state.strip(),
# # # #         city=request.city.strip(),
# # # #         lat=request.lat,
# # # #         lng=request.lng,
# # # #         timestamp=rounded_ts,
# # # #         is_visible=False,
# # # #     )
# # # #     db.add(report)
# # # #     db.commit()
# # # #     db.refresh(report)

# # # #     # k-anonymity check — mark visible if threshold met
# # # #     passes = check_k_anonymity(db, incident_type, request.state.strip())
# # # #     if passes:
# # # #         from sqlalchemy import text as sql_text
# # # #         db.execute(
# # # #             sql_text(
# # # #                 "UPDATE incident_reports SET is_visible = true "
# # # #                 "WHERE incident_type = :itype AND state = :state"
# # # #             ),
# # # #             {"itype": incident_type, "state": request.state.strip()},
# # # #         )
# # # #         db.commit()

# # # #     return {
# # # #         "stored": True,
# # # #         "visible_on_map": passes,
# # # #         "message": (
# # # #             "Your report has been recorded and will appear on the map."
# # # #             if passes
# # # #             else "Your report has been recorded anonymously. "
# # # #                  "It will appear on the map once enough reports exist in your area."
# # # #         ),
# # # #     }


# # # # if __name__ == "__main__":
# # # #     import uvicorn
# # # #     uvicorn.run("app:app", host=settings.host, port=settings.port, reload=True)



# # # """
# # # app.py
# # # ------
# # # FastAPI entry point. Wires together every backend module into HTTP
# # # endpoints consumed by the React frontend.

# # # Endpoints:
# # #   GET  /api/health                       - liveness check
# # #   POST /api/chat                         - Phase 1: RAG chatbot (now with
# # #                                             general-knowledge fallback,
# # #                                             per-session memory, and
# # #                                             complaint-intent detection)
# # #   GET  /api/chat/history/{session_id}    - view/clear a session's memory
# # #   DELETE /api/chat/history/{session_id}
# # #   POST /api/analyze-document             - Phase 2 + 3: upload PDF, get clause
# # #                                             analysis + risk score
# # #   POST /api/recommend-law                - Phase 4: law recommendation
# # #   POST /api/generate-report              - Phase 5: PDF report download
# # #   POST /api/draft-complaint              - draft a formal complaint (JSON preview)
# # #   POST /api/generate-complaint-pdf       - render the drafted complaint as PDF
# # #   GET  /api/safemap/geojson              - SafeMap: crime heatmap GeoJSON
# # #   GET  /api/safemap/pins                 - SafeMap: live community report pins
# # #   GET  /api/safemap/categories           - SafeMap: available crime categories
# # #   POST /api/safemap/report               - SafeMap: submit anonymous report

# # # Run with:
# # #     uvicorn app:app --reload --host 127.0.0.1 --port 8000
# # # """

# # # from dataclasses import asdict
# # # from datetime import datetime
# # # from typing import Optional

# # # from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
# # # from fastapi.middleware.cors import CORSMiddleware
# # # from fastapi.responses import Response
# # # from pydantic import BaseModel
# # # from sqlalchemy.orm import Session

# # # from analyzer import DocumentAnalyzer, DocumentAnalysisResult
# # # from chatbot import LegalChatbot
# # # from complaint_generator import ComplaintGenerator, ComplaintDraft
# # # from config import settings
# # # from law_recommender import LawRecommender, LawRecommendation
# # # from pdf_reader import PDFReader
# # # from rag import get_vector_store
# # # from report import ReportGenerator
# # # from safemap import (
# # #     init_db, get_db, build_safemap_geojson,
# # #     get_live_pins, check_k_anonymity,
# # #     CRIME_CATEGORIES, IncidentReport
# # # )
# # # from utils.logger import logger
# # # from fastapi import FastAPI
# # # from news import router as news_router



# # # app = FastAPI(
# # #     title="Digital Lawyer API",
# # #     description="RAG-powered AI Legal Assistant backend",
# # #     version="1.0.0",
# # # )
# # # app.include_router(news_router, prefix="/api")

# # # # Initialise SafeMap database tables on startup
# # # init_db()

# # # # Allow the local Vite dev server to call this API.
# # # app.add_middleware(
# # #     CORSMiddleware,
# # #     allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
# # #     allow_credentials=True,
# # #     allow_methods=["*"],
# # #     allow_headers=["*"],
# # # )

# # # # Lazily-initialized singletons
# # # _vector_store = None
# # # _chatbot: Optional[LegalChatbot] = None
# # # _analyzer: Optional[DocumentAnalyzer] = None
# # # _recommender: Optional[LawRecommender] = None
# # # _report_generator = ReportGenerator()
# # # _complaint_generator = ComplaintGenerator()

# # # _last_analysis: dict[str, DocumentAnalysisResult] = {}
# # # _last_recommendation: dict[str, LawRecommendation] = {}
# # # _last_complaint_draft: dict[str, ComplaintDraft] = {}


# # # def get_chatbot() -> LegalChatbot:
# # #     global _chatbot
# # #     if _chatbot is None:
# # #         _chatbot = LegalChatbot(get_vector_store())
# # #     return _chatbot


# # # def get_analyzer() -> DocumentAnalyzer:
# # #     global _analyzer
# # #     if _analyzer is None:
# # #         _analyzer = DocumentAnalyzer()
# # #     return _analyzer


# # # def get_recommender() -> LawRecommender:
# # #     global _recommender
# # #     if _recommender is None:
# # #         _recommender = LawRecommender(get_vector_store())
# # #     return _recommender


# # # # ─────────────────────────────────────────────────────────────────────────────
# # # # Request / response schemas
# # # # ─────────────────────────────────────────────────────────────────────────────

# # # class ChatRequest(BaseModel):
# # #     question: str
# # #     session_id: str = "default"


# # # class LawRecommendRequest(BaseModel):
# # #     situation: str
# # #     session_id: str = "default"


# # # class ReportRequest(BaseModel):
# # #     session_id: str = "default"
# # #     document_name: str = "Uploaded Document"


# # # class IncidentReportRequest(BaseModel):
# # #     incident_type: str
# # #     state: str
# # #     district: str = ""
# # #     city: str
# # #     lat: float = None
# # #     lng: float = None


# # # class DraftComplaintRequest(BaseModel):
# # #     session_id: str = "default"
# # #     incident_type: str
# # #     location: str = ""
# # #     additional_details: dict = {}
# # #     # If true, pull the recent conversation for this session in as context
# # #     # so the draft reflects what the user already told the chatbot.
# # #     use_conversation_context: bool = True


# # # class GenerateComplaintPdfRequest(BaseModel):
# # #     session_id: str = "default"
# # #     complainant_name: str = "Complainant"


# # # # ─────────────────────────────────────────────────────────────────────────────
# # # # Existing routes (unchanged)
# # # # ─────────────────────────────────────────────────────────────────────────────

# # # @app.get("/api/health")
# # # def health_check():
# # #     store = get_vector_store()
# # #     return {
# # #         "status": "ok",
# # #         "vector_store_loaded": store.index is not None,
# # #         "chunks_indexed": len(store.metadata),
# # #         "gemini_model": settings.gemini_model,
# # #     }


# # # @app.post("/api/chat")
# # # def chat(request: ChatRequest, http_request: Request):
# # #     """
# # #     Phase 1: Answer a legal question using RAG over the knowledge base,
# # #     falling back to Gemini's general legal knowledge when the knowledge
# # #     base has nothing relevant, and staying aware of the session's
# # #     conversation history so follow-up questions keep their context.

# # #     If the conversation has reached the point where the user confirms
# # #     they want a complaint generated (e.g. "generate it", "draft it"),
# # #     this also auto-drafts the complaint from the conversation so far and
# # #     returns a `complaint_draft` block - the frontend just needs to offer
# # #     a "Download PDF" button that calls /api/generate-complaint-pdf with
# # #     the same session_id, no separate form required.
# # #     """
# # #     if not request.question.strip():
# # #         raise HTTPException(status_code=400, detail="Question must not be empty")
# # #     try:
# # #         result = get_chatbot().ask(request.question, session_id=request.session_id)
# # #     except Exception as exc:
# # #         logger.exception("Chat request failed")
# # #         raise HTTPException(status_code=500, detail=str(exc)) from exc

# # #     response = {
# # #         "answer": result.answer,
# # #         "sources": result.sources,
# # #         "confidence": result.confidence,
# # #         "used_fallback": result.used_fallback,
# # #         "complaint_intent": result.complaint_intent,
# # #         "complaint_ready": result.complaint_ready,
# # #         "complaint_draft": None,
# # #     }

# # #     if result.complaint_ready:
# # #         try:
# # #             conversation_context = get_chatbot().memory.as_prompt_block(request.session_id)
# # #             draft = _complaint_generator.draft(
# # #                 incident_type="",  # inferred from conversation_context
# # #                 location="",
# # #                 additional_details={},
# # #                 conversation_context=conversation_context,
# # #             )
# # #             _last_complaint_draft[request.session_id] = draft
# # #             response["complaint_draft"] = asdict(draft)
# # #             # Build an ABSOLUTE url from the backend's own base URL (not a
# # #             # relative path), so it's correct regardless of which port the
# # #             # frontend dev server happens to be running on.
# # #             backend_base = str(http_request.base_url).rstrip("/")
# # #             download_url = f"{backend_base}/api/generate-complaint-pdf?session_id={request.session_id}"
# # #             # Keep the raw url out of the prose answer - the frontend
# # #             # should render complaint_pdf_url as an actual download
# # #             # button/card (see complaint_draft below), not as clickable
# # #             # text buried in a paragraph.
# # #             response["complaint_pdf_url"] = download_url
# # #         except Exception:
# # #             # Don't fail the whole chat turn just because auto-drafting
# # #             # failed - the user still gets their chat answer and can retry
# # #             # via /api/draft-complaint directly.
# # #             logger.exception("Auto-drafting complaint from chat failed")

# # #     return response


# # # @app.get("/api/chat/history/{session_id}")
# # # def get_chat_history(session_id: str):
# # #     """Return the rolling conversation memory for a session (debug / UI use)."""
# # #     history = get_chatbot().memory.get(session_id)
# # #     return {"session_id": session_id, "history": history}


# # # @app.delete("/api/chat/history/{session_id}")
# # # def clear_chat_history(session_id: str):
# # #     """Reset a session's conversation memory (e.g. user starts a new topic)."""
# # #     get_chatbot().memory.clear(session_id)
# # #     return {"session_id": session_id, "cleared": True}


# # # @app.post("/api/analyze-document")
# # # async def analyze_document(session_id: str = "default", file: UploadFile = File(...)):
# # #     """Phase 2 + 3: Upload a contract PDF and get clause-level analysis + risk score."""
# # #     if not file.filename.lower().endswith(".pdf"):
# # #         raise HTTPException(status_code=400, detail="Only PDF files are supported")
# # #     try:
# # #         file_bytes = await file.read()
# # #         text = PDFReader.extract_text_from_bytes(file_bytes, filename=file.filename)
# # #         if not text.strip():
# # #             raise HTTPException(
# # #                 status_code=422,
# # #                 detail="No extractable text found in this PDF.",
# # #             )
# # #         result = get_analyzer().analyze(text)
# # #         _last_analysis[session_id] = result
# # #     except HTTPException:
# # #         raise
# # #     except Exception as exc:
# # #         logger.exception("Document analysis failed")
# # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # #     return {
# # #         "document_type_guess": result.document_type_guess,
# # #         "overall_summary": result.overall_summary,
# # #         "risk_score": result.risk_score,
# # #         "risk_level": result.risk_level,
# # #         "missing_clauses": result.missing_clauses,
# # #         "clauses": [asdict(c) for c in result.clauses],
# # #     }


# # # @app.post("/api/recommend-law")
# # # def recommend_law(request: LawRecommendRequest):
# # #     """Phase 4: Recommend applicable laws / remedies for a described situation."""
# # #     if not request.situation.strip():
# # #         raise HTTPException(status_code=400, detail="Situation must not be empty")
# # #     try:
# # #         result = get_recommender().recommend(request.situation)
# # #         _last_recommendation[request.session_id] = result
# # #     except Exception as exc:
# # #         logger.exception("Law recommendation failed")
# # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # #     return asdict(result)


# # # @app.post("/api/generate-report")
# # # def generate_report(request: ReportRequest):
# # #     """Phase 5: Generate a downloadable PDF report from the last analysis."""
# # #     analysis = _last_analysis.get(request.session_id)
# # #     if analysis is None:
# # #         raise HTTPException(
# # #             status_code=404,
# # #             detail="No document analysis found for this session. "
# # #                    "Call /api/analyze-document first.",
# # #         )
# # #     recommendation = _last_recommendation.get(request.session_id)
# # #     try:
# # #         pdf_bytes = _report_generator.generate(
# # #             analysis, recommendation, document_name=request.document_name
# # #         )
# # #     except Exception as exc:
# # #         logger.exception("Report generation failed")
# # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # #     return Response(
# # #         content=pdf_bytes,
# # #         media_type="application/pdf",
# # #         headers={"Content-Disposition": 'attachment; filename="legal_report.pdf"'},
# # #     )


# # # # ─────────────────────────────────────────────────────────────────────────────
# # # # Complaint drafting routes (new)
# # # # ─────────────────────────────────────────────────────────────────────────────

# # # @app.post("/api/draft-complaint")
# # # def draft_complaint(request: DraftComplaintRequest):
# # #     """
# # #     Draft a formal complaint from the incident type/location/details given,
# # #     optionally pulling in the session's chat history for extra context.
# # #     Returns a JSON preview the frontend can show and let the user edit
# # #     before generating the final PDF.
# # #     """
# # #     conversation_context = ""
# # #     if request.use_conversation_context:
# # #         conversation_context = get_chatbot().memory.as_prompt_block(request.session_id)

# # #     try:
# # #         draft = _complaint_generator.draft(
# # #             incident_type=request.incident_type,
# # #             location=request.location,
# # #             additional_details=request.additional_details,
# # #             conversation_context=conversation_context,
# # #         )
# # #         _last_complaint_draft[request.session_id] = draft
# # #     except Exception as exc:
# # #         logger.exception("Complaint drafting failed")
# # #         raise HTTPException(status_code=500, detail=str(exc)) from exc

# # #     return asdict(draft)


# # # @app.get("/api/generate-complaint-pdf")
# # # def generate_complaint_pdf_get(session_id: str = "default", complainant_name: str = "Complainant"):
# # #     """
# # #     GET version of the same operation as the POST endpoint below - exists
# # #     so the download link returned in /api/chat (and pasted into a browser
# # #     or an <a href> tag) works directly, since POST endpoints can't be
# # #     opened as a plain link.
# # #     """
# # #     return generate_complaint_pdf(
# # #         GenerateComplaintPdfRequest(session_id=session_id, complainant_name=complainant_name)
# # #     )


# # # @app.post("/api/generate-complaint-pdf")
# # # def generate_complaint_pdf(request: GenerateComplaintPdfRequest):
# # #     """Render the last drafted complaint for this session as a downloadable PDF."""
# # #     draft = _last_complaint_draft.get(request.session_id)
# # #     if draft is None:
# # #         raise HTTPException(
# # #             status_code=404,
# # #             detail="No complaint draft found for this session. "
# # #                    "Call /api/draft-complaint first.",
# # #         )
# # #     try:
# # #         pdf_bytes = _complaint_generator.render_pdf(draft, complainant_name=request.complainant_name)
# # #     except Exception as exc:
# # #         logger.exception("Complaint PDF generation failed")
# # #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# # #     return Response(
# # #         content=pdf_bytes,
# # #         media_type="application/pdf",
# # #         headers={"Content-Disposition": 'attachment; filename="complaint.pdf"'},
# # #     )


# # # # ─────────────────────────────────────────────────────────────────────────────
# # # # SafeMap routes (unchanged)
# # # # ─────────────────────────────────────────────────────────────────────────────

# # # @app.get("/api/safemap/categories")
# # # def safemap_categories():
# # #     """Return available crime categories for the map filter."""
# # #     return {
# # #         "categories": [
# # #             {"key": k, "label": v}
# # #             for k, v in CRIME_CATEGORIES.items()
# # #         ]
# # #     }


# # # @app.get("/api/safemap/geojson")
# # # def safemap_geojson(
# # #     category: str = "domestic_violence",
# # #     year: int = 2023,
# # #     db: Session = Depends(get_db),
# # # ):
# # #     """
# # #     Return GeoJSON FeatureCollection with fused crime scores per state.
# # #     category: domestic_violence | rape | kidnapping | dowry |
# # #               assault | cybercrime | stalking | harassment
# # #     year:     2019 | 2020 | 2021 | 2022 | 2023
# # #     """
# # #     if category not in CRIME_CATEGORIES:
# # #         raise HTTPException(
# # #             status_code=400,
# # #             detail=f"Invalid category. Choose from: {list(CRIME_CATEGORIES.keys())}",
# # #         )
# # #     geojson = build_safemap_geojson(category=category, year=year, db=db)
# # #     return geojson


# # # @app.get("/api/safemap/pins")
# # # def safemap_pins(
# # #     category: str = None,
# # #     db: Session = Depends(get_db),
# # # ):
# # #     """Return visible community report pins."""
# # #     pins = get_live_pins(db, category)
# # #     return {"pins": pins, "total": len(pins)}


# # # # @app.post("/api/safemap/report")
# # # # def submit_incident_report(
# # # #     request: IncidentReportRequest,
# # # #     db: Session = Depends(get_db),
# # # # ):
# # # #     """
# # # #     Accept an anonymous incident report.
# # # #     k-anonymity enforced: report only visible on map when
# # # #     at least 2 reports of same type exist in same state within 24 hours.
# # # #     No PII stored — only type, state, city, and hour-rounded timestamp.
# # # #     """
# # # #     # Accept both category keys and full labels
# # # #     if request.incident_type in CRIME_CATEGORIES:
# # # #         incident_type = CRIME_CATEGORIES[request.incident_type]
# # # #     elif request.incident_type in CRIME_CATEGORIES.values():
# # # #         incident_type = request.incident_type
# # # #     else:
# # # #         raise HTTPException(
# # # #             status_code=400,
# # # #             detail=f"Unknown incident type: {request.incident_type}",
# # # #         )

# # # #     # Round timestamp to nearest hour for privacy
# # # #     now = datetime.utcnow()
# # # #     rounded_ts = now.replace(minute=0, second=0, microsecond=0)

# # # #     report = IncidentReport(
# # # #         incident_type=incident_type,
# # # #         state=request.state.strip(),
# # # #         city=request.city.strip(),
# # # #         lat=request.lat,
# # # #         lng=request.lng,
# # # #         timestamp=rounded_ts,
# # # #         is_visible=False,
# # # #     )
# # # #     db.add(report)
# # # #     db.commit()
# # # #     db.refresh(report)

# # # #     # k-anonymity check — mark visible if threshold met
# # # #     passes = check_k_anonymity(db, incident_type, request.state.strip())
# # # #     if passes:
# # # #         from sqlalchemy import text as sql_text
# # # #         db.execute(
# # # #             sql_text(
# # # #                 "UPDATE incident_reports SET is_visible = true "
# # # #                 "WHERE incident_type = :itype AND state = :state"
# # # #             ),
# # # #             {"itype": incident_type, "state": request.state.strip()},
# # # #         )
# # # #         db.commit()

# # # #     return {
# # # #         "stored": True,
# # # #         "visible_on_map": passes,
# # # #         "message": (
# # # #             "Your report has been recorded and will appear on the map."
# # # #             if passes
# # # #             else "Your report has been recorded anonymously. "
# # # #                  "It will appear on the map once enough reports exist in your area."
# # # #         ),
# # # #     }

# # # # REPLACE only the submit_incident_report route in your app.py with this:

# # # @app.post("/api/safemap/report")
# # # def submit_incident_report(
# # #     request: IncidentReportRequest,
# # #     db: Session = Depends(get_db),
# # # ):
# # #     # Accept both category keys and full labels
# # #     if request.incident_type in CRIME_CATEGORIES:
# # #         incident_type = CRIME_CATEGORIES[request.incident_type]
# # #     elif request.incident_type in CRIME_CATEGORIES.values():
# # #         incident_type = request.incident_type
# # #     else:
# # #         raise HTTPException(status_code=400, detail=f"Unknown incident type: {request.incident_type}")

# # #     now        = datetime.utcnow()
# # #     rounded_ts = now.replace(minute=0, second=0, microsecond=0)

# # #     report = IncidentReport(
# # #         incident_type=incident_type,
# # #         state=request.state.strip(),
# # #         district=getattr(request, "district", "").strip() if getattr(request, "district", None) else None,
# # #         city=request.city.strip(),
# # #         lat=request.lat,
# # #         lng=request.lng,
# # #         timestamp=rounded_ts,
# # #         is_visible=True,   # ← set True immediately so pin shows on map right away
# # #     )
# # #     db.add(report)
# # #     db.commit()

# # #     return {
# # #         "stored": True,
# # #         "visible_on_map": True,
# # #         "message": "Your report has been recorded anonymously and is now visible on the map."
# # #     }
# # # if __name__ == "__main__":
# # #     import uvicorn
# # #     uvicorn.run("app:app", host=settings.host, port=settings.port, reload=True)





# # """
# # app.py
# # ------
# # FastAPI entry point. Wires together every backend module into HTTP
# # endpoints consumed by the React frontend.

# # Endpoints:
# #   GET  /api/health                       - liveness check
# #   POST /api/chat                         - Phase 1: RAG chatbot (now with
# #                                             general-knowledge fallback,
# #                                             per-session memory, and
# #                                             complaint-intent detection)
# #   GET  /api/chat/history/{session_id}    - view/clear a session's memory
# #   DELETE /api/chat/history/{session_id}
# #   POST /api/tts                          - text-to-speech (gTTS, free) for
# #                                             "read aloud" on assistant replies
# #   POST /api/analyze-document             - Phase 2 + 3: upload PDF, get clause
# #                                             analysis + risk score
# #   POST /api/recommend-law                - Phase 4: law recommendation
# #   POST /api/generate-report              - Phase 5: PDF report download
# #   POST /api/draft-complaint              - draft a formal complaint (JSON preview)
# #   POST /api/generate-complaint-pdf       - render the drafted complaint as PDF
# #   GET  /api/safemap/geojson              - SafeMap: crime heatmap GeoJSON
# #   GET  /api/safemap/pins                 - SafeMap: live community report pins
# #   GET  /api/safemap/categories           - SafeMap: available crime categories
# #   POST /api/safemap/report               - SafeMap: submit anonymous report

# # Run with:
# #     uvicorn app:app --reload --host 127.0.0.1 --port 8000
# # """

# # from dataclasses import asdict
# # from datetime import datetime
# # import io
# # from typing import Optional

# # from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
# # from fastapi.middleware.cors import CORSMiddleware
# # from fastapi.responses import Response
# # from gtts import gTTS
# # from pydantic import BaseModel
# # from sqlalchemy.orm import Session

# # from analyzer import DocumentAnalyzer, DocumentAnalysisResult
# # from chatbot import LegalChatbot
# # from complaint_generator import ComplaintGenerator, ComplaintDraft
# # from config import settings
# # from law_recommender import LawRecommender, LawRecommendation
# # from pdf_reader import PDFReader
# # from rag import get_vector_store
# # from report import ReportGenerator
# # from safemap import (
# #     init_db, get_db, build_safemap_geojson,
# #     get_live_pins, check_k_anonymity,
# #     CRIME_CATEGORIES, IncidentReport
# # )
# # from utils.logger import logger

# # app = FastAPI(
# #     title="Digital Lawyer API",
# #     description="RAG-powered AI Legal Assistant backend",
# #     version="1.0.0",
# # )

# # # Initialise SafeMap database tables on startup
# # init_db()

# # # Allow the local Vite dev server to call this API.
# # app.add_middleware(
# #     CORSMiddleware,
# #     allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
# #     allow_credentials=True,
# #     allow_methods=["*"],
# #     allow_headers=["*"],
# # )

# # # Lazily-initialized singletons
# # _vector_store = None
# # _chatbot: Optional[LegalChatbot] = None
# # _analyzer: Optional[DocumentAnalyzer] = None
# # _recommender: Optional[LawRecommender] = None
# # _report_generator = ReportGenerator()
# # _complaint_generator = ComplaintGenerator()

# # _last_analysis: dict[str, DocumentAnalysisResult] = {}
# # _last_recommendation: dict[str, LawRecommendation] = {}
# # _last_complaint_draft: dict[str, ComplaintDraft] = {}


# # def get_chatbot() -> LegalChatbot:
# #     global _chatbot
# #     if _chatbot is None:
# #         _chatbot = LegalChatbot(get_vector_store())
# #     return _chatbot


# # def get_analyzer() -> DocumentAnalyzer:
# #     global _analyzer
# #     if _analyzer is None:
# #         _analyzer = DocumentAnalyzer()
# #     return _analyzer


# # def get_recommender() -> LawRecommender:
# #     global _recommender
# #     if _recommender is None:
# #         _recommender = LawRecommender(get_vector_store())
# #     return _recommender


# # # ─────────────────────────────────────────────────────────────────────────────
# # # Request / response schemas
# # # ─────────────────────────────────────────────────────────────────────────────

# # class ChatRequest(BaseModel):
# #     question: str
# #     session_id: str = "default"
# #     language: str = "en"


# # class LawRecommendRequest(BaseModel):
# #     situation: str
# #     session_id: str = "default"


# # class ReportRequest(BaseModel):
# #     session_id: str = "default"
# #     document_name: str = "Uploaded Document"


# # class IncidentReportRequest(BaseModel):
# #     incident_type: str
# #     state: str
# #     city: str
# #     lat: float = None
# #     lng: float = None


# # class DraftComplaintRequest(BaseModel):
# #     session_id: str = "default"
# #     incident_type: str
# #     location: str = ""
# #     additional_details: dict = {}
# #     # If true, pull the recent conversation for this session in as context
# #     # so the draft reflects what the user already told the chatbot.
# #     use_conversation_context: bool = True


# # class GenerateComplaintPdfRequest(BaseModel):
# #     session_id: str = "default"
# #     complainant_name: str = "Complainant"


# # class TTSRequest(BaseModel):
# #     text: str
# #     language: str = "en"


# # # ─────────────────────────────────────────────────────────────────────────────
# # # Existing routes (unchanged)
# # # ─────────────────────────────────────────────────────────────────────────────

# # @app.get("/api/health")
# # def health_check():
# #     store = get_vector_store()
# #     return {
# #         "status": "ok",
# #         "vector_store_loaded": store.index is not None,
# #         "chunks_indexed": len(store.metadata),
# #         "gemini_model": settings.gemini_model,
# #     }


# # @app.post("/api/chat")
# # def chat(request: ChatRequest, http_request: Request):
# #     """
# #     Phase 1: Answer a legal question using RAG over the knowledge base,
# #     falling back to Gemini's general legal knowledge when the knowledge
# #     base has nothing relevant, and staying aware of the session's
# #     conversation history so follow-up questions keep their context.

# #     If the conversation has reached the point where the user confirms
# #     they want a complaint generated (e.g. "generate it", "draft it"),
# #     this also auto-drafts the complaint from the conversation so far and
# #     returns a `complaint_draft` block - the frontend just needs to offer
# #     a "Download PDF" button that calls /api/generate-complaint-pdf with
# #     the same session_id, no separate form required.
# #     """
# #     if not request.question.strip():
# #         raise HTTPException(status_code=400, detail="Question must not be empty")
# #     try:
# #         result = get_chatbot().ask(request.question, session_id=request.session_id, language=request.language)
# #     except Exception as exc:
# #         logger.exception("Chat request failed")
# #         raise HTTPException(status_code=500, detail=str(exc)) from exc

# #     response = {
# #         "answer": result.answer,
# #         "sources": result.sources,
# #         "confidence": result.confidence,
# #         "used_fallback": result.used_fallback,
# #         "complaint_intent": result.complaint_intent,
# #         "complaint_ready": result.complaint_ready,
# #         "complaint_draft": None,
# #     }

# #     if result.complaint_ready:
# #         try:
# #             conversation_context = get_chatbot().memory.as_prompt_block(request.session_id)
# #             draft = _complaint_generator.draft(
# #                 incident_type="",  # inferred from conversation_context
# #                 location="",
# #                 additional_details={},
# #                 conversation_context=conversation_context,
# #             )
# #             _last_complaint_draft[request.session_id] = draft
# #             response["complaint_draft"] = asdict(draft)
# #             # Build an ABSOLUTE url from the backend's own base URL (not a
# #             # relative path), so it's correct regardless of which port the
# #             # frontend dev server happens to be running on.
# #             backend_base = str(http_request.base_url).rstrip("/")
# #             download_url = f"{backend_base}/api/generate-complaint-pdf?session_id={request.session_id}"
# #             # Keep the raw url out of the prose answer - the frontend
# #             # should render complaint_pdf_url as an actual download
# #             # button/card (see complaint_draft below), not as clickable
# #             # text buried in a paragraph.
# #             response["complaint_pdf_url"] = download_url
# #         except Exception:
# #             # Don't fail the whole chat turn just because auto-drafting
# #             # failed - the user still gets their chat answer and can retry
# #             # via /api/draft-complaint directly.
# #             logger.exception("Auto-drafting complaint from chat failed")

# #     return response


# # @app.get("/api/chat/history/{session_id}")
# # def get_chat_history(session_id: str):
# #     """Return the rolling conversation memory for a session (debug / UI use)."""
# #     history = get_chatbot().memory.get(session_id)
# #     return {"session_id": session_id, "history": history}


# # @app.delete("/api/chat/history/{session_id}")
# # def clear_chat_history(session_id: str):
# #     """Reset a session's conversation memory (e.g. user starts a new topic)."""
# #     get_chatbot().memory.clear(session_id)
# #     return {"session_id": session_id, "cleared": True}


# # # gTTS-supported subset of the languages we let the chatbot answer in.
# # # (All of these are supported by gTTS; kept as an explicit allow-list so a
# # # typo'd/unknown code fails safely to English instead of erroring.)
# # _TTS_SUPPORTED_LANGS = {"en", "hi", "ta", "te", "kn", "ml", "bn", "mr", "gu", "pa", "ur"}


# # @app.post("/api/tts")
# # def text_to_speech(request: TTSRequest):
# #     """
# #     Convert text to speech using gTTS (free, no API key required - uses
# #     the same public endpoint Google Translate's own "listen" button uses).
# #     Used for the "read aloud" button on assistant messages, and works for
# #     every Indian language the chatbot itself can answer in.
# #     """
# #     if not request.text.strip():
# #         raise HTTPException(status_code=400, detail="Text must not be empty")
# #     lang = request.language if request.language in _TTS_SUPPORTED_LANGS else "en"
# #     try:
# #         tts = gTTS(text=request.text, lang=lang)
# #         buffer = io.BytesIO()
# #         tts.write_to_fp(buffer)
# #         audio_bytes = buffer.getvalue()
# #     except Exception as exc:
# #         logger.exception("Text-to-speech generation failed")
# #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# #     return Response(content=audio_bytes, media_type="audio/mpeg")


# # @app.post("/api/analyze-document")
# # async def analyze_document(session_id: str = "default", file: UploadFile = File(...)):
# #     """Phase 2 + 3: Upload a contract PDF and get clause-level analysis + risk score."""
# #     if not file.filename.lower().endswith(".pdf"):
# #         raise HTTPException(status_code=400, detail="Only PDF files are supported")
# #     try:
# #         file_bytes = await file.read()
# #         text = PDFReader.extract_text_from_bytes(file_bytes, filename=file.filename)
# #         if not text.strip():
# #             raise HTTPException(
# #                 status_code=422,
# #                 detail="No extractable text found in this PDF.",
# #             )
# #         result = get_analyzer().analyze(text)
# #         _last_analysis[session_id] = result
# #     except HTTPException:
# #         raise
# #     except Exception as exc:
# #         logger.exception("Document analysis failed")
# #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# #     return {
# #         "document_type_guess": result.document_type_guess,
# #         "overall_summary": result.overall_summary,
# #         "risk_score": result.risk_score,
# #         "risk_level": result.risk_level,
# #         "missing_clauses": result.missing_clauses,
# #         "clauses": [asdict(c) for c in result.clauses],
# #     }


# # @app.post("/api/recommend-law")
# # def recommend_law(request: LawRecommendRequest):
# #     """Phase 4: Recommend applicable laws / remedies for a described situation."""
# #     if not request.situation.strip():
# #         raise HTTPException(status_code=400, detail="Situation must not be empty")
# #     try:
# #         result = get_recommender().recommend(request.situation)
# #         _last_recommendation[request.session_id] = result
# #     except Exception as exc:
# #         logger.exception("Law recommendation failed")
# #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# #     return asdict(result)


# # @app.post("/api/generate-report")
# # def generate_report(request: ReportRequest):
# #     """Phase 5: Generate a downloadable PDF report from the last analysis."""
# #     analysis = _last_analysis.get(request.session_id)
# #     if analysis is None:
# #         raise HTTPException(
# #             status_code=404,
# #             detail="No document analysis found for this session. "
# #                    "Call /api/analyze-document first.",
# #         )
# #     recommendation = _last_recommendation.get(request.session_id)
# #     try:
# #         pdf_bytes = _report_generator.generate(
# #             analysis, recommendation, document_name=request.document_name
# #         )
# #     except Exception as exc:
# #         logger.exception("Report generation failed")
# #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# #     return Response(
# #         content=pdf_bytes,
# #         media_type="application/pdf",
# #         headers={"Content-Disposition": 'attachment; filename="legal_report.pdf"'},
# #     )


# # # ─────────────────────────────────────────────────────────────────────────────
# # # Complaint drafting routes (new)
# # # ─────────────────────────────────────────────────────────────────────────────

# # @app.post("/api/draft-complaint")
# # def draft_complaint(request: DraftComplaintRequest):
# #     """
# #     Draft a formal complaint from the incident type/location/details given,
# #     optionally pulling in the session's chat history for extra context.
# #     Returns a JSON preview the frontend can show and let the user edit
# #     before generating the final PDF.
# #     """
# #     conversation_context = ""
# #     if request.use_conversation_context:
# #         conversation_context = get_chatbot().memory.as_prompt_block(request.session_id)

# #     try:
# #         draft = _complaint_generator.draft(
# #             incident_type=request.incident_type,
# #             location=request.location,
# #             additional_details=request.additional_details,
# #             conversation_context=conversation_context,
# #         )
# #         _last_complaint_draft[request.session_id] = draft
# #     except Exception as exc:
# #         logger.exception("Complaint drafting failed")
# #         raise HTTPException(status_code=500, detail=str(exc)) from exc

# #     return asdict(draft)


# # @app.get("/api/generate-complaint-pdf")
# # def generate_complaint_pdf_get(session_id: str = "default", complainant_name: str = "Complainant"):
# #     """
# #     GET version of the same operation as the POST endpoint below - exists
# #     so the download link returned in /api/chat (and pasted into a browser
# #     or an <a href> tag) works directly, since POST endpoints can't be
# #     opened as a plain link.
# #     """
# #     return generate_complaint_pdf(
# #         GenerateComplaintPdfRequest(session_id=session_id, complainant_name=complainant_name)
# #     )


# # @app.post("/api/generate-complaint-pdf")
# # def generate_complaint_pdf(request: GenerateComplaintPdfRequest):
# #     """Render the last drafted complaint for this session as a downloadable PDF."""
# #     draft = _last_complaint_draft.get(request.session_id)
# #     if draft is None:
# #         raise HTTPException(
# #             status_code=404,
# #             detail="No complaint draft found for this session. "
# #                    "Call /api/draft-complaint first.",
# #         )
# #     try:
# #         pdf_bytes = _complaint_generator.render_pdf(draft, complainant_name=request.complainant_name)
# #     except Exception as exc:
# #         logger.exception("Complaint PDF generation failed")
# #         raise HTTPException(status_code=500, detail=str(exc)) from exc
# #     return Response(
# #         content=pdf_bytes,
# #         media_type="application/pdf",
# #         headers={"Content-Disposition": 'attachment; filename="complaint.pdf"'},
# #     )


# # # ─────────────────────────────────────────────────────────────────────────────
# # # SafeMap routes (unchanged)
# # # ─────────────────────────────────────────────────────────────────────────────

# # @app.get("/api/safemap/categories")
# # def safemap_categories():
# #     """Return available crime categories for the map filter."""
# #     return {
# #         "categories": [
# #             {"key": k, "label": v}
# #             for k, v in CRIME_CATEGORIES.items()
# #         ]
# #     }


# # @app.get("/api/safemap/geojson")
# # def safemap_geojson(
# #     category: str = "domestic_violence",
# #     year: int = 2023,
# #     db: Session = Depends(get_db),
# # ):
# #     """
# #     Return GeoJSON FeatureCollection with fused crime scores per state.
# #     category: domestic_violence | rape | kidnapping | dowry |
# #               assault | cybercrime | stalking | harassment
# #     year:     2019 | 2020 | 2021 | 2022 | 2023
# #     """
# #     if category not in CRIME_CATEGORIES:
# #         raise HTTPException(
# #             status_code=400,
# #             detail=f"Invalid category. Choose from: {list(CRIME_CATEGORIES.keys())}",
# #         )
# #     geojson = build_safemap_geojson(category=category, year=year, db=db)
# #     return geojson


# # @app.get("/api/safemap/pins")
# # def safemap_pins(
# #     category: str = None,
# #     db: Session = Depends(get_db),
# # ):
# #     """Return visible community report pins."""
# #     pins = get_live_pins(db, category)
# #     return {"pins": pins, "total": len(pins)}


# # @app.post("/api/safemap/report")
# # def submit_incident_report(
# #     request: IncidentReportRequest,
# #     db: Session = Depends(get_db),
# # ):
# #     """
# #     Accept an anonymous incident report.
# #     k-anonymity enforced: report only visible on map when
# #     at least 2 reports of same type exist in same state within 24 hours.
# #     No PII stored — only type, state, city, and hour-rounded timestamp.
# #     """
# #     # Accept both category keys and full labels
# #     if request.incident_type in CRIME_CATEGORIES:
# #         incident_type = CRIME_CATEGORIES[request.incident_type]
# #     elif request.incident_type in CRIME_CATEGORIES.values():
# #         incident_type = request.incident_type
# #     else:
# #         raise HTTPException(
# #             status_code=400,
# #             detail=f"Unknown incident type: {request.incident_type}",
# #         )

# #     # Round timestamp to nearest hour for privacy
# #     now = datetime.utcnow()
# #     rounded_ts = now.replace(minute=0, second=0, microsecond=0)

# #     report = IncidentReport(
# #         incident_type=incident_type,
# #         state=request.state.strip(),
# #         city=request.city.strip(),
# #         lat=request.lat,
# #         lng=request.lng,
# #         timestamp=rounded_ts,
# #         is_visible=False,
# #     )
# #     db.add(report)
# #     db.commit()
# #     db.refresh(report)

# #     # k-anonymity check — mark visible if threshold met
# #     passes = check_k_anonymity(db, incident_type, request.state.strip())
# #     if passes:
# #         from sqlalchemy import text as sql_text
# #         db.execute(
# #             sql_text(
# #                 "UPDATE incident_reports SET is_visible = true "
# #                 "WHERE incident_type = :itype AND state = :state"
# #             ),
# #             {"itype": incident_type, "state": request.state.strip()},
# #         )
# #         db.commit()

# #     return {
# #         "stored": True,
# #         "visible_on_map": passes,
# #         "message": (
# #             "Your report has been recorded and will appear on the map."
# #             if passes
# #             else "Your report has been recorded anonymously. "
# #                  "It will appear on the map once enough reports exist in your area."
# #         ),
# #     }


# # if __name__ == "__main__":
# #     import uvicorn
# #     uvicorn.run("app:app", host=settings.host, port=settings.port, reload=True)



# """
# app.py
# ------
# FastAPI entry point. Wires together every backend module into HTTP
# endpoints consumed by the React frontend.

# Endpoints:
#   GET  /api/health                       - liveness check
#   POST /api/chat                         - Phase 1: RAG chatbot (now with
#                                             general-knowledge fallback,
#                                             per-session memory, and
#                                             complaint-intent detection)
#   GET  /api/chat/history/{session_id}    - view/clear a session's memory
#   DELETE /api/chat/history/{session_id}
#   POST /api/tts                          - text-to-speech (gTTS, free) for
#                                             "read aloud" on assistant replies
#   POST /api/analyze-document             - Phase 2 + 3: upload PDF, get clause
#                                             analysis + risk score
#   POST /api/recommend-law                - Phase 4: law recommendation
#   POST /api/generate-report              - Phase 5: PDF report download
#   POST /api/draft-complaint              - draft a formal complaint (JSON preview)
#   POST /api/generate-complaint-pdf       - render the drafted complaint as PDF
#   GET  /api/safemap/geojson              - SafeMap: crime heatmap GeoJSON
#   GET  /api/safemap/pins                 - SafeMap: live community report pins
#   GET  /api/safemap/categories           - SafeMap: available crime categories
#   POST /api/safemap/report               - SafeMap: submit anonymous report

# Run with:
#     uvicorn app:app --reload --host 127.0.0.1 --port 8000
# """

# from dataclasses import asdict
# from datetime import datetime
# import io
# from typing import Optional

# from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
# from fastapi.middleware.cors import CORSMiddleware
# from fastapi.responses import Response
# from gtts import gTTS
# from pydantic import BaseModel
# from sqlalchemy.orm import Session

# from analyzer import DocumentAnalyzer, DocumentAnalysisResult
# from chatbot import LegalChatbot
# from complaint_generator import ComplaintGenerator, ComplaintDraft
# from config import settings
# from law_recommender import LawRecommender, LawRecommendation
# from pdf_reader import PDFReader
# from rag import get_vector_store
# from report import ReportGenerator
# from safemap import (
#     init_db, get_db, build_safemap_geojson,
#     get_live_pins, check_k_anonymity,
#     CRIME_CATEGORIES, IncidentReport
# )
# from utils.logger import logger
# from fastapi import FastAPI
# from news import router as news_router



# app = FastAPI(
#     title="Digital Lawyer API",
#     description="RAG-powered AI Legal Assistant backend",
#     version="1.0.0",
# )
# app.include_router(news_router, prefix="/api")

# # Initialise SafeMap database tables on startup
# init_db()

# # Allow the local Vite dev server to call this API.
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

# # Lazily-initialized singletons
# _vector_store = None
# _chatbot: Optional[LegalChatbot] = None
# _analyzer: Optional[DocumentAnalyzer] = None
# _recommender: Optional[LawRecommender] = None
# _report_generator = ReportGenerator()
# _complaint_generator = ComplaintGenerator()

# _last_analysis: dict[str, DocumentAnalysisResult] = {}
# _last_recommendation: dict[str, LawRecommendation] = {}
# _last_complaint_draft: dict[str, ComplaintDraft] = {}


# def get_chatbot() -> LegalChatbot:
#     global _chatbot
#     if _chatbot is None:
#         _chatbot = LegalChatbot(get_vector_store())
#     return _chatbot


# def get_analyzer() -> DocumentAnalyzer:
#     global _analyzer
#     if _analyzer is None:
#         _analyzer = DocumentAnalyzer()
#     return _analyzer


# def get_recommender() -> LawRecommender:
#     global _recommender
#     if _recommender is None:
#         _recommender = LawRecommender(get_vector_store())
#     return _recommender


# # ─────────────────────────────────────────────────────────────────────────────
# # Request / response schemas
# # ─────────────────────────────────────────────────────────────────────────────

# class ChatRequest(BaseModel):
#     question: str
#     session_id: str = "default"
#     language: str = "en"


# class LawRecommendRequest(BaseModel):
#     situation: str
#     session_id: str = "default"


# class ReportRequest(BaseModel):
#     session_id: str = "default"
#     document_name: str = "Uploaded Document"


# class IncidentReportRequest(BaseModel):
#     incident_type: str
#     state: str
#     district: str = ""
#     city: str
#     lat: float = None
#     lng: float = None


# class DraftComplaintRequest(BaseModel):
#     session_id: str = "default"
#     incident_type: str
#     location: str = ""
#     additional_details: dict = {}
#     # If true, pull the recent conversation for this session in as context
#     # so the draft reflects what the user already told the chatbot.
#     use_conversation_context: bool = True


# class GenerateComplaintPdfRequest(BaseModel):
#     session_id: str = "default"
#     complainant_name: str = "Complainant"


# class TTSRequest(BaseModel):
#     text: str
#     language: str = "en"


# # ─────────────────────────────────────────────────────────────────────────────
# # Existing routes (unchanged)
# # ─────────────────────────────────────────────────────────────────────────────

# @app.get("/api/health")
# def health_check():
#     store = get_vector_store()
#     return {
#         "status": "ok",
#         "vector_store_loaded": store.index is not None,
#         "chunks_indexed": len(store.metadata),
#         "gemini_model": settings.gemini_model,
#     }


# @app.post("/api/chat")
# def chat(request: ChatRequest, http_request: Request):
#     """
#     Phase 1: Answer a legal question using RAG over the knowledge base,
#     falling back to Gemini's general legal knowledge when the knowledge
#     base has nothing relevant, and staying aware of the session's
#     conversation history so follow-up questions keep their context.

#     `language` controls the answer language (see chatbot._LANGUAGE_NAMES) -
#     defaults to English.

#     If the conversation has reached the point where the user confirms
#     they want a complaint generated (e.g. "generate it", "draft it"),
#     this also auto-drafts the complaint from the conversation so far and
#     returns a `complaint_draft` block - the frontend just needs to offer
#     a "Download PDF" button that calls /api/generate-complaint-pdf with
#     the same session_id, no separate form required.
#     """
#     if not request.question.strip():
#         raise HTTPException(status_code=400, detail="Question must not be empty")
#     try:
#         result = get_chatbot().ask(
#             request.question,
#             session_id=request.session_id,
#             language=request.language,
#         )
#     except Exception as exc:
#         logger.exception("Chat request failed")
#         raise HTTPException(status_code=500, detail=str(exc)) from exc

#     response = {
#         "answer": result.answer,
#         "sources": result.sources,
#         "confidence": result.confidence,
#         "used_fallback": result.used_fallback,
#         "complaint_intent": result.complaint_intent,
#         "complaint_ready": result.complaint_ready,
#         "complaint_draft": None,
#     }

#     if result.complaint_ready:
#         try:
#             conversation_context = get_chatbot().memory.as_prompt_block(request.session_id)
#             draft = _complaint_generator.draft(
#                 incident_type="",  # inferred from conversation_context
#                 location="",
#                 additional_details={},
#                 conversation_context=conversation_context,
#             )
#             _last_complaint_draft[request.session_id] = draft
#             response["complaint_draft"] = asdict(draft)
#             # Build an ABSOLUTE url from the backend's own base URL (not a
#             # relative path), so it's correct regardless of which port the
#             # frontend dev server happens to be running on.
#             backend_base = str(http_request.base_url).rstrip("/")
#             download_url = f"{backend_base}/api/generate-complaint-pdf?session_id={request.session_id}"
#             # Keep the raw url out of the prose answer - the frontend
#             # should render complaint_pdf_url as an actual download
#             # button/card (see complaint_draft below), not as clickable
#             # text buried in a paragraph.
#             response["complaint_pdf_url"] = download_url
#         except Exception:
#             # Don't fail the whole chat turn just because auto-drafting
#             # failed - the user still gets their chat answer and can retry
#             # via /api/draft-complaint directly.
#             logger.exception("Auto-drafting complaint from chat failed")

#     return response


# @app.get("/api/chat/history/{session_id}")
# def get_chat_history(session_id: str):
#     """Return the rolling conversation memory for a session (debug / UI use)."""
#     history = get_chatbot().memory.get(session_id)
#     return {"session_id": session_id, "history": history}


# @app.delete("/api/chat/history/{session_id}")
# def clear_chat_history(session_id: str):
#     """Reset a session's conversation memory (e.g. user starts a new topic)."""
#     get_chatbot().memory.clear(session_id)
#     return {"session_id": session_id, "cleared": True}


# # gTTS-supported subset of the languages we let the chatbot answer in.
# # (All of these are supported by gTTS; kept as an explicit allow-list so a
# # typo'd/unknown code fails safely to English instead of erroring.)
# _TTS_SUPPORTED_LANGS = {"en", "hi", "ta", "te", "kn", "ml", "bn", "mr", "gu", "pa", "ur"}


# @app.post("/api/tts")
# def text_to_speech(request: TTSRequest):
#     """
#     Convert text to speech using gTTS (free, no API key required - uses
#     the same public endpoint Google Translate's own "listen" button uses).
#     Used for the "read aloud" button on assistant messages, and works for
#     every Indian language the chatbot itself can answer in.
#     """
#     if not request.text.strip():
#         raise HTTPException(status_code=400, detail="Text must not be empty")
#     lang = request.language if request.language in _TTS_SUPPORTED_LANGS else "en"
#     try:
#         tts = gTTS(text=request.text, lang=lang)
#         buffer = io.BytesIO()
#         tts.write_to_fp(buffer)
#         audio_bytes = buffer.getvalue()
#     except Exception as exc:
#         logger.exception("Text-to-speech generation failed")
#         raise HTTPException(status_code=500, detail=str(exc)) from exc
#     return Response(content=audio_bytes, media_type="audio/mpeg")


# @app.post("/api/analyze-document")
# async def analyze_document(session_id: str = "default", file: UploadFile = File(...)):
#     """Phase 2 + 3: Upload a contract PDF and get clause-level analysis + risk score."""
#     if not file.filename.lower().endswith(".pdf"):
#         raise HTTPException(status_code=400, detail="Only PDF files are supported")
#     try:
#         file_bytes = await file.read()
#         text = PDFReader.extract_text_from_bytes(file_bytes, filename=file.filename)
#         if not text.strip():
#             raise HTTPException(
#                 status_code=422,
#                 detail="No extractable text found in this PDF.",
#             )
#         result = get_analyzer().analyze(text)
#         _last_analysis[session_id] = result
#     except HTTPException:
#         raise
#     except Exception as exc:
#         logger.exception("Document analysis failed")
#         raise HTTPException(status_code=500, detail=str(exc)) from exc
#     return {
#         "document_type_guess": result.document_type_guess,
#         "overall_summary": result.overall_summary,
#         "risk_score": result.risk_score,
#         "risk_level": result.risk_level,
#         "missing_clauses": result.missing_clauses,
#         "clauses": [asdict(c) for c in result.clauses],
#     }


# @app.post("/api/recommend-law")
# def recommend_law(request: LawRecommendRequest):
#     """Phase 4: Recommend applicable laws / remedies for a described situation."""
#     if not request.situation.strip():
#         raise HTTPException(status_code=400, detail="Situation must not be empty")
#     try:
#         result = get_recommender().recommend(request.situation)
#         _last_recommendation[request.session_id] = result
#     except Exception as exc:
#         logger.exception("Law recommendation failed")
#         raise HTTPException(status_code=500, detail=str(exc)) from exc
#     return asdict(result)


# @app.post("/api/generate-report")
# def generate_report(request: ReportRequest):
#     """Phase 5: Generate a downloadable PDF report from the last analysis."""
#     analysis = _last_analysis.get(request.session_id)
#     if analysis is None:
#         raise HTTPException(
#             status_code=404,
#             detail="No document analysis found for this session. "
#                    "Call /api/analyze-document first.",
#         )
#     recommendation = _last_recommendation.get(request.session_id)
#     try:
#         pdf_bytes = _report_generator.generate(
#             analysis, recommendation, document_name=request.document_name
#         )
#     except Exception as exc:
#         logger.exception("Report generation failed")
#         raise HTTPException(status_code=500, detail=str(exc)) from exc
#     return Response(
#         content=pdf_bytes,
#         media_type="application/pdf",
#         headers={"Content-Disposition": 'attachment; filename="legal_report.pdf"'},
#     )


# # ─────────────────────────────────────────────────────────────────────────────
# # Complaint drafting routes (new)
# # ─────────────────────────────────────────────────────────────────────────────

# @app.post("/api/draft-complaint")
# def draft_complaint(request: DraftComplaintRequest):
#     """
#     Draft a formal complaint from the incident type/location/details given,
#     optionally pulling in the session's chat history for extra context.
#     Returns a JSON preview the frontend can show and let the user edit
#     before generating the final PDF.
#     """
#     conversation_context = ""
#     if request.use_conversation_context:
#         conversation_context = get_chatbot().memory.as_prompt_block(request.session_id)

#     try:
#         draft = _complaint_generator.draft(
#             incident_type=request.incident_type,
#             location=request.location,
#             additional_details=request.additional_details,
#             conversation_context=conversation_context,
#         )
#         _last_complaint_draft[request.session_id] = draft
#     except Exception as exc:
#         logger.exception("Complaint drafting failed")
#         raise HTTPException(status_code=500, detail=str(exc)) from exc

#     return asdict(draft)


# @app.get("/api/generate-complaint-pdf")
# def generate_complaint_pdf_get(session_id: str = "default", complainant_name: str = "Complainant"):
#     """
#     GET version of the same operation as the POST endpoint below - exists
#     so the download link returned in /api/chat (and pasted into a browser
#     or an <a href> tag) works directly, since POST endpoints can't be
#     opened as a plain link.
#     """
#     return generate_complaint_pdf(
#         GenerateComplaintPdfRequest(session_id=session_id, complainant_name=complainant_name)
#     )


# @app.post("/api/generate-complaint-pdf")
# def generate_complaint_pdf(request: GenerateComplaintPdfRequest):
#     """Render the last drafted complaint for this session as a downloadable PDF."""
#     draft = _last_complaint_draft.get(request.session_id)
#     if draft is None:
#         raise HTTPException(
#             status_code=404,
#             detail="No complaint draft found for this session. "
#                    "Call /api/draft-complaint first.",
#         )
#     try:
#         pdf_bytes = _complaint_generator.render_pdf(draft, complainant_name=request.complainant_name)
#     except Exception as exc:
#         logger.exception("Complaint PDF generation failed")
#         raise HTTPException(status_code=500, detail=str(exc)) from exc
#     return Response(
#         content=pdf_bytes,
#         media_type="application/pdf",
#         headers={"Content-Disposition": 'attachment; filename="complaint.pdf"'},
#     )


# # ─────────────────────────────────────────────────────────────────────────────
# # SafeMap routes (unchanged)
# # ─────────────────────────────────────────────────────────────────────────────

# @app.get("/api/safemap/categories")
# def safemap_categories():
#     """Return available crime categories for the map filter."""
#     return {
#         "categories": [
#             {"key": k, "label": v}
#             for k, v in CRIME_CATEGORIES.items()
#         ]
#     }


# @app.get("/api/safemap/geojson")
# def safemap_geojson(
#     category: str = "domestic_violence",
#     year: int = 2023,
#     db: Session = Depends(get_db),
# ):
#     """
#     Return GeoJSON FeatureCollection with fused crime scores per state.
#     category: domestic_violence | rape | kidnapping | dowry |
#               assault | cybercrime | stalking | harassment
#     year:     2019 | 2020 | 2021 | 2022 | 2023
#     """
#     if category not in CRIME_CATEGORIES:
#         raise HTTPException(
#             status_code=400,
#             detail=f"Invalid category. Choose from: {list(CRIME_CATEGORIES.keys())}",
#         )
#     geojson = build_safemap_geojson(category=category, year=year, db=db)
#     return geojson


# @app.get("/api/safemap/pins")
# def safemap_pins(
#     category: str = None,
#     db: Session = Depends(get_db),
# ):
#     """Return visible community report pins."""
#     pins = get_live_pins(db, category)
#     return {"pins": pins, "total": len(pins)}


# @app.post("/api/safemap/report")
# def submit_incident_report(
#     request: IncidentReportRequest,
#     db: Session = Depends(get_db),
# ):
#     # Accept both category keys and full labels
#     if request.incident_type in CRIME_CATEGORIES:
#         incident_type = CRIME_CATEGORIES[request.incident_type]
#     elif request.incident_type in CRIME_CATEGORIES.values():
#         incident_type = request.incident_type
#     else:
#         raise HTTPException(status_code=400, detail=f"Unknown incident type: {request.incident_type}")

#     now        = datetime.utcnow()
#     rounded_ts = now.replace(minute=0, second=0, microsecond=0)

#     report = IncidentReport(
#         incident_type=incident_type,
#         state=request.state.strip(),
#         district=getattr(request, "district", "").strip() if getattr(request, "district", None) else None,
#         city=request.city.strip(),
#         lat=request.lat,
#         lng=request.lng,
#         timestamp=rounded_ts,
#         is_visible=True,   # ← set True immediately so pin shows on map right away
#     )
#     db.add(report)
#     db.commit()

#     return {
#         "stored": True,
#         "visible_on_map": True,
#         "message": "Your report has been recorded anonymously and is now visible on the map."
#     }
# if __name__ == "__main__":
#     import uvicorn
#     uvicorn.run("app:app", host=settings.host, port=settings.port, reload=True)






"""
app.py
------
FastAPI entry point for Aadhira / Digital Lawyer.

Endpoints:
  GET  /api/health                - liveness check
  POST /api/chat                  - RAG chatbot
  POST /api/analyze-document      - PDF clause analysis + risk score
  POST /api/recommend-law         - law recommendation
  POST /api/generate-report       - downloadable PDF report
  GET  /api/safemap/geojson       - crime heatmap GeoJSON
  GET  /api/safemap/pins          - live community report pins
  GET  /api/safemap/categories    - available crime categories
  POST /api/safemap/report        - submit anonymous incident report

Run:
    uvicorn app:app --reload --host 127.0.0.1 --port 8000
"""

import os
import io
from dataclasses import asdict
from datetime import datetime
from typing import Optional

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from gtts import gTTS
from pydantic import BaseModel
from sqlalchemy import text as sql_text
from sqlalchemy.orm import Session

from analyzer import DocumentAnalyzer, DocumentAnalysisResult
from chatbot import LegalChatbot
from complaint_generator import ComplaintGenerator, ComplaintDraft
from config import settings
from law_recommender import LawRecommender, LawRecommendation
from news import router as news_router
from pdf_reader import PDFReader
from rag import get_vector_store
from report import ReportGenerator
from safemap import (
    init_db, get_db, build_safemap_geojson,
    get_live_pins, check_k_anonymity, CRIME_CATEGORIES, IncidentReport
)
from utils.logger import logger

app = FastAPI(
    title="Aadhira / Digital Lawyer API",
    description="RAG-powered AI Legal Assistant",
    version="2.0.0",
)

# Include news router (/api/news)
app.include_router(news_router, prefix="/api")

# Initialise SafeMap DB tables on startup
init_db()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Singletons ────────────────────────────────────────────────────────────────
_chatbot:       Optional[LegalChatbot]      = None
_analyzer:      Optional[DocumentAnalyzer]  = None
_recommender:   Optional[LawRecommender]   = None
_report_gen     = ReportGenerator()
_complaint_gen  = ComplaintGenerator()

_last_analysis:        dict = {}
_last_recommendation:  dict = {}
_last_complaint_draft: dict[str, ComplaintDraft] = {}


def get_chatbot() -> LegalChatbot:
    global _chatbot
    if _chatbot is None:
        _chatbot = LegalChatbot(get_vector_store())
    return _chatbot


def get_analyzer() -> DocumentAnalyzer:
    global _analyzer
    if _analyzer is None:
        _analyzer = DocumentAnalyzer()
    return _analyzer


def get_recommender() -> LawRecommender:
    global _recommender
    if _recommender is None:
        _recommender = LawRecommender(get_vector_store())
    return _recommender


# ── Request / Response schemas ────────────────────────────────────────────────

class ChatRequest(BaseModel):
    question:   str
    session_id: str = "default"
    language:   str = "en"


class TTSRequest(BaseModel):
    text:     str
    language: str = "en"


class LawRecommendRequest(BaseModel):
    situation:  str
    session_id: str = "default"


class ReportRequest(BaseModel):
    session_id:    str = "default"
    document_name: str = "Uploaded Document"


class IncidentReportRequest(BaseModel):
    incident_type: str
    state:         str
    district:      str = ""      # CAPS name for TN districts e.g. "CHENNAI"
    city:          str
    lat:           float = None
    lng:           float = None


class DraftComplaintRequest(BaseModel):
    session_id: str = "default"
    incident_type: str = ""
    location: str = ""
    additional_details: dict = {}
    use_conversation_context: bool = True


class GenerateComplaintPdfRequest(BaseModel):
    session_id: str = "default"
    complainant_name: str = "Complainant"


# ── Supported TTS Languages ───────────────────────────────────────────────────
_TTS_SUPPORTED_LANGS = {"en", "hi", "ta", "te", "kn", "ml", "bn", "mr", "gu", "pa", "ur"}
MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10 MB limit


# ── Existing routes ───────────────────────────────────────────────────────────

@app.get("/api/health")
def health_check():
    store = get_vector_store()
    return {
        "status":               "ok",
        "vector_store_loaded":  store.index is not None,
        "chunks_indexed":       len(store.metadata),
        "gemini_model":         settings.gemini_model,
    }


@app.post("/api/chat")
def chat(request: ChatRequest, http_request: Request):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question must not be empty")
    try:
        result = get_chatbot().ask(
            request.question,
            session_id=request.session_id,
            language=request.language,
        )
    except Exception as exc:
        logger.exception("Chat request failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    response = {
        "answer":             result.answer,
        "sources":            result.sources,
        "confidence":         result.confidence,
        "used_fallback":      result.used_fallback,
        "complaint_intent":   result.complaint_intent,
        "complaint_ready":    result.complaint_ready,
        "complaint_draft":    None,
        "official_resources": getattr(result, "official_resources", []),
    }

    if result.complaint_ready:
        try:
            conversation_context = get_chatbot().memory.as_prompt_block(request.session_id)
            draft = _complaint_gen.draft(
                incident_type="",
                location="",
                additional_details={},
                conversation_context=conversation_context,
            )
            _last_complaint_draft[request.session_id] = draft
            response["complaint_draft"] = asdict(draft)
            backend_base = str(http_request.base_url).rstrip("/")
            response["complaint_pdf_url"] = f"{backend_base}/api/generate-complaint-pdf?session_id={request.session_id}"
        except Exception:
            logger.exception("Auto-drafting complaint from chat failed")

    return response


@app.post("/api/tts")
def text_to_speech(request: TTSRequest):
    if not request.text.strip():
        raise HTTPException(status_code=400, detail="Text must not be empty")
    lang = request.language if request.language in _TTS_SUPPORTED_LANGS else "en"
    try:
        tts = gTTS(text=request.text, lang=lang)
        buffer = io.BytesIO()
        tts.write_to_fp(buffer)
        audio_bytes = buffer.getvalue()
    except Exception as exc:
        logger.exception("Text-to-speech generation failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return Response(content=audio_bytes, media_type="audio/mpeg")


@app.post("/api/draft-complaint")
def draft_complaint(request: DraftComplaintRequest):
    """Draft a formal complaint from incident details and/or conversation context."""
    conversation_context = ""
    if request.use_conversation_context:
        conversation_context = get_chatbot().memory.as_prompt_block(request.session_id)
    try:
        draft = _complaint_gen.draft(
            incident_type=request.incident_type,
            location=request.location,
            additional_details=request.additional_details,
            conversation_context=conversation_context,
        )
        _last_complaint_draft[request.session_id] = draft
    except Exception as exc:
        logger.exception("Complaint drafting failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return asdict(draft)


@app.post("/api/generate-complaint-pdf")
def generate_complaint_pdf(request: GenerateComplaintPdfRequest):
    """Render the last drafted complaint for this session as a downloadable PDF."""
    draft = _last_complaint_draft.get(request.session_id)
    if draft is None:
        raise HTTPException(
            status_code=404,
            detail="No complaint draft found for this session. Call /api/draft-complaint first.",
        )
    try:
        pdf_bytes = _complaint_gen.render_pdf(draft, complainant_name=request.complainant_name)
    except Exception as exc:
        logger.exception("Complaint PDF generation failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="complaint.pdf"'},
    )


@app.get("/api/generate-complaint-pdf")
def generate_complaint_pdf_get(session_id: str = "default", complainant_name: str = "Complainant"):
    """GET version for direct browser download links."""
    return generate_complaint_pdf(
        GenerateComplaintPdfRequest(session_id=session_id, complainant_name=complainant_name)
    )


@app.post("/api/analyze-document")
async def analyze_document(session_id: str = "default", file: UploadFile = File(...)):
    # 1. Filename sanitization & path traversal prevention
    raw_filename = file.filename or "upload.pdf"
    clean_filename = os.path.basename(raw_filename)

    # 2. File extension check
    if not clean_filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files (.pdf) are supported.")

    # 3. Content-Type MIME check
    if file.content_type and "pdf" not in file.content_type.lower() and file.content_type != "application/octet-stream":
        raise HTTPException(status_code=400, detail="Invalid content type. Uploaded file must be a PDF document.")

    # 4. Read bytes and check file size limit
    try:
        file_bytes = await file.read()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to read uploaded file: {exc}") from exc

    if len(file_bytes) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File size ({len(file_bytes)/(1024*1024):.1f}MB) exceeds maximum allowed limit of 10MB."
        )

    # 5. Magic byte header check
    if not file_bytes.startswith(b"%PDF"):
        raise HTTPException(status_code=400, detail="Invalid or corrupted PDF file (missing PDF magic header).")

    # 6. Extract text with PyMuPDF and OCR fallback
    try:
        text = PDFReader.extract_text_from_bytes(file_bytes, filename=clean_filename)
        if not text.strip():
            raise HTTPException(status_code=422, detail="No extractable text found in this PDF.")
        result = get_analyzer().analyze(text)
        _last_analysis[session_id] = result
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("Document analysis failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return {
        "document_type_guess": result.document_type_guess,
        "overall_summary":     result.overall_summary,
        "risk_score":          result.risk_score,
        "risk_level":          result.risk_level,
        "missing_clauses":     result.missing_clauses,
        "clauses":             [asdict(c) for c in result.clauses],
    }


@app.post("/api/recommend-law")
def recommend_law(request: LawRecommendRequest):
    if not request.situation.strip():
        raise HTTPException(status_code=400, detail="Situation must not be empty")
    try:
        result = get_recommender().recommend(request.situation)
        _last_recommendation[request.session_id] = result
    except Exception as exc:
        logger.exception("Law recommendation failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return asdict(result)


@app.post("/api/generate-report")
def generate_report(request: ReportRequest):
    analysis = _last_analysis.get(request.session_id)
    if analysis is None:
        raise HTTPException(
            status_code=404,
            detail="No document analysis found for this session. Call /api/analyze-document first.",
        )
    recommendation = _last_recommendation.get(request.session_id)
    try:
        pdf_bytes = _report_gen.generate(
            analysis, recommendation, document_name=request.document_name
        )
    except Exception as exc:
        logger.exception("Report generation failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="legal_report.pdf"'},
    )


# ── SafeMap routes ────────────────────────────────────────────────────────────

@app.get("/api/safemap/categories")
def safemap_categories():
    """Return all available crime categories for the map filter."""
    return {
        "categories": [
            {"key": k, "label": v}
            for k, v in CRIME_CATEGORIES.items()
        ]
    }


@app.get("/api/safemap/geojson")
def safemap_geojson(
    category: str = "domestic_violence",
    year:     int = 2023,
    db: Session = Depends(get_db),
):
    """
    Return GeoJSON FeatureCollection.
    Tamil Nadu → 38 individual district polygons coloured by district-level score.
    All other states → one polygon per state coloured by state-level score.
    """
    if category not in CRIME_CATEGORIES:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category. Choose from: {list(CRIME_CATEGORIES.keys())}",
        )
    return build_safemap_geojson(category=category, year=year, db=db)


@app.get("/api/safemap/pins")
def safemap_pins(
    category: str = None,
    db: Session = Depends(get_db),
):
    """Return all visible community incident report pins."""
    pins = get_live_pins(db, category)
    return {"pins": pins, "total": len(pins)}


@app.post("/api/safemap/report")
def submit_incident_report(
    request: IncidentReportRequest,
    db: Session = Depends(get_db),
):
    """
    Accept an anonymous incident report.
    For Tamil Nadu reports the district field must be the CAPS GeoJSON name
    e.g. 'CHENNAI', 'THE NILGIRIS', 'KALLAKKURICHI'.
    Enforces privacy (k-anonymity): Report is initially stored with is_visible=False,
    and only marked visible when the privacy threshold (k-anonymity count) is satisfied.
    No PII stored — only type, state, district, city, and hour-rounded timestamp.
    """
    # Accept both category keys and full labels
    if request.incident_type in CRIME_CATEGORIES:
        incident_type = CRIME_CATEGORIES[request.incident_type]
    elif request.incident_type in CRIME_CATEGORIES.values():
        incident_type = request.incident_type
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown incident type: {request.incident_type}",
        )

    rounded_ts = datetime.utcnow().replace(minute=0, second=0, microsecond=0)

    report = IncidentReport(
        incident_type = incident_type,
        state         = request.state.strip(),
        district      = request.district.strip().upper() if request.district else None,
        city          = request.city.strip(),
        lat           = request.lat,
        lng           = request.lng,
        timestamp     = rounded_ts,
        is_visible    = False,   # Initially hidden for privacy
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    # k-anonymity privacy check — mark visible if threshold met
    passes = check_k_anonymity(db, incident_type, request.state.strip())
    if passes:
        db.execute(
            sql_text(
                "UPDATE incident_reports SET is_visible = true "
                "WHERE incident_type = :itype AND state = :state"
            ),
            {"itype": incident_type, "state": request.state.strip()},
        )
        db.commit()

    return {
        "stored":         True,
        "visible_on_map": passes,
        "message":        (
            "Your report has been recorded anonymously and is now visible on the map."
            if passes
            else "Your report has been recorded anonymously. It will appear on the map once privacy thresholds are met."
        ),
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host=settings.host, port=settings.port, reload=True)