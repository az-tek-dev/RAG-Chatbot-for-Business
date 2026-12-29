# RAG Chatbot for Business

Production-style retrieval-augmented generation (RAG) chatbot for SaaS knowledge bases. Teams upload product docs, policies, and runbooks; the assistant answers with grounded responses and source citations.

This project follows a LangChain-style architecture: document loading, chunking, embeddings, a tenant-isolated vector store, query rewriting, retrieval, and citation-aware generation. 

For technical support, questions, or collaboration opportunities, feel free to contact me at [gmail: k0913613@gmail.com, telegram: https://t.me/az_tekDev].

## Features

- Multi-tenant knowledge bases with API-key authentication
- Ingestion for PDF, Markdown, HTML, DOCX, CSV, and TXT
- Recursive chunking with overlap and metadata (`filename`, `page`, `chunk_index`)
- Chroma vector store with MMR retrieval and score thresholds
- Conversation memory and follow-up query rewriting
- Streaming chat over Server-Sent Events
- Source citations on every grounded answer
- FastAPI backend and a browser UI for upload + chat
- SQLite metadata store for knowledge bases, documents, and conversations
- Docker Compose deployment
- Provider switch: OpenAI, Azure OpenAI, Groq, or Ollama

## Architecture

```text
Browser UI / API client
        |
        v
   FastAPI  (/api/v1)
        |
        +--> Auth + tenant isolation
        +--> Knowledge base & document services
        +--> Conversation store (SQLite)
        |
        v
   RAG pipeline
        |-- loaders / chunking
        |-- embeddings
        |-- Chroma collections per tenant + knowledge base
        |-- retriever (MMR + threshold)
        +-- LLM answer with citations
```

Each tenant knowledge base is stored in its own Chroma collection. Retrieval never crosses tenant or knowledge-base boundaries.

## Project structure

```text
app/
  api/                 REST routes for health, KBs, documents, chat, conversations
  core/                auth, logging, middleware, errors
  db/                  SQLAlchemy models and session
  models/              Pydantic schemas
  rag/                 loaders, chunking, providers, vector store, pipeline
  services/            ingest, chat, knowledge base, conversations
  static/              web UI
data/sample/           Sample knowledge base
scripts/seed_sample.py seed helper
tests/                 unit and API tests
```

## Requirements

- Python 3.11+
- An LLM + embedding provider key (OpenAI by default)
- Optional: Docker

## Quick start

1. Copy environment variables:

```bash
copy .env.example .env
```

On macOS/Linux use `cp .env.example .env`.

2. Edit `.env`:

- Set `API_KEY` to a long random secret
- Set `OPENAI_API_KEY`
- Keep `LLM_PROVIDER=openai` unless you are using Azure, Groq, or Ollama

3. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

4. Start the app:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

5. Open [http://127.0.0.1:8000](http://127.0.0.1:8000), paste the API key, create a knowledge base, and upload files from `data/sample/`.

Optional seed (API must already be running):

```bash
python scripts/seed_sample.py
```

Then ask: `What is the Enterprise uptime SLA?`

## Docker

```bash
copy .env.example .env
docker compose up --build
```

The API and UI are published on port `8000`. Persist `./data` so Chroma, uploads, and SQLite survive restarts.

## Configuration

| Variable | Purpose |
| --- | --- |
| `API_KEY` | Shared secret required on protected routes |
| `DEFAULT_TENANT_ID` | Tenant used when `X-Tenant-Id` is omitted |
| `LLM_PROVIDER` | `openai`, `azure`, `groq`, or `ollama` |
| `EMBEDDING_PROVIDER` | Embedding backend |
| `RETRIEVAL_TOP_K` | Number of chunks sent to the LLM |
| `RETRIEVAL_MMR` | Enable maximal marginal relevance |
| `CHUNK_SIZE` / `CHUNK_OVERLAP` | Splitter settings |
| `MAX_UPLOAD_MB` | Upload size limit |
| `ENABLE_QUERY_REWRITE` | Rewrite follow-up questions before retrieval |

See `.env.example` for the full list.

## API

All protected routes require:

```http
X-API-Key: <your-api-key>
X-Tenant-Id: demo
```

Interactive docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/api/v1/health` | Liveness |
| `GET` | `/api/v1/ready` | Pipeline readiness |
| `POST` | `/api/v1/knowledge-bases` | Create a knowledge base |
| `GET` | `/api/v1/knowledge-bases` | List knowledge bases |
| `DELETE` | `/api/v1/knowledge-bases/{id}` | Delete a knowledge base |
| `POST` | `/api/v1/knowledge-bases/{id}/documents` | Upload and index a file |
| `GET` | `/api/v1/knowledge-bases/{id}/documents` | List documents |
| `DELETE` | `/api/v1/knowledge-bases/{id}/documents/{doc_id}` | Delete a document |
| `POST` | `/api/v1/chat` | Grounded answer |
| `POST` | `/api/v1/chat/stream` | Streaming grounded answer |
| `GET` | `/api/v1/conversations` | List conversations |
| `GET` | `/api/v1/conversations/{id}` | Conversation transcript |

Example chat request:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -H "X-API-Key: change-me-to-a-long-random-secret" \
  -H "X-Tenant-Id: demo" \
  -d "{\"knowledge_base_id\":\"<kb-id>\",\"message\":\"How do refunds work?\"}"
```

## RAG behavior

1. Uploaded files are stored on disk and parsed into text.
2. Text is split into overlapping chunks.
3. Chunks are embedded and written to a tenant-specific Chroma collection.
4. A user question is optionally rewritten using recent conversation turns.
5. The retriever returns the top chunks, optionally with MMR.
6. The LLM answers only from those chunks and cites `filename #chunk`.
7. The question, answer, and citations are saved to the conversation.

If retrieval finds nothing relevant, the assistant is instructed to say the knowledge base does not contain the answer.

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

Health, auth, loaders, and chunking tests run without a live LLM key. End-to-end chat requires provider credentials.

## Security notes

- Change `API_KEY` before any shared deployment.
- Keep `.env` out of source control.
- Tenant IDs isolate metadata and vector collections; treat API keys as workspace secrets.
- Uploaded files are stored under `data/uploads/<tenant>/<knowledge-base>/`.
- Rotate keys if they are exposed. This sample uses a single workspace key for simplicity.

## Production hardening checklist

- Put the API behind HTTPS and a reverse proxy
- Replace SQLite with Postgres for concurrent writers
- Move Chroma to a managed vector database if you outgrow a single node
- Add per-tenant API keys and SSO
- Add request tracing, structured logs, and uptime alerts
- Evaluate retrieval quality with a golden question set before launch

## Contact Information

- Gmail: k0913613@gmail.com
- Telegram: https://t.me/az_tekDev
