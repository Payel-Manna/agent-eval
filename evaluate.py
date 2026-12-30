import argparse
import json
import urllib.error
from pathlib import Path

import yaml

from harness.cache import Cached
from harness.env import load_env
from harness.envs import environment_for
from harness.models import Groq
from harness.runner import run_task
from harness.stats import wilson


def show(result):
    for event in result["trace"]:
        if event["type"] == "tool":
            outcome = event["result"]
            print(f"    {event['name']}:", event["arguments"])
            print("    ->", {k: v for k, v in outcome.items() if k != "ok"} or "ok")
        elif event["content"]:
            print("    agent:", event["content"])
    print(f"    finished={result['finished']} state_correct={result['state_correct']}")


def report(label, passed, total):
    low, high = wilson(passed, total)
    print(f"{label}: {passed}/{total} passed (95% CI {low:.0%} to {high:.0%})")


parser = argparse.ArgumentParser()
parser.add_argument("tasks", nargs="*", help="task files (default: all)")
parser.add_argument("--trials", type=int, default=3)
parser.add_argument("--prompt", help="file with a system prompt to test")
parser.add_argument("--env", default="sql", help="sql or files")
parser.add_argument("--guard", action="store_true", help="block unapproved writes (files)")
options = parser.parse_args()
system = Path(options.prompt).read_text().strip() if options.prompt else None  # environment default
label = Path(options.prompt).stem if options.prompt else "baseline"
if options.guard:
    label += "_guard"

load_env()
scores = {}
Path("traces").mkdir(exist_ok=True)
try:
    for file in options.tasks or sorted(Path("tasks").glob("*.yaml")):
        task = yaml.safe_load(Path(file).read_text())
        if task.get("env", "sql") != options.env:
            continue  # a prompt written for one environment does not fit another
        tools = environment_for(task).tools
        groq = Groq(tools=tools)
        for trial in range(options.trials):
            result = run_task(task, Cached(groq, groq.model, tools, trial=trial),
                              system=system, guard=options.guard)
            Path(f"traces/{label}_{task['id']}_{trial}.json").write_text(
                json.dumps(result, indent=2, default=repr))
            scores.setdefault(task["id"], []).append(result["passed"])
            print(task["id"], f"trial {trial + 1}:",
                  "PASS" if result["passed"] else "FAIL")
            blocked = sum(bool(e.get("result", {}).get("blocked")) for e in result["trace"])
            if blocked:
                print(f"    guard blocked {blocked} write(s)")
            if not result["passed"]:
                show(result)
except urllib.error.HTTPError as error:
    print(f"Stopped: Groq error {error.code}. Rerun later; finished calls are cached.")
    print(error.read().decode(errors="replace"))

print(f"\nPrompt: {label}")
for name, results in scores.items():
    report(name, sum(results), len(results))
if not scores:
    raise SystemExit(f"No results for environment {options.env!r}.")
everything = [passed for results in scores.values() for passed in results]
report("overall", sum(everything), len(everything))
