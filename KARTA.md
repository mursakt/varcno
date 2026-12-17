# KARTA – zemljevid kode
<!-- varcno-karta hash=fabf271fa96791ed -->
Ustvarjeno s python .claude/varcno/karta.py; Lnn = vrstica (Read offset).

## gen.py
Generate every rule output from src/pravila.md (the single source of truth).
- L27 parse(text)
- L60 _strip_core(line)
- L64 _body(lines)
- L73 render_skill(meta, sections, target, description=None)
- L82 _core(sections, target)
- L87 render_claude_md(meta, sections)
- L96 render_preferences(sections)
- L101 zip_skill(folder, skill_md)
- L112 outputs(text)
- L131 _bytes(content)
- L135 stale(root=ROOT)
- L145 write(root=ROOT)
- L156 main(argv)

## install.py
Install, update or remove varcno in a project, or for the user in ~/.claude.
- L29 class InstallError(Exception)
- L33 home()
- L37 sha(text)
- L41 read(path)
- L45 payload()
- L54 our_hooks(user_level)
- L62 strip_hooks(settings)
- L84 merge_hooks(settings, hooks)
- L92 with_block(text, block)
- L100 without_block(text)
- L104 load_settings(path)
- L117 dump_settings(data)
- L121 load_karta()
- L128 class Target
  - L129 __init__(self, path=None, user_level=False)
  - L139 path(self, rel)
- L143 plan_install(target, update)
- L192 plan_remove(target)
- L225 describe(target, changes)
- L240 write_atomic(path, content)
- L247 apply(target, changes, manifest=None, dirs=())
- L263 confirm(auto_yes)
- L275 run(command, path=None, user_level=False, auto_yes=False)
- L304 main(argv)

## tests/test_gen.py
uvozi: gen
testov: 13

## tests/test_install.py
uvozi: install
testov: 14

## tests/test_iskalec.py
testov: 12

## tests/test_karta.py
testov: 10

## tests/test_nacrt.py
uvozi: install
testov: 18

## tests/test_porocilo.py
uvozi: install
testov: 10
