"""Orakel auf anderem Rechenweg: PIBT ein zweites Mal geschrieben (ohne Rekursion, mit eigenem Stapel, eigener SplitMix64, eigener Breitensuche und
eigenen Nachbarlisten), Voraussetzung der Zusage mit networkx (keine Brücke = jedes benachbarte Paar liegt auf einem Kreis), Kleinstkarten mit
vollständiger Zustandssuche über alle Zufallsentscheidungen."""

from collections import deque
from itertools import permutations, product

import networkx as nx
import pytest

import pib_constants as C
import pib_live as L
from agv_karte import karte_aus_bild
from agv_verfahren import lauf

M = (1 << 64) - 1


class SplitMix:
    def __init__(self, seed):
        self.z = seed & M

    def naechste(self):
        self.z = (self.z + 0x9E3779B97F4A7C15) % (1 << 64)
        a = self.z
        a = (a ^ (a >> 30)) * 0xBF58476D1CE4E5B9 % (1 << 64)
        a = (a ^ (a >> 27)) * 0x94D049BB133111EB % (1 << 64)
        return a ^ (a >> 31)

    def mische(self, werte):
        i = len(werte) - 1
        while i > 0:
            j = self.naechste() % (i + 1)
            werte[i], werte[j] = werte[j], werte[i]
            i -= 1
        return werte


class Netz:
    """Nachbarlisten allein aus den Koordinaten (rechts, links, unten, oben), Entfernungen per eigener Breitensuche."""

    def __init__(self, zellen):
        orte = {tuple(p): k for k, p in enumerate(zellen)}
        self.m = len(zellen)
        self.nach = [[orte[(x + dx, y + dy)] for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (x + dx, y + dy) in orte] for x, y in zellen]
        self._d = {}

    def abstand(self, ziel):
        if ziel not in self._d:
            d = {ziel: 0}
            q = deque([ziel])
            while q:
                a = q.popleft()
                for b in self.nach[a]:
                    if b not in d:
                        d[b] = d[a] + 1
                        q.append(b)
            self._d[ziel] = d
        return self._d[ziel]


def takt(netz, pos, ziele, wart, eps, kandidaten):
    """Ein Takt PIBT mit eigenem Stapel. `kandidaten(i)` liefert die Felder des Fahrzeugs i in der Reihenfolge, in der es sie probiert."""
    n = len(pos)
    auf = {p: i for i, p in enumerate(pos)}
    neu = [None] * n
    weg = set()
    for start in sorted(range(n), key=lambda i: (-wart[i], eps[i])):
        if neu[start] is not None:
            continue
        stapel = [(start, None, iter(kandidaten(start)))]
        antwort = None                                              # Ergebnis des zuletzt beendeten Aufrufs
        while stapel:
            i, schieber, rest = stapel[-1]
            if antwort is True:
                stapel.pop()
                continue
            antwort = None
            for c in rest:
                if c in weg or (schieber is not None and c == pos[schieber]):
                    continue
                neu[i] = c
                weg.add(c)
                j = auf.get(c)
                if j is not None and j != i and neu[j] is None:
                    stapel.append((j, i, iter(kandidaten(j))))
                    break
                antwort = True
                stapel.pop()
                break
            else:
                neu[i] = pos[i]
                weg.add(pos[i])
                antwort = False
                stapel.pop()
    return neu


