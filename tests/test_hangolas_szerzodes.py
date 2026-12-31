"""A záró projekt hangolási szerződése (26. blokk). Nem a projekted témáját nézi, hanem azt, hogy a kód tiszta-e
(ruff a CI-ben), a prompt fájlból jön-e és verziózott-e, és hogy a hangolás mérhetően javított-e valamin
(teljesitmeny.yaml: előtte → keret, és a mérés tartja a keretet).
NE módosítsd – ha valami nem illik a projektedhez, beszéld meg a tanárral."""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from app import api
from app.adatbazis import Adatbazis
from app.meres import betolt, merni
from app.promptok import PROMPTOK, mind

ROOT = Path(__file__).resolve().parent.parent
JAVULAS = 0.8                 # legalább 20%-kal jobb keret az egyik mutatóban
CI_TURES_MS = 50              # a GitHub gépe lassabb lehet: a p95-keretre ennyi ráhagyás (és legfeljebb háromszoros)


@pytest.fixture(scope="module")
def teljesitmeny():
    return betolt(ROOT / "teljesitmeny.yaml")


@pytest.fixture(scope="module")
def meres(teljesitmeny):
    try:
        return merni(api, Adatbazis, betolt(ROOT / "validacio.yaml"), teljesitmeny.get("esetek") or [],
                     int(teljesitmeny.get("ismetles", 20)))
    except (ValueError, RuntimeError) as e:
        return e                                  # a teszt írja ki, mi a baj


def lefutott(meres):
    if isinstance(meres, Exception):
        pytest.fail(f"A mérés nem fut: {meres}")
    return meres


# ---------------------------------------------------------------- kódminőség
def test_ruff_tiszta():
    try:
        r = subprocess.run([sys.executable, "-m", "ruff", "check", str(ROOT), "--output-format", "concise"],
                           capture_output=True, text=True, cwd=ROOT, timeout=120)
    except FileNotFoundError:
        pytest.fail("A ruff nincs telepítve: python -m pip install ruff")
    assert "No module named ruff" not in r.stderr, "A ruff nincs telepítve: python -m pip install ruff"
    assert r.returncode == 0, "python -m ruff check . – javítsd ezeket:\n" + "\n".join(r.stdout.splitlines()[:25])


def test_ruff_a_ci_ben():
    req = (ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert re.search(r"^ruff\b", req, re.M), "requirements.txt: ruff hiányzik."
    ci = "\n".join(f.read_text(encoding="utf-8") for f in (ROOT / ".github" / "workflows").glob("*.y*ml"))
    assert "ruff check" in ci, "A CI-ben, a pytest előtt: - run: python -m ruff check ."


# ---------------------------------------------------------------- prompt
def sajat_promptok() -> dict:
    return {nev: v for nev, v in mind().items() if "pelda" not in nev.lower()}


def test_prompt_fajlbol_verziozva():
    assert not (PROMPTOK / "pelda.md").exists(), "Töröld a promptok/pelda.md-t, ha a saját promptod kész."
    p = sajat_promptok()
    assert p, "Tedd a rendszerpromptot a promptok/ mappába (pl. promptok/rendszer.md), verziófejléccel."
    for nev, (fej, szoveg) in p.items():
        assert re.fullmatch(r"\d+", fej.get("verzio", "")), f"promptok/{nev}.md: a fejlécben verzio: <szám> kell."
        assert len(szoveg) >= 40, f"promptok/{nev}.md: üres vagy túl rövid prompt."


def test_a_prompt_fajlbol_jut_a_modellhez(meres):
    kontextus = "\n".join(lefutott(meres).kontextusok)
    for nev, (_, szoveg) in sajat_promptok().items():
        reszlet = json.dumps(szoveg.splitlines()[0].strip(), ensure_ascii=False)[1:-1][:60]
        assert reszlet in kontextus, f"promptok/{nev}.md nem jut el a modellhez – a kód még a régi, beégetett promptot használja?"


def test_promptnaplo():
    t = (ROOT / "PROMPTNAPLO.md").read_text(encoding="utf-8")
    assert "pelda" not in t.lower() and "PÉLDA" not in t and "___" not in t, "A PROMPTNAPLO.md még a példa."
    reszek = re.split(r"\n## (?=v\d)", t)[1:]
    assert len(reszek) >= 2, "Legalább 2 verzió kell a naplóban: ## v1 … és ## v2 …"
    for r in reszek:
        assert "**Mérés:**" in r and re.search(r"\d", r.split("**Mérés:**", 1)[1].split("\n")[0]), \
            f"## {r.splitlines()[0]}: a **Mérés:** sorba számok kellenek."


# ---------------------------------------------------------------- teljesítmény
def test_teljesitmeny_formaja(teljesitmeny):
    assert "pelda" not in teljesitmeny, "A teljesitmeny.yaml még a példa – töröld a pelda: sort."
    assert len(teljesitmeny.get("esetek") or []) >= 2, "Legalább 2 eset kell a méréshez a validacio.yaml-ból."
    e, k = teljesitmeny.get("elotte") or {}, teljesitmeny.get("koltsegvetes") or {}
    for kulcs in ("p95_ms", "kontextus_token_max"):
        assert float(e.get(kulcs) or 0) > 0 and float(k.get(kulcs) or 0) > 0, f"elotte és koltsegvetes: {kulcs} (a mért szám)."
    javult = [kulcs for kulcs in ("p95_ms", "kontextus_token_max") if float(k[kulcs]) <= JAVULAS * float(e[kulcs])]
    assert javult, "A keret legalább az egyik mutatóban 20%-kal jobb legyen, mint az előtte mért érték – ez a hangolás."


def test_a_meres_tartja_a_keretet(teljesitmeny, meres):
    meres = lefutott(meres)
    k = teljesitmeny.get("koltsegvetes") or {}
    assert meres.kontextus_token_max <= float(k.get("kontextus_token_max", 0)), \
        f"A kontextus {meres.kontextus_token_max} token, a keret {k.get('kontextus_token_max')} – python teljesitmeny_futtat.py --reszletes"
    hatar = max(3 * float(k.get("p95_ms", 0)), float(k.get("p95_ms", 0)) + CI_TURES_MS)
    assert meres.p95_ms <= hatar, f"p95 = {meres.p95_ms} ms, a keret {k.get('p95_ms')} ms (ráhagyással {hatar:.0f} ms)."


# ---------------------------------------------------------------- napló
def test_haladasi_naplo_26():
    md = (ROOT / "HALADAS.md").read_text(encoding="utf-8")
    resz = md.split("## 26. blokk", 1)[1].split("\n## ", 1)[0] if "## 26. blokk" in md else ""
    assert resz and "TODO" not in resz, "Töltsd ki a HALADAS.md 26. blokkos részét (minta: HANGOLAS.md vége)."
    assert re.search(r"\*\*Lezárt hibajegyek:\*\*\s*\S", resz), "**Lezárt hibajegyek:** melyik hibajegyeket zártátok le (#…), vagy hogy miért nem."
    assert re.search(r"\*\*Előtte → utána:\*\*.*\d.*→.*\d", resz), "**Előtte → utána:** a mért számok (pl. 480 → 360 token)."
    assert re.search(r"\*\*Állapot:\*\*\s*(zöld|sárga|piros)\b", resz), "Az állapot: zöld, sárga vagy piros."
