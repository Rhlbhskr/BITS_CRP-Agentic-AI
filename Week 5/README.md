# Week 5 — Vector search and grounded agents

**Rahul Bhaskar (2023A7PS0107U)**

| Lab | Exercise |
|---|---|
| 01 | Build, save, reload, and query a FAISS cosine index. |
| 02 | Store the same chunks and vectors in Chroma and compare the search results. |
| 03 | Rerank vector candidates using keyword overlap and measure recall at 3. |
| 04 | Let a support agent decide when to search, cite a result, or abstain. |
| 05 | Grade ten saved answers for citations, support, abstention, and instructions embedded in retrieved text. |
| 06 | Pass grounded research notes to a separate writer. |
| 07 | Represent that research and writing flow as a graph with shared state. |
| 08 | Send reviewer feedback back to the writer and stop after at most three drafts. |

## Run

Install the dependencies in `requirements.txt` and use the same `.env` as the
earlier weeks. Chat uses `LLM_PROVIDER` and `LLM_MODEL`. Embeddings use OpenAI's
`text-embedding-3-small` when an OpenAI key is configured and a local BGE encoder
otherwise. The local model downloads on first use if it is missing from the
cache. Set `COURSE_EMBEDDINGS=local` to select it explicitly.

From the repository root:

```powershell
python "Week 5/skeleton/01_faiss.py"
python scripts/run_course_checks.py --week 5
python scripts/run_course_checks.py --week 5 --live --labs '04,06,07,08'
```

Running a lab normally opens its Gradio interface. Pass `--check` to run the
terminal demo without opening a browser. Lab 03 shows the vector search and
reranked results side by side with a slider for the weight.

## Recorded results

- FAISS and Chroma returned matching top-three chunk IDs and scores rounded to
  two decimals for all three sample queries.
- With the local BGE encoder, vector-only search and 0.25-weight reranking each
  scored **9/10**. Reranking recovered E-4210 and displaced the correct hit for
  “Does my microphone work with a laptop?” Keyword overlap rewarded shared terms
  over the more relevant paraphrase. Weights 0.50 through 1.00 scored **8/10**.
- The grounding grader agreed with all **10** human verdicts. The sequential
  hand-off and its graph version each passed **3/3** cases. The review loop
  approved both normal cases and stopped the picky reviewer at round 3.

[Local verification](evidence/offline_checks/summary.json) ·
[Live chat verification](evidence/live_checks/summary_04_06_07_08.json)