def nachrechnen(netz, n, seed, takte):
    """Der ganze Lauf: Start, Ziele, Vorrang, Gleichstände."""
    rng = SplitMix(seed)
    pos = rng.mische(list(range(netz.m)))[:n]
    folgen = [SplitMix(seed * 1000003 + i) for i in range(n)]

    def ziel_neu(i):
        z = pos[i]
        while z == pos[i]:
            z = folgen[i].naechste() % netz.m
        return z

    ziele = [ziel_neu(i) for i in range(n)]
    eps = [rng.naechste() for _ in range(n)]
    wart = [0] * n
    verlauf = [list(pos)]
    for _ in range(takte):
        def kandidaten(i):
            c = [pos[i], *netz.nach[pos[i]]]
            rng.mische(c)
            d = netz.abstand(ziele[i])
            return sorted(c, key=d.__getitem__)

        pos = takt(netz, pos, ziele, wart, eps, kandidaten)
        verlauf.append(list(pos))
        fertig = []
        for i in range(n):
            if pos[i] == ziele[i]:
                wart[i] = 0
                fertig.append(i)
            else:
                wart[i] += 1
        for i in fertig:
            ziele[i] = ziel_neu(i)
    return verlauf


@pytest.mark.parametrize("kartenname,n,seed", [("gaenge", 4, 1), ("gaenge", 32, 1), ("gaenge", 100, 7), ("sackgassen", 16, 2),
                                               ("sackgassen", 64, 31400)])
def test_zweite_umsetzung_bitgleich(kartenname, n, seed):
    karte = L.karte(kartenname)
    erwartet = lauf(karte, "pibt", n, seed, 400, 100, spur=True).spur["pos"]
    assert nachrechnen(Netz(karte.zellen), n, seed, 400) == erwartet


def test_zweite_umsetzung_auf_zufallskarten():
    zufall = SplitMix(99)
    geprueft = 0
    while geprueft < 60:
        b, h = 3 + zufall.naechste() % 4, 2 + zufall.naechste() % 3
        bild = ["".join("#" if zufall.naechste() % 4 == 0 else "." for _ in range(b)) for _ in range(h)]
        try:
            karte = karte_aus_bild(bild)
        except ValueError:
            continue
        if karte.m < 3:
            continue
        n = 1 + zufall.naechste() % (karte.m - 1)
        seed = zufall.naechste() % 1000
        e = lauf(karte, "pibt", n, seed, 60, 0, spur=True)
        assert nachrechnen(Netz(karte.zellen), n, seed, 60) == e.spur["pos"], (bild, n, seed)
        geprueft += 1


def test_jeder_takt_ist_regelgerecht():
    """Eigene Prüfung, unabhängig von pruefe_takt: keine Doppelbelegung, nur Nachbarfelder, kein Platztausch."""
    for kartenname in C.KARTEN:
        karte = L.karte(kartenname)
        netz = Netz(karte.zellen)
        pos = lauf(karte, "pibt", 80, 3, 400, 100, spur=True, pruefen=False).spur["pos"]
        for alt, neu in zip(pos, pos[1:]):
            assert len(set(neu)) == len(neu)
            assert all(a == b or b in netz.nach[a] for a, b in zip(alt, neu))
            wechsel = {(a, b) for a, b in zip(alt, neu) if a != b}
            assert not any((b, a) in wechsel for a, b in wechsel)


def _graph(karte):
    return nx.Graph((a, b) for a in range(karte.m) for b in karte.nach[a])


def test_voraussetzung_der_zusage_mit_networkx():
    assert not nx.has_bridges(_graph(L.karte("gaenge"))) and nx.is_biconnected(_graph(L.karte("gaenge")))
    assert nx.has_bridges(_graph(L.karte("sackgassen")))
    for name, hat in (("nische", True), ("ring", False)):
        assert nx.has_bridges(_graph(karte_aus_bild(list(L.KLEIN[name][0])))) is hat


def test_durchmesser_mit_networkx():
    for name in C.KARTEN:
        assert L.durchmesser(name) == nx.diameter(_graph(L.karte(name)))


