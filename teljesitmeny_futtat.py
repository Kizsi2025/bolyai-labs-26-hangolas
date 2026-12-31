"""Teljesítménymérés (26. blokk).

    python teljesitmeny_futtat.py                 # a teljesitmeny.yaml szerint, a keretekkel összevetve
    python teljesitmeny_futtat.py --reszletes     # + a legnagyobb kontextus üzenetenként: mi foglalja a helyet?

A modell forgatott: a mért idő a TE kódod ideje, a modell válaszideje nélkül. Élesben ehhez jön a modell ideje,
ami nagyjából a kontextus méretével nő.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from app import api  # noqa: E402
from app.adatbazis import Adatbazis  # noqa: E402
from app.meres import betolt, legnagyobb_kontextus, merni, osszegzes  # noqa: E402


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--reszletes", action="store_true")
    p.add_argument("--ismetles", type=int)
    a = p.parse_args()
    t = betolt(ROOT / "teljesitmeny.yaml")
    v = betolt(ROOT / "validacio.yaml")
    m = merni(api, Adatbazis, v, t.get("esetek") or [], a.ismetles or int(t.get("ismetles", 20)))
    print(f"Mérés: {', '.join(t.get('esetek') or [])} · {m.kerdesek} kérés · forgatott modell\n")
    print(osszegzes(m, t.get("koltsegvetes")))
    if t.get("elotte"):
        e = t["elotte"]
        print(f"\nElőtte: p95 {e.get('p95_ms')} ms · kontextus max {e.get('kontextus_token_max')} token")
    if a.reszletes:
        print("\nA legnagyobb kontextus:\n" + legnagyobb_kontextus(m))


if __name__ == "__main__":
    main()
