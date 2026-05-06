# Codebase Assistant

An AI-powered tool that lets you ask questions about any GitHub repository in plain English. Point it at a codebase, and ask questions like *"How does authentication work?"* or *"Where is the database connection set up?"* — it finds the relevant code and explains it clearly.

## Live Demo

- **Frontend**: https://codebase-assistant-one.vercel.app
- **Backend API**: https://abd-452-codebase-assistant-api.hf.space/docs

## How It Works

1. **Ingest** — Paste a GitHub URL. The backend clones the repo, parses all code files into chunks using Tree-sitter, and converts them into vector embeddings stored in PostgreSQL.
2. **Query** — Ask a question in plain English. The backend finds the most relevant code chunks using vector similarity search, then sends them to an LLM which generates a clear answer.

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | FastAPI, Python |
| Code Parsing | Tree-sitter |
| Embeddings | HuggingFace Inference API (`sentence-transformers/all-MiniLM-L6-v2`) |
| Vector Search | pgvector (PostgreSQL) |
| Database | Supabase |
| LLM | Groq (`llama-3.3-70b-versatile`) |
| Backend Hosting | HuggingFace Spaces (Docker) |
| Frontend Hosting | Vercel |

## Running Locally

### Prerequisites
- Python 3.11+
- Node.js 18+
- Git

### Backend

```bash
cd backend
pip install -r requirements.txt
```

Create a `.env` file in the `backend` folder:

```env
DATABASE_URL=your_supabase_connection_string
HF_API_TOKEN=your_huggingface_token
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=llama-3.3-70b-versatile
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2
```

Start the server:

```bash
python -m uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`

## Usage

1. Enter a project name
2. Paste a GitHub repository URL
3. Click **Start ingestion** and wait for it to complete
4. Enter the same project name in Step 2
5. Ask any question about the codebase

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/ingest` | Ingest a repository (GitHub URL or local path) |
| POST | `/query` | Ask a question, returns answer + relevant chunks |
| POST | `/query/stream` | Same as above but streams the answer token by token |
| GET | `/health` | Health check |
