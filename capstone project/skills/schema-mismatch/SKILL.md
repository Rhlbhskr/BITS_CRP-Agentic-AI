---
name: schema-mismatch
description: Diagnose source schema drift
---

## When to use or skip

Use when CSV columns are missing or renamed. Skip when validation passed.

## Allowed tools

inspect_source_batch, read_ingestion_logs, search_runbook

## Required evidence

Actual and expected headers and RB-003

## Procedure

List missing fields and hold the batch for the data owner.

## Verification

Check the batch remains on hold until corrected source is available.

## Prohibitions and escalation

Never guess a mapping, alter schema, or bypass human review.
