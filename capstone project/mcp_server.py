"""Serve the two pipeline diagnostic tools over FastMCP stdio."""
import json
import sys

from mcp.server.fastmcp import FastMCP

from pipeline import Pipeline


def serve(root, scenario):
    pipeline = Pipeline(root, scenario)
    server = FastMCP("Pipeline diagnostics")

    @server.tool()
    def get_pipeline_status(branch_id: str) -> str:
        """Get expected and actual ingestion counts for one branch or all branches."""
        return json.dumps(pipeline.get_pipeline_status(branch_id))

    @server.tool()
    def read_ingestion_logs(batch_id: str) -> str:
        """Read the status and error code from the ingestion log for a batch."""
        return json.dumps(pipeline.read_ingestion_logs(batch_id))

    server.run(transport="stdio")


if __name__ == "__main__":
    serve(*sys.argv[1:3])
