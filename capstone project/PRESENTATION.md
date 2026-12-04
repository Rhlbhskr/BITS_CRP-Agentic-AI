# Seven-minute presentation

## Architecture slide

**Agentic Data Pipeline Recovery System**

A failed branch CSV made the reporting dashboard appear complete with only 2,000 of 3,000 orders. The on-call data engineer needs a cause, a safe action, and proof that the reporting data is correct.

```mermaid
flowchart LR
    A[Data engineer] --> B[Read-only investigation agent]
    B <-->|Counts, logs, source and cited runbooks| C[Pipeline evidence]
    B --> D[Evidence-checked proposal]
    D --> E[Human approval]
    E --> F[Atomic replay and journal]
    F --> G[Independent verification]
    G --> A
```

## Talk and demo timing

| Time | Show | Say or do |
|---|---|---|
| 0:00–1:00 | Architecture slide | Introduce the reporting gap, the on-call engineer, and the approval boundary. |
| 1:00–4:00 | Dashboard | Start at 2,000. Run the missing-batch investigation. Show the Sharjah log and RB-001. Approve the specific replay, show 3,000 and matching totals, then show the zero-insert retry. |
| 4:00–5:00 | Guard proof | Show a write request without approval. The saved proof shows the denial, the audit event, and unchanged 2,000-order count. |
| 5:00–6:00 | Results, risks and impact | Use the measured figures in the evidence files. Explain that the agent consolidates evidence for the engineer and gives analysts a verification check before they trust the dashboard. |
| 6:00–7:00 | Questions and handover | Be ready to describe the receipt transaction, exact source checksum, and cases that require escalation. |

| Risk | Implemented control |
|---|---|
| Replay without approval | Backend gate checks the operator, action, batch and proposal |
| Double insert after a restart | Unique order IDs and one atomic receipt per approval |
| Source changes after review | Checksum compared with the inspected and approved source |
| Fabricated or injected evidence | Tool allow-list, filtering, exact citations and deterministic verifier |
| Unsafe reset | Application identifier restricts reset to synthetic databases |

## 90-second fallback recording script

- **0–15 sec.** “This synthetic retailer expects 3,000 orders. The dashboard shows 2,000 because one branch never loaded.”
- **15–35 sec.** Start the investigation. Show the failed Sharjah batch, the inspected CSV, and RB-001. Name the model mode visible in the sidebar.
- **35–55 sec.** Show the approved action and resulting transaction. Switch to the overview and point out 3,000 orders.
- **55–75 sec.** Point out the independent counts and totals, then click retry and show zero inserts.
- **75–90 sec.** Show the saved blocked attempt. “The order count stayed at 2,000 on the unapproved attempt. The engineer can review the decision and the audit trail.”

Practise in the same environment you plan to screen-share. Record and save the fallback video after rehearsing with the timer. [Task results](evidence/s20/golden.txt) · [Trace status](evidence/s20/trace_link.txt)
