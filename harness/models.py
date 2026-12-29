import json
import os
import time
import urllib.error
import urllib.request

TOOLS = [{"type": "function", "function": {
    "name": "run_sql",
    "description": "Run one SQLite statement and return up to 50 rows.",
    "parameters": {"type": "object",
                   "properties": {"query": {"type": "string"}},
                   "required": ["query"]}}}]


class Groq:
    def __init__(self, model="openai/gpt-oss-120b", tools=TOOLS):
        self.tools = tools
        self.model = model
        self.key = os.environ.get("GROQ_API_KEY")

    def __call__(self, messages):
        if not self.key:
            raise SystemExit("GROQ_API_KEY is missing. Add it to .env")
        body = {"model": self.model, "messages": messages,
                "tools": self.tools, "temperature": 0}
        request = urllib.request.Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=json.dumps(body).encode(),
            headers={"Authorization": f"Bearer {self.key}",
                     "Content-Type": "application/json",
                     "User-Agent": "agent-eval/0.1"})
        for attempt in range(5):
            try:
                with urllib.request.urlopen(request, timeout=60) as response:
                    data = json.load(response)
                break
            except urllib.error.HTTPError as error:
                wait = float(error.headers.get("retry-after") or 60)
                # Wait out per-minute limits; give up on daily ones.
                if error.code != 429 or wait > 120 or attempt == 4:
                    raise
                time.sleep(wait)
        return data["choices"][0]["message"], data.get("usage", {})


class Scripted:
    """Fake model that replays fixed replies, so tests cost no API calls."""

    def __init__(self, queries):
        self.queries = list(queries)

    def __call__(self, messages):
        if not self.queries:
            return {"role": "assistant", "content": "Done."}, {}
        item = self.queries.pop(0)
        name, arguments = item if isinstance(item, tuple) else ("run_sql", {"query": item})
        args = json.dumps(arguments)
        return {"role": "assistant", "content": None, "tool_calls": [
            {"id": f"call_{len(messages)}", "type": "function",
             "function": {"name": name, "arguments": args}}]}, {}
