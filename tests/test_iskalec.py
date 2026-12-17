import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "preveri_iskalca", ROOT / ".claude" / "varcno" / "preveri_iskalca.py")
pi = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pi)


def test_agent_definition_is_haiku_and_read_only():
    text = (ROOT / ".claude" / "agents" / "iskalec.md").read_text(encoding="utf-8")
    head = dict(l.split(":", 1) for l in text.split("---")[1].strip().splitlines())
    assert head["name"].strip() == "iskalec"
    assert head["model"].strip() == "haiku"
    assert {t.strip() for t in head["tools"].split(",")} == {"Read", "Grep", "Glob"}


def _result(agent_type, agent_id, model=None):
    res = {"agentType": agent_type, "agentId": agent_id}
    if model:
        res["resolvedModel"] = model
    return {"type": "user", "toolUseResult": res}


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "cfg"))
    root = tmp_path / "my proj"
    root.mkdir()
    folder = pi.project_dir(root)
    folder.mkdir(parents=True)
    return root, folder


def _write(path, entries, extra=""):
    path.write_text("\n".join(json.dumps(e) for e in entries) + "\n" + extra, encoding="utf-8")


def test_project_dir_encodes_path(project):
    root, folder = project
    assert folder.name.endswith("-my-proj")


def test_report_ok_on_haiku(project):
    root, folder = project
    _write(folder / "s.jsonl", [_result("iskalec", "a1", "claude-haiku-5-5"), _result("Explore", "x", "opus")],
           extra="{half-written line")
    code, lines = pi.report(root)
    assert code == 0 and lines == ["V REDU: iskalec (a1) je tekel na claude-haiku-5-5."]


def test_report_warns_when_not_haiku(project):
    root, folder = project
    _write(folder / "s.jsonl", [_result("iskalec", "a1", "claude-opus-5-5")])
    code, lines = pi.report(root)
    assert code == 1 and lines[0].startswith("POZOR") and "ni upošteval" in lines[1]


def test_fallback_reads_subagent_transcript(project):
    root, folder = project
    _write(folder / "s.jsonl", [_result("iskalec", "a2")])
    sub = folder / "s" / "subagents"
    sub.mkdir(parents=True)
    _write(sub / "agent-a2.jsonl", [{"type": "assistant", "message": {"model": "claude-haiku-5-5"}}])
    assert pi.report(root)[0] == 0


def test_no_runs_and_no_sessions(project, tmp_path):
    root, folder = project
    assert pi.report(root)[0] == 2
    _write(folder / "s.jsonl", [{"type": "user"}])
    code, lines = pi.report(root)
    assert code == 2 and "še ni tekel" in lines[0]


def test_default_uses_newest_session_only(project):
    import os
    root, folder = project
    _write(folder / "old.jsonl", [_result("iskalec", "a1", "claude-opus-5-5")])
    _write(folder / "new.jsonl", [_result("iskalec", "a2", "claude-haiku-5-5")])
    os.utime(folder / "old.jsonl", (1, 1))
    assert pi.report(root)[0] == 0
    assert pi.report(root, all_sessions=True)[0] == 1


def test_executor_agents_checked_against_their_own_model(project):
    root, folder = project
    agents = root / ".claude" / "agents"
    agents.mkdir(parents=True)
    for name, model in (("iskalec", "haiku"), ("izvajalec-sonnet", "sonnet"), ("izvajalec-opus", "opus")):
        (agents / f"{name}.md").write_text(f"---\nname: {name}\nmodel: {model}\n---\nx\n", encoding="utf-8")
    _write(folder / "s.jsonl", [_result("iskalec", "a1", "claude-haiku-5-5"),
                                _result("izvajalec-sonnet", "a2", "claude-sonnet-5-5"),
                                _result("izvajalec-opus", "a3", "claude-sonnet-5-5")])  # opus ignored by Claude Code
    assert pi.agent_names(root) == ["iskalec", "izvajalec-opus", "izvajalec-sonnet"]
    code, lines = pi.report_all(root)
    assert code == 1
    assert "V REDU: izvajalec-sonnet (a2) je tekel na claude-sonnet-5-5." in lines
    assert any(l.startswith("POZOR: izvajalec-opus (a3)") and "ne na opus" in l for l in lines)
    assert pi.report(root, agent="izvajalec-sonnet")[0] == 0


def test_report_all_lists_agents_that_did_not_run(project):
    root, folder = project
    _write(folder / "s.jsonl", [_result("iskalec", "a1", "claude-haiku-5-5")])
    code, lines = pi.report_all(root)
    assert code == 0 and lines == ["V REDU: iskalec (a1) je tekel na claude-haiku-5-5."]
    _write(folder / "s.jsonl", [{"type": "user"}])
    assert pi.report_all(root)[0] == 2


def _background_launch(tool_use_id, agent_id, model):
    """A background Agent call: the tool_use names the type, the result has no agentType."""
    return [
        {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": tool_use_id, "name": "Agent",
             "input": {"subagent_type": "izvajalec-haiku", "run_in_background": True}}]}},
        {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": tool_use_id}]},
         "toolUseResult": {"isAsync": True, "status": "async_launched", "agentId": agent_id, "resolvedModel": model}},
    ]


def test_background_runs_are_found_via_the_agent_tool_call(project):
    root, folder = project
    _write(folder / "s.jsonl", _background_launch("t1", "b1", "claude-haiku-5-5")
           + _background_launch("t2", "b2", "claude-haiku-5-5"))
    assert pi.find_runs(folder / "s.jsonl", "izvajalec-haiku") == [("b1", "claude-haiku-5-5"), ("b2", "claude-haiku-5-5")]
    assert pi.find_runs(folder / "s.jsonl", "iskalec") == []


def test_meta_file_is_a_source_and_does_not_double_count(project):
    root, folder = project
    _write(folder / "s.jsonl", _background_launch("t1", "b1", "claude-haiku-5-5"))
    sub = folder / "s" / "subagents"
    sub.mkdir(parents=True)
    (sub / "agent-b1.meta.json").write_text(json.dumps({"agentType": "izvajalec-haiku", "model": "claude-haiku-5-5"}))
    (sub / "agent-b2.meta.json").write_text(json.dumps({"agentType": "izvajalec-haiku", "model": "claude-sonnet-5-5"}))
    (sub / "agent-b3.meta.json").write_text("{ broken")
    (sub / "agent-b4.meta.json").write_text(json.dumps({"agentType": "iskalec", "model": "claude-haiku-5-5"}))
    # b1 appears in both sources but counts once; b2 only has a meta file, its model comes from there
    assert pi.find_runs(folder / "s.jsonl", "izvajalec-haiku") == [("b1", "claude-haiku-5-5"), ("b2", "claude-sonnet-5-5")]


def test_background_run_on_wrong_model_is_flagged(project):
    root, folder = project
    agents = root / ".claude" / "agents"
    agents.mkdir(parents=True)
    (agents / "izvajalec-haiku.md").write_text("---\nname: izvajalec-haiku\nmodel: haiku\n---\nx\n", encoding="utf-8")
    _write(folder / "s.jsonl", _background_launch("t1", "b1", "claude-sonnet-5-5"))
    code, lines = pi.report(root, agent="izvajalec-haiku")
    assert code == 1 and lines[0].startswith("POZOR: izvajalec-haiku (b1)")
