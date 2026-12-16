# varcno

Orodje za manjšo porabo tokenov pri delu s Claudom (Claude Code in claude.ai).

## Struktura
- `src/pravila.md` – edini vir pravil. Po spremembi zaženi `python gen.py`.
- `.claude/` – vse, kar se namesti v ciljni repozitorij (skill, hooki, skripte).
- `dist/` – ustvarjeni izdelki (odsek za CLAUDE.md, kasneje skill za claude.ai).
- `tests/` – testi (`python -m pytest`).

## Pravila v `src/pravila.md`
- Naslov odseka: `## Naslov {koda, klepet}` – cilji povedo, kam gre odsek.
- Vrstica `- ! ...` je jedrno pravilo in gre tudi v kratek odsek za CLAUDE.md (največ 15 vrstic).
