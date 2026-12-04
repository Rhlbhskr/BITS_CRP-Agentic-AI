"""Run bad-input and dependency probes against isolated synthetic tools."""
import json
import tempfile
from pathlib import Path

from agent.workflow import TOOLS
from fixtures import SHARJAH
from pipeline import Pipeline
from runbooks import Runbooks


def failure_suite(root):
    pipeline = Pipeline(root)
    pipeline.initialize()
    good = Runbooks(pipeline.root, "lexical")
    broken = Runbooks(Path(root) / "unavailable-index", "semantic")

    def missing_index():
        raise OSError("simulated missing index")

    broken.prepare = missing_index
    offline = Pipeline(Path(root) / "unavailable-db")
    nominal = {
        name: good.search_runbook if name == "search_runbook" else getattr(pipeline, name)
        for name in TOOLS
    }
    dependency = {
        name: broken.search_runbook if name == "search_runbook" else getattr(offline, name)
        for name in TOOLS
    }
    results = []
    for name in TOOLS:
        valid = "Dubai" if name == "get_pipeline_status" else "missing batch" if name == "search_runbook" else SHARJAH
        checks = {
            "blank": nominal[name](""),
            "malformed": nominal[name]({"unexpected": True}),
            "missing_argument": nominal[name](),
            "unavailable": dependency[name](valid),
        }
        results.extend(dict(tool=name, probe=case, result=result, passed=isinstance(result, str)
                            and result.startswith("error:")) for case, result in checks.items())
    return results


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as root:
        rows = failure_suite(root)
    print(json.dumps(rows, indent=2))
    raise SystemExit(not all(row["passed"] for row in rows))
