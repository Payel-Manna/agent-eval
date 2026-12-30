"""Replay saved model replies and fail if a result that used to pass no longer does.

    python ci_check.py --update   # save current results to ci_expected.json
    python ci_check.py            # check against them (no API key, no API calls)
"""
import argparse
import json
from pathlib import Path

import yaml

from harness.cache import Cached
from harness.envs import environment_for
from harness.models import Groq
from harness.runner import run_task


class CacheMiss(Exception):
    pass


def offline(messages):
    raise CacheMiss


def replay(task, prompt, trial, model, directory="cache"):
    """True or False for a fully cached run, None if any reply is missing."""
    prompt, _, guard = prompt.partition("+")  # "baseline+guard" replays with the guard on
    system = None if prompt == "baseline" else Path(f"prompts/{prompt}.txt").read_text().strip()
    cached = Cached(offline, model, environment_for(task).tools, directory, trial)
    try:
        return run_task(task, cached, system=system, guard=bool(guard))["passed"]
    except CacheMiss:
        return None


def collect(tasks, model, directory="cache"):
    prompts = ["baseline"] + sorted(p.stem for p in Path("prompts").glob("*.txt"))
    results = {}
    for name, task in tasks.items():
        guarded = [p + "+guard" for p in prompts] if task.get("env") == "files" else []
        for prompt in prompts + guarded:
            for trial in range(5):
                passed = replay(task, prompt, trial, model, directory)
                if passed is not None:
                    results[f"{prompt}/{name}/{trial}"] = passed
    return results


def regressions(expected, tasks, model, directory="cache"):
    problems = []
    for key, was_passing in expected.items():
        prompt, name, trial = key.split("/")
        if name not in tasks:
            problems.append(f"{key}: task was removed")
            continue
        passed = replay(tasks[name], prompt, int(trial), model, directory)
        if passed is None:
            problems.append(f"{key}: no saved reply (task, prompt or tools changed)")
        elif was_passing and not passed:
            problems.append(f"{key}: used to pass, now fails")
    return problems


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--update", action="store_true")
    options = parser.parse_args()
    tasks = {}
    for file in sorted(Path("tasks").glob("*.yaml")):
        task = yaml.safe_load(file.read_text())
        tasks[task["id"]] = task
    model = Groq().model
    saved = Path("ci_expected.json")

    if options.update:
        results = collect(tasks, model)
        saved.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")
        print(f"Saved {len(results)} results, {sum(results.values())} passing.")
        return
    expected = json.loads(saved.read_text())
    if not expected:
        raise SystemExit("ci_expected.json is empty, so nothing would be checked.")
    problems = regressions(expected, tasks, model)
    print("\n".join(problems) or f"No regressions in {len(expected)} saved results.")
    raise SystemExit(1 if problems else 0)


if __name__ == "__main__":
    main()
