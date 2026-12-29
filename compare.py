"""Compare two prompts using saved traces. Makes no API calls."""
import argparse
import json
from collections import Counter
from pathlib import Path

import yaml

from harness.envs import environment_for


def diagnose(task, result):
    """Replay the agent's tool calls and say how its final state differs."""
    if result["passed"]:
        return "pass", ""
    if not result["finished"]:
        return "did not finish", ""
    env = environment_for(task)(task)
    for event in result["trace"]:
        if event["type"] != "tool":
            continue
        # Traces saved before environments existed only recorded the SQL.
        name = event.get("name", "run_sql")
        arguments = event.get("arguments") or {"query": event.get("query")}
        try:
            env.call(name, arguments)
        except (ValueError, KeyError, TypeError):
            pass  # the call failed during the run too
    return env.diagnose()


def load(label, tasks):
    results = {}
    for file in Path("traces").glob(f"{label}_*.json"):
        result = json.loads(file.read_text())
        trial = file.stem.rsplit("_", 1)[1]
        if file.stem == f"{label}_{result['task']}_{trial}" and result["task"] in tasks:
            results[result["task"], trial] = diagnose(tasks[result["task"]], result)
    return results


parser = argparse.ArgumentParser()
parser.add_argument("first", nargs="?", default="baseline")
parser.add_argument("second", nargs="?", default="check_values")
parser.add_argument("--env", default="sql")
options = parser.parse_args()

tasks = {}
for file in Path("tasks").glob("*.yaml"):
    task = yaml.safe_load(file.read_text())
    if task.get("env", "sql") == options.env:
        tasks[task["id"]] = task
first, second = load(options.first, tasks), load(options.second, tasks)
shared = sorted(first.keys() & second.keys())  # compare like with like
if not shared:
    raise SystemExit("No matching traces. Run evaluate.py with both prompts first.")

print(f"{'task':<26}{'trial':<7}{options.first:<15}{options.second}")
for name, trial in shared:
    marks = ["PASS" if r[name, trial][0] == "pass" else "FAIL" for r in (first, second)]
    print(f"{name:<26}{int(trial) + 1:<7}{marks[0]:<15}{marks[1]}")

for label, results in ((options.first, first), (options.second, second)):
    outcomes = [results[key] for key in shared]
    print(f"\n{label}: {sum(o[0] == 'pass' for o in outcomes)}/{len(shared)} passed")
    for kind, count in Counter(o[0] for o in outcomes if o[0] != "pass").items():
        print(f"  {kind}: {count}")
    for (name, trial), (kind, detail) in zip(shared, outcomes):
        if detail:
            print(f"    {name} trial {int(trial) + 1}: {detail}")
