import logging
from pathlib import Path
from tree_sitter import Parser
from tree_sitter_language_pack import get_language
from app.ingestion.languages import language_for_file
from app.models.code_chunk import CodeChunk

logger = logging.getLogger(__name__)

SYMBOL_NODE_TYPES = {
    "function_definition", "class_definition", "method_definition",
    "function_declaration", "method_declaration", "class_declaration",
    "lexical_declaration", "interface_declaration", "struct_item",
    "impl_item", "trait_item", "function_item", "method_declaration",
}

NAME_FIELD_CANDIDATES = ("name", "declarator")


class TreeSitterCodeParser:
    def __init__(self, max_chunk_chars: int = 3200, overlap_lines: int = 8):
        self.max_chunk_chars = max_chunk_chars
        self.overlap_lines = overlap_lines

    def parse_file(self, repo_id: str, repo_root: Path, file_path: Path) -> list[CodeChunk]:
        language = language_for_file(file_path)
        if not language:
            return []

        raw = file_path.read_bytes()
        text = raw.decode("utf-8", errors="ignore")
        rel_path = str(file_path.relative_to(repo_root))

        try:
            parser = Parser(get_language(language))
            tree = parser.parse(raw)
        except Exception:
            logger.warning("Tree-sitter parse failed for %s, falling back to line chunks", rel_path, exc_info=True)
            return self._line_chunks(repo_id, rel_path, language, text, {"parse_error": True})

        chunks = []
        self._collect_symbol_chunks(tree.root_node, chunks, repo_id, rel_path, language, text)
        if not chunks:
            return self._line_chunks(repo_id, rel_path, language, text, {"fallback": "line_chunks"})
        return self._split_oversized(chunks)

    def _collect_symbol_chunks(self, node, chunks, repo_id, rel_path, language, text):
        if node.type in SYMBOL_NODE_TYPES and node.end_byte > node.start_byte:
            content = text[node.start_byte:node.end_byte]
            symbol_name = self._symbol_name(node, text)
            chunks.append(CodeChunk(
                repo_id=repo_id,
                file_path=rel_path,
                language=language,
                symbol_name=symbol_name,
                symbol_type=node.type,
                start_line=node.start_point[0] + 1,
                end_line=node.end_point[0] + 1,
                content=content,
                metadata={"parser": "tree-sitter"},
            ))
            return
        for child in node.children:
            self._collect_symbol_chunks(child, chunks, repo_id, rel_path, language, text)

    def _symbol_name(self, node, text: str) -> str | None:
        for field in NAME_FIELD_CANDIDATES:
            child = node.child_by_field_name(field)
            if child:
                candidate = text[child.start_byte:child.end_byte].strip().split("\n", 1)[0]
                return candidate[:160]
        for child in node.children[:8]:
            if child.type in {"identifier", "property_identifier", "type_identifier"}:
                return text[child.start_byte:child.end_byte].strip()[:160]
        return None

    def _split_oversized(self, chunks: list[CodeChunk]) -> list[CodeChunk]:
        out = []
        for chunk in chunks:
            if len(chunk.content) <= self.max_chunk_chars:
                out.append(chunk)
            else:
                out.extend(self._line_chunks(
                    chunk.repo_id,
                    chunk.file_path,
                    chunk.language,
                    chunk.content,
                    {**chunk.metadata, "parent_symbol": chunk.symbol_name, "split": True},
                    start_offset=chunk.start_line - 1,
                ))
        return out

    def _line_chunks(self, repo_id, rel_path, language, text, metadata, start_offset=0) -> list[CodeChunk]:
        lines = text.splitlines()
        chunks = []
        i = 0
        while i < len(lines):
            current = []
            char_count = 0
            start = i
            while i < len(lines) and char_count + len(lines[i]) + 1 <= self.max_chunk_chars:
                current.append(lines[i])
                char_count += len(lines[i]) + 1
                i += 1
            if current:
                chunks.append(CodeChunk(
                    repo_id=repo_id,
                    file_path=rel_path,
                    language=language,
                    symbol_name=None,
                    symbol_type="line_chunk",
                    start_line=start_offset + start + 1,
                    end_line=start_offset + i,
                    content="\n".join(current),
                    metadata=metadata,
                ))
            i = i if self.overlap_lines == 0 else max(i - self.overlap_lines, start + 1)
        return chunks
