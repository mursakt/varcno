"""Generate every rule output from src/pravila.md (the single source of truth).

Usage:
    python gen.py            # write outputs
    python gen.py --preveri  # exit 1 if outputs are out of date
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "src" / "pravila.md"
REQUIRED_META = ("name", "description", "opomnik")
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


def render_skill(meta, sections, target):
    out = ["---", f"name: {meta['name']}", f"description: {meta['description']}", "---",
           GENERATED_NOTE, "", "# Varčno delo"]
    for title, targets, lines in sections:
        if target in targets:
            out += ["", f"## {title}"] + [_strip_core(l) for l in _body(lines)]
    return "\n".join(out) + "\n"


def render_claude_md(meta, sections):
    core = [_strip_core(l) for _, targets, lines in sections if "koda" in targets
            for l in lines if CORE_RE.match(l)]
    body = ["## Varčno delo",
            f"Podrobna pravila: skill `{meta['name']}` (.claude/skills/{meta['name']}/SKILL.md)."] + core
    if len(body) > MAX_CLAUDE_MD_LINES:
        raise ValueError(f"odsek za CLAUDE.md ima {len(body)} vrstic (največ {MAX_CLAUDE_MD_LINES})")
    return "\n".join([START_MARK] + body + [END_MARK]) + "\n"


def outputs(text):
    """Map output path (relative to ROOT) to its generated content."""
    meta, sections = parse(text)
    return {
        f".claude/skills/{meta['name']}/SKILL.md": render_skill(meta, sections, "koda"),
        "dist/CLAUDE-odsek.md": render_claude_md(meta, sections),
        ".claude/varcno/opomnik.txt": meta["opomnik"] + "\n",
    }


def stale(root=ROOT):
    """Return relative paths whose content differs from what gen.py would write."""
    result = []
    for rel, content in outputs((root / "src" / "pravila.md").read_text(encoding="utf-8")).items():
        path = root / rel
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            result.append(rel)
    return result


def write(root=ROOT):
    written = []
    for rel, content in outputs((root / "src" / "pravila.md").read_text(encoding="utf-8")).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text(encoding="utf-8") != content:
            path.write_text(content, encoding="utf-8", newline="\n")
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
