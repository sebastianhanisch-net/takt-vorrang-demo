"""Randfälle: offene Ziele aus Handspuren, Ausschnitt der Draufsicht, ein und zwei Fahrzeuge, volle Fläche, Gleichstände."""

import pytest

import pib_constants as C
import pib_daten as D
import pib_evaluation as ev
import pib_live as L
from agv_karte import karte_aus_bild
from agv_verfahren import lauf, pibt_reihenfolge


def test_anfahrten_von_hand():
    """Ein Fahrzeug: Ziel 5 bis Takt 2 (neues Ziel in Zustand 2), Ziel 7 bis zum Ende in Zustand 5. Zwei Fahrzeuge mit offenem Ziel."""
    ziele = [[5, 9], [5, 9], [7, 9], [7, 9], [7, 9], [7, 9]]
    assert L.anfahrten(ziele) == [(0, 0, 2, False), (0, 2, 3, True), (1, 0, 5, True)]


def test_ankunft_im_letzten_takt_laesst_kein_leeres_offenes_ziel():
    assert L.anfahrten([[1], [1], [2]]) == [(0, 0, 2, False)]


def test_anfahrten_gleich_der_laengsten_anfahrt_des_kerns():
    for name in C.KARTEN:
        e = lauf(L.karte(name), "pibt", 24, 5, 300, 0, spur=True)
        assert max(a[2] for a in L.anfahrten(e.spur["ziel"])) == e.laengste_anfahrt


def test_ein_fahrzeug_faehrt_immer_auf_kuerzestem_weg():
    """Allein: jedes Ziel wird nach genau seiner Weglänge erreicht, die längste Anfahrt ist höchstens der Durchmesser."""
    k = L.karte("gaenge")
    e = lauf(k, "pibt", 1, 3, 400, 0, spur=True)
    for _, ab, dauer, offen in L.anfahrten(e.spur["ziel"]):
        if not offen:
            assert dauer == k.dist(e.spur["ziel"][ab][0])[e.spur["pos"][ab][0]]
    assert e.laengste_anfahrt <= L.durchmesser("gaenge")


def test_zwei_fahrzeuge_auf_zwei_feldern_stehen_still():
    """Kleinste Karte, volle Belegung: ein Tausch ist verboten, also bewegt sich nichts, und nichts wirft."""
    k = karte_aus_bild([".."])
    e = lauf(k, "pibt", 2, 1, 20, 0, spur=True)
    assert all(p == e.spur["pos"][0] for p in e.spur["pos"]) and e.durchsatz == 0 and e.laengste_anfahrt == 20


def test_volle_flaeche_auf_einem_ring_dreht_sich():
    """Acht Fahrzeuge auf den acht Feldern eines Rings: nur alle gemeinsam im Kreis, ohne Regelverstoß."""
    k = karte_aus_bild(["...", ".#.", "..."])
    e = lauf(k, "pibt", 8, 2, 40, 0)
    assert e.erreicht_gesamt > 0


def test_gleichstand_im_vorrang_entscheidet_die_kleinere_zufallszahl():
    assert pibt_reihenfolge([(3, 9), (3, 2), (5, 7)]) == [2, 1, 0]


@pytest.mark.parametrize("laengste,offen,ab,erwartet", [
    (50, False, 0, (0, C.SZENE_TAKTE)),                              # nichts Langes: der Anfang
    (C.SCHWELLE_BILD, False, 300, (300, 500)),                       # lang, aber erreicht: ab der Vergabe
    (C.SCHWELLE_BILD, False, 750, (C.SCHRITTE - C.SZENE_TAKTE, C.SCHRITTE)),
])
def test_ausschnitt(laengste, offen, ab, erwartet):
    kenn = L.Kennzahlen(0.0, 0, laengste, 0, ab, offen, 0)
    assert L.ausschnitt({"pos": [[0]] * (C.SCHRITTE + 1)}, kenn) == erwartet


def test_ausschnitt_beim_haengenden_fahrzeug_beginnt_kurz_davor():
    """Das Fahrzeug fährt bis Zustand 300 und steht danach: der Ausschnitt beginnt SZENE_VORLAUF Takte davor."""
    pos = [[t] for t in range(301)] + [[300]] * (C.SCHRITTE - 300)
    kenn = L.Kennzahlen(0.0, 0, 600, 0, 200, True, 1)
    von, bis = L.ausschnitt({"pos": pos}, kenn)
    assert (von, bis) == (300 - C.SZENE_VORLAUF, 300 - C.SZENE_VORLAUF + C.SZENE_TAKTE)


def test_zahlen_in_deutscher_schreibweise():
    assert ev.zahl(2.0) == "2" and ev.zahl(2.04, 2) == "2,04" and ev.zahl(0.5, 3) == "0,500" and ev.ganz(12345) == "12.345"


def test_naechstes_n_bei_gleichem_abstand_das_kleinere():
    assert D.naechstes_n(20) == 16 and D.naechstes_n(100) == 100 and D.naechstes_n(4) == 4 and D.naechstes_n(90) == 80


def test_bestes_n_bei_gleichstand_das_kleinere():
    assert D.bestes([{"n": 8, "durchsatz": 1.0}, {"n": 4, "durchsatz": 1.0}])["n"] == 4


@pytest.mark.parametrize("n", [C.N_MIN, C.N_MAX])
@pytest.mark.parametrize("name", list(C.KARTEN))
def test_regler_grenzen_rechnen(n, name):
    kenn, spur = L.rechne(n, name, C.SEED_MAX)
    assert len(spur["pos"]) == C.SCHRITTE + 1 and 0 < kenn.laengste <= C.SCHRITTE and kenn.durchsatz >= 0 and kenn.erreicht_gesamt > 0
    bild, von, bis = L.bild(name, spur, kenn)
    assert len(bild["pos"]) == bis - von + 1
