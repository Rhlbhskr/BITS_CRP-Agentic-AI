import threading
from pathlib import Path

import pytest

from diagnostics import HttpDiagnostics, McpDiagnostics
from fixtures import SHARJAH, ScriptedModel
from local_api import create_server
from pipeline import Pipeline
from runbooks import Runbooks
from runtime import run_investigation


@pytest.fixture
def pipeline(tmp_path):
    p = Pipeline(tmp_path)
    p.initialize()
    return p


def test_http_actual_metadata_and_outage(pipeline):
    with create_server(pipeline, port=0) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            client = HttpDiagnostics(f"http://127.0.0.1:{server.server_port}")
            assert client.functions["get_pipeline_status"](branch_id="all")["actual"] == 2000
            assert client.functions["read_ingestion_logs"](batch_id=SHARJAH)["error_code"] == "LOAD_TIMEOUT"
            assert client.functions["read_ingestion_logs"](batch_id="unknown").startswith("error:")
        finally:
            server.shutdown()
            thread.join()
    assert client.functions["get_pipeline_status"](branch_id="Dubai").startswith("error:")


def test_reject_non_loopback():
    with pytest.raises(ValueError):
        HttpDiagnostics("https://example.com")


@pytest.mark.parametrize("fault", ["malformed_json", "wrong_schema", "timeout"])
def test_http_error_contract(monkeypatch, fault):
    import requests
    from unittest.mock import Mock

    def get(*_args, **_kwargs):
        if fault == "timeout":
            raise requests.Timeout
        response = Mock(status_code=200)
        if fault == "malformed_json":
            response.json.side_effect = requests.exceptions.JSONDecodeError("bad JSON", "x", 0)
        else:
            response.json.return_value = {"n": 2000}
        return response

    monkeypatch.setattr(requests.Session, "get", get)
    client = HttpDiagnostics("http://127.0.0.1:1")
    assert client.functions["get_pipeline_status"](branch_id="all").startswith("error:")


def test_mcp_discovery_and_real_execution(pipeline):
    pytest.importorskip("mcp")
    with McpDiagnostics(pipeline.root.parent, pipeline.scenario) as mcp:
        assert mcp.name == "Pipeline diagnostics"
        assert set(mcp.schemas) == {"get_pipeline_status", "read_ingestion_logs"}
        assert mcp.functions["read_ingestion_logs"](batch_id=SHARJAH)["error_code"] == "LOAD_TIMEOUT"
        assert mcp.functions["read_ingestion_logs"](batch_id="unknown").startswith("error:")
    result = run_investigation(pipeline, Runbooks(pipeline.root, "lexical"), ScriptedModel(),
                               "Investigate missing Sharjah batch.", transport="mcp")
    assert result["proposal"]
    assert result["events"][0]["mcp_server"] == "Pipeline diagnostics"


def test_mcp_server_unavailable(pipeline):
    pytest.importorskip("mcp")
    with pytest.raises(Exception):
        McpDiagnostics(pipeline.root.parent, pipeline.scenario, script=Path(pipeline.root / "missing-server.py"))
