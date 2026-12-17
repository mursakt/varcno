# Delegiranje opravil cenejšim modelom

Ideja: **Opus samo načrtuje** (faze in opravila), **cenejši model vodi izvajanje**, posamezna opravila pa opravijo agenti na modelu, ki ustreza težavnosti.

| Težavnost | Kdo opravi | Primeri |
|---|---|---|
| lahka | `izvajalec-haiku` (ali vodilna seja sama, če je opravilo majhno) | preimenovanje, novo polje, test za obstoječo funkcijo |
| srednja | `izvajalec-sonnet` | nova funkcionalnost v enem modulu, popravek z jasnim opisom |
| težka | `izvajalec-opus` | arhitektura, več modulov, nejasna zahteva |
| kritično (varnost, vnos, podatki, denar) | najmanj Sonnet, nikoli Haiku | |

Če opravilo dvakrat ne uspe, ga prevzame naslednji model (Haiku → Sonnet → Opus). Po dveh neuspehih na Opusu se opravilo ustavi (`ZATAKNJENO`) in čaka na tvojo odločitev.

## Kako uporabljaš (korak za korakom)
1. V projekt namesti varcno (`python install.py namesti <pot>`; če je že nameščen, `posodobi`). Spremembe commitaj.
2. **Začni novo sejo na Opusu** (agenti in skilli se naložijo ob začetku seje). V PowerShellu na Windows `claude.cmd`:
   ```bash
   claude --model opus
   ```
3. Napiši `/nacrt` in opiši projekt. Opus ustvari `NACRT.md`. Preglej ga; težavnost lahko popraviš z urejevalnikom (polje `tezavnost`). Nato zapri sejo z `/exit`.
4. **Začni novo sejo na cenejšem modelu** in zaženi izvajanje:
   ```bash
   claude --model sonnet
   ```
   ```
   /izvedi
   ```
   Po vsaki fazi se ustavi in počaka. Za vse naenkrat napiši `/izvedi vse`.
   V aplikaciji Claude Code (namizje, brskalnik) terminala ne potrebuješ: novo sejo začni v istem repozitoriju, na veji, kamor je `/nacrt` pushal `NACRT.md` (ali pa najprej združi PR), in v izbirniku modela izberi Sonnet.
   Zakaj nova seja in ne `/model` sredi seje: pri preizkusu je vodilna seja po `/model sonnet` še vedno vsa tekla na Opusu in plačala dolg kontekst po njegovi ceni. Nova seja je zanesljiva in začne brez zgodovine načrtovanja.
5. Kadar koli vidiš stanje z ukazom v terminalu:
   ```bash
   python .claude/varcno/nacrt.py stanje
   ```

## Format NACRT.md
```
# Ime projekta

## Faza 1: Ime faze
### 1.1 Naslov opravila
- tezavnost: lahka | srednja | tezka
- datoteke: a.py, b.py
- cilj: kaj mora biti res po opravilu
- preveritev: pytest tests/test_a.py
- kriticno: da          (neobvezno)
- obseg: majhen         (neobvezno, samo lahka)
- model: opus           (neobvezno, samo navzgor)
```
`stanje` in `poskusi` dodaja `nacrt.py` sam. Preverjanje formata: `python .claude/varcno/nacrt.py preveri`.

## Merjenje: ali je res cenejše in ali so agenti na pravem modelu
```bash
python .claude/varcno/preveri_iskalca.py --vsi
```
Za vsakega agenta izpiše `V REDU` ali `POZOR` (če Claude Code ni upošteval modela v definiciji agenta). Nato:
```bash
python .claude/varcno/porocilo.py --po-modelih
```
Pokaže, koliko odgovorov, tokenov in USD je šlo na Haiku, Sonnet in Opus.

## Pošteno o prihranku
- Haiku je ~40-krat cenejši od Opusa, Sonnet samo ~2-krat. Največ prihrani lahko delo na Haiku; delegiranje na Sonnet prinese manj.
- Vsak agent začne brez konteksta. Pri zelo majhnih opravilih je ceneje, da jih opravi vodilna seja sama (`obseg: majhen`).
- Največji strošek je običajno dolg kontekst vodilne seje; zato vodi izvajanje cenejši model, ne Opus. Pri prvem preizkusu doma je vodilna seja vsa tekla na Opusu (~2 USD, večinoma branje predpomnilnika), izvajalci na Haiku in Sonnet pa skoraj nič: prihranek je odvisen od modela vodilne seje.
- Opusa, ki rešuje težka opravila, ne zamenjaš; kakovost ima prednost pred ceno.

## Preizkus (predlog)
Vzemi majhen projekt s ~6 opravili (2 lahka, 2 srednja, 2 težka) in ga naredi dvakrat v ločenih sejah: (A) vse v eni seji na Opusu, brez `/nacrt`; (B) z `/nacrt` in `/izvedi`. Primerjaj `porocilo.py --po-modelih` in preveri, da testi v obeh primerih prehajajo. En zagon ima veliko šuma; ponovi vsaj dvakrat.

## Kar še ni preizkušeno v živo
Agentov `izvajalec-*` in skillov `/nacrt` in `/izvedi` nisem mogel zagnati v seji, v kateri so nastali (naložijo se ob začetku seje). Preizkušeni so: razčlenjevanje in preverjanje načrta, usmerjanje po modelu, stopnjevanje in vodenje stanja (testi in poskusna zanka), ne pa obnašanje modelov v pravi seji. Prvi pravi zagon naj bo na majhnem projektu.
