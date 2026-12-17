import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / ".claude" / "varcno" / "nacrt.py"
_spec = importlib.util.spec_from_file_location("nacrt", SCRIPT)
nacrt = importlib.util.module_from_spec(_spec)
sys.modules["nacrt"] = nacrt  # dataclasses need the module registered
_spec.loader.exec_module(nacrt)

PLAN = """# Moj projekt

## Predpostavke
- Python 3.12.

## Faza 1: Osnova
### 1.1 Preimenuj funkcijo
- tezavnost: lahka
- obseg: majhen
- datoteke: app.py
- cilj: preimenuj foo v bar
- preveritev: pytest tests/test_app.py

### 1.2 Dodaj izvoz
Opis, ki ga skripta ignorira.
- tezavnost: srednja
- datoteke: export.py, tests/test_export.py
- cilj: izvoz v CSV
- preveritev: pytest tests/test_export.py
- stanje: odprto

## Faza 2: Varnost
### 2.1 Preverjanje vnosa
- tezavnost: tezka
- kriticno: da
- datoteke: api.py
- cilj: zavrni neveljaven vnos
- preveritev: pytest tests/test_api.py
"""


def parsed(text=PLAN):
    return nacrt.parse(text)


def test_parse_structure():
    plan = parsed()
    assert plan.title == "Moj projekt"
    assert plan.phases == [(1, "Osnova"), (2, "Varnost")]
    assert [t.id for t in plan.tasks] == ["1.1", "1.2", "2.1"]
    assert plan.tasks[1].get("datoteke") == "export.py, tests/test_export.py"
    assert plan.tasks[0].naslov == "Preimenuj funkcijo"
    assert nacrt.validate(plan) == []


@pytest.mark.parametrize("old, new, message", [
    ("- tezavnost: lahka\n- obseg", "- tezavnost: zelo\n- obseg", "tezavnost mora biti"),
    ("- cilj: preimenuj foo v bar\n", "", "manjka polje 'cilj'"),
    ("- obseg: majhen", "- obseg: velik", "obseg mora biti"),
    ("- stanje: odprto", "- stanje: pozno", "stanje mora biti"),
    ("- kriticno: da", "- kriticno: morda", "kriticno mora biti"),
    ("- kriticno: da", "- barva: modra", "neznano polje 'barva'"),
    ("- tezavnost: srednja", "- tezavnost: srednja\n- model: haiku", "prešibek"),
    ("- tezavnost: srednja", "- tezavnost: srednja\n- model: gpt", "model mora biti"),
    ("- tezavnost: srednja", "- tezavnost: srednja\n- poskusi: x", "poskusi mora biti celo"),
    ("### 1.2 Dodaj izvoz", "### 1.1 Dodaj izvoz", "podvojeno"),
    ("### 2.1 Preverjanje vnosa", "### 1.9 Preverjanje vnosa", "mora začeti s 2"),
    ("## Faza 2: Varnost", "## Faza 2 Varnost", "Neveljaven naslov faze"),
    ("### 1.2 Dodaj izvoz", "### 1.2Dodaj izvoz", "Neveljaven naslov opravila"),
    ("- tezavnost: tezka\n- kriticno", "- tezavnost: tezka\n- datoteke: x\n- kriticno", "podvojeno"),
])
def test_validate_reports_errors(old, new, message):
    errors = nacrt.validate(parsed(PLAN.replace(old, new, 1)))
    assert any(message in e for e in errors), errors


def test_validate_rejects_empty_plan_and_empty_phase():
    assert any("nobenega opravila" in e for e in nacrt.validate(parsed("# Nič\n")))
    assert any("Faza 3 nima opravil" in e for e in nacrt.validate(parsed(PLAN + "\n## Faza 3: Prazna\n")))


def test_critical_task_never_on_haiku_and_small_only_when_easy():
    bad = PLAN.replace("- tezavnost: tezka\n- kriticno: da", "- tezavnost: lahka\n- kriticno: da")
    assert any("ne sme na haiku" in e for e in nacrt.validate(parsed(bad)))
    ok = bad.replace("- kriticno: da", "- kriticno: da\n- model: sonnet")
    assert not any("haiku" in e for e in nacrt.validate(parsed(ok)))
    small = PLAN.replace("- tezavnost: srednja", "- tezavnost: srednja\n- obseg: majhen")
    assert any("samo pri lahkem" in e for e in nacrt.validate(parsed(small)))


def test_routing_by_difficulty_and_escalation():
    plan = parsed()
    easy, medium, hard = plan.tasks[0], plan.tasks[1], plan.tasks[2]
    assert (nacrt.izvajalec(easy), nacrt.izvajalec(medium), nacrt.izvajalec(hard)) == \
        ("sam", "izvajalec-sonnet", "izvajalec-opus")
    easy.polja.pop("obseg")
    assert nacrt.izvajalec(easy) == "izvajalec-haiku" and nacrt.max_poskusov(easy) == 6
    for attempts, expected in ((0, "haiku"), (1, "haiku"), (2, "sonnet"), (3, "sonnet"), (4, "opus"), (9, "opus")):
        easy.polja["poskusi"] = str(attempts)
        assert nacrt.LADDER[nacrt.level(easy)] == expected
    assert nacrt.max_poskusov(medium) == 4 and nacrt.max_poskusov(hard) == 2


