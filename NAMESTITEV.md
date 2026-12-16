# Namestitev varcno

Vse, kar varčuje, se zapiše v ciljni repozitorij (mapa `.claude/`, `KARTA.md`, odsek v `CLAUDE.md`).
Ko je to commitano, deluje v terminalu, desktop aplikaciji, spletnih sejah in GitHub Actions.

## A) Projekt na tvojem računalniku (terminal)
1. Odpri terminal v mapi, kjer je repozitorij varcno.
2. Zaženi (namesto `../ivek` vpiši pot do svojega projekta):
   ```bash
   python install.py namesti ../ivek
   ```
3. Pokaže seznam sprememb (`ustvari …`, `posodobi CLAUDE.md …`) in vpraša `Nadaljujem? [d/N]`. Vpiši `d` in Enter.
4. Na koncu moraš videti `Končano. Spremembe commitaj v repozitorij.`
5. V projektu commitaj in pushaj nove datoteke (`.claude/`, `KARTA.md`, `CLAUDE.md`).

Novejša verzija: `python install.py posodobi ../ivek`. Odstranitev: `python install.py odstrani ../ivek`
(zbriše samo, kar je dodal varcno; datotek, ki si jih po namestitvi spremenil, ne zbriše, ampak izpiše `OHRANIM`).

## B) Projekt, ki ga urejaš samo v brskalniku
1. Na claude.ai/code začni novo sejo in izberi **ciljni** repozitorij (npr. mursakt/ivek).
2. Pošlji to sporočilo (za posodobitev zamenjaj `namesti` s `posodobi`):
   ```
   Namesti varcno iz mursakt/varcno: dodaj repozitorij mursakt/varcno v sejo in ga kloniraj,
   nato v korenu tega repozitorija zaženi `python <pot-do-klona-varcno>/install.py namesti . --da`,
   spremembe commitaj na nov branch in odpri PR z opisom v slovenščini.
   ```
3. Claude odpre PR. Preglej ga in ga združi (merge).
4. Od naslednje seje naprej varcno deluje v tem repozitoriju.

## C) Uporabniška namestitev (~/.claude) za projekte, ki niso na GitHubu
Velja za vse seje Claude Code na tvojem računalniku, ne pa za spletne seje in GitHub Actions.
1. V mapi varcno zaženi:
   ```bash
   python install.py namesti --uporabnik
   ```
2. Potrdi z `d`. Na koncu: `Končano.`
3. Karta se v uporabniški namestitvi ne ustvari sama (da ne bi pisala datotek v vsako mapo).
   V projektu, kjer jo želiš, jo ustvari enkrat (namesto `moj-projekt` vpiši svojo mapo projekta):
   ```bash
   cd moj-projekt
   python ~/.claude/varcno/karta.py
   ```
   Od tedaj jo hook ob začetku seje sam posodablja.
Če ima projekt tudi svojo namestitev varcno, se uporabniška v njem samodejno umakne (brez dvojnih opomnikov).
Odstranitev: `python install.py odstrani --uporabnik`.

## GitHub Actions
claude-code-action prebere `.claude/` in `CLAUDE.md` iz repozitorija, zato po commitu ni treba nič dodatnega.
Hooki potrebujejo Python 3, ki je na GitHubovih Ubuntu strežnikih že nameščen.
