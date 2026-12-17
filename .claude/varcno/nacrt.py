"""Project plan in NACRT.md: phases -> tasks, each with difficulty, model routing and state.

Run from the project root (or pass --koren PATH):
    python .claude/varcno/nacrt.py preveri          # validate the plan
    python .claude/varcno/nacrt.py stanje           # progress and planned model split
    python .claude/varcno/nacrt.py naslednje        # next open task with its executor and prompt
    python .claude/varcno/nacrt.py zacni ID         # mark task in progress
    python .claude/varcno/nacrt.py konec ID         # mark task done
    python .claude/varcno/nacrt.py neuspeh ID       # count a failed attempt (escalates the model)
"""
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

PLAN = "NACRT.md"
LADDER = ("haiku", "sonnet", "opus")  # cheapest to most capable
DEFAULT_MODEL = {"lahka": "haiku", "srednja": "sonnet", "tezka": "opus"}
STATES = ("odprto", "v-teku", "koncano", "zataknjeno")
REQUIRED = ("tezavnost", "cilj", "datoteke", "preveritev")
OPTIONAL = ("model", "kriticno", "obseg", "stanje", "poskusi")
SHOWN = {"odprto": "odprto", "v-teku": "v teku", "koncano": "končano", "zataknjeno": "ZATAKNJENO"}
PHASE_RE = re.compile(r"^## Faza (\d+):\s*(.+?)\s*$")
TASK_RE = re.compile(r"^### (\d+)\.(\d+)\s+(.+?)\s*$")
FIELD_RE = re.compile(r"^- ([a-z]+):\s*(.*?)\s*$")


@dataclass
class Task:
    id: str
    faza: int
    naslov: str
    start: int  # heading line index
    end: int  # first line after the task block
    polja: dict = field(default_factory=dict)

    def get(self, key, default=""):
        return self.polja.get(key, default)


@dataclass
class Plan:
    title: str = ""
    phases: list = field(default_factory=list)  # [(number, title)]
    tasks: list = field(default_factory=list)
    napake: list = field(default_factory=list)  # structural problems found while parsing

    def find(self, task_id):
        return next((t for t in self.tasks if t.id == task_id), None)


def parse(text):
    plan, lines = Plan(), text.split("\n")
    phase, cur = None, None

    def close(index):
        nonlocal cur
        if cur:
            cur.end = index
            plan.tasks.append(cur)
            cur = None

    for i, line in enumerate(lines):
        if line.startswith("# ") and not plan.title:
            plan.title = line[2:].strip()
            continue
        match = PHASE_RE.match(line)
        if match:
            close(i)
            phase = int(match[1])
            if any(n == phase for n, _ in plan.phases):
                plan.napake.append(f"Faza {phase} je podvojena.")
            plan.phases.append((phase, match[2]))
        elif line.startswith("## "):
            close(i)
            phase = None
            if line.startswith("## Faza"):
                plan.napake.append(f"Neveljaven naslov faze '{line}' (pričakujem '## Faza N: Ime').")
        elif line.startswith("### "):
            close(i)
            match = TASK_RE.match(line)
            if not match:
                plan.napake.append(f"Neveljaven naslov opravila '{line}' (pričakujem '### N.M Naslov').")
                continue
            task_id = f"{match[1]}.{match[2]}"
            if phase is None:
                plan.napake.append(f"Opravilo {task_id} je izven faze.")
            elif int(match[1]) != phase:
                plan.napake.append(f"Opravilo {task_id} je v fazi {phase}; številka opravila mora začeti s {phase}.")
            cur = Task(task_id, phase if phase is not None else int(match[1]), match[3], i, len(lines))
        elif cur:
            match = FIELD_RE.match(line)
            if match:
                if match[1] in cur.polja:
                    plan.napake.append(f"Opravilo {cur.id}: polje '{match[1]}' je podvojeno.")
                cur.polja[match[1]] = match[2]
    close(len(lines))
    return plan


def poskusi(task):
    value = task.get("poskusi", "0")
    return int(value) if value.isdigit() else 0


def base_level(task):
    model = task.get("model") or DEFAULT_MODEL.get(task.get("tezavnost"), "opus")
    return LADDER.index(model) if model in LADDER else len(LADDER) - 1


