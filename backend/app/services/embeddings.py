import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer
from app.core.config import get_settings


class CodeBertEmbedder:
    def __init__(self):
        settings = get_settings()
        self.tokenizer = AutoTokenizer.from_pretrained(settings.embedding_model)
        self.model = AutoModel.from_pretrained(settings.embedding_model)
        self.model.eval()

    @torch.inference_mode()
    def embed_batch(self, texts: list[str], batch_size: int = 8) -> list[list[float]]:
        vectors: list[list[float]] = []
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            encoded = self.tokenizer(
                batch,
                padding=True,
                truncation=True,
                max_length=512,
                return_tensors="pt",
            )
            output = self.model(**encoded)
            mask = encoded["attention_mask"].unsqueeze(-1)
            pooled = (output.last_hidden_state * mask).sum(dim=1) / mask.sum(dim=1).clamp(min=1)
            normalized = torch.nn.functional.normalize(pooled, p=2, dim=1)
            vectors.extend(normalized.cpu().numpy().astype(np.float32).tolist())
        return vectors