def test_explicit_model_overrides_default_upwards():
    plan = parsed(PLAN.replace("- tezavnost: srednja", "- tezavnost: srednja\n- model: opus"))
    assert nacrt.izvajalec(plan.tasks[1]) == "izvajalec-opus"
    assert nacrt.validate(plan) == []


def test_next_task_brief_and_phase_end(tmp_path):
    (tmp_path / "NACRT.md").write_text(PLAN, encoding="utf-8")
    code, lines = nacrt.run(tmp_path, "naslednje")
    assert code == 0 and lines[0] == "OPRAVILO 1.1: Preimenuj funkcijo"
    assert lines[1].startswith("Izvajalec: sam") and "Zadnje opravilo faze: ne" in lines
    assert "Cilj: preimenuj foo v bar" in lines and "Preveritev: pytest tests/test_app.py" in lines
    nacrt.run(tmp_path, "konec", "1.1")
    code, lines = nacrt.run(tmp_path, "naslednje")
    assert lines[0] == "OPRAVILO 1.2: Dodaj izvoz" and "Zadnje opravilo faze: da" in lines
    assert "--- PROMPT ZA IZVAJALCA (dobesedno) ---" in lines and lines[-1] == "--- KONEC ---"
    assert "Izvajalec: izvajalec-sonnet (model sonnet, poskus 1 od 4)" in lines


def test_critical_task_prompt_has_warning(tmp_path):
    (tmp_path / "NACRT.md").write_text(PLAN.replace("izvoz v CSV", "x"), encoding="utf-8")
    for task_id in ("1.1", "1.2"):
        nacrt.run(tmp_path, "konec", task_id)
    _, lines = nacrt.run(tmp_path, "naslednje")
    assert any(l.startswith("Kritično:") for l in lines)


def test_state_changes_edit_only_task_lines(tmp_path):
    path = tmp_path / "NACRT.md"
    path.write_text(PLAN, encoding="utf-8")
    assert nacrt.run(tmp_path, "zacni", "1.2")[1] == ["Opravilo 1.2 je v teku."]
    text = path.read_text(encoding="utf-8")
    assert "- stanje: v-teku" in text and text.count("- stanje:") == 1
    nacrt.run(tmp_path, "konec", "1.1")  # no stanje line yet: it is added after the last field
    text = path.read_text(encoding="utf-8")
    assert text.replace("- stanje: koncano\n", "", 1).replace("- stanje: v-teku", "- stanje: odprto") == PLAN
    assert "- preveritev: pytest tests/test_app.py\n- stanje: koncano\n" in text
    assert not (tmp_path / "NACRT.md.tmp").exists()


def test_failures_escalate_and_finally_stick(tmp_path):
    path = tmp_path / "NACRT.md"
    path.write_text(PLAN.replace("- obseg: majhen\n", ""), encoding="utf-8")
    messages = [nacrt.run(tmp_path, "neuspeh", "1.1")[1][0] for _ in range(6)]
    assert messages[0].startswith("Neuspeh 1. Naslednji poskus: izvajalec-haiku")
    assert messages[1].startswith("Neuspeh 2. Naslednji poskus: izvajalec-sonnet")
    assert messages[3].startswith("Neuspeh 4. Naslednji poskus: izvajalec-opus")
    assert messages[5] == "Opravilo 1.1 je ZATAKNJENO po 6 poskusih."
    code, lines = nacrt.run(tmp_path, "naslednje")
    assert code == 2 and lines[0].startswith("ZATAKNJENO: opravilo 1.1")
    assert "- poskusi: 6" in path.read_text(encoding="utf-8")


def test_unknown_task_invalid_plan_and_missing_file(tmp_path):
    assert nacrt.run(tmp_path, "stanje")[0] == 2
    (tmp_path / "NACRT.md").write_text(PLAN, encoding="utf-8")
    assert nacrt.run(tmp_path, "konec", "9.9") == (2, ["Opravila 9.9 ni v načrtu."])
    (tmp_path / "NACRT.md").write_text(PLAN.replace("- cilj: izvoz v CSV\n", ""), encoding="utf-8")
    before = (tmp_path / "NACRT.md").read_text(encoding="utf-8")
    code, lines = nacrt.run(tmp_path, "konec", "1.1")
    assert code == 2 and "ni veljaven" in lines[0]
    assert (tmp_path / "NACRT.md").read_text(encoding="utf-8") == before  # nothing written


def test_state_report_and_all_done(tmp_path):
    (tmp_path / "NACRT.md").write_text(PLAN, encoding="utf-8")
    nacrt.run(tmp_path, "konec", "1.1")
    _, lines = nacrt.run(tmp_path, "stanje")
    assert "Faza 1: Osnova — 1/2 končano" in lines and "Faza 2: Varnost — 0/1 končano" in lines
    assert lines[-1] == "Načrtovano po izvajalcih: sam 1, sonnet 1, opus 1"
    for task_id in ("1.2", "2.1"):
        nacrt.run(tmp_path, "konec", task_id)
    assert nacrt.run(tmp_path, "naslednje") == (0, ["Vsa opravila so končana."])


