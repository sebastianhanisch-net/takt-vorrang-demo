"""Die Live-Rechnung eines Klicks: ein PIBT-Lauf, die offenen Ziele darin, die Rechenzeit je Takt neben der Fensterplanung und die
Szenen der Draufsicht. Dazu die einmalige Aufgabe auf zwei Kleinstkarten (Voraussetzung der Zusage).

Die Verfahren selbst stehen im gemeinsamen Kern der Linie (`agv_verfahren`), hier wird nur aufgerufen und ausgewertet."""

from dataclasses import dataclass
from functools import lru_cache
from time import perf_counter

import pib_constants as C
from agv_bewegung import pruefe_takt
from agv_karte import karte_aus_bild, standard_karte
from agv_rng import Zufall
from agv_szene import szene
from agv_verfahren import lauf, pibt_reihenfolge, pibt_schritt


@dataclass(frozen=True)
class Kennzahlen:
    """Was die App von einem Lauf über SCHRITTE Takte zeigt."""

    durchsatz: float                    # erreichte Ziele je Takt, Takte WARM .. SCHRITTE-1
    erreicht_gesamt: int                # erreichte Ziele in allen Takten
    laengste: int                       # längste Zeit (Takte), die ein Ziel offen war
    fahrzeug: int                       # welches Fahrzeug dieses Ziel hatte (ab 0 gezählt)
    ab: int                             # Takt, in dem dieses Ziel vergeben wurde
    offen: bool                         # am Ende des Laufs noch nicht erreicht
    lange: int                          # Fahrzeuge mit einem Ziel, das mindestens SCHWELLE Takte offen war


def karte(name: str):
    """'gaenge' ist die Fläche der Linie, 'sackgassen' dieselbe mit zugestellten Gangstellen."""
    return standard_karte(sackgassen=name == "sackgassen")


@lru_cache(maxsize=None)
def durchmesser(name: str) -> int:
    """Längster kürzester Weg zwischen zwei Feldern der Karte."""
    k = karte(name)
    return max(max(k.dist(z)) for z in range(k.m))


def anfahrten(ziele: list) -> list:
    """Aus der Zielspur (Zustände 0 .. T) je Ziel: (Fahrzeug, vergeben im Takt, Dauer in Takten, am Ende noch offen).

    Ein neues Ziel ist nie das Feld, auf dem das Fahrzeug steht, also nie das eben erreichte: jeder Wechsel ist eine Ankunft."""
    ende = len(ziele) - 1
    aus = []
    for i in range(len(ziele[0])):
        ab = 0
        for t in range(1, ende + 1):
            if ziele[t][i] != ziele[t - 1][i]:
                aus.append((i, ab, t - ab, False))
                ab = t
        if ab < ende:
            aus.append((i, ab, ende - ab, True))
    return aus


def rechne(n: int, kartenname: str, seed: int) -> tuple:
    """(Kennzahlen, Spur) des PIBT-Laufs über SCHRITTE Takte; jeder Takt wird geprüft (keine Doppelbelegung, kein Sprung, kein Tausch)."""
    e = lauf(karte(kartenname), "pibt", n, seed, C.SCHRITTE, C.WARM, spur=True)
    alle = anfahrten(e.spur["ziel"])
    i, ab, dauer, offen = max(alle, key=lambda a: (a[2], -a[1], -a[0]))
    lange = len({a[0] for a in alle if a[2] >= C.SCHWELLE})
    return Kennzahlen(e.durchsatz, e.erreicht_gesamt, dauer, i, ab, offen, lange), e.spur


def zeit_je_takt(verfahren: str, n: int, kartenname: str, seed: int, takte: int) -> tuple:
    """(Millisekunden je Takt, gescheiterte Fensterplanungen). Die Entfernungen werden vorher berechnet, damit beide Verfahren sie schon haben."""
    k = karte(kartenname)
    for z in range(k.m):
        k.dist(z)
    anfang = perf_counter()
    e = lauf(k, verfahren, n, seed, takte, 0, pruefen=False)
    return (perf_counter() - anfang) * 1000 / takte, e.plan_fehlschlaege


def ausschnitt(spur: dict, kenn: Kennzahlen) -> tuple:
    """Zustände (von, bis) der Draufsicht: der Anfang; bei einem lange offenen Ziel die Zeit, ab der dessen Fahrzeug dort hängt."""
    if kenn.laengste < C.SCHWELLE_BILD:
        return 0, C.SZENE_TAKTE
    i = kenn.fahrzeug
    if kenn.offen:                                  # letzter Zustand, in dem das Fahrzeug noch woanders stand
        ende = spur["pos"][-1][i]
        t = len(spur["pos"]) - 1
        while t > kenn.ab and spur["pos"][t - 1][i] == ende:
            t -= 1
        von = max(0, t - C.SZENE_VORLAUF)
    else:
        von = kenn.ab
    von = min(von, C.SCHRITTE - C.SZENE_TAKTE)
    return von, von + C.SZENE_TAKTE


