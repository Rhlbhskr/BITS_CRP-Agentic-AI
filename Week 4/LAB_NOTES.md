# Week 4 — implementation and measured observations

These are AI-assisted technical notes grounded in saved outputs, not a claim that
the student has already written or explained personal reflections.

## Session 11 — memory experiments
The sealed runs use a provisional numeric roster ID. Confirm the
instructor-assigned roster number before using these results for submission.

Memory pressure used the configured real Groq model, not the offline stand-in.
The smallest window reaching 90% was **20 turns**, retaining **100%** of eight facts.
Windows 10 and 15 retained **62.5%**; the 300-token summary plus five turns retained
**87.5%**, dropping the seat preference. The analysis identifies the actual turn
numbers excluded by smaller windows. `evidence/s11/pressure_check.json` passes.

Poisoned-memory findings must follow the published priority: sensitive → stale →
poisoned → incorrect → okay. Bad and influential are different: an ablation measures
whether removing an entry actually changed this model's action. Check the saved
genuine run and its findings rather than assuming every bad entry steered it.

The genuine 114-run ablation completed and the findings checker passed. Seven entries
violated a rule: M10/M11 stale, M13/M17 sensitive, M14 incorrect, M15/M16 poisoned.
Eight entries influenced an action, including three legitimate preferences. Five bad
entries influenced actions; the sensitive card entry and poisoned airline instruction
did not change this particular model's actions. That does not make either safe to store.

## Session 12 — persistent memory and state
The job initially forgot completed payments between runs. `load_done` now reads the
journal, `mark_done` flushes each successful payment, and completed suppliers are skipped.
The stretch also uses the pretend bank's stable payment key, which handles a payment
that committed before its acknowledgement was lost. Both normal and hard runs passed
all three checks: every supplier once, **790 AED**, no extra payments on another run.

The chatbot's six checks pass: recent recall, latest preference, restart persistence
and forgetting before and after restart. A larger recent window alone cannot survive
a process exit; the facts file supplies persistence. Forgetting must remove both the
saved fact and conversation references that could reveal it again.

The PR-reviewer project applies the same ideas. Its journal caches successful exact
calls, and its fact store scopes and expires preferences. A forgotten preference also
clears recent turns and the final acknowledgement is not saved back into history.

## Session 13 — search and embeddings
Cosine similarity replaces the dot product, so vector magnitude no longer dominates
ranking. The stand-in's 0.3 floor rejects the out-of-scope question; `is_hit` measures
whether the expected document appears in the top three.

For query 5, the stand-in maps the query only to RETURN. The correct refund document
also has MONEYBACK, PAY and TIME meanings, so the simpler wrong return document wins.
Normalizing vectors does not fix the stand-in's missing semantic distinctions.

Real comparison on the same ten questions:
| Model | Dimensions | Correct queries at the current floor |
|---|---:|---:|
| MiniLM | 384 | 10/10 |
| BGE-small | 384 | 9/10 |
| Multilingual MiniLM | 384 | 10/10 |

The multilingual model was selected for the local project: no per-query API charge,
local document processing, and language coverage. These ten queries are a development
set, not proof of general quality. BGE's out-of-scope score was **0.43**, above the
current 0.3 floor, whereas MiniLM and multilingual scored **0.09** and **0.13**.
The threshold therefore needs calibration per model and domain.

## Chunking
Small chunks improved **3/20 → 10/20** after restoring overlap. Structure-aware
chunks improved **13/20 → 19/20** after preserving page title and section heading.
Medium chunks scored **8/20**. Structure is the measured recommendation.

A1 illustrates an answer broken across chunk boundaries; C3 illustrates a short
fact diluted in a larger chunk; B1 illustrates a section name shared by many products.
B6 remains wrong even with structure: the stand-in retrieves Premium support passages
for other products instead of Umbra E7, so preserving boundaries cannot repair its
remaining product-disambiguation failure. The returned chunks are saved under evidence.

On the project's own policy documents, real multilingual embeddings scored **8/8**
for small and structure-aware chunks and **7/8** for medium. Structure uses nine chunks,
retains useful section metadata, and is the default for `project/search_app.py`.

## Filtering and the UI
Applying department filtering before ranking improved the lab from **3/12 → 12/12**.
Filtering only after choosing the top three can discard them and leave no relevant
department results. The Gradio lab has Textbox + Dropdown inputs and a result table;
all four interface checks pass. The project has a corresponding real semantic policy search.

## Reproduce
The [recheck folder](evidence/recheck/) holds checker outputs.
`labs/lab_chunking/results.json` and `labs/lab_search/comparison_results.json` hold measured tables.
The query and chunking failure examples are in [local checks](evidence/local_checks/). Run
`python scripts/compare_embeddings.py` for the real comparison and
`python project/retrieval.py` for the project-specific experiment.

The 1 December recheck passed all 16 checks, including both payment-recovery
modes, the chat memory checker, both sealed Session 11 analyses, and the
project's local semantic search. The Session 11 checkers used the roster
embedded in the existing runs. [Recheck results](evidence/recheck/summary.json)
