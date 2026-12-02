# Digital Lawyer — AI Legal Assistant

A RAG-powered legal assistant: a FastAPI backend does retrieval (FAISS +
Sentence-Transformers) and generation (Google Gemini), and a React +
TypeScript + Tailwind frontend presents it as a chat/analysis tool.

**Current scope: Phases 1–5** (RAG chatbot, document analysis, risk
detection, law recommendation, PDF report generation). Phases 6–10
(multilingual, voice, OCR, form generator, case search) are described in
"Extending the Project" below with a stub already in place for OCR
(`backend/ocr.py`) — the architecture is designed so they can be added
without restructuring what's already built.

---

## 1. Project Structure

```
digital-lawyer/
├── backend/
│   ├── app.py              # FastAPI app + all API routes
│   ├── config.py           # Settings loaded from .env
│   ├── rag.py               # FAISS vector store + retrieval
│   ├── ingest.py            # Builds the vector store from dataset/
│   ├── pdf_reader.py        # PDF text extraction (PyMuPDF)
│   ├── embeddings.py        # Sentence-Transformers wrapper
│   ├── chatbot.py           # Phase 1: Gemini + RAG chat
│   ├── analyzer.py          # Phase 2/3: clause analysis + risk scoring
│   ├── law_recommender.py   # Phase 4: law recommendation
│   ├── report.py            # Phase 5: PDF report generator (ReportLab)
│   ├── ocr.py                # Phase 8 stub (not wired in yet)
│   ├── utils/
│   │   ├── logger.py
│   │   └── text_utils.py
│   ├── dataset/              # Sample legal reference documents (.txt)
│   ├── vectorstore/           # FAISS index gets written here by ingest.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/                  # React + TypeScript + Tailwind (Vite)
│   └── src/
│       ├── App.tsx
│       ├── api.ts
│       └── components/
├── .gitignore
└── README.md
```

---

## 2. Prerequisites (Windows)

- **Python 3.11 or 3.12** — https://www.python.org/downloads/ (check "Add
  python.exe to PATH" during install)
- **Node.js 18+** — https://nodejs.org/
- **A Gemini API key** — https://aistudio.google.com/app/apikey
- **A current Gemini model name.** This project defaults to
  `gemini-3.5-flash` (GA as of June 2026). Do not assume this stays valid
  forever — Google renames/retires model versions (e.g. `gemini-2.0-flash`
  was shut down 1 June 2026). Check
  https://ai.google.dev/gemini-api/docs/models if requests start failing.

> ⚠️ **About your API key:** never paste a real API key into a chat, commit
> it to git, or hardcode it into a source file. Put it only in
> `backend\.env` (which is git-ignored). If you've ever pasted a real key
> anywhere public, regenerate it at the link above first.

---

## 3. Backend Setup (PowerShell)

Open **PowerShell** in the `digital-lawyer` folder.

```powershell
cd backend

# Create and activate a virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1
```

> If PowerShell blocks the activation script with an execution-policy error,
> run this once (in an Administrator PowerShell), then retry activation:
> ```powershell
> Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
> ```

```powershell
# Install dependencies (this will take a few minutes the first time -
# it downloads PyTorch for sentence-transformers)
pip install -r requirements.txt
```

```powershell
# Create your .env file from the template
Copy-Item .env.example .env
notepad .env
```

In Notepad, set:
```
GEMINI_API_KEY=your_actual_key_here
GEMINI_MODEL=<current gemini flash model name from ai.google.dev/gemini-api/docs/models>
```
Save and close Notepad.

```powershell
# Build the FAISS knowledge base from backend/dataset/ (run once, and again
# any time you add/change files in dataset/)
python ingest.py
```

You should see output ending in something like
`Ingestion complete. Total chunks indexed: NN`.

> **First run needs internet access once:** `sentence-transformers` downloads
> the `all-MiniLM-L6-v2` model (~90 MB) from Hugging Face the first time
> `ingest.py` runs. After that it's cached locally and works offline.

```powershell
# Start the API server
uvicorn app:app --reload --host 127.0.0.1 --port 8000
```

Leave this PowerShell window running. Visit http://127.0.0.1:8000/api/health
in a browser — you should see `"status": "ok"`.

Interactive API docs are auto-generated at http://127.0.0.1:8000/docs.

---

## 4. Frontend Setup (a second PowerShell window)

Open a **new** PowerShell window (keep the backend one running).

```powershell
cd digital-lawyer\frontend
npm install
npm run dev
```

