"""Jede Zahl der README (und der festen Texte der App), aus data/ nachgerechnet; die Stichproben in test_daten_und_pdf.py rechnen die Läufe neu.
Bedingungen wie in der README: diese Flächen, 800 Takte, Durchsatz ab Takt 200, Zufalls-Seeds ab 31400.

Die Zeiten je Takt (data/zeiten.json) sind Messungen auf einem Rechner: die Tests halten nur fest, dass die README die gespeicherten Werte nennt."""

from pathlib import Path

import networkx as nx
import pytest

import pib_constants as C
import pib_daten as D
import pib_live as L

README = " ".join((Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8").split())


def _de(x, stellen=1):
    return f"{x:.{stellen}f}".replace(".", ",")


def _g(n, anzahl=20):
    return D.laeufe("pibt", "gaenge", n, anzahl)


def _s(n, anzahl=20):
    return D.laeufe("pibt", "sackgassen", n, anzahl)


def test_flaechen_und_umfang():
    g, s = L.karte("gaenge"), L.karte("sackgassen")
    assert (g.b, g.h, g.m, s.m) == (26, 16, 216, 206)
    assert (L.durchmesser("gaenge"), L.durchmesser("sackgassen")) == (40, 42)
    daten = D.messung()
    assert sum(len(z) for art in ("pibt", "fenster") for k in daten[art].values() for z in k.values()) == 720
    assert sum(len(z) for z in daten["pibt"]["gaenge"].values()) == 300


def test_auf_den_gaengen_bleibt_in_keinem_der_300_laeufe_ein_ziel_lang_offen():
    zellen = [D.laeufe("pibt", "gaenge", n) for n in C.N_RASTER]
    assert sum(D.mit_langem_ziel(z) for z in zellen) == 0
    assert max(w[1] for n in C.N_RASTER if n <= C.N_MAX for w in D.laeufe("pibt", "gaenge", n)) == 138
    assert max(w[1] for n in C.N_RASTER for w in D.laeufe("pibt", "gaenge", n)) == 403


def test_durchsatz_auf_den_gaengen():
    werte = {n: round(D.durchsatz(_g(n)), 3) for n in (4, 16, 32, 64, 80, 100, 120, 160, 200)}
    assert werte == {4: 0.262, 16: 0.874, 32: 1.415, 64: 1.889, 80: 1.932, 100: 1.827, 120: 1.742, 160: 1.435, 200: 1.017}
    assert D.bestes(D.kurve("pibt", "gaenge"))["n"] == 80


def test_p1_ist_knapp_widerlegt():
    """Vorab festgelegt: D(120) höchstens das 0,9-Fache von D(80). Gemessen: 9,9 Prozent weniger, in 20 von 20 Läufen paarweise weniger."""
    d80, d120, d200 = (D.durchsatz(_g(n)) for n in (80, 120, 200))
    assert d120 > 0.9 * d80
    assert round(100 * (d80 - d120) / d80, 1) == 9.9 and round(100 * (d80 - d200) / d80) == 47
    assert sum(b[0] < a[0] for a, b in zip(_g(80), _g(120))) == 20
    assert sum(b[0] <= 0.9 * a[0] for a, b in zip(_g(80), _g(120))) == 10


def test_p2_sackgassen_bei_16_fahrzeugen():
    s, g = D.laeufe("pibt", "sackgassen", 16), D.laeufe("pibt", "gaenge", 16)
    assert (len(s), D.mit_langem_ziel(s), D.mit_langem_ziel(g)) == (40, 28, 0)
    assert round(D.durchsatz(s), 3) == 0.206 and round(D.durchsatz(g), 3) == 0.877


def test_sackgassen_ueber_das_raster():
    assert [D.mit_langem_ziel(_s(n)) for n in (4, 8, 12, 16)] == [2, 6, 14, 16]
    assert all(D.mit_langem_ziel(_s(n)) == 20 for n in C.N_RASTER if n >= 24)
    assert [round(D.durchsatz(_s(n)), 3) for n in (4, 8, 32, 48)] == [0.185, 0.315, 0.063, 0.024]
    assert all(D.durchsatz(_s(n)) < 0.001 for n in (80, 100, 120, 140, 160))
    assert round(D.durchsatz(_s(200)), 3) == 0.012


def test_fensterplanung_auf_den_sackgassen():
    zellen = {n: D.laeufe("fenster", "sackgassen", n) for n in C.N_FENSTER}
    assert all(D.mit_langem_ziel(z) == 0 and len(z) == 10 for z in zellen.values())
    assert [round(D.durchsatz(zellen[n]), 3) for n in (16, 48, 64)] == [0.745, 1.31, 1.343]
    assert max(w[1] for z in zellen.values() for w in z) == 336


def test_auf_den_gaengen_liegen_pibt_und_fensterplanung_hoechstens_vier_prozent_auseinander():
    """Gleiche zehn Seeds, jede Fahrzeugzahl bis 64."""
    abstaende = [100 * (D.durchsatz(_g(n, 10)) / D.durchsatz(D.laeufe("fenster", "gaenge", n)) - 1) for n in C.N_FENSTER]
    assert round(max(abs(a) for a in abstaende), 1) == 4.0
    assert sum(a > 0 for a in abstaende) == 3 and sum(a < 0 for a in abstaende) == 3


def test_fensterplanung_findet_auf_den_gaengen_bei_64_nicht_immer_einen_plan():
    assert sum(w[2] for w in D.laeufe("fenster", "gaenge", 64)) == 4
    assert sum(w[2] for w in D.laeufe("fenster", "sackgassen", 64)) == 34


def test_zeit_je_takt_wie_in_der_readme():
    z = D.zeiten()
    assert round(z["pibt"]["100"] / z["pibt"]["25"], 1) == 4.2
    assert [round(z["pibt"][n], 2) for n in ("25", "100")] == [0.14, 0.59]
    assert round(z["fenster"]["48"] / z["pibt"]["48"]) == 15 and round(z["fenster"]["64"] / z["pibt"]["64"]) == 25


def test_die_kleinstkarten():
    nische, ring = L.klein_zaehlung("nische"), L.klein_zaehlung("ring")
    assert (nische["folgen"], nische["keines"], nische["jedes"]) == (100, 100, 0)
    assert (ring["jedes"], ring["beide"], ring["spaetestens"]) == (100, 0, 5)


def test_preset_hilfe_voll():
    assert D.durchsatz(_g(100)) < D.durchsatz(_g(80))
    assert 100 / 216 == pytest.approx(0.46, abs=0.005)


def test_woran_es_haengt_zwei_stehende_fahrzeuge_an_einer_bruecke():
    """Alle Läufe mit 4 (20 Seeds) oder 16 Fahrzeugen (40 Seeds) und einem am Ende seit mindestens 500 Takten offenen Ziel."""
    karte = L.karte("sackgassen")
    bruecken = {frozenset(e) for e in nx.bridges(nx.Graph((a, b) for a in range(karte.m) for b in karte.nach[a]))}
    assert len(bruecken) == 30
    mit_offenem = mit_paar = 0
    for n, anzahl in ((4, 20), (16, 40)):
        for s in range(anzahl):
            kenn, spur = L.rechne(n, "sackgassen", C.SEED_AB + s)
            if not (kenn.offen and kenn.laengste >= C.SCHWELLE):
                continue
            mit_offenem += 1
            ende = spur["pos"][-1]
            steht = [i for i in range(n) if all(p[i] == ende[i] for p in spur["pos"][-300:])]
            mit_paar += any(frozenset((ende[i], ende[j])) in bruecken for i in steht for j in steht if i < j)
    assert (mit_offenem, mit_paar) == (30, 30)
    assert "In jedem der %d Läufe mit 4 oder 16 Fahrzeugen" % mit_paar in README


def test_readme_nennt_die_nachgerechneten_werte_der_befundtabelle():
    """Jede Zeile der Tabelle aus data/ (Kleinstkarten: neu gerechnet) zusammengesetzt und im README-Text gesucht."""
    punkte = {n: _de(D.durchsatz(_g(n)), 3) for n in (4, 16, 32, 64, 80, 100, 120, 200)}
    assert ("%s Ziele je Takt bei 4 Fahrzeugen, %s bei 16, %s bei 32, %s bei 64, **%s bei 80** (größter Wert der gerechneten Punkte), "
            "%s bei 100, %s bei 120, %s bei 200" % tuple(punkte[n] for n in (4, 16, 32, 64, 80, 100, 120, 200))) in README
    zellen = {n: D.laeufe("pibt", "gaenge", n) for n in C.N_RASTER}
    assert "In keinem der %d PIBT-Läufe" % sum(len(z) for z in zellen.values()) in README
    assert "bis %d Fahrzeuge höchstens %d Takte, bei 200 höchstens %d" % (
        C.N_MAX, max(w[1] for n, z in zellen.items() if n <= C.N_MAX for w in z), max(w[1] for z in zellen.values() for w in z)) in README
    s, g = D.laeufe("pibt", "sackgassen", 16), D.laeufe("pibt", "gaenge", 16)
    assert "In **%d von %d** Läufen war ein Ziel %d Takte oder länger offen, auf den Gängen in %d von %d; im Mittel %s gegen %s" % (
        D.mit_langem_ziel(s), len(s), C.SCHWELLE, D.mit_langem_ziel(g), len(g), _de(D.durchsatz(s), 3), _de(D.durchsatz(g), 3)) in README
    assert all(D.mit_langem_ziel(_s(n)) == 20 for n in C.N_RASTER if n >= 24)
    assert "Mit Sackgassen bei 4, 8, 12 Fahrzeugen in %d, %d und %d von 20 Läufen, ab 24 Fahrzeugen in 20 von 20" % tuple(
        D.mit_langem_ziel(_s(n)) for n in (4, 8, 12)) in README
    assert "Durchsatz bei 4, 8, 32, 48 Fahrzeugen %s, %s, %s und %s, bei 80 bis 160 unter 0,001" % tuple(
        _de(D.durchsatz(_s(n)), 3) for n in (4, 8, 32, 48)) in README
    fenster = {n: D.laeufe("fenster", "sackgassen", n) for n in C.N_FENSTER}
    assert "In den %d Läufen mit Sackgassen (4 bis 64 Fahrzeuge) war kein Ziel %d Takte offen (längstes %d); %s Ziele je Takt bei 16, %s bei 48" % (
        sum(len(z) for z in fenster.values()), C.SCHWELLE, max(w[1] for z in fenster.values() for w in z),
        _de(D.durchsatz(fenster[16]), 3), _de(D.durchsatz(fenster[48]), 3)) in README
    abstand = max(abs(100 * (D.durchsatz(_g(n, 10)) / D.durchsatz(D.laeufe("fenster", "gaenge", n)) - 1)) for n in C.N_FENSTER)
    assert "höchstens %s %% auseinander, je dreimal" % _de(abstand) in README
    z = D.zeiten()
    assert ("PIBT braucht bei 25 Fahrzeugen %s ms, bei 100 Fahrzeugen %s ms (%s-fach bei 4-facher Zahl)" % (
        _de(z["pibt"]["25"], 2), _de(z["pibt"]["100"], 2), _de(z["pibt"]["100"] / z["pibt"]["25"]))) in README
    assert "bei 48 Fahrzeugen das %d-Fache, bei 64 das %d-Fache" % tuple(
        round(z["fenster"][n] / z["pibt"][n]) for n in ("48", "64")) in README
    nische, ring = L.klein_zaehlung("nische"), L.klein_zaehlung("ring")
    assert "in %d von %d Zufallsfolgen erreicht **keines** je sein Ziel (%d Takte)" % (
        nische["keines"], nische["folgen"], nische["takte"]) in README
    assert "In %d von %d Folgen erreicht jedes sein Ziel (spätestens in Takt %d)" % (
        ring["jedes"], ring["folgen"], ring["spaetestens"]) in README


def test_readme_nennt_die_nachgerechneten_werte_der_korrekturen():
    d80, d120, d200 = (D.durchsatz(_g(n)) for n in (80, 120, 200))
    weniger = sum(b[0] < a[0] for a, b in zip(_g(80), _g(120)))
    deutlich = sum(b[0] <= 0.9 * a[0] for a, b in zip(_g(80), _g(120)))
    assert "von 80 auf 120 Fahrzeuge %s %% weniger (in %d von 20 Läufen weniger, in %d von 20 um mindestens 10 %%)" % (
        _de(100 * (d80 - d120) / d80), weniger, deutlich) in README
    assert "bis 200 Fahrzeuge sind es %d %% unter dem Wert bei 80" % round(100 * (d80 - d200) / d80) in README
    assert "(es sind %d)" % D.mit_langem_ziel(D.laeufe("pibt", "sackgassen", 16)) in README
