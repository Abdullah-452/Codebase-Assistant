import httpx
import numpy as np
from app.core.config import get_settings


class CodeBertEmbedder:
    def __init__(self):
        settings = get_settings()
        self._model = settings.embedding_model
        self._headers = {
            "Authorization": f"Bearer {settings.hf_api_token}",
            "Content-Type": "application/json",
        }
        self._api_url = f"https://api-inference.huggingface.co/models/{self._model}"

    def embed_batch(self, texts: list[str], batch_size: int = 8) -> list[list[float]]:
        vectors: list[list[float]] = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            with httpx.Client(timeout=30) as client:
                response = client.post(
                    self._api_url,
                    headers=self._headers,
                    json={"inputs": batch, "options": {"wait_for_model": True}},
                )
                response.raise_for_status()
                result = response.json()

            # result is list of embeddings, each embedding may be [1, hidden] or [hidden]
            for item in result:
                arr = np.array(item, dtype=np.float32)
                if arr.ndim == 2:
                    arr = arr.mean(axis=0)
                norm = np.linalg.norm(arr)
                if norm > 0:
                    arr = arr / norm
                vectors.append(arr.tolist())
        return vectors
