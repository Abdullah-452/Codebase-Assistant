import json
import logging
from collections.abc import Generator
import httpx
from app.core.config import get_settings

logger = logging.getLogger(__name__)

PROMPT_TEMPLATE = """\
You are an expert software engineer. Use the following code snippets to answer the question concisely.

{context}

Question: {question}
Answer:"""


class CodeLlamaGenerator:
    def __init__(self):
        settings = get_settings()
        self._api_base = f"https://api-inference.huggingface.co/models/{settings.hf_codellama_model}"
        self._headers = {
            "Authorization": f"Bearer {settings.hf_api_token}",
            "Content-Type": "application/json",
        }

    def stream_tokens(self, question: str, chunks: list[dict]) -> Generator[str, None, None]:
        context = "\n\n---\n\n".join(
            f"# {c['file_path']} lines {c['start_line']}-{c['end_line']}\n"
            f"```{c['language']}\n{c['content']}\n```"
            for c in chunks
        )
        prompt = PROMPT_TEMPLATE.format(context=context, question=question)

        try:
            with httpx.Client(timeout=60) as client:
                with client.stream(
                    "POST",
                    f"{self._api_base}/generate_stream",
                    headers=self._headers,
                    json={
                        "inputs": prompt,
                        "parameters": {
                            "max_new_tokens": 512,
                            "temperature": 0.2,
                            "return_full_text": False,
                        },
                    },
                ) as response:
                    response.raise_for_status()
                    for line in response.iter_lines():
                        if not line.startswith("data:"):
                            continue
                        payload = json.loads(line[5:].strip())
                        token_text = payload.get("token", {}).get("text", "")
                        if token_text:
                            yield token_text
        except httpx.HTTPStatusError as exc:
            logger.error("HuggingFace API error %s: %s", exc.response.status_code, exc.response.text)
            raise
        except Exception as exc:
            logger.error("Generation stream failed: %s", exc, exc_info=True)
            raise