@pytest.mark.parametrize("n,seed", [(8, 1), (32, 1), (100, 4), (160, 9)])
def test_hoechster_vorrang_kommt_jeden_takt_naeher(n, seed):
    """Prüfbare Folge der Zusage auf Karten ohne Brücken (hier: die Gänge); Entfernungen mit eigener Breitensuche."""
    karte = L.karte("gaenge")
    netz = Netz(karte.zellen)
    e = lauf(karte, "pibt", n, seed, 800, 200, spur=True)
    for t in range(800):
        i = e.spur["vorrang"][t].index(1)
        d = netz.abstand(e.spur["ziel"][t][i])
        assert d[e.spur["pos"][t + 1][i]] == d[e.spur["pos"][t][i]] - 1, t
    assert e.laengste_anfahrt <= L.durchmesser("gaenge") * n


def test_zusage_auf_kleinen_karten_ohne_bruecke():
    """Jede Karte ohne Brücke, jede Fahrzeugzahl bis zur Feldzahl minus 1: kein Ziel länger offen als diam mal n."""
    for bild in (["...", ".#.", "..."], ["....", "...."], ["...", "...", "..."], [".....", ".#.#.", "....."]):
        karte = karte_aus_bild(bild)
        g = _graph(karte)
        assert not nx.has_bridges(g)
        diam = nx.diameter(g)
        for n in range(1, karte.m):
            for seed in range(5):
                e = lauf(karte, "pibt", n, seed, 300, 0)
                assert e.laengste_anfahrt <= diam * n, (bild, n, seed, e.laengste_anfahrt)


def _erreichbare(name):
    """Alle Stellungen, die PIBT auf einer Kleinstkarte aus dem Start erreichen kann, für beide Vorrangfolgen und jede Gleichstandsentscheidung,
    solange keines der beiden am Ziel war: dann warten beide gleich lang, und allein die feste Zufallszahl (`eps`) ordnet sie."""
    bild, start, ziel = L.KLEIN[name]
    karte = karte_aus_bild(list(bild))
    netz = Netz(karte.zellen)
    s = tuple(karte.zelle(*p) for p in start)
    z = [karte.zelle(*p) for p in ziel]
    gesehen = set()
    for eps in ((0, 1), (1, 0)):
        offen, lokal = [s], {s}
        while offen:
            pos = offen.pop()
            folgen = []
            for i in (0, 1):
                d = netz.abstand(z[i])
                folgen.append({tuple(sorted(p, key=d.__getitem__)) for p in permutations([pos[i], *netz.nach[pos[i]]])})
            for a, b in product(*folgen):
                neu = tuple(takt(netz, list(pos), z, [0, 0], eps, lambda i: (a, b)[i]))
                if neu not in lokal:
                    lokal.add(neu)
                    offen.append(neu)
        gesehen |= lokal
    return gesehen, z


def test_nische_bei_keiner_zufallsentscheidung_erreicht_eines_sein_ziel():
    """Keine erreichbare Stellung hat ein Fahrzeug am Ziel, also bleibt die Annahme gleicher Wartezeit in jedem Lauf wahr (Induktion)."""
    stellungen, ziel = _erreichbare("nische")
    assert all(p[0] != ziel[0] and p[1] != ziel[1] for p in stellungen)


def test_nische_hat_trotzdem_eine_loesung():
    """Gemeinsame Zustandssuche (networkx): beide Fahrzeuge können die Enden tauschen."""
    bild, start, ziel = L.KLEIN["nische"]
    karte = karte_aus_bild(list(bild))
    nach = [[a, *karte.nach[a]] for a in range(karte.m)]
    g = nx.DiGraph()
    for p in product(range(karte.m), repeat=2):
        if p[0] == p[1]:
            continue
        for q in product(nach[p[0]], nach[p[1]]):
            if q[0] != q[1] and not (q[0] == p[1] and q[1] == p[0]):
                g.add_edge(p, q)
    s = tuple(karte.zelle(*p) for p in start)
    z = tuple(karte.zelle(*p) for p in ziel)
    assert nx.has_path(g, s, z)


def test_ring_jedes_erreicht_sein_ziel_aber_nie_beide_zugleich_in_den_folgen():
    zaehlung = L.klein_zaehlung("ring")
    assert zaehlung["jedes"] == 100 and zaehlung["beide"] == 0
