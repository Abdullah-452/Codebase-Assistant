import logging
import shutil
import tempfile
from pathlib import Path
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException
from app.ingestion.pipeline import IngestionPipeline

router = APIRouter(prefix="/ingest", tags=["ingestion"])
logger = logging.getLogger(__name__)


class IngestRequest(BaseModel):
    repo_id: str
    repo_url: str | None = None
    repo_path: str | None = None
    clean: bool = False


@router.post("")
def ingest_repo(payload: IngestRequest):
    if not payload.repo_url and not payload.repo_path:
        raise HTTPException(status_code=400, detail="Provide either repo_url or repo_path")

    tmp_dir = None

    try:
        if payload.repo_url:
            tmp_dir = tempfile.mkdtemp()
            _clone_repo(payload.repo_url, tmp_dir)
            repo_path = tmp_dir
        else:
            resolved = Path(payload.repo_path).resolve()
            if not resolved.is_dir():
                raise HTTPException(status_code=400, detail="repo_path must be an existing directory")
            repo_path = str(resolved)

        return IngestionPipeline().ingest_repo(payload.repo_id, repo_path, clean=payload.clean)

    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Ingestion failed for repo_id=%s: %s", payload.repo_id, exc, exc_info=True)
        raise HTTPException(status_code=500, detail="Ingestion failed") from exc
    finally:
        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)


def _clone_repo(url: str, target_dir: str) -> None:
    import subprocess
    result = subprocess.run(
        ["git", "clone", "--depth=1", url, target_dir],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"Git clone failed: {result.stderr}")
