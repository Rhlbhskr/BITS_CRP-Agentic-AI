# Day 21 Standards Cards

AI-assisted draft for student review. The examples come from the Week 6 support desk and escalation labs. Sources accessed 2 December 2026.

## ISO/IEC 42001:2023

- **Publisher and year** ISO and IEC, 2023.
- **Purpose** Help an organization establish and improve its AI management system.
- **Type** International management-system standard against which an organization can seek certification.
- **AI policy and ownership** Define who approves AI use and who is accountable for operating the agent.
- **Risk and impact assessment** Assess risks from unsupported answers, sensitive order details, and unintended escalations before deployment.
- **Monitoring and improvement** Review incidents and evaluation results, and record which controls were changed as a result.
- **Lab control** Lab 16 sends a narrow escalation payload and reports a failed webhook as a failure. [Lab script](../../Week%206/skeleton/16_n8n_tool.py) ? [Saved check](../../Week%206/evidence/offline_checks/01_16_n8n_tool.txt)
- **Readiness** Partly. The lab demonstrates a control and retains evidence. A pilot would still need documented operating roles and management review.

[ISO official summary](https://www.iso.org/standard/42001) · [ISO requirements and certification overview](https://www.iso.org/insights/iso-42001-explained)

## NIST AI Risk Management Framework 1.0

- **Publisher and year** National Institute of Standards and Technology, 2023.
- **Purpose** Help teams identify, measure, and manage AI risks over the system lifecycle.
- **Type** Voluntary risk-management framework with four functions named Govern, Map, Measure, and Manage.
- **Govern 2.1** Document who owns risk decisions, who reviews them, and how those people communicate.
- **Measure 2.6** Test identified safety risks regularly and check that the agent can fail safely when its evidence is incomplete.
- **Manage 2.3** Establish a response and recovery procedure for risks discovered during operation.
- **Lab control** Lab 18 checks routing, grounding, and escalation. Its unsupported-question case requires the assistant to abstain. [Lab script](../../Week%206/skeleton/18_measure.py) ? [Saved check](../../Week%206/evidence/live_checks/03_18_measure.txt)
- **Readiness** Partly. The lab has repeatable evaluations and an abstention case. Deployment monitoring and rehearsed incident recovery still need evidence.

[NIST AI RMF 1.0, sections 5.1, 5.3, and 5.4](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf)

## Two gaps and their smallest fixes

1. **ISO AI policy and ownership** Document who owns the desk, who reviews risky escalations, and who can pause the webhook.
2. **NIST Manage 2.3** Rehearse an unintended escalation. Disable the webhook, retain the relevant trace, notify the owner, and rerun the failed-webhook and escalation checks before restoring it.
