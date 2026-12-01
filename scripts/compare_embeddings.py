"""Measure the three real local embedding models and retain the lab decision."""
import os
from pathlib import Path
import sys
import json
import re

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / ".cache"
os.environ["HF_HOME"] = str(CACHE / "huggingface")
os.environ["TORCH_HOME"] = str(CACHE / "torch")
os.environ["XDG_CACHE_HOME"] = str(CACHE)
os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
os.environ["HF_HUB_DISABLE_XET"] = "1"
os.environ.setdefault("USE_TF", "0")
LAB = ROOT / "Week 4" / "labs" / "lab_search"
sys.path.insert(0, str(LAB))
sys.path.insert(0, str(CACHE / "embedding-deps"))


def main():
    import compare_models as lab
    from sentence_transformers import SentenceTransformer
    loaded = {}
    for config in lab.MODELS:
        print("Loading real model:", config["name"], flush=True)
        loaded[config["name"]] = SentenceTransformer(config["model"])
    # Reuse models so repeated loading/download time does not distort the comparison.
    def embed(config, texts):
        return loaded[config["name"]].encode(texts).tolist()
    lab.embed_with = embed
    results = lab.compare(lab.MODELS)
    (LAB / "comparison_results.json").write_text(json.dumps({"mode":"real local models; warm embeddings timing",
                                                           "results":results}, indent=2), encoding="utf-8")
    ran = [r for r in results if "error" not in r]
    if len(ran) < 2:
        return 1
    pick = sorted(ran, key=lambda r: (-r["recall"], r["dims"], r["secs"]))[0]
    reason = (f"{pick['name']} recalled {pick['recall']}/10 queries with {pick['dims']} dimensions in {pick['secs']:.2f} seconds; "
              "local inference avoids per-query API cost and keeps documents on this machine. "
              "Recalibrate the threshold before using another model or language.")
    lab.MY_PICK, lab.MY_REASON = pick["name"], reason
    source = (LAB / "compare_models.py").read_text(encoding="utf-8")
    source = re.sub(r'^MY_PICK = .*$', 'MY_PICK = ' + repr(pick["name"]), source, flags=re.M)
    source = re.sub(r'^MY_REASON = .*$', 'MY_REASON = ' + repr(reason), source, flags=re.M)
    (LAB / "compare_models.py").write_text(source, encoding="utf-8")
    print("Measured recommendation:", reason, flush=True)
    lab.check(lab.MODELS)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
