"""Check from local Claude Code transcripts which model the 'iskalec' subagent actually ran on.

Usage: python .claude/varcno/preveri_iskalca.py [--vse] [--agent NAME]
  default: newest session of this project; --vse: all sessions of this project.
Exit code: 0 all runs on Haiku, 1 some run was not on Haiku, 2 no runs found.
"""
import json
import os
import re
import sys
from pathlib import Path


def projects_dir():
    base = os.environ.get("CLAUDE_CONFIG_DIR")
    return (Path(base) if base else Path.home() / ".claude") / "projects"


def project_dir(project_root):
    """Claude Code stores transcripts in a folder named after the path, non-alphanumerics as '-'."""
    return projects_dir() / re.sub(r"[^A-Za-z0-9]", "-", str(Path(project_root).resolve()))


def _subagent_model(session_file, agent_id):
    """Fallback: read the served model from the subagent's own transcript, if stored separately."""
    path = session_file.with_suffix("") / "subagents" / f"agent-{agent_id}.jsonl"
    if not path.exists():
        return None
    for entry in _entries(path):
        model = (entry.get("message") or {}).get("model")
        if entry.get("type") == "assistant" and model:
            return model
    return None


def _entries(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue  # a line may be half-written while the session runs
            if isinstance(entry, dict):
                yield entry


def find_runs(session_file, agent="iskalec"):
    """Return [(agent_id, model or None)] for every finished run of the given subagent type."""
    runs = []
    for entry in _entries(session_file):
        result = entry.get("toolUseResult")
        if isinstance(result, dict) and result.get("agentType") == agent:
            agent_id = result.get("agentId", "?")
            model = result.get("resolvedModel") or _subagent_model(session_file, agent_id)
            runs.append((agent_id, model))
    return runs


def is_haiku(model):
    return bool(model) and "haiku" in model.lower()


def report(project_root, all_sessions=False, agent="iskalec"):
    """Return (exit_code, lines of Slovenian output)."""
    folder = project_dir(project_root)
    sessions = sorted(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime) if folder.is_dir() else []
    if not sessions:
        return 2, [f"Ni zapisov sej za ta projekt (iskal sem v {folder})."]
    if not all_sessions:
        sessions = sessions[-1:]
    runs = [run for s in sessions for run in find_runs(s, agent)]
    if not runs:
        return 2, [f"Agent '{agent}' v tej seji še ni tekel.",
                   f"Najprej napiši npr.: Uporabi agenta {agent}: kje je definirana funkcija main?"]
    lines, code = [], 0
    for agent_id, model in runs:
        if is_haiku(model):
            lines.append(f"V REDU: {agent} ({agent_id}) je tekel na {model}.")
        else:
            code = 1
            lines.append(f"POZOR: {agent} ({agent_id}) je tekel na {model or 'neznanem modelu'}, ne na Haiku!")
    if code:
        lines.append("Claude Code ni upošteval 'model: haiku' iz .claude/agents/" + agent + ".md. "
                     "Posodobi Claude Code in ponovi preverjanje; dotlej iskalec ne varčuje.")
    return code, lines


def main(argv):
    agent = argv[argv.index("--agent") + 1] if "--agent" in argv else "iskalec"
    root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    code, lines = report(root, "--vse" in argv, agent)
    sys.stdout.buffer.write(("\n".join(lines) + "\n").encode("utf-8"))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
