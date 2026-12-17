"""Install, update or remove varcno in a project, or for the user in ~/.claude.

Usage:
    python install.py namesti  <path> [--da]
    python install.py posodobi <path> [--da]
    python install.py odstrani <path> [--da]
    python install.py namesti --uporabnik [--da]     # ~/.claude, for projects not on GitHub
--da skips the confirmation prompt (for non-interactive runs).
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parent
VERSION = "0.7.3"
MANIFEST = ".claude/varcno/namestitev.json"
SETTINGS = ".claude/settings.json"
OUR_MARK = "/.claude/varcno/"  # every varcno hook command contains this
START, END = "<!-- varcno -->", "<!-- /varcno -->"
BLOCK_RE = re.compile(r"\n?" + re.escape(START) + r".*?" + re.escape(END) + r"\n?", re.S)
PROJECT_VAR_RE = re.compile(r'"\$CLAUDE_PROJECT_DIR(/\.claude/varcno/[^"]+)"')


class InstallError(Exception):
    pass


def home():
    return Path.home()


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read(path):
    return path.read_text(encoding="utf-8") if path.exists() else None


def payload():
    """Map relative path -> content of every file copied into a target."""
    rels = sorted(p.relative_to(SRC).as_posix() for p in (SRC / ".claude" / "skills").glob("*/SKILL.md"))
    rels += sorted(p.relative_to(SRC).as_posix() for p in (SRC / ".claude" / "agents").glob("*.md"))
    rels += sorted(p.relative_to(SRC).as_posix() for p in (SRC / ".claude" / "varcno").iterdir()
                   if p.is_file() and p.suffix in (".py", ".txt", ".json") and p.name != "namestitev.json")
    return {rel: (SRC / rel).read_text(encoding="utf-8") for rel in rels}


def our_hooks(user_level):
    hooks = json.loads((SRC / SETTINGS).read_text(encoding="utf-8"))["hooks"]
    if user_level:  # point at ~/.claude and let the scripts defer to a project install
        text = PROJECT_VAR_RE.sub(r'"$HOME\1" --uporabnik', json.dumps(hooks))
        hooks = json.loads(text)
    return hooks


def strip_hooks(settings):
    """Remove every varcno hook entry, leaving the user's own hooks and keys untouched."""
    hooks = settings.get("hooks")
    if not isinstance(hooks, dict):
        return settings
    for event in list(hooks):
        groups = []
        for group in hooks[event]:
            kept = [h for h in group.get("hooks", []) if OUR_MARK not in h.get("command", "")]
            if kept:
                groups.append({**group, "hooks": kept})
            elif not group.get("hooks"):
                groups.append(group)
        if groups:
            hooks[event] = groups
        else:
            del hooks[event]
    if not hooks:
        del settings["hooks"]
    return settings


def merge_hooks(settings, hooks):
    settings = strip_hooks(settings)
    target = settings.setdefault("hooks", {})
    for event, groups in hooks.items():
        target.setdefault(event, []).extend(groups)
    return settings


def with_block(text, block):
    if BLOCK_RE.search(text):
        return BLOCK_RE.sub(lambda m: ("\n" if m.group(0).startswith("\n") else "") + block, text, count=1)
    if not text:
        return block
    return text + ("" if text.endswith("\n") else "\n") + "\n" + block


def without_block(text):
    return BLOCK_RE.sub("", text, count=1)


def load_settings(path):
    text = read(path)
    if text is None:
        return {}
    try:
        data = json.loads(text)
    except json.JSONDecodeError as err:
        raise InstallError(f"{path} ni veljaven JSON ({err}); nič nisem spremenil.") from None
    if not isinstance(data, dict):
        raise InstallError(f"{path} ni JSON objekt; nič nisem spremenil.")
    return data


