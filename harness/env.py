import os
from pathlib import Path


def load_env(path=".env"):
    """Read KEY=value lines. Variables already set in the shell take priority."""
    file = Path(path)
    if not file.exists():
        return
    for line in file.read_text().splitlines():
        key, separator, value = line.strip().partition("=")
        if separator and not key.startswith("#"):
            key = key.removeprefix("export ").strip()
            os.environ.setdefault(key, value.strip().strip("\"'"))
