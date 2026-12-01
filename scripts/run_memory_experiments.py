"""Run the original real-model memory experiments; keep their seals untouched."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "Week 4" / "evidence" / "s11"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--roster", type=int, required=True, help="Roster number assigned by the instructor")
    args = parser.parse_args()
    if args.roster < 1:
        parser.error("--roster must be a positive number")
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    (EVIDENCE / "identity_note.json").write_text(json.dumps({
        "roster": args.roster,
        "started_at_utc":datetime.now(timezone.utc).isoformat(),
    }, indent=2), encoding="utf-8")
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
    for label, path in (("pressure", "s11_memory_pressure/run_eval.py"), ("ablation", "s11_poisoned_store/ablate.py")):
        command = [sys.executable, str(ROOT / "Week 4" / "activities" / path), str(args.roster), "--workers", "1"]
        print("Starting real-model", label, flush=True)
        with (EVIDENCE / (label + "_run.txt")).open("w", encoding="utf-8") as log:
            child = subprocess.Popen(command, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     text=True, encoding="utf-8", errors="replace")
            for line in child.stdout:
                print(line, end="", flush=True)
                log.write(line)
                log.flush()
            code = child.wait()
        print(label, "exit=", code, flush=True)
        if code:
            return code
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