def level(task):
    """Current model level: the planned one, one step up for every two failed attempts."""
    return min(base_level(task) + poskusi(task) // 2, len(LADDER) - 1)


def max_poskusov(task):
    """Failed attempts after which the task is stuck: two at every level from the planned one up."""
    return 2 * (len(LADDER) - base_level(task))


def izvajalec(task):
    if task.get("obseg") == "majhen" and poskusi(task) == 0:
        return "sam"
    return "izvajalec-" + LADDER[level(task)]


def validate(plan):
    errors = list(plan.napake)
    if not plan.tasks:
        errors.append("Načrt nima nobenega opravila.")
    for number, _ in plan.phases:
        if not any(t.faza == number for t in plan.tasks):
            errors.append(f"Faza {number} nima opravil.")
    seen = set()
    for t in plan.tasks:
        p = f"Opravilo {t.id}"
        if t.id in seen:
            errors.append(f"{p} je podvojeno.")
        seen.add(t.id)
        errors += [f"{p}: manjka polje '{k}'." for k in REQUIRED if not t.get(k)]
        errors += [f"{p}: neznano polje '{k}'." for k in t.polja if k not in REQUIRED + OPTIONAL]
        difficulty, model = t.get("tezavnost"), t.get("model")
        if difficulty and difficulty not in DEFAULT_MODEL:
            errors.append(f"{p}: tezavnost mora biti lahka, srednja ali tezka (je '{difficulty}').")
        if model and model not in LADDER:
            errors.append(f"{p}: model mora biti haiku, sonnet ali opus (je '{model}').")
        elif model and difficulty in DEFAULT_MODEL and LADDER.index(model) < LADDER.index(DEFAULT_MODEL[difficulty]):
            errors.append(f"{p}: model {model} je prešibek za težavnost {difficulty}.")
        if t.get("kriticno", "ne") not in ("da", "ne"):
            errors.append(f"{p}: kriticno mora biti da ali ne.")
        elif t.get("kriticno") == "da" and base_level(t) == 0:
            errors.append(f"{p}: kritično opravilo (varnost, preverjanje vnosa, podatki) ne sme na haiku.")
        if t.get("obseg", "navaden") not in ("majhen", "navaden"):
            errors.append(f"{p}: obseg mora biti majhen ali navaden.")
        elif t.get("obseg") == "majhen" and difficulty != "lahka":
            errors.append(f"{p}: obseg majhen je dovoljen samo pri lahkem opravilu.")
        if t.get("stanje", "odprto") not in STATES:
            errors.append(f"{p}: stanje mora biti {', '.join(STATES)}.")
        if "poskusi" in t.polja and not t.get("poskusi").isdigit():
            errors.append(f"{p}: poskusi mora biti celo število.")
    return errors


def set_fields(text, task_id, updates):
    """Return text with the given fields of one task replaced (or added after its last field)."""
    task = parse(text).find(task_id)
    lines, end = text.split("\n"), task.end
    for key, value in updates.items():
        index = next((i for i in range(task.start + 1, end)
                      if (m := FIELD_RE.match(lines[i])) and m[1] == key), None)
        if index is not None:
            lines[index] = f"- {key}: {value}"
        else:
            last = max((i for i in range(task.start + 1, end) if FIELD_RE.match(lines[i])), default=task.start)
            lines.insert(last + 1, f"- {key}: {value}")
            end += 1
    return "\n".join(lines)


def next_task(plan):
    return next((t for t in plan.tasks if t.get("stanje", "odprto") != "koncano"), None)


def is_last_of_phase(plan, task):
    return not any(t.faza == task.faza and t.id != task.id and t.get("stanje", "odprto") != "koncano"
                   and plan.tasks.index(t) > plan.tasks.index(task) for t in plan.tasks)


def prompt_for(task):
    lines = [f"Opravilo {task.id}: {task.naslov}", f"Cilj: {task.get('cilj')}",
             f"Datoteke: {task.get('datoteke')}", f"Preveritev: {task.get('preveritev')}"]
    if task.get("kriticno") == "da":
        lines.append("Kritično: ne oslabi validacije, varnosti ali ravnanja s podatki.")
    return lines


def report_next(plan):
    task = next_task(plan)
    if task is None:
        return 0, ["Vsa opravila so končana."]
    if task.get("stanje") == "zataknjeno":
        return 2, [f"ZATAKNJENO: opravilo {task.id} ({task.naslov}) ni uspelo po {poskusi(task)} poskusih.",
                   "Potrebna je odločitev uporabnika (spremeniti opravilo ali ga opraviti ročno)."]
    who, attempt = izvajalec(task), poskusi(task) + 1
    head = [f"OPRAVILO {task.id}: {task.naslov}",
            f"Izvajalec: {who} (model {LADDER[level(task)]}, poskus {attempt} od {max_poskusov(task)})",
            f"Zadnje opravilo faze: {'da' if is_last_of_phase(plan, task) else 'ne'}"]
    if attempt > 1:
        head.append("Dodaj v prompt eno vrstico z napako prejšnjega poskusa.")
    head.append("Izvedi sam, po spodnjem besedilu:" if who == "sam" else "--- PROMPT ZA IZVAJALCA (dobesedno) ---")
    return 0, head + prompt_for(task) + ([] if who == "sam" else ["--- KONEC ---"])


def report_state(plan):
    lines = [f"Načrt: {plan.title or '(brez naslova)'}"]
    split = {}
    for number, title in plan.phases:
        tasks = [t for t in plan.tasks if t.faza == number]
        done = sum(t.get("stanje", "odprto") == "koncano" for t in tasks)
        lines.append(f"Faza {number}: {title} — {done}/{len(tasks)} končano")
        for t in tasks:
            lines.append(f"  {t.id:5} {SHOWN.get(t.get('stanje', 'odprto'), '?'):11} {izvajalec(t):17} {t.naslov}")
            split[izvajalec(t).replace("izvajalec-", "")] = split.get(izvajalec(t).replace("izvajalec-", ""), 0) + 1
    order = ["sam", *LADDER]
    lines.append("Načrtovano po izvajalcih: " + ", ".join(f"{k} {split[k]}" for k in order if k in split))
    return 0, lines


def change_state(path, text, plan, task_id, action):
    task = plan.find(task_id)
    if task is None:
        return 2, [f"Opravila {task_id} ni v načrtu."]
    if action == "zacni":
        updates, message = {"stanje": "v-teku"}, f"Opravilo {task_id} je v teku."
    elif action == "konec":
        updates, message = {"stanje": "koncano"}, f"Opravilo {task_id} je končano."
    else:
        failed = poskusi(task) + 1
        stuck = failed >= max_poskusov(task)
        updates = {"poskusi": str(failed), "stanje": "zataknjeno" if stuck else "odprto"}
        task.polja["poskusi"] = str(failed)
        message = (f"Opravilo {task_id} je ZATAKNJENO po {failed} poskusih." if stuck else
                   f"Neuspeh {failed}. Naslednji poskus: {izvajalec(task)} (model {LADDER[level(task)]}).")
    new_text = set_fields(text, task_id, updates)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(new_text, encoding="utf-8", newline="\n")
    os.replace(tmp, path)
    return 0, [message]


def run(root, command, task_id=None):
    path = Path(root) / PLAN
    if not path.exists():
        return 2, [f"{PLAN} ne obstaja. Ustvari ga z ukazom /nacrt."]
    text = path.read_text(encoding="utf-8")
    plan = parse(text)
    errors = validate(plan)
    if command == "preveri":
        return (1, ["Napake v načrtu:"] + [f"  {e}" for e in errors]) if errors else \
            (0, [f"Načrt je veljaven: {len(plan.phases)} faz, {len(plan.tasks)} opravil."])
    if errors:
        return 2, ["Načrt ni veljaven; najprej popravi (nacrt.py preveri):"] + [f"  {e}" for e in errors]
    if command == "stanje":
        return report_state(plan)
    if command == "naslednje":
        return report_next(plan)
    return change_state(path, text, plan, task_id, command)


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    root = argv[argv.index("--koren") + 1] if "--koren" in argv else os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    args = [a for a in args if a != root]
    stateful = ("zacni", "konec", "neuspeh")
    if not args or args[0] not in ("preveri", "stanje", "naslednje", *stateful) or \
            (args[0] in stateful and len(args) != 2):
        sys.stdout.buffer.write("Uporaba: nacrt.py preveri | stanje | naslednje | zacni ID | konec ID | neuspeh ID\n"
                                .encode("utf-8"))
        return 2
    code, lines = run(root, args[0], args[1] if len(args) > 1 else None)
    sys.stdout.buffer.write(("\n".join(lines) + "\n").encode("utf-8"))
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
