import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from harness.envs import FileEnv
from harness.experiment import run_experiment
from harness.models import ChatModel, Groq, ModelError, Scripted
from harness.runner import run_task

TASK = {"id": "t", "prompt": "p", "setup_sql": "CREATE TABLE t(x);",
        "reference_sql": "SELECT 1;"}


class ModelTest(unittest.TestCase):
    def test_groq_keeps_the_old_cache_name_and_others_are_distinct(self):
        self.assertEqual(Groq().cache_name, "openai/gpt-oss-120b")
        self.assertEqual(ChatModel("ollama", "m").cache_name, "ollama:m")

    def test_missing_key_is_a_model_error(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(ModelError):
                Groq()([])

    def test_reply_is_extracted_and_bad_shape_is_reported(self):
        good = {"choices": [{"message": {"content": "hi"}}], "usage": {"prompt_tokens": 3}}
        for body, fails in ((good, False), ({}, True)):
            response = io.BytesIO(json.dumps(body).encode())
            with mock.patch("urllib.request.urlopen", return_value=response):
                if fails:
                    with self.assertRaises(ModelError):
                        ChatModel("ollama", "m")([])
                else:
                    self.assertEqual(ChatModel("ollama", "m")([])[0]["content"], "hi")


class RunnerTest(unittest.TestCase):
    def test_tool_budget_stops_the_run(self):
        result = run_task(TASK, Scripted(["SELECT 1"] * 5), max_tool_calls=2)
        self.assertEqual(result["stop_reason"], "tool_budget")
        self.assertEqual(result["totals"]["tool_calls"], 2)
        self.assertFalse(result["passed"])

    def test_malformed_tool_call_is_recorded_not_raised(self):
        replies = iter([{"tool_calls": [{"id": "1"}]}, {"content": "done"}])
        result = run_task(TASK, lambda messages: (next(replies), {}))
        self.assertFalse(result["trace"][1]["result"]["ok"])


class GuardTest(unittest.TestCase):
    def test_repeated_key_cannot_hide_a_protected_change(self):
        env = FileEnv({"files": {"a.json": '{"debug": false}'}})
        env.guard = True
        result = env.call("write_file", {"path": "a.json",
                                         "content": '{"debug": true, "debug": false}'})
        self.assertTrue(result["blocked"])


class ExperimentTest(unittest.TestCase):
    def test_unavailable_provider_does_not_stop_the_others(self):
        class Fake:
            def __init__(self, provider, model, tools):
                self.provider = self.cache_name = provider

            def __call__(self, messages):
                if self.provider == "down":
                    raise ModelError("no key")
                return {"content": "done"}, {}

        config = {"name": "t", "variants": [{"name": "v", "env": "sql"}],
                  "models": [{"provider": "down", "model": "m"}, {"provider": "up", "model": "m"}]}
        with tempfile.TemporaryDirectory() as directory:
            folder, summary = run_experiment(config, directory, directory + "/cache", Fake)
            saved = json.loads((folder / "config.json").read_text())
        self.assertEqual(summary["down:m", "v"][1], 0)
        self.assertEqual(summary["up:m", "v"][2], 0)
        self.assertIn("commit", saved["code"])


if __name__ == "__main__":
    unittest.main()
