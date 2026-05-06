import json
import numpy as np
from psycopg.rows import dict_row
from pgvector.psycopg import register_vector
from app.db.postgres import get_conn
from app.models.code_chunk import CodeChunk


class PgVectorStore:
    def upsert_chunks(self, chunks: list[CodeChunk], embeddings: list[list[float]]) -> int:
        if len(chunks) != len(embeddings):
            raise ValueError("chunks and embeddings must have the same length")

        rows = [
            (
                chunk.stable_id,
                chunk.repo_id,
                chunk.file_path,
                chunk.language,
                chunk.symbol_name,
                chunk.symbol_type,
                chunk.start_line,
                chunk.end_line,
                chunk.content,
                json.dumps(chunk.metadata),
                embedding,
            )
            for chunk, embedding in zip(chunks, embeddings)
        ]

        with get_conn() as conn:
            register_vector(conn)
            with conn.cursor(row_factory=dict_row) as cur:
                cur.executemany(
                    """
                    insert into code_chunks (
                        id, repo_id, file_path, language, symbol_name, symbol_type,
                        start_line, end_line, content, metadata, embedding
                    ) values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    on conflict (id) do update set
                        symbol_name = excluded.symbol_name,
                        symbol_type = excluded.symbol_type,
                        content = excluded.content,
                        metadata = excluded.metadata,
                        embedding = excluded.embedding,
                        updated_at = now()
                    """,
                    rows,
                )
            conn.commit()
        return len(rows)

    def search_chunks(self, repo_id: str, query_embedding: list[float], top_k: int = 8) -> list[dict]:
        embedding = np.array(query_embedding, dtype=np.float32)
        with get_conn() as conn:
            register_vector(conn)
            with conn.cursor(row_factory=dict_row) as cur:
                cur.execute(
                    "SELECT * FROM match_code_chunks(%s, %s, %s)",
                    (embedding, repo_id, top_k),
                )
                return cur.fetchall()

    def delete_repo(self, repo_id: str) -> None:
        with get_conn() as conn:
            with conn.cursor() as cur:
                cur.execute("delete from code_chunks where repo_id = %s", (repo_id,))
            conn.commit()
