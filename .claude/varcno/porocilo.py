"""Token and cost report from local Claude Code transcripts (JSONL) or a claude-code-action execution file.

Usage:
    python .claude/varcno/porocilo.py                    # sessions of this project
    python .claude/varcno/porocilo.py --vse              # sessions of all projects
    python .claude/varcno/porocilo.py --pred 2026-12-20  # average per session before vs. from that date
    python .claude/varcno/porocilo.py --zadnjih 50       # how many sessions to list (default 20)
    python .claude/varcno/porocilo.py --po-modelih       # tokens and cost per model (Haiku/Sonnet/Opus split)
    python .claude/varcno/porocilo.py --actions FILE     # claude-code-action execution_file (JSON)
"""
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from preveri_iskalca import project_dir, projects_dir  # noqa: E402

FIELDS = ("input", "output", "cache_write_5m", "cache_write_1h", "cache_read")
LABELS = {"input": "vhod", "output": "izhod", "cache_write_5m": "zapis 5m",
          "cache_write_1h": "zapis 1h", "cache_read": "branje pp"}


def load_pricing(path=HERE / "pricing.json"):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    mult, prices = data["mnozilniki"], {}
    for model, p in data["modeli"].items():
        prices[model] = {"input": p["input"], "output": p["output"],
                         **{k: p.get(k, p["input"] * mult[k]) for k in ("cache_write_5m", "cache_write_1h", "cache_read")}}
    return prices


def price_for(model, prices):
    """Longest pricing key that prefixes the model id (handles suffixes like dates or [1m])."""
    matches = [k for k in prices if model.startswith(k)]
    return prices[max(matches, key=len)] if matches else None


def usage_tokens(usage):
    """Split an API usage object into the five billed token kinds."""
    created = usage.get("cache_creation_input_tokens") or 0
    split = usage.get("cache_creation") or {}
    one_hour = split.get("ephemeral_1h_input_tokens") or 0
    five_min = split.get("ephemeral_5m_input_tokens")
    return {"input": usage.get("input_tokens") or 0, "output": usage.get("output_tokens") or 0,
            "cache_write_5m": created - one_hour if five_min is None else five_min,
            "cache_write_1h": one_hour, "cache_read": usage.get("cache_read_input_tokens") or 0}


def cost(tokens, price):
    return sum(tokens[f] * price[f] for f in FIELDS) / 1_000_000


