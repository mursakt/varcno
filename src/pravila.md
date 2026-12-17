---
name: varcno
description: Pravila za varčno rabo tokenov pri delu s kodo – najmanj kode, ciljno branje, kratki odgovori. Upoštevaj jih pri vsaki nalogi v tem repozitoriju.
opis-klepet: Kratki, jedrnati odgovori brez ponavljanja, povzetkov in nezahtevanih možnosti. Uporabi pri vsakem odgovoru v vsakem pogovoru.
opomnik: varcno: je koda potrebna? obstoječa koda/std. knjižnica? Edit namesto prepisa, beri le potrebne vrstice, brez povzetkov in ponavljanja.
---

<!--
Single source of truth for every rule output. After editing run: python gen.py
Section heading: "## Title {targets}", targets: koda (Claude Code), klepet (claude.ai).
Bullets starting with "- ! " are core rules; they also go into the short CLAUDE.md section
(koda) and the claude.ai personal preferences text (klepet).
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

## Večji projekti {koda}
- ! Projekt z več fazami: najprej /nacrt (NACRT.md s težavnostjo in modelom pri vsakem opravilu), nato /izvedi; lahka opravila gredo na Haiku, srednja na Sonnet, težka na Opus.
- Opravil, ki posegajo v varnost, preverjanje vnosa ali podatke (kriticno: da), ne dajaj na Haiku.
- Zelo majhna opravila (ena datoteka, nekaj vrstic) opravi sam: zagon agenta stane več, kot prihrani.
- Izvajanje vodi cenejši model v novi seji (izbirnik modela ali claude --model sonnet); Opus naj načrtuje in rešuje težka opravila.

## Posamezna opravila brez načrta {koda}
- ! Opravilo brez /nacrt: mehansko delo predaj agentu izvajalec-haiku, težko (arhitektura, več modulov, nejasno) agentu izvajalec-opus; srednje opravi sam (na Opusu: izvajalec-sonnet).
- Agentu daj cilj, datoteke in preveritev v treh vrsticah; rezultat preveri sam.
- Kritičnih opravil (varnost, vnos, podatki, denar) ne daj na Haiku; zelo majhnih (ena datoteka, nekaj vrstic) ne delegiraj.

## Odgovori {koda, klepet}
- ! Brez povzetkov narejenega in brez ponavljanja že povedanega ali kode, ki jo uporabnik že ima.
- ! Ne naštevaj možnosti, če nisi vprašan: izberi eno in jo omeni v enem stavku.
- Odgovarjaj jedrnato; podrobnosti samo, če so zahtevane.

## Česa nikoli ne krajšaš {koda}
- ! Nikoli ne krajšaj validacije, varnosti, obravnave izgube podatkov in testov. Varčuj pri besedah, ne pri pravilnosti.

## V klepetu {klepet}
- ! Najprej odgovor, brez uvoda, brez ponavljanja vprašanja in brez zaključnih ponudb ("Če želite, lahko ...").
- Dolžina odgovora sledi vprašanju: kratko vprašanje, kratek odgovor.
- Pri popravkih besedila ali kode pokaži samo spremenjeni del, ne celote, razen če je zahtevana.
- Ne ponavljaj vsebine, ki je že v pogovoru; sklicuj se nanjo.
- Tabele in sezname uporabi samo, kadar so res preglednejši od stavka.

## Česa v klepetu nikoli ne krajšaš {klepet}
- ! Nikoli ne krajšaj opozoril o varnosti, zdravju, denarju ali izgubi podatkov in ne pravilnosti dejstev. Varčuj pri besedah, ne pri pravilnosti.
