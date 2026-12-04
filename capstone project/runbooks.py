"""Section-based runbook retrieval with a persistent semantic index."""
import hashlib
import json
import math
import os
import re
import tempfile
from pathlib import Path
from functools import lru_cache

from pipeline import argument, tool

KB = Path(__file__).resolve().parent / "kb"
MODEL = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def encoder():
    os.environ.setdefault("USE_TF", "0")
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(MODEL, device="cpu", local_files_only=os.getenv("HF_HUB_OFFLINE") == "1")


def tokens(text):
    return set(re.findall(r"[a-z]+", text.lower()))


def passages(folder):
    for path in sorted(Path(folder).glob("RB-*.md")):
        identifier = path.stem
        title, *sections = re.split(r"^## ", path.read_text(encoding="utf-8"), flags=re.M)
        for section in sections:
            heading, _, body = section.partition("\n")
            yield {"id": identifier, "section": heading.strip(), "title": title.strip("# \n"),
                   "text": body.strip()}


class Runbooks:
    def __init__(self, root, mode="semantic", folder=KB):
        if mode not in ("semantic", "lexical"):
            raise ValueError("retrieval mode must be semantic or lexical")
        self.mode, self.root = mode, Path(root)
        self.documents = list(passages(folder))
        self.index = self.encoder = None

    def prepare(self):
        import faiss

        self.root.mkdir(parents=True, exist_ok=True)
        fingerprint = hashlib.sha256(json.dumps([MODEL, self.documents]).encode()).hexdigest()[:24]
        filename = self.root / f"runbooks-{fingerprint}.faiss"
        self.encoder = encoder()
        if filename.is_file():
            self.index = faiss.read_index(str(filename))
            if self.index.ntotal == len(self.documents):
                return
        vectors = self.encoder.encode([self.content(doc) for doc in self.documents],
                                      normalize_embeddings=True, show_progress_bar=False)
        self.index = faiss.IndexFlatIP(vectors.shape[1])
        self.index.add(vectors)
        with tempfile.NamedTemporaryFile(dir=self.root, delete=False) as stream:
            temporary = Path(stream.name)
        try:
            faiss.write_index(self.index, str(temporary))
            temporary.replace(filename)
        finally:
            temporary.unlink(missing_ok=True)

    @staticmethod
    def content(document):
        return f"{document['title']} {document['section']} {document['text']}"

    @tool
    def search_runbook(self, query: str, *, weight=0.0):
        query = argument(query, "query")
        query_tokens = tokens(query)
        lexical = []
        for document in self.documents:
            vocabulary = tokens(self.content(document))
            lexical.append(len(query_tokens & vocabulary) / math.sqrt(max(1, len(query_tokens) * len(vocabulary))))
        if self.mode == "semantic":
            if self.index is None:
                self.prepare()
            query_vector = self.encoder.encode([query], normalize_embeddings=True, show_progress_bar=False)
            scores, indices = self.index.search(query_vector, len(self.documents))
            ranked = [(int(i), float(s)) for i, s in zip(indices[0], scores[0]) if float(s) >= 0.30]
        else:
            ranked = [(i, score) for i, score in enumerate(lexical) if score >= 0.10]
        ranked.sort(key=lambda item: (1 - weight) * item[1] + weight * lexical[item[0]], reverse=True)
        hits, seen = [], set()
        for index, score in ranked:
            passage = self.documents[index]
            if passage["id"] in seen:
                continue
            seen.add(passage["id"])
            hits.append(dict(passage, score=round(score, 4), evidence_id=f"{passage['id']}:{passage['section']}"))
            if len(hits) == 3:
                break
        return {"status": "found" if hits else "no_match", "passages": hits, "retrieval": self.mode}
