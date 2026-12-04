"""Configure execution and save sanitized evidence."""
import json
import os
from contextlib import nullcontext
from functools import partial
from pathlib import Path

from dotenv import load_dotenv

from agent.workflow import investigate
from diagnostics import HttpDiagnostics, McpDiagnostics
from utils.llm_client import LLMClient, OPENAI_STYLE

load_dotenv()


class CourseLiveModel:
    """Set a response budget and keep only standard assistant fields in tool messages."""

    def __init__(self, provider):
        self.course = LLMClient(provider=provider)
        self.course.client = self.course.client.with_options(timeout=10.0, max_retries=0)
        self.name = self.course._default_model()
        if provider == "groq" and (self.name.startswith("openai/gpt-oss-") or self.name == "qwen/qwen3.8-27b"):
            completion = self.course.client.chat.completions
            options = {"reasoning_effort": "low"} if self.name.startswith("openai/") else {
                "reasoning_effort": "none", "reasoning_format": "hidden"
            }
            completion.create = partial(completion.create, **options)

    def chat(self, messages, **kwargs):
        result = self.course.chat(messages, max_tokens=1600, **kwargs)
        if result.wants_tools:
            result.raw_message = {
                "role": "assistant",
                "content": result.text,
                "tool_calls": [
                    {"id": call.id, "type": "function", "function": {
                        "name": call.name, "arguments": call.raw.function.arguments
                    }}
                    for call in result.tool_calls
                ],
            }
        return result

    def get_completion(self, prompt, **kwargs):
        kwargs["max_tokens"] = max(kwargs.get("max_tokens", 0), 1200)
        return self.course.get_completion(prompt, **kwargs)


def live_model():
    provider = os.getenv("LLM_PROVIDER", "groq")
    if provider not in OPENAI_STYLE:
        raise ValueError("native tool calling in the course client needs Groq, OpenAI, or Ollama")
    return CourseLiveModel(provider)


def tracing_enabled():
    return os.getenv("LANGSMITH_TRACING", "").lower() == "true" and bool(os.getenv("LANGSMITH_API_KEY"))


def run_investigation(pipeline, runbooks, model, goal, *, transport="local", **kwargs):
    context = {
        "local": lambda: nullcontext(),
        "http": lambda: nullcontext(HttpDiagnostics(os.getenv("PIPELINE_API_URL", "http://127.0.0.1:8765"))),
        "mcp": lambda: McpDiagnostics(pipeline.root.parent, pipeline.scenario),
    }[transport]
    with context() as diagnostic:
        if tracing_enabled():
            result = None
            try:
                from langsmith import Client, trace
                client = Client(timeout_ms=5000)
                with trace("Pipeline investigation", project_name=os.getenv("LANGSMITH_PROJECT", "pipeline-recovery"),
                           run_type="chain", tags=["pipeline-recovery", kwargs.get("variant", "C"), "v1"],
                           inputs={"scenario": pipeline.scenario, "transport": transport}, client=client) as run:
                    result = investigate(pipeline, runbooks, model, goal, diagnostic=diagnostic, **kwargs)
                    run.end(outputs={key: result[key] for key in ("status", "stop_reason", "duration_ms", "events")})
                client.flush(timeout=5)
                result["trace_url"] = client.get_run_url(run=client.read_run(run.id))
            except Exception:
                if result is None:
                    result = investigate(pipeline, runbooks, model, goal, diagnostic=diagnostic, **kwargs)
                result["trace_url"] = None
                result["trace_export"] = "Hosted trace unavailable. A local trace was saved."
        else:
            result = investigate(pipeline, runbooks, model, goal, diagnostic=diagnostic, **kwargs)
    save_trace(pipeline, result["run_id"], result)
    return result


def save_trace(pipeline, identifier, record):
    from agent.workflow import scrub
    directory = pipeline.root / "traces"
    directory.mkdir(exist_ok=True)
    filename = directory / f"{identifier}.json"
    filename.write_text(json.dumps(scrub(record), indent=2, ensure_ascii=False), encoding="utf-8")
    return filename
