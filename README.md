# varcno

Orodje za manjšo porabo tokenov pri delu s Claudom (Claude Code in claude.ai).

## Struktura
- `src/pravila.md` – edini vir pravil. Po spremembi zaženi `python gen.py`.
- `.claude/` – vse, kar se namesti v ciljni repozitorij (skill, hooki, skripte).
- `dist/` – ustvarjeni izdelki (odsek za CLAUDE.md, skill in nastavitve za claude.ai).
- `tests/` – testi (`python -m pytest`).

## Namestitev v projekt
`python install.py namesti <pot>` (in `posodobi`, `odstrani`, `--uporabnik`). Navodila korak za korakom, tudi za brskalnik: [NAMESTITEV.md](NAMESTITEV.md).

## Navaden klepet (claude.ai)
`dist/claude-ai/varcno.zip` (skill) in `dist/claude-ai/nastavitve.txt` (osebne nastavitve) nastaneta iz istih pravil. Navodila: [dist/claude-ai/NAVODILA.md](dist/claude-ai/NAVODILA.md).

## Delegiranje cenejšim modelom
`/nacrt` (Opus načrtuje v `NACRT.md`) in `/izvedi` (opravila po težavnosti na Haiku, Sonnet ali Opus). Navodila in omejitve: [DELEGIRANJE.md](DELEGIRANJE.md).

## Merjenje porabe
`python .claude/varcno/porocilo.py [--pred DATUM]` – tokeni in strošek po sejah iz lokalnih zapisov. Omejitve, GitHub Actions in načrt testa na Iveku: [MERJENJE.md](MERJENJE.md).

## Preverjanje, da iskalec teče na Haiku
Agent `iskalec` (`.claude/agents/iskalec.md`) ima `model: haiku`. Claude Code tega včasih ne upošteva, zato preveri:
1. Začni **novo** sejo (agenti se naložijo ob začetku seje).
2. Napiši: `Uporabi agenta iskalec: kje je definirana funkcija main?`
3. Nato napiši: `Zaženi python .claude/varcno/preveri_iskalca.py in mi pokaži izpis.`
4. Pričakovano: `V REDU: iskalec (...) je tekel na claude-haiku-...`.
   Če piše `POZOR: ... ne na Haiku!`, model subagenta ni bil upoštevan in iskalec ne varčuje.

Skripta bere lokalne zapise seje (`~/.claude/projects/...`), deluje v terminalu, desktop aplikaciji in spletni seji (med sejo). `--vse` pregleda vse seje projekta.

## Zemljevid kode (KARTA.md)
`python .claude/varcno/karta.py` ustvari `KARTA.md` (datoteke, docstring, razredi, funkcije z vrsticami, interni uvozi; testne datoteke samo s številom testov) in izpiše velikost v tokenih.
Hook `SessionStart` ob začetku vsake seje (tudi spletne) karto posodobi, če se je koda spremenila; sicer je tiho.

## Pravila v `src/pravila.md`
- Naslov odseka: `## Naslov {koda, klepet}` – cilji povedo, kam gre odsek.
- Vrstica `- ! ...` je jedrno pravilo in gre tudi v kratek odsek za CLAUDE.md (največ 15 vrstic).
