# KARTA – zemljevid kode
<!-- varcno-karta hash=5b03deda2faa5c54 -->
Ustvarjeno s python .claude/varcno/karta.py; Lnn = vrstica (Read offset).

## gen.py
Generate every rule output from src/pravila.md (the single source of truth).
- L23 parse(text)
- L56 _strip_core(line)
- L60 _body(lines)
- L69 render_skill(meta, sections, target)
- L78 render_claude_md(meta, sections)
- L88 outputs(text)
- L98 stale(root=ROOT)
- L108 write(root=ROOT)
- L119 main(argv)

## tests/test_gen.py
uvozi: gen
testov: 9

## tests/test_iskalec.py
testov: 7

## tests/test_karta.py
testov: 10
