from pathlib import Path
from tqdm import tqdm
from app.core.config import get_settings
from app.ingestion.parser import TreeSitterCodeParser
from app.models.code_chunk import should_skip
from app.services.embeddings import CodeBertEmbedder
from app.db.vector_store import PgVectorStore


class IngestionPipeline:
    def __init__(self):
        settings = get_settings()
        self.parser = TreeSitterCodeParser(settings.max_chunk_chars, settings.chunk_overlap_lines)
        self.embedder = CodeBertEmbedder()
        self.store = PgVectorStore()

    def ingest_repo(self, repo_id: str, repo_path: str | Path, clean: bool = False) -> dict:
        root = Path(repo_path).expanduser().resolve()
        if not root.exists() or not root.is_dir():
            raise FileNotFoundError(f"Repository path does not exist or is not a directory: {root}")

        if clean:
            self.store.delete_repo(repo_id)

        files = [p for p in root.rglob("*") if p.is_file() and not should_skip(p)]
        chunks = []
        for path in tqdm(files, desc="Parsing files"):
            chunks.extend(self.parser.parse_file(repo_id, root, path))

        embeddings = []
        contents = [self._embedding_text(chunk) for chunk in chunks]
        for i in tqdm(range(0, len(contents), 16), desc="Embedding chunks"):
            embeddings.extend(self.embedder.embed_batch(contents[i:i + 16], batch_size=8))

        written = self.store.upsert_chunks(chunks, embeddings) if chunks else 0
        return {
            "repo_id": repo_id,
            "repo_path": str(root),
            "files_seen": len(files),
            "chunks_written": written,
        }

    @staticmethod
    def _embedding_text(chunk) -> str:
        header = f"file: {chunk.file_path}\nlanguage: {chunk.language}\nsymbol: {chunk.symbol_name or ''}\n"
        return header + chunk.content
