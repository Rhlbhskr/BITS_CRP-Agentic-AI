"""Build a FAISS index for the Lumo help articles and check it after reloading."""
import os, sys, json
import numpy as np
import faiss

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, ".."))          # Week 5/utils/llm_client.py is shared
from utils.llm_client import LLMClient

with open(os.path.join(HERE, "data", "chunks.json"), encoding="utf-8") as source:
    chunks = json.load(source)
client = LLMClient.for_embeddings()
INDEX_FILE = os.path.join(HERE, "chunks.faiss")


def embed(texts):
    """Return a float32 matrix with one row per text."""
    return np.ascontiguousarray(client.embed(texts), dtype="float32")


# Step 1: build the index
vectors = embed([c["text"] for c in chunks])

# With unit-length vectors, inner product gives cosine similarity.
faiss.normalize_L2(vectors)
index = faiss.IndexFlatIP(vectors.shape[1])
index.add(vectors)
print("Embeddings:", client.embedding_id)
print("Step 1: the index holds", index.ntotal, "vectors")

# Step 2: save it, load it back
faiss.write_index(index, INDEX_FILE)
index = faiss.read_index(INDEX_FILE)

print("Step 2: saved and loaded again:", index.ntotal, "vectors")


# Step 3: search
def search(question, k=3):
    if not question.strip() or k < 1:
        return []
    query = embed([question])
    faiss.normalize_L2(query)
    scores, rows = index.search(query, min(k, index.ntotal))
    return [(chunks[row]["id"], float(score)) for score, row in zip(scores[0], rows[0])]


print("\nStep 3: search")
for question in ["Can I get my money back?", "How do I reset my password?", "What is the warranty on the Falcon S2 Pro?"]:
    print(" ", question)
    for chunk_id, score in search(question):
        print("     %.2f  %s" % (score, chunk_id))


# Search app
import gradio as gr

TEXT = {c["id"]: c["text"] for c in chunks}


def run_search(question):
    if not question.strip():
        return []
    return [[rank, round(score, 2), chunk_id, TEXT[chunk_id]] for rank, (chunk_id, score) in enumerate(search(question, 5), 1)]


with gr.Blocks(title="FAISS search") as app:
    gr.Markdown("## FAISS search\nType a question or some key terms, then press Enter.")
    box = gr.Textbox(label="Search", placeholder="for example: refund, E-4210, warranty")
    table = gr.Dataframe(headers=["rank", "score", "chunk", "text"], wrap=True)
    box.submit(run_search, box, table)
    gr.Button("Search", variant="primary").click(run_search, box, table)
    gr.Examples(["Can I get my money back?", "E-4210", "How do I reset my password?", "Falcon S2 Pro warranty", "PN-30147"], inputs=box, fn=run_search, outputs=table, run_on_click=True)

if __name__ == "__main__" and "--check" not in sys.argv:
    app.launch(inbrowser=True)
