# Day 21 Standards Cards

AI-assisted draft for student review. The assessment uses the PR Reviewer & Test Runner prototype and its saved lab evidence. Sources accessed 1 December 2026.

## ISO/IEC 42001:2023

- **Publisher and year** ISO and IEC, 2023.
- **Purpose** Help an organization establish and improve its AI management system.
- **Type** International management-system standard against which an organization can seek certification.
- **AI policy and ownership** Define who approves AI use and who is accountable for operating the agent.
- **Risk and impact assessment** Assess risks from false review verdicts, sensitive PR data, and unintended posting before deployment.
- **Monitoring and improvement** Review incidents and evaluation results, and record which controls were changed as a result.
- **Control in this project** `project/kit_agent.py` checks human approval before a risky tool runs. `project/trace_G4.json` shows a denied posting attempt.
- **Readiness** Partly. The prototype demonstrates a control and retains evidence. The project still needs documented operating roles and a management review process.

[ISO official summary](https://www.iso.org/standard/42001) · [ISO requirements and certification overview](https://www.iso.org/insights/iso-42001-explained)

## NIST AI Risk Management Framework 1.0

- **Publisher and year** National Institute of Standards and Technology, 2023.
- **Purpose** Help teams identify, measure, and manage AI risks over the system lifecycle.
- **Type** Voluntary risk-management framework with four functions named Govern, Map, Measure, and Manage.
- **Govern 2.1** Document who owns risk decisions, who reviews them, and how those people communicate.
- **Measure 2.6** Test identified safety risks regularly and check that the agent can fail safely when its evidence is incomplete.
- **Manage 2.3** Establish a response and recovery procedure for risks discovered during operation.
- **Control in this project** `project/eval_report.json` records the expected failure when checks cannot run. The agent withholds a passing verdict when test evidence is unavailable.
- **Readiness** Partly. The project has repeatable lab evaluations and examples of safe failure. Deployment monitoring and rehearsed incident recovery still need evidence.

[NIST AI RMF 1.0, sections 5.1, 5.3, and 5.4](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-1.pdf)

## Two gaps and their smallest fixes

1. **ISO AI policy and ownership** Add a short ownership table to `project/PROJECT_SPEC.md` with a project owner, a reviewer authorized to approve posting, and a person responsible for pausing the agent.
2. **NIST Manage 2.3** Write and rehearse a short procedure for an unexpected review post. Disable the write tool, retain the relevant trace, notify the assigned owner, and rerun the approval-denial case before re-enabling it.
