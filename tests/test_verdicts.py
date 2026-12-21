"""Verdikte als reine Funktionen: jede Verzweigung und jede Zahl im Text an handgesetzten Werten."""

import pytest

import pib_constants as C
import pib_evaluation as ev
import pib_live as L


def _kenn(laengste, offen=False, lange=0, fahrzeug=2):
    return L.Kennzahlen(1.0, 500, laengste, fahrzeug, 100, offen, lange)


def test_lauf_gaenge_unter_der_schwelle_ist_ein_erfolg():
    art, text = ev.verdikt_lauf("gaenge", 32, _kenn(78), 40)
    assert art == "success"
    for teil in ("1.280 Takte", "Durchmesser 40 mal 32 Fahrzeuge", "**kein Ziel länger als 78 Takte**", "Fahrzeug 3", "dann erreicht"):
        assert teil in text, teil


def test_lauf_gaenge_ueber_der_schwelle_ist_nur_ein_hinweis():
    art, text = ev.verdikt_lauf("gaenge", 100, _kenn(C.SCHWELLE, offen=True), 40)
    assert art == "info" and "am Ende des Laufs noch nicht erreicht" in text and "späte Grenze" in text


@pytest.mark.parametrize("laengste,art", [(C.SCHWELLE - 1, "info"), (C.SCHWELLE, "warning")])
def test_lauf_sackgassen_die_schwelle_gilt_inklusive(laengste, art):
    bekommen, text = ev.verdikt_lauf("sackgassen", 16, _kenn(laengste, offen=True, lange=4), 42)
    assert bekommen == art and "**verletzt**" in text
    if art == "warning":
        assert "**500 Takte**" in text and "4 von 16 Fahrzeugen" in text
    else:
        assert "höchstens 499" in text


def _zeile(n, d, lang=0, laeufe=20):
    return {"n": n, "durchsatz": d, "lang": lang, "laeufe": laeufe}


def test_kurve_abfall_eingetreten_und_nicht():
    art, text = ev.verdikt_kurve(_zeile(32, 1.4), _zeile(80, 2.0), _zeile(200, 1.0), _zeile(80, 2.0), _zeile(120, 1.8))
    assert art == "warning" and "10 Prozent weniger" in text and "**nicht**" not in text      # genau 10 %: inklusive
    art, text = ev.verdikt_kurve(_zeile(32, 1.4), _zeile(80, 2.0), _zeile(200, 1.0), _zeile(80, 2.0), _zeile(120, 1.81))
    assert art == "info" and "9,5 Prozent weniger" in text and "**nicht**" in text


def test_kurve_zunahme_heisst_mehr():
    art, text = ev.verdikt_kurve(_zeile(32, 1.4), _zeile(120, 2.2), _zeile(200, 1.0), _zeile(80, 2.0), _zeile(120, 2.2))
    assert art == "info" and "10 Prozent mehr" in text


def test_sackgassen_mehr_als_auf_den_gaengen_warnt():
    art, text = ev.verdikt_sackgassen(_zeile(16, 0.9, 0, 40), _zeile(16, 0.2, 28, 40), _zeile(16, 0.7, 0, 10))
    assert art == "warning" and "28 von 40" in text and "0 von 40" in text and "0 von 10" in text and "0,200" in text


def test_sackgassen_ohne_lange_ziele_bleibt_vorsichtig():
    art, text = ev.verdikt_sackgassen(_zeile(4, 0.3), _zeile(4, 0.25))
    assert art == "info" and "kein Beweis" in text and "Fensterplanung" not in text


def test_sackgassen_gleich_viele_ist_nur_ein_hinweis():
    art, text = ev.verdikt_sackgassen(_zeile(4, 0.3, 1), _zeile(4, 0.25, 1))
    assert art == "info" and "kein Beweis" not in text


def test_zeit_linear_und_mehr_als_linear():
    art, text = ev.verdikt_zeit({"25": 0.1, "100": 0.5, "64": 0.3}, {"64": 9.0})
    assert art == "success" and "5-Fache" in text and "30-Fache" in text                          # 5,0 zählt noch als höchstens 5
    art, text = ev.verdikt_zeit({"25": 0.1, "100": 0.51, "64": 0.3}, {"64": 9.0})
    assert art == "warning" and "mehr als linear" in text


def test_klein_text_nennt_die_zaehlungen():
    nische = {"folgen": 100, "takte": 200, "keines": 100, "jedes": 0, "beide": 0, "spaetestens": 0}
    ring = {"folgen": 100, "takte": 200, "keines": 0, "jedes": 100, "beide": 0, "spaetestens": 5}
    art, text = ev.verdikt_klein(nische, ring)
    assert art == "info"
    for teil in ("In 100 von 100 Zufallsfolgen", "in 200 Takten", "spätestens in Takt 5", "in 0 von 100 stehen beide"):
        assert teil in text, teil
