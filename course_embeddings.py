"""Use the course embedding API or the local encoder from the Week 4 comparison."""

import os
from pathlib import Path
import sys


DEFAULT_LOCAL_MODEL = "BAAI/bge-small-en-v1.5"
ROOT = Path(__file__).resolve().parent


class LocalEmbeddings:
    def __init__(self, model_name):
        compatibility_path = ROOT / ".cache" / "embedding-deps"
        if compatibility_path.is_dir() and str(compatibility_path) not in sys.path:
            sys.path.insert(0, str(compatibility_path))
        os.environ.setdefault("HF_HOME", str(ROOT / ".cache" / "huggingface"))
        os.environ.setdefault("USE_TF", "0")
        from sentence_transformers import SentenceTransformer

        self.embedding_id = f"local:{model_name}"
        self.model = SentenceTransformer(model_name, device="cpu")

    def embed(self, texts):
        if isinstance(texts, str):
            texts = [texts]
        return self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False).tolist()


def embedding_client(client_class, provider_defaults):
    provider = os.getenv("COURSE_EMBEDDINGS") or (
        "openai" if os.getenv("OPENAI_API_KEY") else "local"
    )
    provider = provider.strip().lower()
    if provider == "local":
        return LocalEmbeddings(os.getenv("COURSE_LOCAL_EMBED_MODEL") or DEFAULT_LOCAL_MODEL)
    if provider not in provider_defaults:
        raise ValueError("COURSE_EMBEDDINGS must be local, openai, or ollama.")
    client = client_class(provider=provider)
    client.embedding_id = f"{provider}:{os.getenv('EMBED_MODEL') or provider_defaults[provider]}"
    return client
