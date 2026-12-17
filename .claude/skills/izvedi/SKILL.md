---
name: izvedi
description: Izvedi opravila iz NACRT.md po težavnosti (lahka na Haiku, srednja na Sonnet, težka na Opus). Uporabi, ko uporabnik pokliče /izvedi ali reče naj se načrt izvede.
---
# Izvajanje načrta

Vodilna seja naj teče na cenejšem modelu: začni novo sejo in v izbirniku modela izberi Sonnet (v terminalu: `claude --model sonnet`). Preklop z `/model` sredi seje ni zanesljiv, saj dolg kontekst še naprej plačuješ po ceni modela, ki ga je seja imela. Če iz podatkov o sebi veš, da teče na Opusu, to v eni vrstici povej in nadaljuj. Težka opravila prevzame agent `izvajalec-opus`.

Ponavljaj:
1. Zaženi `python .claude/varcno/nacrt.py naslednje`.
   - `Vsa opravila so končana` ali `ZATAKNJENO`: ustavi se in uporabniku v 3 vrsticah povej stanje oziroma kaj je treba odločiti.
2. Izpis navaja izvajalca.
   - `sam`: opravilo opravi sam po izpisanem besedilu.
   - Sicer zaženi `nacrt.py zacni ID` in pokliči orodje Agent: `subagent_type` je izvajalec, `prompt` je blok med črtama dobesedno. Pri poskusu 2 ali več dodaj eno vrstico z napako prejšnjega poskusa. Ne dodajaj vsebine datotek.
3. Preveri sam: če je `Preveritev` ukaz, ga zaženi in preberi samo zadnjih ~15 vrstic izpisa; sicer preberi ciljne vrstice (Read z offset in limit). Poročilu agenta ne zaupaj brez tega.
4. Uspelo: `nacrt.py konec ID` in commit na trenutni branch (`ID naslov`); pushanje je dovoljeno. Ni uspelo: `nacrt.py neuspeh ID` (izpiše naslednjega izvajalca) in nazaj na 1.
5. Če je izpis pri 1. koraku javil `Zadnje opravilo faze: da` in je opravilo končano, najprej zaženi celoten test projekta (pytest ali ukaz iz README/CLAUDE.md; če testov ni, to povej) in preberi zadnjih ~15 vrstic. Če testi padejo, faze ne zaključi: popravi z novim opravilom ali sporoči uporabniku. Nato se ustavi: v 3 vrsticah povej, kaj je narejeno in kaj sledi, in počakaj na uporabnika; v poročilu navedi rezultat celotnega testa. Če je uporabnik rekel »izvedi vse«, nadaljuj.

Ne spreminjaj `NACRT.md` ročno med izvajanjem; stanje vodi `nacrt.py`.
