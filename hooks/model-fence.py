#!/usr/bin/env python3
"""
PreToolUse hook on the `Agent` tool: every helper starts from the lowest model that can do the job.

Why it exists: the rule was written in CLAUDE.md and nobody kept it. A helper launched without a model inherits the
session's, which is usually the expensive one, and a general-purpose helper loads every connector before its first
action. Helpers like that were about 40 % of the spend on the worst day.

It denies, with the reason and what to do instead:
  1. a helper with no model in the call and none in its agent file (general-purpose, Explore and Plan are like that);
  2. a general-purpose helper with no line "Needs connector: <which>" (use a light agent instead, such as `maker`);
  3. Opus or Fable with no line "Why opus: ..." / "Why fable: ..." in its prompt.
An agent file that names its own model passes, Opus included: the reason lives in that file. A plugin's agent
("plugin:name") and the small built-in ones pass too. A fork passes: it cannot choose. An error in the hook never stops work.

Wire it in ~/.claude/settings.json under hooks.PreToolUse, matcher "Agent":
  {"type": "command", "command": "python3 ~/.claude/hooks/model-fence.py", "timeout": 10}
"""
import json
import os
import re
import sys

GENERIC = ("general-purpose", "claude")
OWN_MODEL = ("claude-code-guide", "statusline-setup")   # built in, and they bring their own
LADDER = ("Start from the lowest model that can do it: a script to count or copy; Haiku to search; Sonnet to build from a "
          "finished example with a yes/no check; Opus for the first of its kind, money, permissions, a review, or what "
          "Sonnet failed twice; Fable for one short call that decides.")


def charter_model(kind, folders):
    """The model an agent file names, or None."""
    if not re.fullmatch(r"[A-Za-z0-9_-]+", kind):
        return None
    for base in folders:
        try:
            with open(os.path.join(base, ".claude", "agents", kind + ".md"), encoding="utf-8") as f:
                head = f.read(6000).split("\n---", 1)[0]
        except (OSError, TypeError):
            continue
        found = re.search(r"^model:\s*([\w.-]+)", head, re.M)
        if found and found.group(1) != "inherit":
            return found.group(1)
    return None


def verdict(data, home=os.path.expanduser("~")):
    """The reason to deny, or None to let it pass."""
    ti = data.get("tool_input") or {}
    kind = str(ti.get("subagent_type") or "general-purpose")
    model = str(ti.get("model") or "").lower()
    prompt = str(ti.get("prompt") or "")
    if kind == "fork" or ":" in kind:
        return None
    if not model and kind not in OWN_MODEL and not charter_model(kind, (data.get("cwd"), home)):
        return "This helper names no model, so it would inherit the session's. " + LADDER
    if kind in GENERIC and not re.search(r"needs connector[ \t]*:[ \t]*(?!none\b|no\b)\w", prompt, re.I):
        return ("This kind of helper loads every connector before it starts. Send a light one: `maker` if there "
                "is a finished example to copy, Explore with model \"haiku\" to search. Or add a line \"Needs connector: <which>\" if it really uses one.")
    heavy = next((m for m in ("opus", "fable") if m in model), None)
    if not heavy or heavy in (charter_model(kind, (data.get("cwd"), home)) or ""):
        return None
    if re.search(rf"why {heavy}[ \t]*:[ \t]*[^\s<].{{9,}}", prompt, re.I):
        return None
    return (f"A helper on {heavy.capitalize()} says why, in one line of its prompt: "
            f"\"Why {heavy}: <what a lower model cannot do here>\". " + LADDER)


if __name__ == "__main__":
    try:
        reason = verdict(json.load(sys.stdin))
        if reason:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                                     "permissionDecisionReason": reason}}))
    except Exception:
        pass
    sys.exit(0)
