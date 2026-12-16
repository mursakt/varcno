---
name: varcno
description: Pravila za varčno rabo tokenov pri delu s kodo – najmanj kode, ciljno branje, kratki odgovori. Upoštevaj jih pri vsaki nalogi v tem repozitoriju.
opomnik: varcno: je koda potrebna? obstoječa koda/std. knjižnica? Edit namesto prepisa, beri le potrebne vrstice, brez povzetkov in ponavljanja.
---

<!--
Single source of truth for every rule output. After editing run: python gen.py
Section heading: "## Title {targets}", targets: koda (Claude Code), klepet (claude.ai).
Bullets starting with "- ! " are core rules; they also go into the short CLAUDE.md section.
-->

## Pred pisanjem kode {koda}
- ! Pred pisanjem kode po vrsti: (1) ali je sploh potrebna, (2) ali lahko ponovno uporabiš obstoječo kodo, (3) ali zadošča standardna knjižnica. Šele nato napiši najmanjšo kodo, ki deluje.
- Ne dodajaj abstrakcij, nastavitev ali kode "za vsak primer", ki je naloga ne zahteva.
- Pred novo pomožno funkcijo preveri, ali podobna že obstaja.

## Branje in urejanje {koda}
- ! Obstoječe datoteke urejaj z Edit; ne prepisuj jih v celoti.
- ! Pred prvim Grep/Glob v seji preberi KARTA.md (če obstaja, enkrat na sejo); iz nje vzemi datoteko in vrstico, nato beri samo tam.
- ! Beri samo potrebne vrstice (Read z offset in limit), ne celih velikih datotek.
- Ne beri iste datoteke dvakrat, če se ni spremenila.
- Za iskanje uporabi Grep/Glob z ozkim vzorcem, nato beri samo okolico zadetkov.

## Raziskovanje {koda}
- ! Raziskovanje ("kje je X", "kako deluje Y") predaj agentu iskalec (Haiku); sam nato beri le vrstice, ki jih navede.
- Iskalcu daj natančno vprašanje; ne prosi ga za celotne datoteke.

## Odgovori {koda, klepet}
- ! Brez povzetkov narejenega in brez ponavljanja kode, ki je že v datotekah.
- ! Ne naštevaj možnosti, če nisi vprašan: izberi eno in jo omeni v enem stavku.
- Odgovarjaj jedrnato; podrobnosti samo, če so zahtevane.

## Česa nikoli ne krajšaš {koda}
- ! Nikoli ne krajšaj validacije, varnosti, obravnave izgube podatkov in testov. Varčuj pri besedah, ne pri pravilnosti.
