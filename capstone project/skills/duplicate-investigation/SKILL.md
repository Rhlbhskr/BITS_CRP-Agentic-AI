---
name: duplicate-investigation
description: Distinguish repeated order IDs
---

## When to use or skip

Use when source rows repeat. Skip for a pure schema or availability incident.

## Allowed tools

inspect_source_batch, get_pipeline_status, search_runbook, verify_recovery

## Required evidence

Repeating IDs, whether fields differ, and RB-002

## Procedure

Compare repeated rows. Hold and escalate conflicts to the data owner.

## Verification

Confirm the reporting table remains unchanged and record the affected IDs.

## Prohibitions and escalation

No automatic deletion, overwrite, or approval. Human reviewers resolve conflicts.
