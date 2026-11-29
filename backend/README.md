# Vihaan AI — Portfolio RAG Backend

CPU-only Retrieval-Augmented Generation (RAG) backend built with **FastAPI**, **Sentence Transformers (`all-MiniLM-L6-v2`)**, **ChromaDB**, **PyMuPDF**, and **Google Gemini API**.

## Architecture

- **Knowledge Base (`data/knowledge_base.json`)**: Structured JSON records with unique IDs, categories, metadata, source URLs, and timestamps.
- **Embeddings (`app/rag/embeddings.py`)**: `all-MiniLM-L6-v2` pinned to `device="cpu"`.
- **Vector Store (`app/rag/store.py`)**: Persistent ChromaDB with deterministic chunk IDs (`<record_id>__chunk_<idx>`) to prevent duplication.
- **Hybrid Retriever (`app/rag/retriever.py`)**: Combines semantic vector search, metadata filtering, structured exact-fact lookup, and URL retrieval.
- **Generator (`app/rag/generator.py`)**: Grounded Gemini prompt with strict anti-hallucination rules and conversation history support.
- **API (`app/main.py`)**: `GET /health`, `POST /chat`, `POST /ingest` (API-key protected), `GET /sources`, plus CORS and IP rate limiting.

## Local Development

```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit .env and set GEMINI_API_KEY
uvicorn app.main:app --reload --port 8000
```

Run tests (CPU-only):

```bash
pytest -v
```

## Environment Variables

See `.env.example`:

- `GEMINI_API_KEY`: Google Gemini API key (required for `/chat`).
- `GEMINI_MODEL`: Default `gemini-3.8-flash`.
- `ADMIN_API_KEY`: Secret key required in `X-API-Key` header for `POST /ingest`.
- `CORS_ORIGINS`: Comma-separated allowed frontend origins.
- `RATE_LIMIT_REQUESTS` / `RATE_LIMIT_WINDOW_SECONDS`: Sliding-window rate limit for `/chat`.

## Deployment (Render / Railway / Cloud Run)

GitHub Pages serves only static files and cannot host Python/FastAPI. Deploy `backend/` separately:

1. **Render (Docker)**:
   - Connect the GitHub repo, set **Root Directory** to `backend`, **Runtime** to `Docker`.
   - Set environment variables (`GEMINI_API_KEY`, `ADMIN_API_KEY`, `CORS_ORIGINS=https://vihaanvarshney.com,https://www.vihaanvarshney.com`).
   - Deploy and copy the service URL (e.g. `https://vihaan-ai-api.onrender.com`).
2. **Connect Frontend**:
   - Update `<meta name="vihaan-ai-api" content="https://your-backend-url">` in root `index.html`.
   - Push to `main` (with your approval) to publish via GitHub Pages.

## Production Testing Checklist

- [ ] `GET /health` returns `{"status": "ok", "device": "cpu", "gemini_configured": true}` and `collection_count > 0`.
- [ ] `GET /sources` lists all verified knowledge base records.
- [ ] `POST /ingest` without `X-API-Key` returns `401`; with valid key returns `200`.
- [ ] `POST /chat` returns grounded answer, `sources`, and clickable `urls`.
- [ ] Frontend widget on `https://vihaanvarshney.com` opens, sends a message, renders clickable source chips, and handles errors/retries cleanly.
- [ ] `GEMINI_API_KEY` is never present in any frontend JS/HTML/network response.
