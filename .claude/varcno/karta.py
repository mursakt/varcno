"""Build KARTA.md: a compact map of every .py file (docstring, classes, functions, internal imports).

Usage:
    python .claude/varcno/karta.py                 # rebuild and print size estimate
    python .claude/varcno/karta.py --ce-zastarela  # SessionStart hook: rebuild only if code changed, silent otherwise
    --uporabnik                                    # from ~/.claude: only refresh an existing KARTA.md,
                                                   # and leave projects with their own varcno alone
    --koren PATH                                   # project root (default: $CLAUDE_PROJECT_DIR or cwd)
"""
import ast
import hashlib
import os
import re
import sys
from pathlib import Path

KARTA = "KARTA.md"
SKIP_DIRS = {"__pycache__", "node_modules", "venv", "env", "site-packages", "build", "dist"}
MAX_SIGNATURE = 100
HASH_RE = re.compile(r"<!-- varcno-karta hash=([0-9a-f]+) -->")


def python_files(root):
    """Sorted relative POSIX paths of .py files, skipping hidden and environment/build folders."""
    found = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in SKIP_DIRS]
        for name in files:
            if name.endswith(".py"):
                found.append(Path(folder, name).relative_to(root).as_posix())
    return sorted(found)


def code_hash(root, files):
    """One hash over all file paths and contents; changes whenever any .py file changes."""
    digest = hashlib.sha256()
    for rel in files:
        digest.update(rel.encode("utf-8") + b"\0")
        digest.update(hashlib.sha256((Path(root) / rel).read_bytes()).digest())
    return digest.hexdigest()[:16]


def module_names(files):
    """Every dotted name under which a repo file could be imported (covers src/ layouts)."""
    names = set()
    for rel in files:
        parts = rel[:-3].split("/")
        if parts[-1] == "__init__":
            parts = parts[:-1]
        for i in range(len(parts)):
            names.add(".".join(parts[i:]))
    return names


def _is_internal(name, internal):
    parts = name.split(".")
    return any(".".join(parts[:i]) in internal for i in range(1, len(parts) + 1))


def _signature(node):
    prefix = "async " if isinstance(node, ast.AsyncFunctionDef) else ""
    ret = f" -> {ast.unparse(node.returns)}" if node.returns else ""
    sig = f"{prefix}{node.name}({ast.unparse(node.args)}){ret}"
    return sig if len(sig) <= MAX_SIGNATURE else sig[:MAX_SIGNATURE - 1] + "…"


def is_test_file(rel):
    name = rel.rsplit("/", 1)[-1]
    return rel.startswith("tests/") or "/tests/" in rel or name.startswith("test_") or name.endswith("_test.py")


def _count_tests(tree):
    return sum(1 for n in ast.walk(tree)
               if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name.startswith("test"))


def describe(source, internal, test=False):
    """Return markdown lines describing one module's source; test files only get a test count."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError) as err:
        return [f"(ni mogoče razčleniti: {err.__class__.__name__})"]
    lines = []
    doc = ast.get_docstring(tree)
    if doc:
        lines.append(doc.strip().splitlines()[0])
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            name = "." * node.level + (node.module or "")
            if node.level or _is_internal(name, internal):
                imports.add(name)
        elif isinstance(node, ast.Import):
            imports.update(a.name for a in node.names if _is_internal(a.name, internal))
    if imports:
        lines.append("uvozi: " + ", ".join(sorted(imports)))
    if test:
        return lines + [f"testov: {_count_tests(tree)}"]
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            lines.append(f"- L{node.lineno} {_signature(node)}")
        elif isinstance(node, ast.ClassDef):
            bases = ", ".join(ast.unparse(b) for b in node.bases)
            lines.append(f"- L{node.lineno} class {node.name}" + (f"({bases})" if bases else ""))
            lines += [f"  - L{n.lineno} {_signature(n)}" for n in node.body
                      if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    return lines


def build(root, files=None):
    """Return the full KARTA.md text for the project at root."""
    files = python_files(root) if files is None else files
    internal = module_names(files)
    out = ["# KARTA – zemljevid kode",
           f"<!-- varcno-karta hash={code_hash(root, files)} -->",
           "Ustvarjeno s python .claude/varcno/karta.py; Lnn = vrstica (Read offset)."]
    for rel in files:
        out += ["", f"## {rel}"] + describe((Path(root) / rel).read_bytes(), internal, is_test_file(rel))
    return "\n".join(out) + "\n"


def stored_hash(root):
    path = Path(root) / KARTA
    if not path.exists():
        return None
    with open(path, encoding="utf-8", errors="replace") as f:
        match = HASH_RE.search(f.read(500))
    return match.group(1) if match else None


def write(root, text):
    """Write KARTA.md atomically so an interrupted run never leaves a half file."""
    path = Path(root) / KARTA
    tmp = path.with_name(KARTA + ".tmp")
    tmp.write_text(text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)


def tokens(chars):
    return chars // 4


def size_report(root, files, karta_text):
    code_chars = sum(len((Path(root) / f).read_text(encoding="utf-8", errors="replace")) for f in files)
    k, c = tokens(len(karta_text)), tokens(code_chars)
    share = f"{100 * k / c:.0f} %" if c else "-"
    return f"KARTA.md: ~{k} tokenov; vsa koda ({len(files)} datotek): ~{c} tokenov; karta = {share} kode."


def refresh_if_stale(root):
    """Rebuild only when the code hash differs. Return a message or None if nothing changed."""
    files = python_files(root)
    if stored_hash(root) == code_hash(root, files):
        return None
    write(root, build(root, files))
    return f"KARTA.md posodobljena ({len(files)} datotek)."


def _out(text):
    sys.stdout.buffer.write((text + "\n").encode("utf-8"))


def main(argv):
    root = Path(argv[argv.index("--koren") + 1]) if "--koren" in argv else \
        Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    if "--uporabnik" in argv and ((root / ".claude" / "varcno" / "karta.py").exists()
                                  or not (root / KARTA).exists()):
        return 0
    if "--ce-zastarela" in argv:
        try:
            message = refresh_if_stale(root)
        except Exception as err:  # a hook must never break session start
            message = f"KARTA.md ni bila posodobljena: {err}"
        if message:
            _out(message)
        return 0
    files = python_files(root)
    text = build(root, files)
    write(root, text)
    _out(size_report(root, files, text))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
