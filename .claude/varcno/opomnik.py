"""UserPromptSubmit hook: print the one-line varcno reminder (added to Claude's context)."""
import os
import sys
from pathlib import Path

# --uporabnik: installed in ~/.claude; stay quiet when the project has its own copy.
if "--uporabnik" in sys.argv:
    project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    if (project / ".claude" / "varcno" / "opomnik.py").exists():
        sys.exit(0)
try:
    line = (Path(__file__).resolve().parent / "opomnik.txt").read_text(encoding="utf-8").strip()
except OSError:
    sys.exit(0)  # never block the prompt
if line:
    sys.stdout.buffer.write((line + "\n").encode("utf-8"))
