#!/usr/bin/env python3
"""Offline tests for model-fence.py: python3 hooks/tests/model-fence-test.py"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

HOOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "model-fence.py")
spec = importlib.util.spec_from_file_location("model_fence", HOOK)
fence = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fence)


class ModelFence(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.TemporaryDirectory()
        os.makedirs(os.path.join(self.home.name, ".claude", "agents"))
        for name, model in (("breaker", "opus"), ("maker", "sonnet"), ("inherits", "inherit")):
            with open(os.path.join(self.home.name, ".claude", "agents", name + ".md"), "w") as f:
                f.write(f"---\nname: {name}\nmodel: {model}\n---\nbody\n")
        with open(os.path.join(self.home.name, ".claude", "agents", "silent.md"), "w") as f:
            f.write("---\nname: silent\n---\nmodel: sonnet is only mentioned in the body\n")

    def tearDown(self):
        self.home.cleanup()

    def ask(self, **tool_input):
        return fence.verdict({"tool_input": tool_input}, self.home.name)

    def stopped(self, saying, **tool_input):
        reason = self.ask(**tool_input)
        self.assertIsNotNone(reason, tool_input)
        self.assertIn(saying, reason)

    def test_a_model_is_named_somewhere(self):
        for kind in ("general-purpose", "claude", "Explore", "Plan", "inherits", "silent"):
            self.stopped("names no model", subagent_type=kind, prompt="read this")
        self.stopped("names no model", prompt="read this")   # no type at all is general-purpose
        self.assertIsNone(self.ask(subagent_type="Explore", prompt="find it", model="haiku"))
        self.assertIsNone(self.ask(subagent_type="maker", prompt="build"))
        self.assertIsNone(self.ask(subagent_type="claude-code-guide", prompt="how do hooks work"))

    def test_a_heavy_start_names_its_connector(self):
        for prompt in ("read this", "Needs connector:", "Needs connector: none"):
            self.stopped("every connector", prompt=prompt, model="sonnet")
        self.stopped("every connector", subagent_type="claude", prompt="read this", model="sonnet")
        self.assertIsNone(self.ask(prompt="Needs connector: tracker", model="sonnet"))

    def test_a_big_model_says_why(self):
        self.stopped("Why opus", prompt="Needs connector: tracker", model="opus")
        self.stopped("Why opus", subagent_type="maker", prompt="build", model="OPUS")
        self.stopped("Why opus", subagent_type="maker", prompt="Why opus: hard", model="opus")
        self.stopped("Why opus", subagent_type="maker", prompt="Why opus: <what a lower model cannot do>", model="opus")
        self.stopped("Why fable", subagent_type="breaker", prompt="Why opus: it moves money", model="fable")
        self.assertIsNone(self.ask(subagent_type="breaker", prompt="review", model="opus"))
        self.assertIsNone(self.ask(subagent_type="maker", prompt="Why opus: it changes who can see the data", model="opus"))

    def test_what_cannot_choose_passes(self):
        self.assertIsNone(self.ask(subagent_type="fork", prompt="go on"))
        self.assertIsNone(self.ask(subagent_type="fork", prompt="go on", model="opus"))
        self.assertIsNone(self.ask(subagent_type="someplugin:helper", prompt="go on"))

    def test_an_agent_file_in_the_project_counts(self):
        data = {"cwd": self.home.name, "tool_input": {"subagent_type": "maker", "prompt": "build"}}
        with tempfile.TemporaryDirectory() as empty:
            self.assertIsNone(fence.verdict(data, empty))

    def test_as_claude_code_runs_it(self):
        run = lambda text: subprocess.run([sys.executable, HOOK], input=text, capture_output=True, text=True)
        said = json.loads(run(json.dumps({"tool_input": {"prompt": "x"}})).stdout)["hookSpecificOutput"]
        self.assertEqual(said["permissionDecision"], "deny")
        broken = run("not json")
        self.assertEqual((broken.returncode, broken.stdout), (0, ""))   # a broken call never stops the work


if __name__ == "__main__":
    unittest.main()
