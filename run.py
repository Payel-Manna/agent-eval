import json
import sys
from pathlib import Path

import yaml

from harness.cache import Cached
from harness.env import load_env
from harness.models import TOOLS, Groq, ModelError
from harness.runner import run_task

load_env()
task = yaml.safe_load(Path(sys.argv[1]).read_text())
groq = Groq()
try:
    result = run_task(task, Cached(groq, groq.model, TOOLS))
except ModelError as error:
    raise SystemExit(f"Model error: {error}")
Path("traces").mkdir(exist_ok=True)
Path(f"traces/{task['id']}.json").write_text(json.dumps(result, indent=2, default=repr))
calls = [e for e in result["trace"] if e["type"] == "model"]
replayed = sum(bool(e["usage"].get("cached")) for e in calls)
print(task["id"], "PASS" if result["passed"] else "FAIL",
      f"({len(calls) - replayed} API calls, {replayed} replayed)")
