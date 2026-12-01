"""Run course labs sequentially and retain real output, without sending webhooks."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser()
    parser.add_argument("--week", type=int, choices=[2, 3, 5, 6], required=True)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--project-only", action="store_true")
    parser.add_argument("--labs", help="Comma-separated lab prefixes, for example 06,07")
    args = parser.parse_args()
    folder = ROOT / f"Week {args.week}"
    evidence = folder / "evidence" / ("live_checks" if args.live else "offline_checks")
    evidence.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, PYTHONIOENCODING="utf-8", WEBHOOK_URL="", N8N_WEBHOOK_URL="")
    if args.week == 2:
        commands = ([[sys.executable, str(p)] for p in sorted((folder / "skeleton").glob("[0-9]*.py"))]
                    if args.live else [[sys.executable, "-m", "unittest", "discover", "-s", str(folder / "tests"), "-v"]])
    elif args.week == 3:
        if args.live:
            commands = [] if args.project_only else [[sys.executable, str(p)] for p in sorted((folder / "skeleton").glob("[0-9]*.py"))]
            commands += [[sys.executable, str(ROOT / "project" / "run_demo.py"), "--mode", mode]
                         for mode in ("react", "plan", "reflect", "eval")]
        else:
            commands = [[sys.executable, "-m", "unittest", "discover", "-s", str(ROOT / "project" / "tests"), "-v"]]
    else:
        scripts = sorted((folder / "skeleton").glob("[0-9]*.py"))
        offline = ("01", "02", "03", "05") if args.week == 5 else ("13", "16")
        if not args.live:
            scripts = [path for path in scripts if path.name.startswith(offline)]
            env["COURSE_EMBEDDINGS"] = "local"
        commands = [[sys.executable, str(path), "--check"] for path in scripts]
        env.update(LANGSMITH_TRACING="false", LANGCHAIN_TRACING_V2="false",
                   ANONYMIZED_TELEMETRY="False", CREWAI_DISABLE_TELEMETRY="true")
        env.setdefault("OMP_NUM_THREADS", "2")
    rows = []
    if args.labs:
        prefixes=tuple(args.labs.split(","))
        commands=[command for command in commands if Path(command[1]).stem.startswith(prefixes)]
        if not commands:
            parser.error("No labs matched --labs")
    for index, command in enumerate(commands):
        label = Path(command[1]).stem if args.live or args.week >= 5 else "offline_tests"
        if "--mode" in command:
            label += "_" + command[-1]
        command_env = env.copy()
        if args.week == 6 and label.startswith(("13", "14", "15", "17", "18")):
            cache_name = f"course-mcp-py{sys.version_info.major}{sys.version_info.minor}"
            package_dir = ROOT / ".cache" / cache_name
            if package_dir.is_dir():
                paths = [str(package_dir)]
                if os.name == "nt":
                    paths.extend(str(package_dir / name) for name in ("win32", "win32/lib"))
                    command_env["PATH"] = os.pathsep.join(
                        [str(package_dir / "pywin32_system32"), command_env.get("PATH", "")]
                    )
                paths.append(command_env.get("PYTHONPATH", ""))
                command_env["PYTHONPATH"] = os.pathsep.join(filter(None, paths))
        print(f"Running {label} ...", flush=True)
        try:
            result = subprocess.run(command, cwd=ROOT, env=command_env, capture_output=True,
                                    text=True, encoding="utf-8", errors="replace", timeout=180)
            output, code = result.stdout + result.stderr, result.returncode
        except subprocess.TimeoutExpired as exc:
            output, code = "Timed out after 180 seconds.\n", 124
        (evidence / f"{index:02}_{label}.txt").write_text(output, encoding="utf-8")
        rows.append({"lab": label, "exit_code": code, "output": f"{index:02}_{label}.txt"})
        print(f"  exit={code}\n{output[-1800:]}", flush=True)
    summary_name="summary_project.json" if args.project_only else ("summary_selected.json" if args.labs else "summary.json")
    if args.week >= 5 and args.labs:
        lab_numbers = [Path(command[1]).name.split("_", 1)[0] for command in commands]
        summary_name = "summary_" + "_".join(lab_numbers) + ".json"
    (evidence / summary_name).write_text(json.dumps({
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(), "mode": "live" if args.live else "offline",
        "webhooks": "mock only", "results": rows,
    }, indent=2), encoding="utf-8")
    return int(any(row["exit_code"] for row in rows))


if __name__ == "__main__":
    raise SystemExit(main())
