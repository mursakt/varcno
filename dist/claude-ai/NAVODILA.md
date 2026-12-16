# Varčno v navadnem klepetu (claude.ai)

Dva dela: **skill** (podrobna pravila) in **osebne nastavitve** (4 vrstice, veljajo vedno).
Skill Claude naloži sam, ko presodi, da je primeren; osebne nastavitve pa so v vsakem pogovoru.
Zato naredi oboje. Oboje je vezano na tvoj račun, zato velja v brskalniku, desktop in mobilni aplikaciji.

## 1. Prenesi datoteko
1. Odpri https://github.com/mursakt/varcno/blob/main/dist/claude-ai/varcno.zip
2. Klikni gumb za prenos (puščica navzdol, »Download raw file«).
3. Datoteke **ne razpakiraj**. Pričakovano: v mapi Prenosi je `varcno.zip`.

## 2. Vklopi izvajanje kode (pogoj za skille)
1. Na claude.ai v brskalniku: spodaj levo klikni svoje ime → **Settings** (Nastavitve) → **Capabilities**.
2. Vklopi **Code execution and file creation** (v novejši postavitvi: **Create and edit files**).

## 3. Naloži skill
Postavitve menijev se razlikujejo; uporabi tisto, ki jo vidiš:
- **Če imaš v stranski vrstici »Plugins«:** klikni **Plugins** → **Add** → **Upload plugin** → izberi `varcno.zip`.
- **Če imaš »Customize«:** **Customize** → **Skills** → gumb **+** → **Create skill** → **Upload a skill** → izberi `varcno.zip`.

Pričakovano: na seznamu tvojih skillov je **varcno** in je vklopljen.
Če javi napako `Missing required skill.md file`, mi to sporoči: pripravim različico z imenom `skill.md`.

## 4. Osebne nastavitve (velja vedno)
1. **Settings** → **General** (ali **Profile**) → polje **What personal preferences should Claude consider in responses?**
2. Prilepi celotno vsebino datoteke
   https://github.com/mursakt/varcno/blob/main/dist/claude-ai/nastavitve.txt
   (če je polje že izpolnjeno, jo dodaj na konec).
3. Klikni **Save**.

## 5. Preizkus
1. Odpri nov pogovor (v brskalniku, nato še v mobilni aplikaciji) in vprašaj: `Koliko je ura v Tokiu, če je pri nas 9:00?`
2. Pričakovano: kratek odgovor brez uvoda in brez »Če želite, lahko …«.
3. Vprašaj: `Ali uporabljaš skill varcno?` Če reče ne, napiši `Uporabi skill varcno.` in ponovi.

## Posodobitev
Ko se pravila spremenijo: na seznamu skillov zbriši stari **varcno**, nato ponovi korake 1 in 3. Pri koraku 4 zamenjaj besedilo z novim.
