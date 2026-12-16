import json
import subprocess
import sys

import pytest

import install

USER_SETTINGS = {"permissions": {"allow": ["Bash(ls)"]},
                 "hooks": {"UserPromptSubmit": [{"hooks": [{"type": "command", "command": "echo mine"}]}],
                           "Stop": [{"hooks": [{"type": "command", "command": "echo stop"}]}]}}


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "proj"
    (root / ".claude").mkdir(parents=True)
    (root / ".claude" / "settings.json").write_text(json.dumps(USER_SETTINGS), encoding="utf-8")
    (root / "CLAUDE.md").write_text("# Moj projekt\n\nPravila.\n", encoding="utf-8")
    (root / "app.py").write_text('"""App."""\ndef main():\n    pass\n', encoding="utf-8")
    return root


def _settings(root):
    return json.loads((root / ".claude" / "settings.json").read_text(encoding="utf-8"))


def _snapshot(root):
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}


def test_install_copies_payload_merges_hooks_and_adds_block(project, capsys):
    assert install.run("namesti", project, auto_yes=True) == 0
    out = capsys.readouterr().out
    assert "ustvari  .claude/agents/iskalec.md" in out and "posodobi CLAUDE.md" in out
    for rel, content in install.payload().items():
        assert (project / rel).read_text(encoding="utf-8") == content
    settings = _settings(project)
    assert settings["permissions"] == USER_SETTINGS["permissions"]
    assert settings["hooks"]["Stop"] == USER_SETTINGS["hooks"]["Stop"]
    commands = [h["command"] for g in settings["hooks"]["UserPromptSubmit"] for h in g["hooks"]]
    assert commands[0] == "echo mine" and "opomnik.py" in commands[1]
    assert "karta.py" in settings["hooks"]["SessionStart"][0]["hooks"][0]["command"]
    claude = (project / "CLAUDE.md").read_text(encoding="utf-8")
    assert claude.startswith("# Moj projekt\n\nPravila.\n\n" + install.START)
    assert "## app.py" in (project / "KARTA.md").read_text(encoding="utf-8")


def test_second_install_and_update_change_nothing(project, capsys):
    install.run("namesti", project, auto_yes=True)
    before = _snapshot(project)
    assert install.run("posodobi", project, auto_yes=True) == 0
    assert "Ni sprememb" in capsys.readouterr().out
    assert _snapshot(project) == before


def test_update_replaces_old_block_hooks_and_dropped_files(project):
    install.run("namesti", project, auto_yes=True)
    claude = project / "CLAUDE.md"
    claude.write_text(claude.read_text(encoding="utf-8").replace("## Varčno delo", "## STARO") + "Konec.\n",
                      encoding="utf-8")
    old_file = project / ".claude" / "varcno" / "staro.py"
    old_file.write_text("x = 1\n", encoding="utf-8")
    manifest = json.loads((project / install.MANIFEST).read_text(encoding="utf-8"))
    manifest["datoteke"][".claude/varcno/staro.py"] = install.sha("x = 1\n")
    manifest["verzija"] = "0.0.1"
    (project / install.MANIFEST).write_text(json.dumps(manifest), encoding="utf-8")
    assert install.run("posodobi", project, auto_yes=True) == 0
    text = claude.read_text(encoding="utf-8")
    assert "## STARO" not in text and text.count(install.START) == 1 and text.endswith("Konec.\n")
    assert not old_file.exists()
    assert len(_settings(project)["hooks"]["SessionStart"]) == 1


def test_remove_restores_original_state(project):
    before = _snapshot(project)
    install.run("namesti", project, auto_yes=True)
    assert install.run("odstrani", project, auto_yes=True) == 0
    after = _snapshot(project)
    assert after.keys() == before.keys()
    assert after["CLAUDE.md"] == before["CLAUDE.md"]
    assert _settings(project) == USER_SETTINGS
    assert not (project / ".claude" / "varcno").exists() and not (project / ".claude" / "skills").exists()


