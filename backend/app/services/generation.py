import logging
from collections.abc import Generator
from groq import Groq
from app.core.config import get_settings

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = "You are an expert software engineer. Answer questions about the codebase concisely and accurately using the provided code snippets."


class CodeLlamaGenerator:
    def __init__(self):
        settings = get_settings()
        self._client = Groq(api_key=settings.groq_api_key)
        self._model = settings.groq_model

    def stream_tokens(self, question: str, chunks: list[dict]) -> Generator[str, None, None]:
        context = "\n\n---\n\n".join(
            f"# {c['file_path']} lines {c['start_line']}-{c['end_line']}\n"
            f"```{c['language']}\n{c['content']}\n```"
            for c in chunks
        )
        user_message = f"Code context:\n\n{context}\n\nQuestion: {question}"

        try:
            stream = self._client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_message},
                ],
                max_tokens=512,
                temperature=0.2,
                stream=True,
            )
            for chunk in stream:
                token = chunk.choices[0].delta.content
                if token:
                    yield token
        except Exception as exc:
            logger.error("Groq generation failed: %s", exc, exc_info=True)
            raise
