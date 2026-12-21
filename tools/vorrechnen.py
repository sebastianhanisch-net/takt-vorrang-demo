"""Vorrechnung für die Experimente (zu teuer für einen Klick in der App).

    python tools/vorrechnen.py            data/messung.json neu rechnen und schreiben (höchstens 3 Prozesse)
    python tools/vorrechnen.py --check    alles neu rechnen und mit der Datei vergleichen (nichts schreiben)
    python tools/vorrechnen.py --zeiten   data/zeiten.json neu messen (ein Prozess; Zeiten hängen vom Rechner ab, kein --check)

data/messung.json enthält je Lauf ganze Zahlen: bei PIBT [erreichte Ziele in Takt 200 bis 799, längste Zeit, die ein Ziel offen war],
bei der Fensterplanung zusätzlich die Zahl der gescheiterten Planungen. Gleiche Zahlen auf jeder Plattform (nur Ganzzahlen, SplitMix64)."""

import json
import platform
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import pib_constants as C  # noqa: E402
import pib_live as L  # noqa: E402
from agv_verfahren import lauf  # noqa: E402

DATEI = ROOT / "data" / "messung.json"
ZEITEN = ROOT / "data" / "zeiten.json"
PROZESSE = 3


def rechne(auftrag):
    """Ein Lauf: (verfahren, karte, n, seed) -> [erreicht, längste offene Anfahrt] (+ gescheiterte Fensterplanungen)."""
    verfahren, name, n, seed = auftrag
    e = lauf(L.karte(name), verfahren, n, seed, C.SCHRITTE, C.WARM)
    aus = [e.erreicht, e.laengste_anfahrt]
    return aus + [e.plan_fehlschlaege] if verfahren == "fenster" else aus


def auftraege():
    aus = []
    for name in C.KARTEN:
        aus += [("pibt", name, n, C.SEED_AB + s) for n in C.N_RASTER for s in range(C.SEEDS_SCHWELLE if n == C.N_SCHWELLE else C.SEEDS_KURVE)]
        aus += [("fenster", name, n, C.SEED_AB + s) for n in C.N_FENSTER for s in range(C.SEEDS_FENSTER)]
    return aus


def bauen(ergebnisse):
    daten = {"format": 1, "schritte": C.SCHRITTE, "warm": C.WARM, "seed_ab": C.SEED_AB, "pibt": {}, "fenster": {}}
    for (verfahren, name, n, _), werte in zip(auftraege(), ergebnisse):
        daten[verfahren].setdefault(name, {}).setdefault(str(n), []).append(werte)
    return daten


def text(daten):
    return json.dumps(daten, separators=(",", ":"), sort_keys=True) + "\n"


def zeiten():
    """Median aus ZEIT_WIEDERHOLUNGEN Messungen je Fahrzeugzahl, Gänge, ein Prozess."""
    daten = {"format": 1, "rechner": "%s, Python %s" % (platform.system(), platform.python_version()), "takte": C.SCHRITTE,
             "wiederholungen": C.ZEIT_WIEDERHOLUNGEN, "pibt": {}, "fenster": {}}
    for verfahren, liste in (("pibt", C.N_ZEIT_PIBT), ("fenster", C.N_ZEIT_FENSTER)):
        for n in liste:
            werte = sorted(L.zeit_je_takt(verfahren, n, "gaenge", C.SEED_AB, C.SCHRITTE)[0] for _ in range(C.ZEIT_WIEDERHOLUNGEN))
            daten[verfahren][str(n)] = round(werte[len(werte) // 2], 4)
            print(verfahren, n, [round(w, 4) for w in werte], flush=True)
    ZEITEN.write_text(json.dumps(daten, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print("GESAMT: Zeiten geschrieben nach %s" % ZEITEN)


def main():
    if "--zeiten" in sys.argv:
        DATEI.parent.mkdir(exist_ok=True)
        zeiten()
        return
    liste = auftraege()
    with Pool(PROZESSE) as p:
        ergebnisse = p.map(rechne, liste, chunksize=2)
    neu = text(bauen(ergebnisse))
    if "--check" in sys.argv:
        gleich = DATEI.is_file() and DATEI.read_text(encoding="utf-8") == neu
        print("GESAMT: %d Läufe geprüft, %d Fehler" % (len(liste), 0 if gleich else 1))
        sys.exit(0 if gleich else 1)
    DATEI.parent.mkdir(exist_ok=True)
    DATEI.write_text(neu, encoding="utf-8", newline="\n")
    print("GESAMT: %d Läufe geschrieben nach %s" % (len(liste), DATEI))


if __name__ == "__main__":
    main()
