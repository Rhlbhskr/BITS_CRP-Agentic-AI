---
name: missing-batch
description: Find why a branch is absent
---

## When to use or skip

Use for a missing batch or timeout. Skip if the pipeline is healthy or the source is invalid.

## Allowed tools

get_pipeline_status, read_ingestion_logs, inspect_source_batch, search_runbook, verify_recovery

## Required evidence

Missing database rows, failure before commit, complete source, and RB-001

## Procedure

Check scope and compare the manifest, log and source. Ask for checksum-bound approval only if the evidence supports replay.

## Verification

Compare orders and money using the read-only verifier.

## Prohibitions and escalation

No automatic approval, writes, or unrestricted replay. Escalate partial imports.
