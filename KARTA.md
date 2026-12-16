# KARTA – zemljevid kode
<!-- varcno-karta hash=fdae558241b4a3aa -->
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
- L53 our_hooks(user_level)
- L61 strip_hooks(settings)
- L83 merge_hooks(settings, hooks)
- L91 with_block(text, block)
- L99 without_block(text)
- L103 load_settings(path)
- L116 dump_settings(data)
- L120 load_karta()
- L127 class Target
  - L128 __init__(self, path=None, user_level=False)
  - L138 path(self, rel)
- L142 plan_install(target, update)
- L191 plan_remove(target)
- L224 describe(target, changes)
- L239 write_atomic(path, content)
- L246 apply(target, changes, manifest=None, dirs=())
- L262 confirm(auto_yes)
- L274 run(command, path=None, user_level=False, auto_yes=False)
- L303 main(argv)

## tests/test_gen.py
uvozi: gen
testov: 13

## tests/test_install.py
uvozi: install
testov: 14

## tests/test_iskalec.py
testov: 7

## tests/test_karta.py
testov: 10

## tests/test_porocilo.py
uvozi: install
testov: 9
