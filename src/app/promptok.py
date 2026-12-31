"""A promptok fájlból (26. blokk): promptok/<nev>.md, a fejlécben a verzióval.

    ---
    verzio: 2
    ---
    A Bolyai házirend-kalauza vagy. …

Használat:  from .promptok import prompt
            RENDSZER = prompt("rendszer")

Miért fájlban? A prompt a termék része, nem a kód része: külön verziózható, a változásai a git-előzményben és a
PROMPTNAPLO.md-ben követhetők, és a mérés megmondja, melyik verzió a jobb.
"""
import re
from functools import lru_cache
from pathlib import Path

PROMPTOK = Path(__file__).resolve().parents[2] / "promptok"
FEJLEC = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)


def _bont(szoveg: str) -> tuple[dict, str]:
    m = FEJLEC.match(szoveg)
    if not m:
        return {}, szoveg.strip()
    adat = {}
    for sor in m[1].splitlines():
        kulcs, _, ertek = sor.partition(":")
        if kulcs.strip():
            adat[kulcs.strip()] = ertek.strip()
    return adat, szoveg[m.end():].strip()


@lru_cache
def prompt(nev: str, mappa: Path = PROMPTOK) -> str:
    """A prompt szövege, fejléc nélkül."""
    return _bont((mappa / f"{nev}.md").read_text(encoding="utf-8"))[1]


def verzio(nev: str, mappa: Path = PROMPTOK) -> str:
    return _bont((mappa / f"{nev}.md").read_text(encoding="utf-8"))[0].get("verzio", "")


def mind(mappa: Path = PROMPTOK) -> dict[str, tuple[dict, str]]:
    return {f.stem: _bont(f.read_text(encoding="utf-8")) for f in sorted(mappa.glob("*.md"))}
