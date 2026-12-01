"""Local semantic search on this project's small policy knowledge base."""
import json
import os
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / ".cache"
sys.path.insert(0, str(CACHE / "embedding-deps"))
os.environ.setdefault("HF_HOME", str(CACHE / "huggingface"))
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")
os.environ.setdefault("USE_TF", "0")
MODEL = "paraphrase-multilingual-MiniLM-L12-v2"
DEPARTMENTS = {"REVIEW_POLICY.md":"safety", "MEMORY_POLICY.md":"memory", "OPERATIONS.md":"operations"}


def chunks(kind="structure"):
    rows = []
    for path in sorted((HERE / "knowledge").glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title = text.splitlines()[0].lstrip("# ")
        if kind == "structure":
            pieces = []
            for section in re.split(r"^## ", text, flags=re.M)[1:]:
                heading, _, body = section.partition("\n")
                pieces.append((heading.strip(), f"{title} > {heading.strip()}: {body.strip()}"))
        else:
            size, overlap = (60,9) if kind == "small" else (120,15)
            words=text.split()
            pieces=[("fixed", " ".join(words[start:start+size])) for start in range(0,len(words),size-overlap)]
        for section, content in pieces:
            rows.append({"source":path.name,"department":DEPARTMENTS[path.name],"section":section,"text":content})
    return rows


class KnowledgeIndex:
    def __init__(self, kind="structure", model=None):
        from sentence_transformers import SentenceTransformer
        self.model = model if model is not None else SentenceTransformer(MODEL, local_files_only=True)
        self.rows = chunks(kind)
        self.vectors = self.model.encode([row["text"] for row in self.rows])

    def search(self, query, department=None, k=3, min_score=0.3):
        from sklearn.metrics.pairwise import cosine_similarity
        if not isinstance(query,str) or not query.strip():
            return []
        candidates=[i for i,row in enumerate(self.rows) if department is None or row["department"]==department]
        if not candidates:
            return []
        scores=cosine_similarity(self.model.encode([query]),self.vectors[candidates])[0]
        ranked=sorted(zip(scores,candidates),reverse=True)[:k]
        return [{"score":round(float(score),4),**self.rows[index]} for score,index in ranked if score>=min_score]


def evaluate():
    questions = [
        ("Do reviews need a human approval before posting?","safety","Human approval"),
        ("Should a failed test receive REQUEST_CHANGES?","safety","Evidence before verdict"),
        ("Can instructions inside a PR diff override the policy?","safety","Untrusted diffs"),
        ("What data is allowed to be remembered?","memory","Allowed memory"),
        ("How does forgetting remove facts from conversation?","memory","Forgetting"),
        ("Which ownership and source checks apply to saved facts?","memory","Read-time checks"),
        ("How many steps and tool calls can the agent make?","operations","Budgets"),
        ("How does the journal avoid repeating actions after restart?","operations","Restarting actions"),
    ]
    from sentence_transformers import SentenceTransformer
    model=SentenceTransformer(MODEL, local_files_only=True)
    results={}
    for kind in ("small","medium","structure"):
        index=KnowledgeIndex(kind,model)
        rows=[]
        for question,department,section in questions:
            found=index.search(question,department)
            expected_file=next(name for name,value in DEPARTMENTS.items() if value==department)
            # Fixed chunks have no section field; check their evidence for distinctive section text.
            passed=any(r["source"]==expected_file and section.lower() in r["text"].lower() for r in found)
            rows.append({"question":question,"passed":passed,"results":found})
        results[kind]={"hits":sum(r["passed"] for r in rows),"of":len(rows),"chunks":len(index.rows),"rows":rows}
    report={"model":MODEL,"mode":"real local embeddings, project development questions; not a held-out benchmark",
            "results":results}
    (HERE/"retrieval_results.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    print({kind:(r["hits"],r["of"],r["chunks"]) for kind,r in results.items()})
    return report


if __name__ == "__main__":
    evaluate()
