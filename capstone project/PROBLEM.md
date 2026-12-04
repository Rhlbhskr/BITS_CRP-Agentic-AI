# Problem statement

**Rahul Bhaskar (2023A7PS0107U)**

When a retail branch’s daily sales file fails to load, reports can appear complete while omitting a whole branch. A data engineer has to compare the manifest, ingestion log, source file, and reporting database before deciding whether a replay is safe.

This project helps on-call data engineers investigate a failed daily batch, cite the evidence and relevant runbook, and prepare a replay for human approval. It uses synthetic sales from Dubai, Abu Dhabi, and Sharjah. In the main scenario, success means restoring 1,000 missing orders, verifying 3,000 unique orders and matching monetary totals, and inserting zero rows on retry. A replay attempted without approval must leave the order table intact and produce an audit event.
