"""Run models x variants x tasks x trials from one config file, and record how.

    python -m harness.experiment experiments/core.yaml
"""
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import yaml

from .cache import Cached
from .env import load_env
from .envs import environment_for
from .models import ChatModel, ModelError
from .runner import run_task


def revision():
    def git(*args):
        done = subprocess.run(["git", *args], capture_output=True, text=True)
        return done.stdout.strip() if done.returncode == 0 else None
    return {"commit": git("rev-parse", "HEAD"), "uncommitted": bool(git("status", "--porcelain"))}


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:12]


def run_experiment(config, output="results", cache="cache", make_model=ChatModel):
    tasks = [yaml.safe_load(f.read_text()) for f in sorted(Path(config.get("tasks", "tasks")).glob("*.yaml"))]
    variants = [{**v, "system": Path(v["prompt"]).read_text().strip() if v.get("prompt") else None}
                for v in config["variants"]]
    started = datetime.now(timezone.utc)
    folder = Path(output) / f"{started:%Y%m%dT%H%M%S%fZ}-{config['name']}"
    folder.mkdir(parents=True)
    record = {"config": config, "variants": variants, "started": started.isoformat(),
              "code": revision(), "tasks": {t["id"]: digest(t) for t in tasks},
              "tools": {e: digest(environment_for({"env": e}).tools) for e in ("sql", "files")}}
    (folder / "config.json").write_text(json.dumps(record, indent=2))

    summary = {}
    with (folder / "results.jsonl").open("w") as out:
        for spec in config["models"]:
            label = f"{spec['provider']}:{spec['model']}"
            unavailable = None
            for variant in variants:
                for task in tasks:
                    if task.get("env", "sql") != variant["env"]:
                        continue
                    for trial in range(config.get("trials", 1)):
                        row = {"model": label, "variant": variant["name"],
                               "task": task["id"], "trial": trial}
                        counts = summary.setdefault((label, variant["name"]), [0, 0, 0])
                        tools = environment_for(task).tools
                        model = make_model(tools=tools, **spec)

                        def call(messages, model=model):
                            nonlocal unavailable
                            if unavailable:  # cached replies still work
                                raise ModelError(unavailable)
                            try:
                                return model(messages)
                            except ModelError as error:
                                unavailable = str(error)
                                raise

                        try:
                            result = run_task(
                                task, Cached(call, model.cache_name, tools, cache, trial),
                                system=variant["system"], guard=variant.get("guard", False),
                                max_steps=config.get("max_steps", 12),
                                max_tool_calls=config.get("max_tool_calls", 20))
                        except ModelError as error:
                            row["error"] = str(error)
                            counts[2] += 1
                        else:
                            row.update(result)
                            counts[0] += result["passed"]
                            counts[1] += 1
                        out.write(json.dumps(row, default=repr) + "\n")
                        out.flush()
                        print(label, variant["name"], task["id"], row.get("passed", "not run"), flush=True)
    return folder, summary


if __name__ == "__main__":
    load_env()
    folder, summary = run_experiment(yaml.safe_load(Path(sys.argv[1]).read_text()))
    for (model, variant), (passed, completed, errors) in summary.items():
        print(f"{model} | {variant}: {passed}/{completed} passed, {errors} not run")
    print("Saved to", folder)
