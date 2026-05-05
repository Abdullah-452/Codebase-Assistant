from contextlib import contextmanager
from psycopg_pool import ConnectionPool
from app.core.config import get_settings

_pool: ConnectionPool | None = None


def _get_pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        settings = get_settings()
        try:
            _pool = ConnectionPool(conninfo=settings.database_url, min_size=1, max_size=8, open=True)
        except Exception as exc:
            raise RuntimeError(f"Failed to connect to database: {exc}") from exc
    return _pool


@contextmanager
def get_conn():
    with _get_pool().connection() as conn:
        yield conn
