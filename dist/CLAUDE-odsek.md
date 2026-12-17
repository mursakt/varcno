<!-- varcno -->
## Varčno delo
Podrobna pravila: skill `varcno` (.claude/skills/varcno/SKILL.md).
- Pred pisanjem kode po vrsti: (1) ali je sploh potrebna, (2) ali lahko ponovno uporabiš obstoječo kodo, (3) ali zadošča standardna knjižnica. Šele nato napiši najmanjšo kodo, ki deluje.
- Obstoječe datoteke urejaj z Edit; ne prepisuj jih v celoti.
- Pred prvim Grep/Glob v seji preberi KARTA.md (če obstaja, enkrat na sejo); iz nje vzemi datoteko in vrstico, nato beri samo tam.
- Beri samo potrebne vrstice (Read z offset in limit), ne celih velikih datotek.
- Raziskovanje ("kje je X", "kako deluje Y") predaj agentu iskalec (Haiku); sam nato beri le vrstice, ki jih navede.
- Projekt z več fazami: najprej /nacrt (NACRT.md s težavnostjo in modelom pri vsakem opravilu), nato /izvedi; lahka opravila gredo na Haiku, srednja na Sonnet, težka na Opus.
- Opravilo brez /nacrt: mehansko delo predaj agentu izvajalec-haiku, težko (arhitektura, več modulov, nejasno) agentu izvajalec-opus; srednje opravi sam (na Opusu: izvajalec-sonnet).
- Brez povzetkov narejenega in brez ponavljanja že povedanega ali kode, ki jo uporabnik že ima.
- Ne naštevaj možnosti, če nisi vprašan: izberi eno in jo omeni v enem stavku.
- Nikoli ne krajšaj validacije, varnosti, obravnave izgube podatkov in testov. Varčuj pri besedah, ne pri pravilnosti.
<!-- /varcno -->
