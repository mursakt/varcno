import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
HERE = ROOT / ".claude" / "varcno"
sys.path.insert(0, str(HERE))
_spec = importlib.util.spec_from_file_location("porocilo", HERE / "porocilo.py")
por = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(por)

PRICES = por.load_pricing()


def _assistant(msg_id, model, ts, usage):
    return {"type": "assistant", "timestamp": ts, "message": {"id": msg_id, "model": model, "usage": usage}}


def _write(path, entries):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8")


@pytest.fixture
def project(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "cfg"))
    root = tmp_path / "proj"
    root.mkdir()
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(root))
    folder = por.project_dir(root)
    folder.mkdir(parents=True)
    return root, folder


def test_pricing_fills_cache_prices_from_multipliers():
    opus = PRICES["claude-opus-5-5"]
    assert opus["cache_read"] == 0.20  # explicit override
    assert opus["cache_write_5m"] == 4.0 * 1.25 and opus["cache_write_1h"] == 8.0
    assert PRICES["claude-haiku-5-5"]["cache_read"] == pytest.approx(0.01)


def test_price_for_uses_longest_prefix():
    assert por.price_for("claude-opus-5-5", PRICES)["input"] == 4.0
    assert por.price_for("claude-opus-5", PRICES)["input"] == 5.0
    assert por.price_for("claude-opus-5-5[1m]", PRICES)["input"] == 4.0
    assert por.price_for("gpt-x", PRICES) is None


def test_usage_tokens_splits_cache_writes():
    usage = {"input_tokens": 10, "output_tokens": 20, "cache_creation_input_tokens": 300,
             "cache_read_input_tokens": 40, "cache_creation": {"ephemeral_5m_input_tokens": 100,
                                                               "ephemeral_1h_input_tokens": 200}}
    assert por.usage_tokens(usage) == {"input": 10, "output": 20, "cache_write_5m": 100,
                                       "cache_write_1h": 200, "cache_read": 40}
    assert por.usage_tokens({"cache_creation_input_tokens": 50})["cache_write_5m"] == 50


def test_session_dedupes_blocks_counts_subagents_and_costs(project):
    root, folder = project
    u = {"input_tokens": 1_000_000, "output_tokens": 0}
    _write(folder / "s1.jsonl", [
        {"type": "user", "timestamp": "2026-12-01T10:00:00Z"},
        _assistant("m1", "claude-opus-5-5", "2026-12-01T10:00:01Z", {"input_tokens": 1_000_000, "output_tokens": 5}),
        _assistant("m1", "claude-opus-5-5", "2026-12-01T10:00:02Z", u),  # same response, later block
        _assistant("x", "<synthetic>", "2026-12-01T10:00:03Z", u),
    ])
    _write(folder / "s1" / "subagents" / "agent-a.jsonl",
           [_assistant("m2", "claude-haiku-5-5", "2026-12-01T10:00:05Z", u)])
    s = por.read_session(folder / "s1.jsonl", PRICES)
    assert s["odgovorov"] == 2 and s["tokeni"]["input"] == 2_000_000
    assert s["strosek"] == pytest.approx(4.0 + 0.10)
    assert s["modeli"] == ["claude-haiku-5-5", "claude-opus-5-5"] and s["zacetek"] == "2026-12-01T10:00:00Z"


def test_unknown_model_is_flagged(project, capsys):
    root, folder = project
    _write(folder / "s.jsonl", [_assistant("m", "claude-new-9", "2026-12-01T10:00:00Z", {"input_tokens": 5})])
    assert por.main([]) == 0
    assert "POZOR: ni cene za claude-new-9" in capsys.readouterr().out


def test_compare_before_and_after(project, capsys):
    root, folder = project
    for name, day, tokens in (("a", "2026-12-01", 3000), ("b", "2026-12-02", 1000), ("c", "2026-12-20", 1000)):
        _write(folder / f"{name}.jsonl",
               [_assistant(name, "claude-opus-5-5", f"{day}T09:00:00Z", {"input_tokens": tokens, "output_tokens": 0})])
    assert por.main(["--pred", "2026-12-10"]) == 0
    out = capsys.readouterr().out
    assert "pred 2026-12-10 (2 sej) proti od 2026-12-10 naprej (1 sej)" in out
    assert "vhod" in out and "2.000 ->" in out and "(-50 %)" in out


def test_bad_date_and_no_sessions(project, capsys):
    assert por.main(["--pred", "16.12.2026"]) == 2
    assert por.main([]) == 2
    out = capsys.readouterr().out
    assert "LLLL-MM-DD" in out and "Ni zapisov sej" in out


def test_actions_execution_file(tmp_path):
    data = [{"type": "assistant"}, {"type": "result", "num_turns": 4, "duration_ms": 12000, "total_cost_usd": 0.1234,
                                    "usage": {"input_tokens": 10, "output_tokens": 2000, "cache_read_input_tokens": 500}}]
    path = tmp_path / "exec.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    code, lines = por.actions_report(path, PRICES)
    text = "\n".join(lines)
    assert code == 0 and "4 korakov, 12 s" in text and "0.123 USD" in text and "2.000" in text
    path.write_text(json.dumps([{"type": "assistant"}]), encoding="utf-8")
    assert por.actions_report(path, PRICES)[0] == 2


def test_pricing_file_is_installed_payload():
    sys.path.insert(0, str(ROOT))
    import install
    assert ".claude/varcno/pricing.json" in install.payload()
    assert ".claude/varcno/porocilo.py" in install.payload()


def test_by_model_split_and_flag(project, capsys):
    root, folder = project
    _write(folder / "s.jsonl", [
        _assistant("a", "claude-opus-5-5", "2026-12-01T10:00:00Z", {"input_tokens": 1_000_000, "output_tokens": 0}),
        _assistant("b", "claude-haiku-5-5", "2026-12-01T10:00:01Z", {"input_tokens": 1_000_000, "output_tokens": 0}),
    ])
    session = por.read_session(folder / "s.jsonl", PRICES)
    assert session["po_modelih"]["claude-opus-5-5"]["strosek"] == pytest.approx(4.0)
    assert session["po_modelih"]["claude-haiku-5-5"]["odgovorov"] == 1
    lines = por.by_model_table([session])
    assert lines[2].startswith("opus-5-5") and lines[2].endswith("98 %")
    assert lines[3].startswith("haiku-5-5") and lines[3].endswith("2 %")
    assert por.main(["--po-modelih"]) == 0
    assert "Po modelih" in capsys.readouterr().out
