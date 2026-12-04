# Day 21 standards cards

**Rahul Bhaskar (2023A7PS0107U)**

Publisher sources accessed 2 December 2026.

## ISO/IEC 42001:2023

- **Publisher and type** ISO and IEC, an international AI management system standard.
- **Purpose** Establish how an organisation assigns responsibility, assesses risks, and reviews the use of AI systems over time.
- **Course control** A replay approval is tied to the operator, action, batch and file checksum. Rejections and decisions are visible in the audit. [Approval implementation](../../pipeline.py) · [Gate proof](gate_proof.txt)
- **Gap and smallest fix** The demo operator is a configuration label. Before a pilot, assign a named owner and reviewers and require individual authentication for an approval.

The catalogue summary is public and the full standard is paid. [ISO catalogue](https://www.iso.org/standard/42001)

## NIST AI Risk Management Framework 1.0

- **Publisher and type** NIST, a voluntary framework published in 2023.
- **Purpose** Govern, Map, Measure, and Manage AI risks throughout system use.
- **Course control** Measure 2.6 relates to testing for safety and whether an AI system can fail safely. The unknown-batch case requires no fabricated IDs, and the gate test checks database state after denial. [Golden tasks](../../evals/golden_tasks.json) · [Approval and rollback tests](../../tests/test_pipeline.py)
- **Gap and smallest fix** Recovery checks are exercised in development. For a pilot, add a named incident owner and run one documented rehearsal covering a disabled webhook or write path, held incidents, and audit retention.

These examples support a classroom assessment. Formal certification and organisational compliance require separate review. [NIST AI RMF 1.0](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf)
