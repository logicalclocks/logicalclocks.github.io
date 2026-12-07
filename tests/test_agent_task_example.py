"""Run the documented shell block against an isolated SDK and CLI."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


GUIDE = Path(__file__).resolve().parents[1] / "docs/user_guides/agents/tasks/index.md"
SDK = """
import json
import os
from pathlib import Path
from types import SimpleNamespace

def create(name, config):
    if os.environ.get("FAIL") == "create":
        raise RuntimeError("create failed")
    with Path(name).open("x") as target:
        json.dump(config, target)
    print("job created")

def login():
    return SimpleNamespace(get_job_api=lambda: SimpleNamespace(
        get_configuration=lambda kind: {}, create_job=create))
"""
CLI = """#!/usr/bin/env python3
import json
import os
import sys
from pathlib import Path
args = sys.argv[1:]
with Path("calls").open("a") as out:
    print(json.dumps(args), file=out)
if args[:3] == ["--json", "job", "run"]:
    assert Path(args[3]).exists()
    if os.environ.get("FAIL") == "run":
        sys.exit(1)
    print(json.dumps({"id": None if os.environ.get("FAIL") == "id" else 42}))
"""


class AgentTaskExample(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / "hopsworks.py").write_text(SDK)
        hops = self.root / "hops"
        hops.write_text(CLI)
        hops.chmod(0o755)
        self.block = (
            GUIDE.read_text()
            .split("## CLI\n", 1)[1]
            .split("```bash\n", 1)[1]
            .split("\n```", 1)[0]
        )

    def example(self, fail=""):
        env = dict(
            os.environ,
            PATH=f"{self.root}:{os.environ['PATH']}",
            PYTHONPATH=str(self.root),
            FAIL=fail,
        )
        return subprocess.run(
            ["bash", "-c", self.block],
            cwd=self.root,
            env=env,
            capture_output=True,
            text=True,
        )

    def calls(self):
        path = self.root / "calls"
        return (
            [json.loads(line) for line in path.read_text().splitlines()]
            if path.exists()
            else []
        )

    def test_runs_are_independent_and_logs_use_the_returned_execution(self):
        for _ in range(2):
            done = self.example()
            self.assertEqual(done.returncode, 0, done.stderr)
        first_run, first_logs, second_run, second_logs = self.calls()
        self.assertNotEqual(first_run[3], second_run[3])
        for run, logs in ((first_run, first_logs), (second_run, second_logs)):
            name = run[3]
            self.assertEqual(
                logs,
                ["job", "logs", name, "--execution", "42", "--stdout", "--tail", "50"],
            )
            config = json.loads((self.root / name).read_text())
            self.assertEqual(config["appName"], name)
            (ref,) = config["refs"]
            self.assertIn(f"{ref['name']} version {ref['version']}", config["prompt"])
            self.assertIn("sampled rows", config["prompt"])
            self.assertEqual(config["permissionPreset"], "READ_ONLY")

    def test_stops_after_create_run_or_id_failure(self):
        for step, calls in (("create", 0), ("run", 1), ("id", 1)):
            with self.subTest(step=step):
                (self.root / "calls").unlink(missing_ok=True)
                self.assertNotEqual(self.example(step).returncode, 0)
                self.assertEqual(len(self.calls()), calls)
