---
name: nacrt
description: Zasnuj večji projekt kot načrt NACRT.md (faze, opravila, težavnost, model). Uporabi, ko uporabnik želi načrtovati projekt ali pokliče /nacrt. Naj teče na Opusu.
---
# Načrtovanje projekta

Načrtuje Opus (`/model opus`). Če seja teče na drugem modelu, to v eni vrstici povej in nadaljuj.

1. Če manjka podatek, ki bi spremenil zasnovo, postavi največ 3 kratka vprašanja naenkrat. Sicer predpostavke zapiši v načrt (`## Predpostavke`).
2. Če obstaja `KARTA.md`, jo preberi. Beri samo kodo, ki jo za zasnovo nujno potrebuješ.
3. Ustvari `NACRT.md` v korenu projekta v točno tej obliki (polja so ena vrstica, ključi brez šumnikov):

```
# Ime projekta

## Predpostavke
- ...

## Faza 1: Ime faze
### 1.1 Naslov opravila
- tezavnost: lahka | srednja | tezka
- datoteke: pot/a.py, pot/b.py
- cilj: kaj mora biti res po opravilu (ena vrstica)
- preveritev: ukaz (npr. pytest tests/test_a.py) ali opazljivo dejstvo
- kriticno: da          (neobvezno)
- obseg: majhen         (neobvezno, samo pri lahkih)
- model: opus           (neobvezno; samo navzgor od privzetega)
```

4. Pravila za razdelitev:
   - Opravilo = ena stvar, ki jo agent opravi samo iz teh štirih polj, v največ ~3 datotekah. Večje razdeli.
   - Opravila so po vrstnem redu izvajanja; poznejša smejo graditi na prejšnjih.
   - Vsako opravilo ima preverljivo `preveritev`; testi so lasten korak ali del opravila, nikoli izpuščeni.
5. Pravila za težavnost:
   - **lahka** (Haiku): mehanično in vzorec že obstaja, npr. preimenovanje, novo polje, test za obstoječo funkcijo, dokumentacija.
   - **srednja** (Sonnet): nova funkcionalnost v enem modulu, popravek napake z jasnim opisom.
   - **tezka** (Opus): arhitekturne odločitve, več modulov, nejasna zahteva.
   - `kriticno: da` pri vsem, kar posega v varnost, preverjanje vnosa, izgubo podatkov ali denar. Tako opravilo ne sme na Haiku.
   - `obseg: majhen` (ena datoteka, nekaj vrstic): opravi ga vodilna seja sama, brez agenta.
6. Zaženi `python .claude/varcno/nacrt.py preveri` in popravljaj, dokler ne javi, da je načrt veljaven.
7. Zaženi `python .claude/varcno/nacrt.py stanje` in uporabniku povej v treh vrsticah, koliko opravil gre na kateri model. Ne izvajaj načrta. Načrt commitaj in pushaj, nato uporabniku povej, naj za izvajanje začne **novo sejo na Sonnetu** in v njej pokliče `/izvedi vse`. Nova seja začne brez zgodovine načrtovanja, zato je izvajanje cenejše; načrt je v `NACRT.md`. Navodilo prilagodi okolju: v aplikaciji Claude Code (namizje, brskalnik) ne omenjaj terminala, ampak reci: nova seja v istem repozitoriju, **na veji z NACRT.md** (ime veje povej; ali pa najprej združi PR), model Sonnet v izbirniku modela. Ukaz `claude --model sonnet` (v PowerShellu `claude.cmd --model sonnet`) omeni le, če seja teče v terminalu.
