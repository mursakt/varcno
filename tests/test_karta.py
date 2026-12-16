import importlib.util
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / ".claude" / "varcno" / "karta.py"
_spec = importlib.util.spec_from_file_location("karta", SCRIPT)
karta = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(karta)


def _make(root, files):
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


PKG = {
    "pkg/__init__.py": "",
    "pkg/core.py": '"""Core logic.\n\nMore text."""\nimport os\nimport pkg.util\nfrom . import util\n'
                   "from pkg.util import helper\n\n\nclass Engine(Base):\n    def run(self, x: int = 1) -> str:\n"
                   "        def inner():\n            pass\n        return ''\n\n    async def stop(self):\n        pass\n\n\n"
                   "def main(argv, *, verbose=False):\n    pass\n",
    "pkg/util.py": "def helper():\n    pass\n",
    "broken.py": "def oops(:\n",
    ".hidden/x.py": "def h(): pass\n",
    "venv/lib.py": "def v(): pass\n",
    "notes.txt": "not python",
}


def test_python_files_skips_hidden_and_env_dirs(tmp_path):
    _make(tmp_path, PKG)
    assert karta.python_files(tmp_path) == ["broken.py", "pkg/__init__.py", "pkg/core.py", "pkg/util.py"]


def test_describe_lists_docstring_classes_functions_and_internal_imports(tmp_path):
    _make(tmp_path, PKG)
    text = karta.build(tmp_path)
    core = text.split("## pkg/core.py\n")[1].split("\n## ")[0].splitlines()
    assert core[0] == "Core logic."
    assert core[1] == "uvozi: ., pkg.util"  # 'os' is external and left out
    assert "- L10 class Engine(Base)" in core
    assert "  - L11 run(self, x: int=1) -> str" in core
    assert "  - L16 async stop(self)" in core
    assert "- L20 main(argv, *, verbose=False)" in core
    assert not any("inner" in l for l in core)  # nested functions are not listed


def test_broken_file_is_reported_not_fatal(tmp_path):
    _make(tmp_path, PKG)
    assert "## broken.py\n(ni mogoče razčleniti: SyntaxError)" in karta.build(tmp_path)


def test_internal_detection_handles_src_layout():
    names = karta.module_names(["src/app/models.py", "src/app/__init__.py"])
    assert karta._is_internal("app.models", names)
    assert karta._is_internal("app.models.User", names)
    assert not karta._is_internal("json", names)


def test_refresh_only_when_code_changes(tmp_path):
    _make(tmp_path, PKG)
    assert karta.refresh_if_stale(tmp_path) == "KARTA.md posodobljena (4 datotek)."
    first = (tmp_path / "KARTA.md").read_text(encoding="utf-8")
    assert karta.refresh_if_stale(tmp_path) is None
    (tmp_path / "pkg" / "util.py").write_text("def helper2():\n    pass\n", encoding="utf-8")
    assert karta.refresh_if_stale(tmp_path) is not None
    assert (tmp_path / "KARTA.md").read_text(encoding="utf-8") != first
    assert not (tmp_path / "KARTA.md.tmp").exists()


def test_hook_mode_is_silent_when_fresh_and_never_fails(tmp_path):
    _make(tmp_path, PKG)
    run = lambda: subprocess.run([sys.executable, str(SCRIPT), "--ce-zastarela", "--koren", str(tmp_path)],
                                 capture_output=True)
    first = run()
    assert first.returncode == 0 and b"posodobljena" in first.stdout
    second = run()
    assert second.returncode == 0 and second.stdout == b"" and second.stderr == b""
    missing = subprocess.run([sys.executable, str(SCRIPT), "--ce-zastarela", "--koren", str(tmp_path / "nope")],
                             capture_output=True)
    assert missing.returncode == 0


def test_size_report_uses_chars_div_4(tmp_path):
    _make(tmp_path, {"a.py": "x" * 400})
    assert karta.size_report(tmp_path, ["a.py"], "y" * 40) == \
        "KARTA.md: ~10 tokenov; vsa koda (1 datotek): ~100 tokenov; karta = 10 % kode."


def test_hook_check_is_fast(tmp_path):
    files = {f"m{i}/mod{j}.py": f'"""Module {j}."""\n' + "def f(a, b):\n    return a + b\n" * 50
             for i in range(10) for j in range(20)}
    _make(tmp_path, files)
    karta.refresh_if_stale(tmp_path)
    start = time.perf_counter()
    assert karta.refresh_if_stale(tmp_path) is None
    assert time.perf_counter() - start < 2


def test_settings_has_session_start_hook():
    import json
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    command = settings["hooks"]["SessionStart"][0]["hooks"][0]["command"]
    assert "$CLAUDE_PROJECT_DIR/.claude/varcno/karta.py\" --ce-zastarela" in command


def test_test_files_only_get_a_count_and_long_signatures_are_cut(tmp_path):
    long_args = ", ".join(f"argument_{i}: int" for i in range(20))
    _make(tmp_path, {"tests/test_a.py": "import app\n\ndef test_one():\n    pass\n\nclass TestX:\n"
                                        "    def test_two(self):\n        pass\n",
                     "app.py": f"def big({long_args}):\n    pass\n"})
    text = karta.build(tmp_path)
    assert "## tests/test_a.py\nuvozi: app\ntestov: 2\n" in text
    big = next(l for l in text.splitlines() if "big(" in l)
    assert big.endswith("…") and len(big) <= len("- L1 ") + karta.MAX_SIGNATURE
