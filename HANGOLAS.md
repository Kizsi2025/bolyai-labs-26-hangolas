# 26. blokk – Hibajavítás, prompt-optimalizálás, teljesítményhangolás

Ez a csomag a záró projekted repójába kerül, a 25. blokk tesztjei mellé. A rendszer működik és tesztelt – most
**jobbá** teszed, és mérésekkel bizonyítod, hogy tényleg jobb lett. Közben a tesztek őriznek: ami zöld volt,
annak zöldnek is kell maradnia.

| | |
| --- | --- |
| **Hibajavítás** | a 25. blokk nyitva maradt hibajegyei; ruff a CI-ben – a gyanús kódot a gép is jelzi |
| **Prompt-optimalizálás** | a prompt fájlba kerül, verziószámmal; minden változás mérve, a PROMPTNAPLO.md-ben |
| **Teljesítményhangolás** | a válaszidő és a modellnek küldött kontextus mérése; keret, amit tartani kell |

| Fájl | |
| --- | --- |
| `ruff.toml` | kész: a kódminőség szabályai (a kész tanári modulokat nem nézi, a te kódodat igen) |
| `src/app/promptok.py` | kész: `prompt("rendszer")` – a prompt a `promptok/rendszer.md`-ből, verziófejléccel |
| `src/app/meres.py`, `teljesitmeny_futtat.py` | kész: válaszidő (p50, p95) és kontextusméret mérése |
| `promptok/` | **a te részed:** a rendszerpromptod (a `pelda.md` helyett) |
| `PROMPTNAPLO.md` | **a te részed:** legalább 2 verzió, mindegyik mérve |
| `teljesitmeny.yaml` | **a te részed:** előtte mért értékek és a keret |
| `requirements.txt`, `ci.yml` | **a te részed:** ruff a CI-ben |
| `tests/test_hangolas_szerzodes.py` | kész – nem szabad módosítani |

## 1. A csomag bemásolása és a kiinduló mérés

```powershell
Expand-Archive ..\bolyai-labs-26-hangolas.zip ..\csomag26
Copy-Item ..\csomag26\bolyai-labs-26-hangolas\* . -Recurse -Force
python -m pip install ruff
python -m pytest -q                 # 8 piros
python -m ruff check .              # mit talál a kódodban?
```

**Mérj, mielőtt bármit változtatsz.** Írd a `teljesitmeny.yaml`-ba a validacio.yaml legalább 2 esetének nevét
(a boldog utakat), aztán:

```powershell
python teljesitmeny_futtat.py
```

A p95 és a kontextus max értékét írd be az `elotte:` alá. Ez a kiindulás – ehhez méred a javulást.

## 2. Mit mér a mérés?

A modell forgatott, tehát a mért idő **a te kódod ideje** (RAG, adatbázis, ágens, védelem), a modell nélkül. Élesben
a válaszidő nagy részét a modell adja, és az a **kontextus méretével** nő: minden modellhívásnál elküldöd a
rendszerpromptot, az eszközleírásokat, az eddigi üzeneteket és az eszközök eredményét. Ez a költség is.

```powershell
python teljesitmeny_futtat.py --reszletes      # a legnagyobb kontextus üzenetenként: mi foglalja a helyet?
```

Hol szokott lenni a tartalék:
- **Eszközleírások:** minden hívásnál elmennek. Rövid, egyértelmű leírás elég – a hosszú magyarázat a promptba vagy sehova.
- **Felajánlott eszközök:** amit úgysem engedsz (pl. veszélyes eszköz jóváhagyó nélkül), azt fel se ajánld.
- **Rendszerprompt:** ismétlődő mondatok, udvariaskodás, példák, amikre nincs szükség.
- **Eszközeredmények:** hány találatot adsz vissza (`k`), és milyen hosszút?
- **Válaszidő:** ami minden kérésnél újra lefut, pedig elég lenne egyszer (pl. index-ellenőrzés, fájlolvasás).

## 3. A prompt fájlba kerül

1. Másold ki a rendszerpromptot a kódból a `promptok/rendszer.md`-be, fejléccel:
   ```markdown
   ---
   verzio: 1
   ---
   A … vagy. …
   ```
2. A kódban: `from .promptok import prompt` és `prompt("rendszer")` a régi változó helyett. Töröld a `promptok/pelda.md`-t.
3. Mérj (teljesítmény és validáció), írd be a PROMPTNAPLO.md-be: `## v1 – kiinduló`, `**Mérés:**` sor számokkal.
4. Javíts a prompton, emeld a verziót (`verzio: 2`), mérj újra, új bejegyzés: `## v2 – …`.

Ha egy teszt eltörik, mert a régi prompt szövegére épült: a tesztet a promptfájlhoz igazítsd
(`startswith(prompt("rendszer"))`), ne a prompt szövegét másold bele.

## 4. A keret

A hangolás után írd be a `koltsegvetes:` alá, amit tartani akarsz. A szerződés: legalább az egyik mutatóban 20%-kal
jobb, mint az `elotte:`, és a mérés tartja. A p95-re a teszt ráhagyást ad (a GitHub gépe lassabb lehet), a
kontextusra nem – az a géptől független.

## 5. Kódminőség és hibajegyek

```powershell
python -m ruff check .          # mit talál?
python -m ruff check . --fix    # a biztonságosan javíthatókat kijavítja
```

A `requirements.txt` végére: `ruff`. A CI-ben a pytest elé:

```yaml
      - run: python -m ruff check .
```

Gyakori találatok: `B904` (kivétel elkapása után `raise … from e`), `F401` (nem használt import), `C901` (túl
bonyolult függvény – bontsd kisebbekre; a tesztek őriznek), `E501` (140 karakternél hosszabb sor).
A 25. blokk nyitva maradt hibajegyeit zárd le: javítás, regressziós teszt, `fix: … (#2)` commit.

## 6. Napló és push

A `HALADAS.md` végére:

```markdown
## 26. blokk – Javítás és hangolás

**Lezárt hibajegyek:** #2, #3 – vagy ha nem volt nyitott, az.
**Előtte → utána:** kontextus max 480 → 322 token; p95 3,5 → 3,0 ms.
**Állapot:** zöld / sárga / piros
```

```powershell
python -m ruff check .
python -m pytest -q --cov=src/app
git add .
git status        # .env NEM lehet a listában!
git commit -m "refactor: prompt fájlból, hangolás és ruff (feladatkártya #26)"
git push
```

## Ha elakadsz

- **`No module named ruff`** – `python -m pip install ruff`, és a requirements.txt-be is.
- **`Nincs ilyen eset a validacio.yaml-ban`** – a `teljesitmeny.yaml` esetneveinek pontosan egyezniük kell.
- **`promptok/rendszer.md nem jut el a modellhez`** – a kód még a régi, beégetett változót használja.
- **`FileNotFoundError: …promptok/rendszer.md`** – a fájlnév és a `prompt("…")` neve egyezzen.
- **A prompt rövidítése után piros a validáció** – a viselkedés megváltozott! Nézd meg, melyik eset: ha a régi
  szövegre épült (`kontextusban`), igazítsd; ha valódi viselkedés romlott el, a prompt rövidítése túl sok volt.
- **A p95 mérésről mérésre ugrál** – a milliszekundumos mérés zajos. Mérj többször, és a keretet hagyd tágabbra.