def _aelteste(ziele: list) -> list:
    """Je Zustand: wie viele Takte das am längsten offene Ziel schon offen ist."""
    seit = [0] * len(ziele[0])
    aus = [0]
    for t in range(1, len(ziele)):
        for i, z in enumerate(ziele[t]):
            if z != ziele[t - 1][i]:
                seit[i] = t
        aus.append(t - min(seit))
    return aus


def bild(kartenname: str, spur: dict, kenn: Kennzahlen) -> tuple:
    """(Szene, von, bis): das Fahrzeug mit dem höchsten Vorrang trägt den dicken Ring, wer geerbt hat einen zweiten Ring (kommt aus der Spur)."""
    von, bis = ausschnitt(spur, kenn)
    marken = [[[v.index(1), "hervor"]] for v in spur["vorrang"]]
    hervor = kenn.fahrzeug if kenn.laengste >= C.SCHWELLE_BILD else None
    zaehler = [["Ältestes offenes Ziel (Takte)", _aelteste(spur["ziel"])]]
    return szene(karte(kartenname), spur, von, bis, marken=marken, zaehler=zaehler, hervor=hervor), von, bis


# ---------------------------------------------------------------- Kleinstkarten: die einmalige Aufgabe
KLEIN = {
    "nische": (("...", "#.#"), ((0, 0), (2, 0)), ((2, 0), (0, 0))),          # Gang aus 3 Feldern mit Nische: kein Kreis
    "ring": (("...", ".#.", "..."), ((0, 0), (2, 0)), ((2, 0), (0, 0))),     # 8 Felder rund um einen Block: ein Kreis
}


def klein_lauf(name: str, seed: int, takte: int) -> tuple:
    """Zwei Fahrzeuge mit je einem festen Ziel (sie bleiben nach der Ankunft Teil der Planung, ihr Vorrang fällt auf null).

    Rückgabe (Karte, Spur, erste Ankunft je Fahrzeug oder None, erster Takt mit beiden gleichzeitig am Ziel oder None)."""
    bildzeilen, start, ziel = KLEIN[name]
    k = karte_aus_bild(list(bildzeilen))
    pos = [k.zelle(*p) for p in start]
    ziele = [k.zelle(*p) for p in ziel]
    rng = Zufall(seed)
    prio = [(0, rng.u64()) for _ in pos]

    def raenge():
        reihe = pibt_reihenfolge(prio)
        return [reihe.index(i) + 1 for i in range(len(prio))]

    spur = {"pos": [list(pos)], "ziel": [list(ziele)], "vorrang": [raenge()], "geerbt": [[]]}
    erste = [None] * len(pos)
    beide = None
    for t in range(takte):
        erbe = []
        neu = pibt_schritt(k, pos, ziele, prio, rng, erbe)
        pruefe_takt(k, pos, neu)
        pos = neu
        for i, p in enumerate(pos):
            if p == ziele[i] and erste[i] is None:
                erste[i] = t + 1
        if beide is None and pos == ziele:
            beide = t + 1
        prio = [(0 if pos[i] == ziele[i] else prio[i][0] + 1, prio[i][1]) for i in range(len(pos))]
        spur["pos"].append(list(pos))
        spur["ziel"].append(list(ziele))
        spur["vorrang"].append(raenge())
        spur["geerbt"].append(sorted({j for _, j in erbe}))
    return k, spur, erste, beide


@lru_cache(maxsize=None)
def klein_zaehlung(name: str) -> dict:
    """Über C.KLEIN_FOLGEN Zufallsfolgen (Seeds ab 0): wie oft erreicht jedes Fahrzeug sein Ziel, wie oft stehen beide zugleich dort."""
    jedes = keines = beide = 0
    spaet = 0
    for seed in range(C.KLEIN_FOLGEN):
        _, _, erste, zugleich = klein_lauf(name, seed, C.KLEIN_TAKTE)
        if None not in erste:
            jedes += 1
            spaet = max(spaet, max(erste))
        keines += all(e is None for e in erste)
        beide += zugleich is not None
    return {"folgen": C.KLEIN_FOLGEN, "takte": C.KLEIN_TAKTE, "jedes": jedes, "keines": keines, "beide": beide, "spaetestens": spaet}


def klein_bilder(seed: int) -> list:
    """[(Titel, Szene), (Titel, Szene)] für die beiden Kleinstkarten."""
    aus = []
    for name, titel in (("nische", "Gang mit Nische (kein Kreis)"), ("ring", "Ring um einen Block (ein Kreis)")):
        k, spur, _, _ = klein_lauf(name, seed, C.KLEIN_SZENE)
        aus.append((titel, szene(k, spur, hervor=1)))                      # Fahrzeug 2 vorausgewählt, sein Ziel ist zu sehen
    return aus
