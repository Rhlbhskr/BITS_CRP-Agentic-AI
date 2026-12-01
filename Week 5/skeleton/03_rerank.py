"""Compare the vector ranking with a keyword rerank on ten sample questions."""
from functools import lru_cache
import os, sys, json
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(HERE, ".."))          # Week 5/utils/llm_client.py is shared
from utils.llm_client import LLMClient
from utils.kb_search import words

with open(os.path.join(HERE, "data", "chunks.json"), encoding="utf-8") as source:
    chunks = json.load(source)
with open(os.path.join(HERE, "data", "questions.json"), encoding="utf-8") as source:
    questions = json.load(source)
client = LLMClient.for_embeddings()
IDS = [c["id"] for c in chunks]
TEXT = {c["id"]: c["text"] for c in chunks}

vectors = np.array(client.embed([c["text"] for c in chunks]))
vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)

# Reuse query scores while comparing weights.
@lru_cache(maxsize=256)
def vector_scores(question):
    query = np.array(client.embed(question)[0])
    return vectors @ (query / np.linalg.norm(query))


def vector_search(question, k=10):
    """Return the k closest chunks as (chunk ID, score) pairs."""
    scores = vector_scores(question)
    return [(IDS[i], float(scores[i])) for i in np.argsort(-scores)[:k]]


def vector_only(question):
    return [chunk_id for chunk_id, _ in vector_search(question, len(IDS))]     # all chunks, best first


# The measure
def recall_at_3(search):
    """search(question) returns chunk ids, best first. Count the questions whose right chunk is in the top 3."""
    return sum(item["answer"] in search(item["question"])[:3] for item in questions)


print("Embeddings:", client.embedding_id)
print("Step 1: vector search alone finds", recall_at_3(vector_only), "of", len(questions))
for item in questions:
    ids = vector_only(item["question"])
    if item["answer"] not in ids[:3]:
        print("   MISS (rank %d): %s" % (ids.index(item["answer"]) + 1, item["question"]))


# The keyword score
def keyword_score(question, text):
    """The share of the question's words that are also in the text: 0 to 1."""
    question_words = set(words(question))
    if not question_words:
        return 0.0
    return len(question_words & set(words(text))) / len(question_words)


print("\nStep 2: keyword_score('falcon s2 warranty', ...)")
print("   Falcon S2 warranty chunk:", round(keyword_score("falcon s2 warranty", TEXT["falcon-s2-warranty"]), 2))
print("   Orion X3 battery chunk:  ", round(keyword_score("falcon s2 warranty", TEXT["orion-x3-battery"]), 2))


# Re-rank
def rerank(question, weight=0.25, candidates=10):
    """Step 1 + step 2. Return chunk ids, best first."""
    scored = []
    for chunk_id, vector_score in vector_search(question, candidates):
        mixed = (1 - weight) * vector_score + weight * keyword_score(question, TEXT[chunk_id])
        scored.append((chunk_id, mixed))
    scored.sort(key=lambda row: row[1], reverse=True)
    return [chunk_id for chunk_id, _ in scored]


print("\nStep 3: re-ranked (weight 0.25) finds", recall_at_3(rerank), "of", len(questions))
for item in questions:
    before = item["answer"] in vector_only(item["question"])[:3]
    after = item["answer"] in rerank(item["question"])[:3]
    if before != after:
        print("   %s -> %s   %s" % ("hit " if before else "MISS", "hit " if after else "MISS", item["question"]))


# Which weight is best?
print("\nStep 4: weight on keywords | hits in top 3")
for weight in (0, 0.25, 0.5, 0.75, 1):
    hits = recall_at_3(lambda question: rerank(question, weight))
    print("   %.2f  |  %d of %d" % (weight, hits, len(questions)))

# Think about it, then answer in the chat (one sentence):
#   Which question got WORSE when keywords counted more, and why?


# Search app
import gradio as gr


def run_search(question, weight):
    if not question.strip():
        return [], []
    vector_rows = [[rank, chunk_id, TEXT[chunk_id]] for rank, chunk_id in enumerate(vector_only(question)[:5], 1)]
    rerank_rows = [[rank, chunk_id, TEXT[chunk_id]] for rank, chunk_id in enumerate(rerank(question, weight)[:5], 1)]
    return vector_rows, rerank_rows


with gr.Blocks(title="Re-rank search") as app:
    gr.Markdown("## Vector search vs re-ranked search\nType a question or some key terms, then press Enter. Move the slider to change how much the keywords count.")
    box = gr.Textbox(label="Search", placeholder="for example: refund, E-4210, PN-30147")
    weight = gr.Slider(0, 1, value=0.25, step=0.05, label="weight on keywords (0 = vector only, 1 = keywords only)")
    with gr.Row():
        vector_table = gr.Dataframe(headers=["rank", "chunk", "text"], label="Step 1: vector search only", wrap=True)
        rerank_table = gr.Dataframe(headers=["rank", "chunk", "text"], label="Step 2: after re-ranking", wrap=True)
    box.submit(run_search, [box, weight], [vector_table, rerank_table])
    weight.change(run_search, [box, weight], [vector_table, rerank_table])
    gr.Button("Search", variant="primary").click(run_search, [box, weight], [vector_table, rerank_table])
    gr.Examples(["Can I get my money back?", "E-4210", "How do I reset my password?", "Falcon S2 Pro warranty", "PN-30147"], inputs=box)

if __name__ == "__main__" and "--check" not in sys.argv:
    app.launch(inbrowser=True)