def _entries(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(entry, dict):
                yield entry


def session_files(main_file):
    """The session transcript plus its subagent transcripts, if stored separately."""
    return [main_file] + sorted(main_file.with_suffix("").glob("subagents/*.jsonl"))


def read_session(main_file, prices):
    """Return a dict with start time, models, token totals, cost and unknown models."""
    messages, start = {}, None
    for path in session_files(main_file):
        for entry in _entries(path):
            stamp = entry.get("timestamp")
            if stamp and (start is None or stamp < start):
                start = stamp
            msg = entry.get("message") or {}
            if entry.get("type") != "assistant" or not isinstance(msg.get("usage"), dict):
                continue
            model = msg.get("model") or "?"
            if model.startswith("<"):
                continue  # synthetic messages carry no real usage
            # One API response is logged once per content block; keep the last (final) copy.
            key = msg.get("id") or entry.get("requestId") or (path.name, entry.get("uuid"))
            messages[key] = (model, usage_tokens(msg["usage"]))
    totals, total_cost, models, unknown, by_model = dict.fromkeys(FIELDS, 0), 0.0, set(), set(), {}
    for model, tokens in messages.values():
        models.add(model)
        entry = by_model.setdefault(model, {"odgovorov": 0, "tokeni": dict.fromkeys(FIELDS, 0), "strosek": 0.0})
        entry["odgovorov"] += 1
        for f in FIELDS:
            totals[f] += tokens[f]
            entry["tokeni"][f] += tokens[f]
        price = price_for(model, prices)
        if price:
            total_cost += cost(tokens, price)
            entry["strosek"] += cost(tokens, price)
        else:
            unknown.add(model)
    return {"id": main_file.stem, "projekt": main_file.parent.name, "zacetek": start or "",
            "modeli": sorted(models), "tokeni": totals, "strosek": total_cost, "neznani": sorted(unknown),
            "odgovorov": len(messages), "po_modelih": by_model}


def find_sessions(root, all_projects):
    folders = sorted(p for p in projects_dir().iterdir() if p.is_dir()) if all_projects else [project_dir(root)]
    return [f for folder in folders if folder.is_dir() for f in folder.glob("*.jsonl")]


def fmt(n):
    return f"{n:,}".replace(",", ".")


def table(sessions):
    head = f"{'začetek':16} {'seja':8} {'odg.':>5} " + " ".join(f"{LABELS[f]:>11}" for f in FIELDS) + f" {'USD':>8}  modeli"
    lines = [head, "-" * len(head)]
    for s in sessions:
        lines.append(f"{s['zacetek'][:16].replace('T', ' '):16} {s['id'][:8]:8} {s['odgovorov']:>5} "
                     + " ".join(f"{fmt(s['tokeni'][f]):>11}" for f in FIELDS)
                     + f" {s['strosek']:>8.3f}  {', '.join(m.replace('claude-', '') for m in s['modeli'])}")
    return lines


def by_model_table(sessions):
    """Totals per model over the given sessions: where the tokens and the cost actually went."""
    total = {}
    for s in sessions:
        for model, e in s["po_modelih"].items():
            agg = total.setdefault(model, {"odgovorov": 0, "tokeni": dict.fromkeys(FIELDS, 0), "strosek": 0.0})
            agg["odgovorov"] += e["odgovorov"]
            agg["strosek"] += e["strosek"]
            for f in FIELDS:
                agg["tokeni"][f] += e["tokeni"][f]
    if not total:
        return []
    head = f"{'model':22} {'odg.':>5} " + " ".join(f"{LABELS[f]:>11}" for f in FIELDS) + f" {'USD':>8} {'delež':>6}"
    lines, all_cost = [head, "-" * len(head)], sum(e["strosek"] for e in total.values())
    for model, e in sorted(total.items(), key=lambda kv: -kv[1]["strosek"]):
        share = f"{100 * e['strosek'] / all_cost:.0f} %" if all_cost else "-"
        lines.append(f"{model.replace('claude-', ''):22} {e['odgovorov']:>5} "
                     + " ".join(f"{fmt(e['tokeni'][f]):>11}" for f in FIELDS) + f" {e['strosek']:>8.3f} {share:>6}")
    return lines


def average(sessions):
    n = len(sessions) or 1
    avg = {f: sum(s["tokeni"][f] for s in sessions) / n for f in FIELDS}
    avg["strosek"] = sum(s["strosek"] for s in sessions) / n
    return avg


def compare(sessions, cutoff):
    before = [s for s in sessions if s["zacetek"][:10] < cutoff]
    after = [s for s in sessions if s["zacetek"][:10] >= cutoff]
    lines = [f"Povprečje na sejo: pred {cutoff} ({len(before)} sej) proti od {cutoff} naprej ({len(after)} sej)"]
    if not before or not after:
        return lines + ["Za primerjavo potrebujem vsaj eno sejo na vsaki strani datuma."]
    a, b = average(before), average(after)
    for key in FIELDS + ("strosek",):
        label = "strošek USD" if key == "strosek" else LABELS[key]
        old, new = a[key], b[key]
        change = f"{100 * (new - old) / old:+.0f} %" if old else "-"
        shown = (f"{old:.3f}", f"{new:.3f}") if key == "strosek" else (fmt(round(old)), fmt(round(new)))
        lines.append(f"  {label:12} {shown[0]:>12} -> {shown[1]:>12}  ({change})")
    return lines


def actions_report(path, prices):
    """Read a claude-code-action execution_file: a JSON list (or JSONL) of Agent SDK messages."""
    text = Path(path).read_text(encoding="utf-8")
    try:
        data = json.loads(text)
        items = data if isinstance(data, list) else [data]
    except json.JSONDecodeError:
        items = [json.loads(l) for l in text.splitlines() if l.strip().startswith("{")]
    results = [i for i in items if isinstance(i, dict) and i.get("type") == "result"]
    if not results:
        return 2, ["V datoteki ni zapisa 'result' – to ni execution_file iz claude-code-action."]
    lines = []
    for r in results:
        tokens = usage_tokens(r.get("usage") or {})
        reported = r.get("total_cost_usd")
        lines.append(f"Zagon: {r.get('num_turns', '?')} korakov, {round((r.get('duration_ms') or 0) / 1000)} s")
        lines += [f"  {LABELS[f]:10} {fmt(tokens[f]):>12}" for f in FIELDS]
        lines.append(f"  strošek po izpisu akcije: {reported:.3f} USD (vključuje subagente)" if reported is not None
                     else "  akcija ni izpisala stroška (total_cost_usd)")
        lines.append("  opomba: tokeni zgoraj ne vključujejo subagentov (tako jih poroča Agent SDK)")
    return 0, lines


def main(argv):
    def arg(name, default=None):
        return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else default

    prices = load_pricing()
    if "--actions" in argv:
        code, lines = actions_report(arg("--actions"), prices)
    else:
        import os
        root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
        cutoff = arg("--pred")
        if cutoff:
            try:
                date.fromisoformat(cutoff)
            except ValueError:
                print(f"Napačen datum '{cutoff}', uporabi obliko LLLL-MM-DD.")
                return 2
        files = find_sessions(root, "--vse" in argv) if projects_dir().is_dir() else []
        sessions = sorted((read_session(f, prices) for f in files), key=lambda s: s["zacetek"])
        sessions = [s for s in sessions if s["odgovorov"]]
        if not sessions:
            print(f"Ni zapisov sej (iskal sem v {projects_dir()}).")
            return 2
        lines = table(sessions[-int(arg("--zadnjih", 20)):])
        unknown = sorted({m for s in sessions for m in s["neznani"]})
        if unknown:
            lines.append(f"POZOR: ni cene za {', '.join(unknown)} – dodaj jih v pricing.json (strošek je prenizek).")
        if "--po-modelih" in argv:
            lines += ["", "Po modelih (vse prikazane seje):"] + by_model_table(sessions[-int(arg("--zadnjih", 20)):])
        if cutoff:
            lines += [""] + compare(sessions, cutoff)
        code = 0
    sys.stdout.buffer.write(("\n".join(lines) + "\n").encode("utf-8"))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
