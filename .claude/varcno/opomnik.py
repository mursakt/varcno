"""UserPromptSubmit hook: print the one-line varcno reminder (added to Claude's context)."""
import sys
from pathlib import Path

try:
    line = (Path(__file__).resolve().parent / "opomnik.txt").read_text(encoding="utf-8").strip()
except OSError:
    sys.exit(0)  # never block the prompt
if line:
    sys.stdout.buffer.write((line + "\n").encode("utf-8"))
