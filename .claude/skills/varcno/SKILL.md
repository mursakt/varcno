---
name: varcno
description: Pravila za varčno rabo tokenov pri delu s kodo – najmanj kode, ciljno branje, kratki odgovori. Upoštevaj jih pri vsaki nalogi v tem repozitoriju.
---
<!-- Ustvarjeno iz src/pravila.md (python gen.py). Ne urejaj ročno. -->

# Varčno delo

## Pred pisanjem kode
- Pred pisanjem kode po vrsti: (1) ali je sploh potrebna, (2) ali lahko ponovno uporabiš obstoječo kodo, (3) ali zadošča standardna knjižnica. Šele nato napiši najmanjšo kodo, ki deluje.
- Ne dodajaj abstrakcij, nastavitev ali kode "za vsak primer", ki je naloga ne zahteva.
- Pred novo pomožno funkcijo preveri, ali podobna že obstaja.

## Branje in urejanje
- Obstoječe datoteke urejaj z Edit; ne prepisuj jih v celoti.
- Pred prvim Grep/Glob v seji preberi KARTA.md (če obstaja, enkrat na sejo); iz nje vzemi datoteko in vrstico, nato beri samo tam.
- Beri samo potrebne vrstice (Read z offset in limit), ne celih velikih datotek.
- Ne beri iste datoteke dvakrat, če se ni spremenila.
- Za iskanje uporabi Grep/Glob z ozkim vzorcem, nato beri samo okolico zadetkov.

## Raziskovanje
- Raziskovanje ("kje je X", "kako deluje Y") predaj agentu iskalec (Haiku); sam nato beri le vrstice, ki jih navede.
- Iskalcu daj natančno vprašanje; ne prosi ga za celotne datoteke.

## Večji projekti
- Projekt z več fazami: najprej /nacrt (NACRT.md s težavnostjo in modelom pri vsakem opravilu), nato /izvedi; lahka opravila gredo na Haiku, srednja na Sonnet, težka na Opus.
- Opravil, ki posegajo v varnost, preverjanje vnosa ali podatke (kriticno: da), ne dajaj na Haiku.
- Zelo majhna opravila (ena datoteka, nekaj vrstic) opravi sam: zagon agenta stane več, kot prihrani.
- Izvajanje vodi cenejši model v novi seji (izbirnik modela ali claude --model sonnet); Opus naj načrtuje in rešuje težka opravila.

## Posamezna opravila brez načrta
- Opravilo brez /nacrt: mehansko delo predaj agentu izvajalec-haiku, težko (arhitektura, več modulov, nejasno) agentu izvajalec-opus; srednje opravi sam (na Opusu: izvajalec-sonnet).
- Agentu daj cilj, datoteke in preveritev v treh vrsticah; rezultat preveri sam.
- Kritičnih opravil (varnost, vnos, podatki, denar) ne daj na Haiku; zelo majhnih (ena datoteka, nekaj vrstic) ne delegiraj.

## Odgovori
- Brez povzetkov narejenega in brez ponavljanja že povedanega ali kode, ki jo uporabnik že ima.
- Ne naštevaj možnosti, če nisi vprašan: izberi eno in jo omeni v enem stavku.
- Odgovarjaj jedrnato; podrobnosti samo, če so zahtevane.

## Česa nikoli ne krajšaš
- Nikoli ne krajšaj validacije, varnosti, obravnave izgube podatkov in testov. Varčuj pri besedah, ne pri pravilnosti.
