"""Check from local Claude Code transcripts which model the 'iskalec' subagent actually ran on.

Usage: python .claude/varcno/preveri_iskalca.py [--vse] [--agent NAME | --vsi]
  --vsi: check iskalec and every izvajalec-* against the `model:` in their definitions.
  default: newest session of this project; --vse: all sessions of this project.
Exit code: 0 all runs on the defined model, 1 some run was on another model, 2 no runs found.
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


def _tool_blocks(entry, kind):
    content = (entry.get("message") or {}).get("content")
    return [b for b in content if isinstance(b, dict) and b.get("type") == kind] if isinstance(content, list) else []


def find_runs(session_file, agent="iskalec"):
    """Return [(agent_id, model or None)] for every run of the given subagent type, foreground or background.

    Sources, merged by agent id: results in the main transcript (a background launch has no agentType,
    so the type comes from the Agent tool call), and the subagents/agent-<id>.meta.json files.
    """
    runs, requested = {}, {}
    for entry in _entries(session_file):
        for block in _tool_blocks(entry, "tool_use"):
            if block.get("name") in ("Agent", "Task"):
                requested[block.get("id")] = (block.get("input") or {}).get("subagent_type")
        result = entry.get("toolUseResult")
        if isinstance(result, dict) and result.get("agentId"):
            kind = result.get("agentType") or next(
                (requested.get(b.get("tool_use_id")) for b in _tool_blocks(entry, "tool_result")), None)
            if kind == agent:
                runs[result["agentId"]] = result.get("resolvedModel") or runs.get(result["agentId"])
    meta_models = {}
    for meta_path in sorted((session_file.with_suffix("") / "subagents").glob("agent-*.meta.json")):
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(meta, dict) and meta.get("agentType") == agent:
            agent_id = meta_path.name[len("agent-"):-len(".meta.json")]
            runs.setdefault(agent_id, None)
            meta_models[agent_id] = meta.get("model")
    return [(i, m or _subagent_model(session_file, i) or meta_models.get(i)) for i, m in runs.items()]


def expected_model(project_root, agent):
    """Model family named by `model:` in .claude/agents/<agent>.md (haiku if unreadable)."""
    path = Path(project_root) / ".claude" / "agents" / f"{agent}.md"
    try:
        for line in path.read_text(encoding="utf-8").split("---")[1].splitlines():
            if line.startswith("model:"):
                return line.split(":", 1)[1].strip().lower()
    except (OSError, IndexError):
        pass
    return "haiku"


def agent_names(project_root):
    """iskalec plus every izvajalec-* defined in the project."""
    folder = Path(project_root) / ".claude" / "agents"
    return ["iskalec"] + sorted(p.stem for p in folder.glob("izvajalec-*.md")) if folder.is_dir() else ["iskalec"]


def latest_sessions(project_root, all_sessions):
    folder = project_dir(project_root)
    sessions = sorted(folder.glob("*.jsonl"), key=lambda p: p.stat().st_mtime) if folder.is_dir() else []
    return sessions if all_sessions else sessions[-1:]


def check_agent(project_root, sessions, agent):
    """Return (code, lines); code 2 and no lines when the agent never ran in these sessions."""
    family = expected_model(project_root, agent)
    lines, code = [], 2
    for agent_id, model in (run for s in sessions for run in find_runs(s, agent)):
        ok = bool(model) and family in model.lower()
        code = 1 if not ok else (code if code == 1 else 0)
        lines.append(f"V REDU: {agent} ({agent_id}) je tekel na {model}." if ok else
                     f"POZOR: {agent} ({agent_id}) je tekel na {model or 'neznanem modelu'}, ne na {family}!")
    if code == 1:
        lines.append(f"Claude Code ni upošteval 'model: {family}' iz .claude/agents/{agent}.md. "
                     "Posodobi Claude Code in ponovi preverjanje; dotlej agent ne varčuje.")
    return code, lines


def report(project_root, all_sessions=False, agent="iskalec"):
    """Return (exit_code, lines of Slovenian output)."""
    sessions = latest_sessions(project_root, all_sessions)
    if not sessions:
        return 2, [f"Ni zapisov sej za ta projekt (iskal sem v {project_dir(project_root)})."]
    code, lines = check_agent(project_root, sessions, agent)
    if code == 2:
        return 2, [f"Agent '{agent}' v tej seji še ni tekel.",
                   f"Najprej ga zaženi, npr.: Uporabi agenta {agent}: ... (opravilo ali vprašanje)."]
    return code, lines


def report_all(project_root, all_sessions=False):
    """Check iskalec and every izvajalec-* at once; agents that did not run are listed as such."""
    sessions = latest_sessions(project_root, all_sessions)
    if not sessions:
        return 2, [f"Ni zapisov sej za ta projekt (iskal sem v {project_dir(project_root)})."]
    lines, codes = [], []
    for agent in agent_names(project_root):
        code, found = check_agent(project_root, sessions, agent)
        lines += found if code != 2 else [f"Ni zagona: {agent}."]
        codes.append(code)
    return (2 if all(c == 2 for c in codes) else 1 if 1 in codes else 0), lines


def main(argv):
    root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    if "--vsi" in argv:
        code, lines = report_all(root, "--vse" in argv)
    else:
        agent = argv[argv.index("--agent") + 1] if "--agent" in argv else "iskalec"
        code, lines = report(root, "--vse" in argv, agent)
    sys.stdout.buffer.write(("\n".join(lines) + "\n").encode("utf-8"))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
