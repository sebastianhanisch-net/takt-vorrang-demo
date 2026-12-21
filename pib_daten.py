"""Die vorgerechneten Läufe (data/messung.json, data/zeiten.json; tools/vorrechnen.py) und ihre Zusammenfassungen. Reine Funktionen."""

import json
from functools import lru_cache
from pathlib import Path

import pib_constants as C

ORDNER = Path(__file__).resolve().parent / "data"
TAKTE_GEZAEHLT = C.SCHRITTE - C.WARM


@lru_cache(maxsize=1)
def messung() -> dict:
    return json.loads((ORDNER / "messung.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def zeiten() -> dict:
    return json.loads((ORDNER / "zeiten.json").read_text(encoding="utf-8"))


def laeufe(verfahren: str, karte: str, n: int, anzahl: int = None) -> list:
    """Je Lauf [erreicht nach der Einschwingzeit, längste offene Anfahrt (, gescheiterte Planungen)] in der Reihenfolge der Seeds ab SEED_AB."""
    zelle = messung()[verfahren][karte][str(n)]
    return zelle if anzahl is None else zelle[:anzahl]


def durchsatz(zelle: list) -> float:
    """Mittel der erreichten Ziele je Takt über die Läufe."""
    return sum(w[0] for w in zelle) / (len(zelle) * TAKTE_GEZAEHLT)


def mit_langem_ziel(zelle: list) -> int:
    """Läufe, in denen ein Ziel mindestens SCHWELLE Takte offen war."""
    return sum(w[1] >= C.SCHWELLE for w in zelle)


def zeile(verfahren: str, karte: str, n: int, anzahl: int = None) -> dict:
    z = laeufe(verfahren, karte, n, anzahl)
    aus = {"n": n, "durchsatz": durchsatz(z), "lang": mit_langem_ziel(z), "laeufe": len(z), "laengste": max(w[1] for w in z)}
    if verfahren == "fenster":
        aus["fehlschlaege"] = sum(w[2] for w in z)
    return aus


def kurve(verfahren: str, karte: str) -> list:
    """Zeilen über das Raster der Fahrzeugzahlen; bei PIBT und N_SCHWELLE nur die ersten SEEDS_KURVE Läufe (gleiche Zahl je Punkt)."""
    raster = C.N_RASTER if verfahren == "pibt" else C.N_FENSTER
    anzahl = C.SEEDS_KURVE if verfahren == "pibt" else C.SEEDS_FENSTER
    return [zeile(verfahren, karte, n, anzahl) for n in raster]


def bestes(zeilen: list) -> dict:
    """Zeile mit dem größten Durchsatz (bei Gleichstand die kleinere Fahrzeugzahl)."""
    return max(zeilen, key=lambda z: (z["durchsatz"], -z["n"]))


def naechstes_n(n: int, raster=C.N_RASTER) -> int:
    """Nächster Rasterpunkt (bei gleichem Abstand der kleinere)."""
    return min(raster, key=lambda m: (abs(m - n), m))


def zeit_ms(verfahren: str, n: int) -> float:
    return zeiten()[verfahren][str(n)]
