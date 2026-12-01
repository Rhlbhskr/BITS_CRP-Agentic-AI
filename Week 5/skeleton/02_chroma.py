"""Run the Lumo search against a persistent Chroma collection."""
import hashlib
import os, sys, json
import numpy as np
import chromadb

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, ".."))          # Week 5/utils/llm_client.py is shared
from utils.llm_client import LLMClient

with open(os.path.join(HERE, "data", "chunks.json"), encoding="utf-8") as source:
    chunks = json.load(source)
client = LLMClient.for_embeddings()


def embed(texts):
    return np.array(client.embed(texts), dtype="float32")


# Step 1: make a collection and put the chunks in
db = chromadb.PersistentClient(path=os.path.join(HERE, "chroma_db"))
# Keep collections separate when either the data or the embedding model changes.
collection_key = json.dumps([client.embedding_id, chunks], sort_keys=True).encode("utf-8")
collection_name = "lumo-" + hashlib.sha256(collection_key).hexdigest()[:16]
collection = db.get_or_create_collection(
    collection_name, metadata={"hnsw:space": "cosine"}, embedding_function=None
)
texts = [chunk["text"] for chunk in chunks]
collection.upsert(ids=[chunk["id"] for chunk in chunks], documents=texts,
                  embeddings=embed(texts).tolist())
print("Embeddings:", client.embedding_id)
print("Step 1: the collection holds", collection.count(), "chunks")


# Step 2: search
def search(question, k=3):
    if not question.strip() or k < 1:
        return []
    result = collection.query(query_embeddings=embed([question]).tolist(),
                              n_results=min(k, collection.count()))
    return [(chunk_id, 1 - distance) for chunk_id, distance in
            zip(result["ids"][0], result["distances"][0])]


print("\nStep 2: search")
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


with gr.Blocks(title="Chroma search") as app:
    gr.Markdown("## Chroma search\nType a question or some key terms, then press Enter.")
    box = gr.Textbox(label="Search", placeholder="for example: refund, E-4210, warranty")
    table = gr.Dataframe(headers=["rank", "score", "chunk", "text"], wrap=True)
    box.submit(run_search, box, table)
    gr.Button("Search", variant="primary").click(run_search, box, table)
    gr.Examples(["Can I get my money back?", "E-4210", "How do I reset my password?", "Falcon S2 Pro warranty", "PN-30147"], inputs=box, fn=run_search, outputs=table, run_on_click=True)

if __name__ == "__main__" and "--check" not in sys.argv:
    app.launch(inbrowser=True)
