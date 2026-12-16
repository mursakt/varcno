# Merjenje porabe

`python .claude/varcno/porocilo.py` prebere lokalne zapise sej Claude Code
(`~/.claude/projects/<projekt>/*.jsonl`, skupaj s subagenti) in za vsako sejo izpiše:
vhodne tokene, izhodne, zapis v predpomnilnik (5 min / 1 h), branje iz predpomnilnika in oceno stroška v USD
po ceniku `.claude/varcno/pricing.json`.

| Ukaz | Kaj naredi |
|---|---|
| `python .claude/varcno/porocilo.py` | seje tega projekta (zadnjih 20) |
| `... --vse` | seje vseh projektov |
| `... --zadnjih 50` | koliko sej izpiše |
| `... --pred 2026-12-20` | povprečje na sejo pred datumom proti od datuma naprej, s spremembo v % |
| `... --actions exec.json` | poraba enega zagona claude-code-action |

Strošek je ocena po javnem ceniku. Pri naročnini (Pro/Max) ga ne plačaš po tokenih, je pa dobro merilo porabe.

## Omejitve
- **Spletne seje (claude.ai/code) svojih zapisov ne ohranijo.** Zapis obstaja samo, dokler seja teče
  (v seji lahko rečeš »zaženi python .claude/varcno/porocilo.py«, a vidiš samo trenutno sejo).
  Zato **meri lokalno**: v terminalu ali desktop aplikaciji na svojem računalniku.
- **Desktop aplikacija** (zavihek Code) piše zapise na isto mesto kot terminal, zato jih poročilo vidi.
- **GitHub Actions:** claude-code-action ima izhod `execution_file` (JSON z vsemi sporočili). Zadnji zapis tipa
  `result` vsebuje `usage` in `total_cost_usd`. Opomba iz dokumentacije Agent SDK: `usage` ne vključuje subagentov,
  `total_cost_usd` jih. Datoteko shraniš kot artefakt z dodatnim korakom v workflowu
  (`claude` je `id` koraka s claude-code-action):
  ```yaml
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: claude-execution
          path: ${{ steps.claude.outputs.execution_file }}
  ```
  Na GitHubu odpri zagon → Artifacts → prenesi `claude-execution`, razpakiraj, nato:
  `python .claude/varcno/porocilo.py --actions claude-execution-output.json` (ime datoteke je lahko drugačno).
  Tega koraka v tej seji nisem mogel preizkusiti na pravem zagonu akcije.

## Načrt testa na Iveku (pred namestitvijo in po njej)
Vse delaj **na svojem računalniku** (terminal ali desktop aplikacija), da ostanejo zapisi sej.
Med testom Iveka ne uporabljaj za drugo delo s Claudom, ker bi poročilo štelo tudi te seje.

**Naloge** (vsako v **novi** seji, prilepi besedilo dobesedno):
1. Raziskovanje: `Kako Ivek prepreči, da bi mesečni strošek API-ja presegel proračun? Navedi datoteke in vrstice.`
2. Majhna sprememba: `V ivek/timeutil.py dodaj funkcijo is_weekend(moment, tz), ki vrne True, če je trenutek v lokalnem času sobota ali nedelja. Dodaj test in zaženi teste.`
3. Sprememba z validacijo: `V ivek/weather.py naj distance_km sproži ValueError, če je zemljepisna širina izven -90..90 ali dolžina izven -180..180. Dodaj test in zaženi teste.`

**Dan 1 – pred namestitvijo**
1. V terminalu pojdi v mapo Iveka in ustvari testni branch:
   ```bash
   git switch -c test-varcno
   ```
2. Zaženi `claude`, preveri model z `/model` (vsakič isti), prilepi nalogo 1, počakaj do konca, zapri sejo (`/exit`).
3. Razveljavi spremembe naloge (samo če `git status` kaže le datoteke te naloge):
   ```bash
   git stash -u
   ```
   ```bash
   git stash drop
   ```
4. Ponovi koraka 2–3 za nalogi 2 in 3.

**Dan 2 – namestitev in po namestitvi**
1. V mapi varcno: `python install.py namesti ../ivek` (pot prilagodi) in potrdi z `d`.
2. V Iveku commitaj namestitev na branch `test-varcno` (`git add -A`, `git commit -m "varcno"`).
3. Ponovi naloge 1–3 kot na dan 1 (vsako v novi seji, enak model, po vsaki razveljavi spremembe).
4. V eni od sej preveri iskalca: `Zaženi python .claude/varcno/preveri_iskalca.py` → `V REDU …`.

**Rezultat** (v mapi Iveka, datum = dan 2):
```bash
python .claude/varcno/porocilo.py --pred 2026-12-18
```
Pričakovano: tabela sej in odsek »Povprečje na sejo: pred … (3 sej) proti od … naprej (3 sej)«.
Pomembni sta vrstici `strošek USD` in `izhod`; negativen odstotek pomeni prihranek.
Ena ponovitev ima velik šum; če je razlika manjša od ~20 %, vsako nalogo ponovi še enkrat na obeh straneh.
