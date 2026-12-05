#!/usr/bin/env python3
"""Rewrite the agent `tools:` lists of an Antigravity (agy) install of this plugin to agy tool names.

`agy plugin install` copies the Claude Code agents unchanged. agy lists them, but refuses to start
any agent whose `tools:` names a tool missing from its registry (`tool "Read" not found in
registry`), and a list mixing Claude and agy names fails the same way, so one agent file cannot
serve both. Run this after every `agy plugin install` or update of academic-writing:

    python agy_agents.py                 # ~/.gemini/config/plugins/academic-writing/agents
    python agy_agents.py --dir PATH      # another agy agents folder
    python agy_agents.py --check         # exit 1 if any agent still names a Claude tool

Only the `tools:` line of each agent's front matter changes. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

DEFAULT_DIR = Path.home() / ".gemini" / "config" / "plugins" / "academic-writing" / "agents"
AGY_TOOLS = {
    "Read": ["read_file"],
    "Skill": ["read_file"],
    "Grep": ["run_command"],
    "Glob": ["run_command"],
    "Bash": ["run_command"],
    "Write": ["write_file", "edit_file"],
    "Edit": ["edit_file"],
}
AGY_NAMES = {name for names in AGY_TOOLS.values() for name in names}
FRONT_MATTER = re.compile(r"\A---\n(.*?)\n---\n", re.S)
TOOLS_LINE = re.compile(r"^tools:[ \t]*(.*)$", re.M)


def parse_tools(value: str) -> list[str]:
    return [name.strip().strip("'\"") for name in value.strip().strip("[]").split(",") if name.strip()]


def agy_tools(claude_tools: list[str]) -> list[str]:
    unknown = [name for name in claude_tools if name not in AGY_TOOLS and name not in AGY_NAMES]
    if unknown:
        raise ValueError(f"no agy equivalent for: {', '.join(unknown)}")
    mapped = [agy for name in claude_tools for agy in AGY_TOOLS.get(name, [name])]
    return list(dict.fromkeys(mapped))


def converted_text(text: str) -> str:
    normalized = text.replace("\r\n", "\n")
    front = FRONT_MATTER.match(normalized)
    line = TOOLS_LINE.search(front.group(1)) if front else None
    if not line:
        return text
    new_line = f"tools: [{', '.join(agy_tools(parse_tools(line.group(1))))}]"
    if line.group(0) == new_line:
        return text
    start, end = front.start(1) + line.start(), front.start(1) + line.end()
    return normalized[:start] + new_line + normalized[end:]


def convert_folder(folder: Path, check_only: bool) -> list[str]:
    pending = []
    for agent in sorted(folder.glob("*.md")):
        original = agent.read_text(encoding="utf-8")
        updated = converted_text(original)
        if updated == original:
            continue
        pending.append(agent.name)
        if not check_only:
            agent.write_text(updated, encoding="utf-8", newline="\n")
    return pending


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dir", type=Path, default=DEFAULT_DIR, help="agy agents folder")
    parser.add_argument("--check", action="store_true", help="report only; exit 1 if any agent needs rewriting")
    args = parser.parse_args(argv)
    if not args.dir.is_dir():
        print(f"agents folder not found: {args.dir}", file=sys.stderr)
        return 2
    pending = convert_folder(args.dir, args.check)
    verb = "needs rewriting" if args.check else "rewritten"
    for name in pending:
        print(f"{verb}: {name}")
    if not pending:
        print("all agents already use agy tool names")
    return 1 if args.check and pending else 0


if __name__ == "__main__":
    sys.exit(main())
