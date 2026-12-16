import json
import subprocess
import sys
from pathlib import Path

import pytest

import gen

ROOT = Path(gen.__file__).resolve().parent

SAMPLE = """---
name: varcno
description: opis
opis-klepet: opis za klepet
opomnik: kratek opomnik
---
<!-- comment before first section is ignored -->

## Koda {koda}
- ! jedrno pravilo
- podrobnost

## Klepet {klepet}
- samo za klepet
"""


def test_parse_meta_and_sections():
    meta, sections = gen.parse(SAMPLE)
    assert meta == {"name": "varcno", "description": "opis", "opis-klepet": "opis za klepet", "opomnik": "kratek opomnik"}
    assert [(t, tg) for t, tg, _ in sections] == [("Koda", {"koda"}), ("Klepet", {"klepet"})]


def test_skill_strips_core_marker_and_filters_targets():
    out = gen.outputs(SAMPLE)[".claude/skills/varcno/SKILL.md"]
    assert out.startswith("---\nname: varcno\ndescription: opis\n---\n")
    assert "- jedrno pravilo" in out and "- ! " not in out
    assert "- podrobnost" in out
    assert "samo za klepet" not in out


def test_claude_md_has_only_core_rules_between_markers():
    out = gen.outputs(SAMPLE)["dist/CLAUDE-odsek.md"]
    lines = out.splitlines()
    assert lines[0] == gen.START_MARK and lines[-1] == gen.END_MARK
    assert "- jedrno pravilo" in lines
    assert "podrobnost" not in out


def test_claude_md_line_limit():
    many = SAMPLE + "\n## Več {koda}\n" + "".join(f"- ! pravilo {i}\n" for i in range(20))
    with pytest.raises(ValueError, match="vrstic"):
        gen.outputs(many)


@pytest.mark.parametrize("bad, msg", [
    ("brez glave", "---"),
    ("---\nname: x\n", "zaprt"),
    ("---\nname: x\ndescription: y\n---\n## A {koda}\n- a\n", "opomnik"),
    (SAMPLE + "\n## Brez ciljev\n", "cilji"),
    ("---\nname: x\ndescription: y\nopis-klepet: c\nopomnik: z\n---\n", "odseka"),
])
def test_parse_rejects_invalid_source(bad, msg):
    with pytest.raises(ValueError, match=msg):
        gen.parse(bad)


def test_committed_outputs_are_up_to_date():
    assert gen.stale() == [], "run: python gen.py"


def test_write_creates_outputs_and_is_idempotent(tmp_path):
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "pravila.md").write_text(SAMPLE, encoding="utf-8")
    assert len(gen.write(tmp_path)) == 6
    assert gen.stale(tmp_path) == []
    assert gen.write(tmp_path) == []


def test_reminder_hook_prints_one_line():
    script = ROOT / ".claude" / "varcno" / "opomnik.py"
    result = subprocess.run([sys.executable, str(script)], capture_output=True, check=True)
    lines = result.stdout.decode("utf-8").splitlines()
    assert len(lines) == 1 and lines[0]
    assert len(lines[0]) < 200


def test_settings_hook_uses_project_dir_not_fixed_path():
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    command = settings["hooks"]["UserPromptSubmit"][0]["hooks"][0]["command"]
    assert "$CLAUDE_PROJECT_DIR/.claude/varcno/opomnik.py" in command
    assert "/home/" not in command and ":\\" not in command


def test_chat_skill_has_chat_sections_and_short_description():
    out = gen.outputs(SAMPLE)
    skill = out["dist/claude-ai/varcno/SKILL.md"]
    assert "description: opis za klepet\n" in skill
    assert "samo za klepet" in skill and "jedrno pravilo" not in skill
    assert out["dist/claude-ai/nastavitve.txt"] == "\n"  # SAMPLE has no core chat rules


def test_preferences_contain_only_core_chat_rules():
    text = SAMPLE + "\n## Več {klepet}\n- ! jedro klepeta\n- podrobnost klepeta\n"
    assert gen.outputs(text)["dist/claude-ai/nastavitve.txt"] == "jedro klepeta\n"


def test_zip_has_skill_folder_at_root_and_is_deterministic():
    import io
    import zipfile
    first = gen.outputs(SAMPLE)["dist/claude-ai/varcno.zip"]
    assert first == gen.outputs(SAMPLE)["dist/claude-ai/varcno.zip"]
    with zipfile.ZipFile(io.BytesIO(first)) as archive:
        assert archive.namelist() == ["varcno/SKILL.md"]
        assert archive.read("varcno/SKILL.md").decode("utf-8") == gen.outputs(SAMPLE)["dist/claude-ai/varcno/SKILL.md"]


@pytest.mark.parametrize("old, new, msg", [
    ("opis-klepet: opis za klepet", "opis-klepet: " + "x" * 201, "200"),
    ("name: varcno", "name: Varčno ime", "male črke"),
])
def test_chat_limits_are_enforced(old, new, msg):
    with pytest.raises(ValueError, match=msg):
        gen.outputs(SAMPLE.replace(old, new))