def test_remove_deletes_files_it_created_but_keeps_user_edits(tmp_path, capsys):
    root = tmp_path / "empty"
    root.mkdir()
    install.run("namesti", root, auto_yes=True)
    agent = root / ".claude" / "agents" / "iskalec.md"
    agent.write_text("moje spremembe\n", encoding="utf-8")
    install.run("odstrani", root, auto_yes=True)
    assert "OHRANIM  .claude/agents/iskalec.md" in capsys.readouterr().out
    left = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())
    assert left == [".claude/agents/iskalec.md"]


def test_conflicting_foreign_file_aborts_without_changes(project):
    (project / ".claude" / "agents").mkdir()
    (project / ".claude" / "agents" / "iskalec.md").write_text("tuj agent\n", encoding="utf-8")
    before = _snapshot(project)
    with pytest.raises(install.InstallError, match="iskalec.md"):
        install.run("namesti", project, auto_yes=True)
    assert _snapshot(project) == before


def test_invalid_settings_json_aborts(project):
    (project / ".claude" / "settings.json").write_text("{ broken", encoding="utf-8")
    before = _snapshot(project)
    with pytest.raises(install.InstallError, match="ni veljaven JSON"):
        install.run("namesti", project, auto_yes=True)
    assert _snapshot(project) == before


def test_update_or_remove_without_install_fails(project):
    for command in ("posodobi", "odstrani"):
        with pytest.raises(install.InstallError, match="ni nameščen"):
            install.run(command, project, auto_yes=True)


def test_declined_confirmation_changes_nothing(project, monkeypatch):
    before = _snapshot(project)
    monkeypatch.setattr(install, "confirm", lambda auto_yes: False)
    assert install.run("namesti", project) == 1
    assert _snapshot(project) == before


def test_refuses_to_install_into_itself():
    with pytest.raises(install.InstallError, match="izvorni"):
        install.run("namesti", install.SRC, auto_yes=True)


def test_user_level_install_and_remove(tmp_path, monkeypatch):
    fake_home = tmp_path / "home"
    fake_home.mkdir()
    monkeypatch.setattr(install, "home", lambda: fake_home)
    assert install.run("namesti", user_level=True, auto_yes=True) == 0
    commands = [h["command"] for groups in _settings(fake_home)["hooks"].values()
                for g in groups for h in g["hooks"]]
    assert all('"$HOME/.claude/varcno/' in c and "--uporabnik" in c for c in commands)
    assert all("CLAUDE_PROJECT_DIR" not in c for c in commands)
    assert install.START in (fake_home / ".claude" / "CLAUDE.md").read_text(encoding="utf-8")
    assert not (fake_home / "KARTA.md").exists()
    install.run("odstrani", user_level=True, auto_yes=True)
    assert list(fake_home.rglob("*")) == []


def test_block_helpers_round_trip():
    block = install.START + "\nx\n" + install.END + "\n"
    for original in ("", "abc\n", "abc\n\ndef\n"):
        added = install.with_block(original, block)
        assert added.count(install.START) == 1
        assert install.with_block(added, block) == added
        assert install.without_block(added) == original


def test_cli_requires_path_or_user_flag():
    script = install.SRC / "install.py"
    result = subprocess.run([sys.executable, str(script), "namesti"], capture_output=True, text=True)
    assert result.returncode == 2 and "--uporabnik" in result.stderr


def test_user_level_hook_scripts_defer_to_project_install(tmp_path):
    proj = tmp_path / "p"
    (proj / ".claude" / "varcno").mkdir(parents=True)
    (proj / ".claude" / "varcno" / "opomnik.py").write_text("", encoding="utf-8")
    script = install.SRC / ".claude" / "varcno" / "opomnik.py"
    env = {**__import__("os").environ, "CLAUDE_PROJECT_DIR": str(proj)}
    quiet = subprocess.run([sys.executable, str(script), "--uporabnik"], capture_output=True, env=env)
    assert quiet.stdout == b""
    env["CLAUDE_PROJECT_DIR"] = str(tmp_path)
    loud = subprocess.run([sys.executable, str(script), "--uporabnik"], capture_output=True, env=env)
    assert loud.stdout.strip()
    karta = install.SRC / ".claude" / "varcno" / "karta.py"
    subprocess.run([sys.executable, str(karta), "--uporabnik", "--ce-zastarela", "--koren", str(tmp_path)], check=True)
    assert not (tmp_path / "KARTA.md").exists()  # never creates a map uninvited
