from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class CodeChunk:
    repo_id: str
    file_path: str
    language: str
    symbol_name: str | None
    symbol_type: str | None
    start_line: int
    end_line: int
    content: str
    metadata: dict[str, Any]

    @property
    def stable_id(self) -> str:
        return f"{self.repo_id}:{self.file_path}:{self.start_line}:{self.end_line}:{hash(self.content)}"


def should_skip(path: Path) -> bool:
    ignored_parts = {
        ".git", "node_modules", "dist", "build", ".venv", "venv", "__pycache__",
        ".next", ".turbo", "coverage", ".pytest_cache", ".mypy_cache"
    }
    ignored_suffixes = {
        ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".pdf", ".zip", ".tar",
        ".gz", ".lock", ".sqlite", ".db", ".pyc", ".so", ".dylib", ".exe"
    }
    return any(part in ignored_parts for part in path.parts) or path.suffix.lower() in ignored_suffixes