def dump_settings(data):
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def load_karta():
    spec = importlib.util.spec_from_file_location("varcno_karta", SRC / ".claude" / "varcno" / "karta.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Target:
    def __init__(self, path=None, user_level=False):
        self.user_level = user_level
        self.base = home() if user_level else Path(path).resolve()
        if not self.base.is_dir():
            raise InstallError(f"Mapa {self.base} ne obstaja.")
        if not user_level and self.base == SRC:
            raise InstallError("To je izvorni repozitorij varcno; namesti v drug projekt.")
        self.claude_md = ".claude/CLAUDE.md" if user_level else "CLAUDE.md"
        self.manifest = json.loads(read(self.base / MANIFEST) or "null")

    def path(self, rel):
        return self.base / rel


def plan_install(target, update):
    """Return (changes, manifest); changes maps rel -> new content (None = delete)."""
    if update and not target.manifest:
        raise InstallError(f"varcno v {target.base} ni nameščen; uporabi ukaz namesti.")
    old = (target.manifest or {}).get("datoteke", {})
    changes, files = {}, payload()

    conflicts = [rel for rel, content in files.items()
                 if rel not in old and (existing := read(target.path(rel))) is not None and existing != content]
    if conflicts:
        raise InstallError("Te datoteke že obstajajo in niso od varcno; nič nisem spremenil:\n  "
                           + "\n  ".join(conflicts))
    for rel, content in files.items():
        if read(target.path(rel)) != content:
            changes[rel] = content
    for rel in old:
        if rel not in files and target.path(rel).exists():
            changes[rel] = None  # dropped from the new version

    settings_path = target.path(SETTINGS)
    settings = merge_hooks(load_settings(settings_path), our_hooks(target.user_level))
    if not settings_path.exists() or load_settings(settings_path) != settings:
        changes[SETTINGS] = dump_settings(settings)

    block = (SRC / "dist" / "CLAUDE-odsek.md").read_text(encoding="utf-8")
    claude_text = read(target.path(target.claude_md))
    new_claude = with_block(claude_text or "", block)
    if new_claude != claude_text:
        changes[target.claude_md] = new_claude

    if not target.user_level:
        karta = load_karta()
        if karta.stored_hash(target.base) != karta.code_hash(target.base, karta.python_files(target.base)):
            changes[karta.KARTA] = karta.build(target.base)

    created = set((target.manifest or {}).get("ustvarjeno", []))
    created |= {rel for rel in list(changes) + [MANIFEST] if not target.path(rel).exists()}
    dirs = set((target.manifest or {}).get("mape", []))
    for rel in list(changes) + [MANIFEST]:
        parent = target.path(rel).parent
        while parent != target.base and not parent.exists():
            dirs.add(parent.relative_to(target.base).as_posix())
            parent = parent.parent
    manifest = {"verzija": VERSION, "raven": "uporabnik" if target.user_level else "projekt",
                "datoteke": {rel: sha(c) for rel, c in files.items()},
                "ustvarjeno": sorted(created), "mape": sorted(dirs)}
    return changes, manifest


def plan_remove(target):
    if not target.manifest:
        raise InstallError(f"varcno v {target.base} ni nameščen (ni {MANIFEST}).")
    changes, kept = {}, []
    for rel, digest in target.manifest.get("datoteke", {}).items():
        content = read(target.path(rel))
        if content is None:
            continue
        if sha(content) == digest:
            changes[rel] = None
        else:
            kept.append(rel)
    created = set(target.manifest.get("ustvarjeno", []))

    settings_path = target.path(SETTINGS)
    if settings_path.exists():
        settings = strip_hooks(load_settings(settings_path))
        if not settings and SETTINGS in created:
            changes[SETTINGS] = None
        elif settings != load_settings(settings_path):
            changes[SETTINGS] = dump_settings(settings)

    claude_text = read(target.path(target.claude_md))
    if claude_text is not None and BLOCK_RE.search(claude_text):
        rest = without_block(claude_text)
        changes[target.claude_md] = None if not rest.strip() and target.claude_md in created else rest

    if not target.user_level and target.path("KARTA.md").exists():
        changes["KARTA.md"] = None
    changes[MANIFEST] = None
    return changes, kept


def describe(target, changes):
    lines = []
    for rel, content in sorted(changes.items()):
        if content is None:
            verb = "zbriši   "
        elif target.path(rel).exists():
            verb = "posodobi "
        else:
            verb = "ustvari  "
        note = {SETTINGS: " (hooki varcno; tvoje nastavitve ostanejo)",
                target.claude_md: " (odsek <!-- varcno -->)"}.get(rel, "")
        lines.append(f"  {verb}{rel}{note}")
    return lines


def write_atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".varcno-tmp")
    tmp.write_text(content, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def apply(target, changes, manifest=None, dirs=()):
    for rel, content in changes.items():
        path = target.path(rel)
        if content is None:
            if path.exists():
                path.unlink()
        else:
            write_atomic(path, content)
    if manifest is not None:
        write_atomic(target.path(MANIFEST), json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    for rel in sorted(dirs, key=len, reverse=True):  # deepest first; only empty dirs we created
        path = target.path(rel)
        if path.is_dir() and not any(path.iterdir()):
            path.rmdir()


def confirm(auto_yes):
    if auto_yes:
        return True
    if not sys.stdin.isatty():
        print("Ni potrditve (zaženi z --da, če naj nadaljujem brez vprašanja).")
        return False
    try:
        return input("Nadaljujem? [d/N] ").strip().lower() in ("d", "da", "y", "yes")
    except EOFError:
        return False


def run(command, path=None, user_level=False, auto_yes=False):
    """Execute a command; return exit code. Output is in Slovenian."""
    target = Target(path, user_level)
    where = "~/.claude (uporabnik)" if user_level else str(target.base)
    if command == "odstrani":
        changes, kept = plan_remove(target)
        print(f"Odstranitev varcno iz {where}:")
        print("\n".join(describe(target, changes)))
        for rel in kept:
            print(f"  OHRANIM  {rel} (spremenjena po namestitvi)")
        if not confirm(auto_yes):
            return 1
        apply(target, changes, dirs=target.manifest.get("mape", []))
        print("Odstranjeno.")
        return 0

    changes, manifest = plan_install(target, update=command == "posodobi")
    if not changes and target.manifest and target.manifest.get("verzija") == VERSION:
        print(f"varcno {VERSION} je v {where} že nameščen in ažuren. Ni sprememb.")
        return 0
    print(f"{'Posodobitev' if command == 'posodobi' else 'Namestitev'} varcno {VERSION} v {where}:")
    print("\n".join(describe(target, changes)) or "  (samo zapis verzije)")
    if not confirm(auto_yes):
        return 1
    apply(target, changes, manifest)
    print("Končano." + ("" if user_level else " Spremembe commitaj v repozitorij."))
    return 0


def main(argv):
    parser = argparse.ArgumentParser(prog="install.py", description="Namestitev orodja varcno.")
    parser.add_argument("ukaz", choices=["namesti", "posodobi", "odstrani"])
    parser.add_argument("pot", nargs="?", help="pot do repozitorija")
    parser.add_argument("--uporabnik", action="store_true", help="namesti v ~/.claude")
    parser.add_argument("--da", action="store_true", help="brez vprašanja za potrditev")
    args = parser.parse_args(argv)
    if bool(args.pot) == args.uporabnik:
        parser.error("podaj pot do repozitorija ALI --uporabnik")
    try:
        return run(args.ukaz, args.pot, args.uporabnik, args.da)
    except InstallError as err:
        print(f"Napaka: {err}")
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
