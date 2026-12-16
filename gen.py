"""Generate every rule output from src/pravila.md (the single source of truth).

Usage:
    python gen.py            # write outputs
    python gen.py --preveri  # exit 1 if outputs are out of date
"""
import io
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "src" / "pravila.md"
REQUIRED_META = ("name", "description", "opis-klepet", "opomnik")
MAX_CHAT_DESCRIPTION = 200  # claude.ai limit
NAME_RE = re.compile(r"^[a-z0-9-]{1,64}$")
MAX_CLAUDE_MD_LINES = 15
START_MARK = "<!-- varcno -->"
END_MARK = "<!-- /varcno -->"
GENERATED_NOTE = "<!-- Ustvarjeno iz src/pravila.md (python gen.py). Ne urejaj ročno. -->"

HEADING_RE = re.compile(r"^## (.+?)\s*\{([^}]*)\}\s*$")
CORE_RE = re.compile(r"^(\s*- )! ")


def parse(text):
    """Return (meta, sections); each section is (title, targets, lines)."""
    lines = text.splitlines()
    meta = {}
    if not lines or lines[0].strip() != "---":
        raise ValueError("pravila.md mora začeti z blokom '---'")
    try:
        end = lines.index("---", 1)
    except ValueError:
        raise ValueError("blok '---' v pravila.md ni zaprt") from None
    for line in lines[1:end]:
        key, sep, value = line.partition(":")
        if sep:
            meta[key.strip()] = value.strip()
    missing = [k for k in REQUIRED_META if not meta.get(k)]
    if missing:
        raise ValueError(f"manjkajo polja v glavi: {', '.join(missing)}")

    sections = []
    for line in lines[end + 1:]:
        match = HEADING_RE.match(line)
        if match:
            targets = {t.strip() for t in match.group(2).split(",") if t.strip()}
            sections.append((match.group(1), targets, []))
        elif line.startswith("## "):
            raise ValueError(f"naslovu manjkajo cilji {{...}}: {line}")
        elif sections:
            sections[-1][2].append(line)
    if not sections:
        raise ValueError("pravila.md nima nobenega odseka")
    return meta, sections


def _strip_core(line):
    return CORE_RE.sub(r"\1", line)


def _body(lines):
    """Drop leading/trailing blank lines."""
    while lines and not lines[0].strip():
        lines = lines[1:]
    while lines and not lines[-1].strip():
        lines = lines[:-1]
    return lines


def render_skill(meta, sections, target, description=None):
    out = ["---", f"name: {meta['name']}", f"description: {description or meta['description']}", "---",
           GENERATED_NOTE, "", "# Varčno delo"]
    for title, targets, lines in sections:
        if target in targets:
            out += ["", f"## {title}"] + [_strip_core(l) for l in _body(lines)]
    return "\n".join(out) + "\n"


def _core(sections, target):
    return [_strip_core(l) for _, targets, lines in sections if target in targets
            for l in lines if CORE_RE.match(l)]


def render_claude_md(meta, sections):
    body = ["## Varčno delo",
            f"Podrobna pravila: skill `{meta['name']}` (.claude/skills/{meta['name']}/SKILL.md)."]
    body += _core(sections, "koda")
    if len(body) > MAX_CLAUDE_MD_LINES:
        raise ValueError(f"odsek za CLAUDE.md ima {len(body)} vrstic (največ {MAX_CLAUDE_MD_LINES})")
    return "\n".join([START_MARK] + body + [END_MARK]) + "\n"


def render_preferences(sections):
    """Plain text for claude.ai personal preferences: core chat rules, always applied."""
    return "\n".join(l[2:] for l in _core(sections, "klepet")) + "\n"


def zip_skill(folder, skill_md):
    """Deterministic ZIP (fixed timestamp) with the skill folder at its root, as claude.ai requires."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        info = zipfile.ZipInfo(f"{folder}/SKILL.md", date_time=(1980, 1, 1, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        archive.writestr(info, skill_md.encode("utf-8"))
    return buffer.getvalue()


def outputs(text):
    """Map output path (relative to ROOT) to its generated content (str or bytes)."""
    meta, sections = parse(text)
    name, chat_desc = meta["name"], meta["opis-klepet"]
    if not NAME_RE.match(name):
        raise ValueError(f"ime '{name}' sme imeti samo male črke, številke in '-' (največ 64 znakov)")
    if len(chat_desc) > MAX_CHAT_DESCRIPTION:
        raise ValueError(f"opis-klepet ima {len(chat_desc)} znakov (claude.ai dovoli največ {MAX_CHAT_DESCRIPTION})")
    chat_skill = render_skill(meta, sections, "klepet", chat_desc)
    return {
        f".claude/skills/{name}/SKILL.md": render_skill(meta, sections, "koda"),
        "dist/CLAUDE-odsek.md": render_claude_md(meta, sections),
        ".claude/varcno/opomnik.txt": meta["opomnik"] + "\n",
        f"dist/claude-ai/{name}/SKILL.md": chat_skill,
        f"dist/claude-ai/{name}.zip": zip_skill(name, chat_skill),
        "dist/claude-ai/nastavitve.txt": render_preferences(sections),
    }


def _bytes(content):
    return content if isinstance(content, bytes) else content.encode("utf-8")


def stale(root=ROOT):
    """Return relative paths whose content differs from what gen.py would write."""
    result = []
    for rel, content in outputs((root / "src" / "pravila.md").read_text(encoding="utf-8")).items():
        path = root / rel
        if not path.exists() or path.read_bytes() != _bytes(content):
            result.append(rel)
    return result


def write(root=ROOT):
    written = []
    for rel, content in outputs((root / "src" / "pravila.md").read_text(encoding="utf-8")).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_bytes() != _bytes(content):
            path.write_bytes(_bytes(content))
            written.append(rel)
    return written


def main(argv):
    try:
        if "--preveri" in argv:
            old = stale()
            if old:
                print("Zastarelo (zaženi: python gen.py):", *old, sep="\n  ")
                return 1
            print("Vse ustvarjene datoteke so ažurne.")
            return 0
        written = write()
        print("Posodobljeno:" if written else "Ni sprememb.", *written, sep="\n  ")
        return 0
    except ValueError as err:
        print(f"Napaka v src/pravila.md: {err}")
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
