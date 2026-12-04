# Governance map

The retention periods below are proposed operating policy. The demo uses local file ownership, a single configured operator, and an operator-driven reset.

| Data | Sensitivity | Readers | Writers | Retention target | Approval and fence |
|---|---|---|---|---|---|
| Synthetic sales CSV | Internal demo | Operator, manifest tools | Synthetic generator | Demo session | Manifest resolves the authorized file; byte limits |
| Central SQLite | Internal demo | Domain tools | Reset utility, approved executor | Demo session | Read-only connections for diagnostic tools; approval and checksum required for replay |
| Ingestion logs | Internal, untrusted | Operator, diagnostic roles | Seed job | Demo session | Read by batch ID; instruction-like messages filtered |
| Recovery journal | Restricted operational | Operator, verifier | Approval-controlled executor | Demo session; 90 days proposed for pilot | Written with orders inside one transaction |
| Operator preferences | Low sensitivity | Same operator scope | Operator controls | 30 days | Confirmed enum values only; forget available |
| Execution traces | Internal, sanitised | Operator and evaluator | Runtime | Demo session; 30 days proposed for pilot | Key-like text redacted; hosted upload opt-in |
| Model API requests | Synthetic operational context | Configured provider | Live runtime | Provider agreement would govern a pilot | Live mode opt-in; structured observations filtered |
| API credentials | Secret | Local operator and provider SDK | Local account owner | Until key rotation | Environment only; absent from tool registry |
| Runbooks | Internal | Diagnostic users | Project maintainer | Until replaced | Fixed local corpus; trusted code makes approval decisions |

[Observed unauthorized replay block](gate_proof.txt)
