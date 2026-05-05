import logging
from pathlib import Path
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException
from app.ingestion.pipeline import IngestionPipeline

router = APIRouter(prefix="/ingest", tags=["ingestion"])
logger = logging.getLogger(__name__)


class IngestRequest(BaseModel):
    repo_id: str
    repo_path: str
    clean: bool = False


@router.post("")
def ingest_repo(payload: IngestRequest):
    repo_path = Path(payload.repo_path).resolve()
    if not repo_path.is_dir():
        raise HTTPException(status_code=400, detail="repo_path must be an existing directory")

    try:
        return IngestionPipeline().ingest_repo(payload.repo_id, str(repo_path), clean=payload.clean)
    except Exception as exc:
        logger.error("Ingestion failed for repo_id=%s: %s", payload.repo_id, exc, exc_info=True)
        raise HTTPException(status_code=500, detail="Ingestion failed") from exc
