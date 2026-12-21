"""End-to-end mit Streamlits AppTest: Standard, jeder Knopf, jeder Regler an beiden Grenzen, Permalink, Zahlen der Ergebniszeile."""

import os
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import pib_constants as C

APP_PATH = os.path.join(str(Path(__file__).resolve().parent.parent), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))


def _fresh_app(query=None) -> AppTest:
    at = AppTest.from_file(APP_PATH)
    for key, value in (query or {}).items():
        at.query_params[key] = value
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def _werte(at):
    return {m.label: m.value for m in at.metric}


def _hinweise(at):
    return [e.value for e in list(at.info) + list(at.warning) + list(at.success)]


def test_standardeinstellung_zeigt_die_erwarteten_zahlen():
    at = _fresh_app()
    werte = _werte(at)
    assert werte["Ziele je Takt"] == "1,375" and werte["Längste Zeit, die ein Ziel offen war"] == "65 Takte"
    assert werte["Rechenzeit je Takt, PIBT"].endswith(" ms") and werte["Rechenzeit je Takt, Fensterplanung"].endswith(" ms")
    assert len(at.get("plotly_chart")) == 3 and len(at.get("iframe")) == 2
    assert any("Voraussetzung der Zusage ist erfüllt" in t for t in _hinweise(at))


def test_ueber_der_live_grenze_laeuft_die_fensterplanung_nicht_mit():
    at = _fresh_app({"n": str(C.N_FENSTER_LIVE + 1)})
    assert _werte(at)["Rechenzeit je Takt, Fensterplanung"] == "nicht live"
    assert any("nur bis %d Fahrzeuge" % C.N_FENSTER_LIVE in c.value for c in at.caption)


@pytest.mark.parametrize("index", range(len(C.PRESETS) + 1))
def test_jeder_knopf_laeuft_durch(index):
    at = _fresh_app()
    assert len(at.button) == len(C.PRESETS) + 1
    at.button[index].click().run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]


@pytest.mark.parametrize("rand", ["min", "max"])
def test_regler_an_seinen_grenzen(rand):
    at = _fresh_app()
    regler = at.slider[0]
    regler.set_value(int(regler.min if rand == "min" else regler.max)).run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]


def test_karte_wechseln():
    at = _fresh_app()
    at.radio[0].set_value("sackgassen").run(timeout=TIMEOUT)
    assert not at.exception and any("**verletzt**" in t for t in _hinweise(at))


def test_permalink_setzt_die_regler_und_begrenzt_unsinn():
    at = _fresh_app({"n": "20", "karte": "sackgassen", "seed": "7"})
    assert at.slider[0].value == 20 and at.radio[0].value == "sackgassen" and at.number_input[0].value == 7
    assert any("nächsten Wert, 16" in c.value for c in at.caption)
    at = _fresh_app({"n": "999", "karte": "nix", "seed": "-3"})
    assert at.slider[0].value == C.N_MAX and at.radio[0].value == C.DEFAULT_KARTE and at.number_input[0].value == 0