def test_cli(tmp_path):
    (tmp_path / "NACRT.md").write_text(PLAN, encoding="utf-8")
    run = lambda *args: subprocess.run([sys.executable, str(SCRIPT), *args, "--koren", str(tmp_path)],
                                       capture_output=True, text=True, encoding="utf-8")
    ok = run("preveri")
    assert ok.returncode == 0 and "3 opravil" in ok.stdout
    assert run("konec", "1.1").returncode == 0
    assert "- stanje: koncano" in (tmp_path / "NACRT.md").read_text(encoding="utf-8")
    bad = subprocess.run([sys.executable, str(SCRIPT), "konec"], capture_output=True, text=True, encoding="utf-8")
    assert bad.returncode == 2 and "Uporaba" in bad.stdout


def _agent(name):
    text = (ROOT / ".claude" / "agents" / f"{name}.md").read_text(encoding="utf-8")
    _, head, body = text.split("---\n", 2)
    return dict(l.split(": ", 1) for l in head.strip().splitlines()), body


@pytest.mark.parametrize("model", nacrt.LADDER)
def test_executor_agents_match_ladder_and_share_one_body(model):
    head, body = _agent(f"izvajalec-{model}")
    assert head["name"] == f"izvajalec-{model}" and head["model"] == model
    assert {t.strip() for t in head["tools"].split(",")} == {"Read", "Grep", "Glob", "Edit", "Write", "Bash"}
    assert body == _agent("izvajalec-haiku")[1]  # one set of instructions, no drift
    assert "ONE task" in body and "Never weaken validation" in body


def test_every_routable_executor_exists_and_skills_are_installed():
    import install
    for model in nacrt.LADDER:
        assert (ROOT / ".claude" / "agents" / f"izvajalec-{model}.md").exists()
    payload = install.payload()
    for rel in (".claude/skills/nacrt/SKILL.md", ".claude/skills/izvedi/SKILL.md", ".claude/varcno/nacrt.py",
                ".claude/agents/izvajalec-haiku.md", ".claude/agents/izvajalec-sonnet.md",
                ".claude/agents/izvajalec-opus.md", ".claude/agents/iskalec.md"):
        assert rel in payload, rel


def test_skills_use_the_real_cli_commands():
    for name in ("nacrt", "izvedi"):
        text = (ROOT / ".claude" / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
        assert text.startswith(f"---\nname: {name}\n")
    nacrt_text = (ROOT / ".claude" / "skills" / "nacrt" / "SKILL.md").read_text(encoding="utf-8")
    assert "nacrt.py preveri" in nacrt_text and "- tezavnost: lahka | srednja | tezka" in nacrt_text
    izvedi_text = (ROOT / ".claude" / "skills" / "izvedi" / "SKILL.md").read_text(encoding="utf-8")
    for command in ("naslednje", "zacni ID", "konec ID", "neuspeh ID"):
        assert command in izvedi_text


def test_example_plan_in_skill_is_parseable():
    text = (ROOT / ".claude" / "skills" / "nacrt" / "SKILL.md").read_text(encoding="utf-8")
    block = text.split("```\n")[1]
    block = block.replace("lahka | srednja | tezka", "lahka").replace("pot/a.py, pot/b.py", "a.py")
    block = block.replace("kaj mora biti res po opravilu (ena vrstica)", "cilj").replace(
        "ukaz (npr. pytest tests/test_a.py) ali opazljivo dejstvo", "pytest")
    block = "\n".join(l.split("  ")[0] for l in block.splitlines() if not l.startswith(("- kriticno", "- obseg", "- model")))
    assert nacrt.validate(nacrt.parse(block)) == [], block


def test_execution_starts_in_a_new_sonnet_session_not_a_mid_session_switch():
    nacrt_text = (ROOT / ".claude" / "skills" / "nacrt" / "SKILL.md").read_text(encoding="utf-8")
    izvedi_text = (ROOT / ".claude" / "skills" / "izvedi" / "SKILL.md").read_text(encoding="utf-8")
    assert "claude --model sonnet" in nacrt_text and "claude --model sonnet" in izvedi_text
    assert "/model sonnet" not in nacrt_text + izvedi_text
    assert "claude --model sonnet" in (ROOT / "DELEGIRANJE.md").read_text(encoding="utf-8")


def test_izvedi_runs_full_tests_at_phase_end_and_allows_push():
    text = (ROOT / ".claude" / "skills" / "izvedi" / "SKILL.md").read_text(encoding="utf-8")
    assert "celoten test projekta" in text
    assert "ne pushaj" not in text.lower()


def test_rules_delegate_single_tasks_without_a_plan():
    rules = (ROOT / "src" / "pravila.md").read_text(encoding="utf-8")
    section = rules.split("## Posamezna opravila brez načrta", 1)[1].split("\n## ", 1)[0]
    assert "izvajalec-haiku" in section and "izvajalec-opus" in section
    assert "- ! " in section  # core rule, lands in the short CLAUDE.md section