Open the URL it prints (typically **http://localhost:5173**) in your browser.

---

## 5. Using the App

- **Ask tab (Phase 1):** ask a legal question; the answer is grounded in
  retrieved chunks from `backend/dataset/`, with sources and a confidence
  stamp shown.
- **Analyze tab (Phase 2/3/5):** upload a text-based contract PDF to get a
  clause-by-clause explanation, risk stamps, missing-clause detection, an
  overall risk score, and a downloadable PDF report.
- **Recommend tab (Phase 4):** describe a situation in plain English (e.g.
  "my landlord won't return my deposit") to get applicable laws, remedies,
  next steps, and relevant portals.

---

## 6. Adding Real Legal Documents

Drop `.pdf` or `.txt` files into `backend/dataset/`, then re-run:

```powershell
cd backend
.\venv\Scripts\Activate.ps1
python ingest.py
```
Restart `uvicorn` (Ctrl+C, then re-run the same command) to pick up the
rebuilt index.

The five `.txt` files shipped in `dataset/` are original plain-English
summaries written for this project as a starter knowledge base — replace or
supplement them with real statute PDFs (Constitution of India, Consumer
Protection Act, labour codes, etc.) for a stronger viva demo.

---

## 7. Troubleshooting

| Problem | Likely cause / fix |
|---|---|
| `uvicorn` fails to import `google.generativeai` | Virtual env not activated, or `pip install -r requirements.txt` didn't finish — re-run it. |
| Chat returns "couldn't find anything relevant" for everything | You haven't run `python ingest.py`, or it failed. Check `backend/vectorstore/` has `faiss.index` and `metadata.pkl`. |
| Gemini call fails with an auth/model error | Check `GEMINI_API_KEY` and `GEMINI_MODEL` in `backend\.env` — verify the model name against https://ai.google.dev/gemini-api/docs/models |
| Frontend shows network errors | Confirm the backend is running on port 8000 and `frontend/src/api.ts`'s `API_BASE` matches. |
| PDF upload says "no extractable text" | The PDF is a scanned image, not real text — this needs OCR (Phase 8, see `backend/ocr.py`), not yet wired into `app.py`. |
| `Activate.ps1` blocked | Run the `Set-ExecutionPolicy` command in section 3. |

---

## 8. Extending to Phases 6–10

The codebase is deliberately modular so each remaining phase is additive:

- **Phase 6 (Multilingual):** add a `translator.py` using the Gemini API
  itself (ask it to translate the final answer) or `googletrans`; call it
  in `app.py` before returning `answer`.
- **Phase 7 (Voice):** add speech-to-text (e.g. Web Speech API on the
  frontend, or `SpeechRecognition` in Python) feeding into the existing
  `/api/chat` endpoint, and text-to-speech on the response.
- **Phase 8 (OCR):** `backend/ocr.py` already has a working `OCRReader`
  class (requires installing the Tesseract binary, not just the Python
  package) — wire it into `/api/analyze-document` as a fallback when
  `PDFReader` extracts no text.
- **Phase 9 (Form Generator):** add a `form_generator.py` with Gemini
  prompts per document type (complaint letter, legal notice, affidavit,
  RTI application) and a `/api/generate-form` endpoint reusing `report.py`'s
  ReportLab patterns for PDF output.
- **Phase 10 (Case Search):** would need a case-law dataset ingested the
  same way as `dataset/` via `ingest.py`, with a dedicated FAISS index (or
  a `source_type` metadata field to filter within the existing one).

---

## 9. Why This Architecture (viva notes)

- **RAG over fine-tuning:** the knowledge base can be updated by dropping
  files into `dataset/` and re-running `ingest.py` — no model retraining.
- **Local embeddings, cloud generation:** Sentence-Transformers runs
  on-device for retrieval (free, fast, no API latency on every keystroke);
  Gemini is only called for the final natural-language generation step.
- **Grounding against hallucination:** `chatbot.py` never sends an
  open-ended prompt — Gemini only ever sees the user's question plus the
  exact retrieved text, with an explicit instruction to say "not enough
  information" rather than guess.
- **Structured extraction for analysis:** `analyzer.py` and
  `law_recommender.py` request strict JSON from Gemini instead of free text,
  so the frontend renders a real table/UI instead of parsing prose.
- **Separation of concerns:** retrieval (`rag.py`), generation (`chatbot.py`),
  and each phase's business logic (`analyzer.py`, `law_recommender.py`,
  `report.py`) are independent modules — each can be explained, tested, or
  swapped out on its own.
