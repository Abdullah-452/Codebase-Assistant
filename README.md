# Codebase Assistant

Full-stack starter for a codebase Q&A assistant.

## Stack

- Backend: FastAPI
- Parsing: Tree-sitter
- Embeddings: CodeBERT (`microsoft/codebert-base`)
- Vector DB: Supabase Postgres + pgvector
- Answer model: CodeLlama through HuggingFace Inference API, reserved for the next retrieval/answering step
- Frontend: React + Vite + TypeScript

## Folder structure

```text
backend/
  app/
    api/              FastAPI routers
    core/             settings
    db/               Postgres / pgvector access
    ingestion/        parser + ingestion pipeline
    models/           dataclasses and domain models
    services/         embedding/model clients
frontend/
  src/                React app
supabase/             SQL migrations
scripts/              helper scripts
```

## 1. Create the database table

Run `supabase/001_code_chunks.sql` in your Supabase SQL editor or against local Supabase Postgres.

The migration creates:

- `code_chunks`
- `vector(768)` embedding column for CodeBERT
- IVFFlat cosine index
- `match_code_chunks(...)` RPC for later retrieval

## 2. Configure backend

```bash
cd backend
cp .env.example .env
# edit DATABASE_URL, SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, HF_API_TOKEN
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 3. Run ingestion from CLI

```bash
cd backend
python -m app.ingestion.cli /absolute/path/to/repo --repo-id my-repo --clean
```

## 4. Run API

```bash
cd backend
uvicorn app.main:app --reload
```

Then POST:

```bash
curl -X POST http://localhost:8000/ingest \
  -H 'Content-Type: application/json' \
  -d '{"repo_id":"my-repo","repo_path":"/absolute/path/to/repo","clean":true}'
```

## 5. Run frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`.

## Current implementation

The ingestion pipeline does the following:

1. Walks the repository and skips generated/binary/heavy directories.
2. Detects language from extension.
3. Uses Tree-sitter to extract symbol-level chunks when possible.
4. Falls back to overlapping line chunks when symbol extraction is unavailable.
5. Embeds chunks with CodeBERT using mean-pooled normalized vectors.
6. Upserts chunks into Supabase Postgres with pgvector.

## Next step

Add retrieval + answer generation:

- embed user query with the same CodeBERT encoder
- call `match_code_chunks`
- build a context prompt with top chunks
- call HuggingFace Inference API for CodeLlama
- stream answers to the React frontend
