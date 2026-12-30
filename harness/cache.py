import hashlib
import json
import time
from pathlib import Path


class Cached:
    """Record each model reply on disk and replay it for identical requests."""

    def __init__(self, model, name, tools, directory="cache", trial=0):
        self.model, self.name, self.tools = model, name, tools
        self.directory, self.trial = Path(directory), trial

    def __call__(self, messages):
        request = json.dumps([self.name, self.tools, self.trial, messages],
                             sort_keys=True)
        path = self.directory / (hashlib.sha256(request.encode()).hexdigest() + ".json")
        if path.exists():
            saved = json.loads(path.read_text())
            usage = {**saved["usage"], "cached": True}
            if "seconds" in saved:
                usage["recorded_seconds"] = saved["seconds"]
            return saved["reply"], usage
        start = time.monotonic()
        reply, usage = self.model(messages)
        seconds = round(time.monotonic() - start, 3)
        self.directory.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps({"reply": reply, "usage": usage, "seconds": seconds}, indent=2))
        temporary.replace(path)  # never leave a half-written entry
        return reply, usage
