import json
import logging
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from app.services.embeddings import CodeBertEmbedder
from app.services.generation import CodeLlamaGenerator
from app.db.vector_store import PgVectorStore
from app.core.config import get_settings

router = APIRouter(prefix="/query", tags=["query"])
logger = logging.getLogger(__name__)

_embedder: CodeBertEmbedder | None = None
_generator: CodeLlamaGenerator | None = None
_store = PgVectorStore()


def _get_embedder() -> CodeBertEmbedder:
    global _embedder
    if _embedder is None:
        _embedder = CodeBertEmbedder()
    return _embedder


def _get_generator() -> CodeLlamaGenerator | None:
    global _generator
    if not get_settings().hf_api_token:
        return None
    if _generator is None:
        _generator = CodeLlamaGenerator()
    return _generator


class QueryRequest(BaseModel):
    repo_id: str
    query: str
    top_k: int = Field(default=8, ge=1, le=20)


@router.post("")
def query_repo(payload: QueryRequest):
    try:
        embedding = _get_embedder().embed_batch([payload.query])[0]
        chunks = _store.search_chunks(payload.repo_id, embedding, payload.top_k)
    except Exception as exc:
        logger.error("Vector search failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail="Query failed") from exc

    generator = _get_generator()
    if not generator:
        return {"chunks": chunks, "answer": None, "note": "Set HF_API_TOKEN to enable answer generation"}

    try:
        answer_tokens: list[str] = []
        for token in generator.stream_tokens(payload.query, chunks):
            answer_tokens.append(token)
        return {"chunks": chunks, "answer": "".join(answer_tokens)}
    except Exception as exc:
        logger.error("Generation failed: %s", exc, exc_info=True)
        return {"chunks": chunks, "answer": None, "error": "Generation failed"}


@router.post("/stream")
def query_stream(payload: QueryRequest):
    try:
        embedding = _get_embedder().embed_batch([payload.query])[0]
        chunks = _store.search_chunks(payload.repo_id, embedding, payload.top_k)
    except Exception as exc:
        logger.error("Vector search failed: %s", exc, exc_info=True)
        raise HTTPException(status_code=500, detail="Query failed") from exc

    generator = _get_generator()

    def event_stream():
        yield f"data: {json.dumps({'type': 'chunks', 'chunks': chunks})}\n\n"

        if not generator:
            yield f"data: {json.dumps({'type': 'done'})}\n\n"
            return

        try:
            for token in generator.stream_tokens(payload.query, chunks):
                yield f"data: {json.dumps({'type': 'token', 'text': token})}\n\n"
        except Exception as exc:
            logger.error("Streaming generation failed: %s", exc, exc_info=True)
            yield f"data: {json.dumps({'type': 'error', 'message': 'Generation failed'})}\n\n"

        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
