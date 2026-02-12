# Agentic Research Assistant

A research assistant powered by **multiple agents** (Planner → Search → Analyzer → Writer) that completes research tasks end-to-end: plan → search → analyze → write.

## How the agent workflow works

1. **User** enters a research topic and optionally toggles “Use local documents only”.
2. **Planner** (LLM): Interprets the goal and produces a short list of research steps.
3. **Search** (no LLM): Retrieves information — either from **local RAG** (chunked documents in a folder) or from **real web search** (DuckDuckGo). Falls back to mock if search fails.
4. **Analyzer** (LLM): Reads the retrieved content and extracts key ideas and themes.
5. **Writer** (LLM): Produces a short markdown report from the analysis.
6. The **orchestrator** runs these agents in sequence and streams progress to the frontend. Guardrails: sources are always listed; if nothing is found, the report says so clearly.

All LLM calls go through a single **shared client** (`backend/app/llm.py`). Without an API key, the backend runs in **mock LLM mode** so the demo works without external access.

## Project structure

```
AgenticAIinPractice/
├── backend/                 # FastAPI
│   ├── app/
│   │   ├── main.py          # POST /run (streaming SSE)
│   │   ├── llm.py           # Single LLM client + mock mode
│   │   ├── config.py
│   │   ├── orchestration.py # Sequential workflow
│   │   ├── agents/          # Planner, Search, Analyzer, Writer
│   │   ├── rag/             # Ingest, index, retrieve (local docs)
│   │   └── tools/           # MCP-ready interface (search, retrieve, save)
│   ├── data/documents/      # .txt files for local-only RAG
│   ├── requirements.txt
│   └── .env.example
├── frontend/                # Next.js (App Router, TypeScript)
│   ├── app/
│   │   ├── page.tsx         # Single page: input, timeline, report, sources
│   │   ├── layout.tsx
│   │   └── globals.css
│   └── package.json
└── README.md
```

## Run locally

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # Edit and add OPENAI_API_KEY if you want real LLM
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- API: `http://localhost:8000`
- Docs: `http://localhost:8000/docs`
- Optional: put PDF, DOCX, or TXT files in `backend/data/documents/` for local RAG, or upload via the UI.

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

- App: `http://localhost:3000`
- Set `NEXT_PUBLIC_API_URL=http://localhost:8000` if the API is on another host.

### 3. Use the demo

1. Open `http://localhost:3000`.
2. Enter a research topic and click **Run Agentic Workflow**.
3. Watch the **Agent Timeline** update as each agent runs.
4. Read the **Final Report** (markdown) and **Sources Used**.

**LLM options:** Set `OPENROUTER_API_KEY` to use [OpenRouter](https://openrouter.ai) (recommended; access to many models). Or set `OPENAI_API_KEY` for OpenAI. If neither is set, **mock LLM** mode runs for demos.

## Environment variables

See `backend/.env.example`:

| Variable | Description |
|----------|-------------|
| `OPENROUTER_API_KEY` | OpenRouter API key (recommended; many models via one API). |
| `OPENROUTER_MODEL` | Model ID, e.g. `openai/gpt-4o-mini`, `anthropic/claude-3-haiku` (default: `openai/gpt-4o-mini`). |
| `OPENAI_API_KEY` | Optional. Use for OpenAI or for RAG embeddings. |
| `OPENAI_MODEL` | OpenAI model if not using OpenRouter (default: `gpt-4o-mini`). |
| `RAG_DOCUMENTS_DIR` | Path to folder with documents (default: `./data/documents`). |
| `CHROMA_DB_PATH` | ChromaDB vector store path (default: `./data/chroma`). |
| `REPORTS_DIR` | Local reports storage (default: `./data/reports`). |
| `SENDGRID_API_KEY` / `MAILGUN_*` | Optional. Email when report is ready (set `notifyEmail` in UI). |
| `ENABLE_GOOGLE_DRIVE` | Optional. Save reports to Google Drive. |
| `MCP_*_URL` | Optional. MCP server URLs for Search, Files, Memory. |
| `HOST` / `PORT` | Server bind (default `0.0.0.0:8000`). |

## Enhancements (Phases 1–4)

1. **RAG & file upload**: Upload PDF/DOCX/TXT via `POST /ingest`; ChromaDB vector store; sync directory with `POST /ingest/sync`.
2. **Storage & notifications**: Reports saved locally and optionally to Google Drive; email via SendGrid/Mailgun when `notifyEmail` is set.
3. **Memory**: Session context and short-term memory (SQLite) for prior reports; Planner/Writer use prior context when relevant.
4. **MCP integration**: `mcp_adapter.py` delegates to MCP servers when `MCP_SEARCH_URL`, `MCP_FILES_URL`, or `MCP_MEMORY_URL` are set.

## MCP-ready design

Tools are behind a clean interface in `backend/app/tools/interface.py`:

- `search(query, local_only)` — RAG, web search (Wikipedia + DuckDuckGo), or MCP Search when configured
- `retrieve_documents(query, top_k)` — local RAG only
- `save_notes(notes)` — no-op; can be wired to MCP

Implementations can be swapped for MCP servers without changing the agents.

## License

MIT (or as you prefer).
