"""Teljesítménymérés (26. blokk): mennyi ideig tart egy kérés, és mekkora kontextust kap a modell.

A mérés úgy fut, mint egy élő szerver: EGY adatbázis az egész mérésre, a kérések egymás után. A modell a
validacio.yaml eseteinek forgatott modellje – így a mért idő a TE kódod ideje (RAG, adatbázis, ágens, védelem),
a modell válaszideje nélkül. A kontextus a modellnek hívásonként elküldött üzenetek és eszközleírások mérete,
becsült tokenben (karakter / 4) – ez a költség és a modell válaszidejének legnagyobb tényezője.
"""
import json
import statistics
import time
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from fastapi.testclient import TestClient

from .validacio import ForgatottLLM, Rogzito


@dataclass
class Meres:
    elso_ms: float
    p50_ms: float
    p95_ms: float
    kontextus_token_max: int
    kontextus_token_atlag: int
    modellhivas_atlag: float
    kerdesek: int
    kontextusok: list[str] = field(default_factory=list, repr=False)


def becsult_token(szoveg: str) -> int:
    return round(len(szoveg) / 4)


def betolt(ut: str | Path) -> dict:
    return yaml.safe_load(Path(ut).read_text(encoding="utf-8")) or {}


def _p(ertekek: list[float], q: float) -> float:
    s = sorted(ertekek)
    return s[min(len(s) - 1, round(q * (len(s) - 1)))] if s else 0.0


def merni(api, Adatbazis, validacio: dict, nevek: list[str], ismetles: int = 20) -> Meres:
    esetek = {e.get("nev"): e for e in validacio.get("esetek") or []}
    hianyzik = [n for n in nevek if n not in esetek]
    if hianyzik:
        raise ValueError(f"Nincs ilyen eset a validacio.yaml-ban: {hianyzik}")
    metodus, _, ut = str(validacio.get("vegpont", "POST /kerdesek")).partition(" ")
    mezo = validacio.get("kerdes_mezo", "szoveg")
    db = Adatbazis(":memory:")
    aktualis: dict = {}
    regi = dict(api.app.dependency_overrides)
    api.app.dependency_overrides = {**regi, api.get_db: lambda: db, api.get_llm: lambda: aktualis["llm"]}
    idok, kontextusok, hivasok = [], [], []
    try:
        with TestClient(api.app, raise_server_exceptions=False) as k:
            for i in range(ismetles):
                for nev in nevek:
                    e = esetek[nev]
                    aktualis["llm"] = Rogzito(ForgatottLLM(e.get("lepesek") or []))
                    torzs = e["torzs"] if "torzs" in e else {mezo: e.get("kerdes", "")}
                    kezdet = time.perf_counter()
                    r = k.request(metodus.upper(), ut.strip(), json=torzs)
                    idok.append((time.perf_counter() - kezdet) * 1000)
                    if r.status_code >= 500:
                        raise RuntimeError(f"{nev}: a szerver {r.status_code}-at adott – előbb a validáció legyen zöld.")
                    kontextusok += aktualis["llm"].hivasok
                    hivasok.append(len(aktualis["llm"].hivasok))
    finally:
        api.app.dependency_overrides = regi
    tokenek = [becsult_token(c) for c in kontextusok] or [0]
    tobbi = idok[1:] or idok
    return Meres(round(idok[0], 1), round(statistics.median(tobbi), 1), round(_p(tobbi, 0.95), 1),
                 max(tokenek), round(statistics.mean(tokenek)), round(statistics.mean(hivasok), 2), len(idok), kontextusok)


def osszegzes(m: Meres, koltsegvetes: dict | None = None) -> str:
    kv = koltsegvetes or {}
    def sor(nev, ertek, kulcs, egyseg):
        hatar = kv.get(kulcs)
        jel = "" if hatar is None else ("  ✓" if ertek <= hatar else "  ✗") + f" (keret: {hatar} {egyseg})"
        return f"{nev:<34}{ertek:>10} {egyseg}{jel}"
    return "\n".join([
        f"{'kérések':<34}{m.kerdesek:>10}",
        f"{'első kérés (bemelegedés)':<34}{m.elso_ms:>10} ms",
        sor("medián (p50)", m.p50_ms, "p50_ms", "ms"),
        sor("p95", m.p95_ms, "p95_ms", "ms"),
        sor("kontextus / modellhívás, max", m.kontextus_token_max, "kontextus_token_max", "token"),
        f"{'kontextus / modellhívás, átlag':<34}{m.kontextus_token_atlag:>10} token",
        f"{'modellhívás / kérés':<34}{m.modellhivas_atlag:>10}",
    ])


def legnagyobb_kontextus(m: Meres) -> str:
    """A legnagyobb elküldött kontextus, olvasható formában – innen látszik, mi foglalja a helyet."""
    if not m.kontextusok:
        return ""
    c = max(m.kontextusok, key=len)
    try:
        uzenetek = json.loads(c[: c.rindex("][") + 1]) if "][" in c else json.loads(c)
    except ValueError:
        return c[:3000]
    sorok = []
    for u in uzenetek:
        tartalom = u.get("content") or json.dumps(u.get("tool_calls"), ensure_ascii=False)
        sorok.append(f"--- {u.get('role')} · ~{becsult_token(str(tartalom))} token\n{str(tartalom)[:600]}")
    return "\n".join(sorok)
