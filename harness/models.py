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


PROVIDERS = {  # all speak the OpenAI chat-completions format
    "groq": ("https://api.groq.com/openai/v1/chat/completions", "GROQ_API_KEY"),
    "openai": ("https://api.openai.com/v1/chat/completions", "OPENAI_API_KEY"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
               "GEMINI_API_KEY"),
    "ollama": ("http://localhost:11434/v1/chat/completions", None),  # local, no key
}


class ModelError(Exception):
    """The provider failed. This says nothing about the agent's ability."""


class ChatModel:
    def __init__(self, provider, model, tools=TOOLS, temperature=0, timeout=60, attempts=5):
        if provider not in PROVIDERS:
            raise ValueError(f"unknown provider {provider!r}")
        self.url, self.key_name = PROVIDERS[provider]
        self.provider, self.model, self.tools = provider, model, tools
        self.temperature, self.timeout, self.attempts = temperature, timeout, attempts

    @property
    def cache_name(self):
        # Groq at temperature 0 keeps the bare model id, so old cache entries still match.
        name = self.model if self.provider == "groq" else f"{self.provider}:{self.model}"
        return name if self.temperature == 0 else f"{name}@t={self.temperature}"

    def __call__(self, messages):
        headers = {"Content-Type": "application/json", "User-Agent": "agent-eval/0.1"}
        if self.key_name:
            key = os.environ.get(self.key_name)  # read late: replay needs no key
            if not key:
                raise ModelError(f"{self.key_name} is not set")
            headers["Authorization"] = f"Bearer {key}"
        body = {"model": self.model, "messages": messages,
                "tools": self.tools, "temperature": self.temperature}
        request = urllib.request.Request(self.url, json.dumps(body).encode(), headers)
        for attempt in range(self.attempts):
            last = attempt == self.attempts - 1
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    data = json.load(response)
                return data["choices"][0]["message"], data.get("usage", {})
            except urllib.error.HTTPError as error:
                wait = float(error.headers.get("retry-after") or (20 if error.code == 429 else 2 ** attempt))
                # Retry short rate limits and server errors; give up on daily limits.
                if last or wait > 120 or not (error.code == 429 or error.code >= 500):
                    detail = error.read().decode(errors="replace")
                    raise ModelError(f"HTTP {error.code}: {detail}") from error
            except OSError as error:  # connection failures and timeouts
                if last:
                    raise ModelError(f"connection failed: {error}") from error
                wait = 2 ** attempt
            except (ValueError, KeyError, IndexError, TypeError) as error:
                raise ModelError(f"unexpected response: {error!r}") from error
            time.sleep(wait)


class Groq(ChatModel):
    def __init__(self, model="openai/gpt-oss-120b", tools=TOOLS):
        super().__init__("groq", model, tools)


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
