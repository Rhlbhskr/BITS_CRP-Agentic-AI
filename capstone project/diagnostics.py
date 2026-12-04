"""Shared diagnostics exposed using native, loopback HTTP, or read-only MCP transport."""
import json
import os
import sys
from contextlib import asynccontextmanager
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlsplit

import requests

from agent.workflow import schema
from pipeline import argument, tool

NAMES = {"get_pipeline_status": "branch_id", "read_ingestion_logs": "batch_id"}


def validate(name, payload, requested):
    if isinstance(payload, str) and payload.startswith("error:"):
        return payload
    if not isinstance(payload, dict) or not isinstance(payload.get("evidence_id"), str):
        raise ValueError("diagnostic response has an invalid structure")
    if name == "get_pipeline_status":
        if (not isinstance(payload.get("branch_id"), str)
                or payload["branch_id"].casefold() != requested.casefold()
                or any(type(payload.get(field)) is not int or payload[field] < 0 for field in ("expected", "actual"))
                or payload.get("status") not in {"healthy", "incomplete"}
                or not isinstance(payload.get("completeness"), (int, float))):
            raise ValueError("status does not match the expected schema")
        if payload["branch_id"] == "all":
            branches = payload.get("branches")
            if not isinstance(branches, list) or len(branches) != 3:
                raise ValueError("all-branch status is incomplete")
            for branch in branches:
                if not isinstance(branch, dict) or branch.get("branch_id") not in {"Dubai", "Abu Dhabi", "Sharjah"}:
                    raise ValueError("unexpected branch in the diagnostic response")
                validate(name, branch, branch["branch_id"])
        elif not isinstance(payload.get("batch_id"), str):
            raise ValueError("branch status is missing its batch")
    elif (payload.get("batch_id") != requested or any(not isinstance(payload.get(k), str)
          for k in ("timestamp", "error_code", "message", "status"))):
        raise ValueError("ingestion log does not match the expected schema")
    return payload


class HttpDiagnostics:
    schemas = {}
    name = None

    def __init__(self, endpoint):
        parsed = urlsplit(endpoint)
        if (parsed.scheme != "http" or parsed.hostname not in ("127.0.0.1", "localhost")
                or parsed.username or parsed.password or parsed.query or parsed.fragment
                or parsed.path not in ("", "/")):
            raise ValueError("local API endpoint must be an HTTP loopback origin")
        self.endpoint = endpoint.rstrip("/")
        self.functions = {name: self.function(name, field) for name, field in NAMES.items()}

    def function(self, name, field):
        @tool
        def request(**kwargs):
            value = argument(kwargs.get(field), field)
            path = "status" if field == "branch_id" else "logs"
            try:
                with requests.Session() as session:
                    session.trust_env = False
                    response = session.get(f"{self.endpoint}/{path}", params={field: value},
                                           timeout=(2, 8), allow_redirects=False)
                    if response.status_code != 200:
                        return f"error: diagnostic API HTTP {response.status_code}"
                    return validate(name, response.json(), value)
            except requests.Timeout:
                return "error: diagnostic API timeout"
            except requests.RequestException:
                return "error: diagnostic API connection or response unavailable"

        return request


@asynccontextmanager
async def session(root, scenario, script=None):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    filename = str(script or Path(__file__).with_name("mcp_server.py"))
    # Inherit Python dependency paths while excluding model and tracing credentials.
    names = ("PATH", "PYTHONPATH", "SYSTEMROOT", "TEMP", "TMP")
    environment = {key: os.environ[key] for key in names if key in os.environ}
    environment["PYTHONIOENCODING"] = "utf-8"
    params = StdioServerParameters(command=sys.executable, args=[filename, str(root), scenario], env=environment)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write, read_timeout_seconds=timedelta(seconds=8)) as client:
            info = await client.initialize()
            yield info.serverInfo.name, client


class McpDiagnostics:
    """Discover on startup, then use the discovered schema for registry and calls."""
    def __init__(self, root, scenario, script=None):
        from anyio.from_thread import start_blocking_portal

        self.portal_context = start_blocking_portal()
        self.portal = self.portal_context.__enter__()
        self.context = self.portal.wrap_async_context_manager(session(root, scenario, script))
        try:
            self.name, self.client = self.context.__enter__()
        except BaseException:
            self.portal_context.__exit__(*sys.exc_info())
            raise
        try:
            listed = self.portal.call(self.client.list_tools)
            self.schemas = {}
            for spec in listed.tools:
                if spec.name not in NAMES:
                    raise ValueError("diagnostic server exposes an unexpected tool")
                field = NAMES[spec.name]
                parameters = spec.inputSchema
                if (set(parameters.get("properties", {})) != {field} or parameters.get("required") != [field]
                        or parameters["properties"][field].get("type") != "string"):
                    raise ValueError("untrusted diagnostic schema")
                self.schemas[spec.name] = schema(spec.name)
                self.schemas[spec.name]["function"]["parameters"] = dict(parameters, additionalProperties=False)
            if set(self.schemas) != set(NAMES):
                raise ValueError("diagnostic server is missing a tool")
            self.functions = {name: self.function(name, field) for name, field in NAMES.items()}
        except BaseException:
            self.close()
            raise

    def function(self, name, field):
        @tool
        def call(**kwargs):
            value = argument(kwargs.get(field), field)
            result = self.portal.call(self.client.call_tool, name, {field: value})
            if result.isError or len(result.content) != 1:
                return "error: MCP diagnostic service unavailable"
            text = getattr(result.content[0], "text", "")
            return validate(name, json.loads(text), value)

        return call

    def close(self):
        try:
            self.context.__exit__(None, None, None)
        finally:
            self.portal_context.__exit__(None, None, None)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()
