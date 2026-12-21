"""Die gespeicherten Läufe (Stichproben neu gerechnet), ihre Zusammenfassungen und das PDF."""

import importlib.util
import json
from pathlib import Path

import pytest

import pib_constants as C
import pib_daten as D
import pib_evaluation as ev
import pib_live as L
import pib_pdf_export as pdf
from agv_verfahren import lauf

ROOT = Path(__file__).resolve().parent.parent


def _vorrechnen():
    spec = importlib.util.spec_from_file_location("vorrechnen", ROOT / "tools" / "vorrechnen.py")
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def test_datei_hat_genau_die_auftraege_des_erzeugers():
    v = _vorrechnen()
    daten = D.messung()
    assert (daten["schritte"], daten["warm"], daten["seed_ab"]) == (C.SCHRITTE, C.WARM, C.SEED_AB)
    assert len(v.auftraege()) == sum(len(z) for art in ("pibt", "fenster") for k in daten[art].values() for z in k.values())


@pytest.mark.parametrize("verfahren,karte,n,nummer", [
    ("pibt", "gaenge", 4, 0), ("pibt", "gaenge", 64, 7), ("pibt", "gaenge", 200, 19), ("pibt", "sackgassen", 16, 39),
    ("pibt", "sackgassen", 100, 3), ("fenster", "gaenge", 16, 9), ("fenster", "sackgassen", 32, 0),
])
def test_stichprobe_neu_gerechnet(verfahren, karte, n, nummer):
    e = lauf(L.karte(karte), verfahren, n, C.SEED_AB + nummer, C.SCHRITTE, C.WARM)
    erwartet = [e.erreicht, e.laengste_anfahrt] + ([e.plan_fehlschlaege] if verfahren == "fenster" else [])
    assert D.laeufe(verfahren, karte, n)[nummer] == erwartet


def test_zeiten_haben_jede_fahrzeugzahl():
    z = D.zeiten()
    assert sorted(map(int, z["pibt"])) == sorted(C.N_ZEIT_PIBT) and sorted(map(int, z["fenster"])) == sorted(C.N_ZEIT_FENSTER)
    assert all(w > 0 for art in ("pibt", "fenster") for w in z[art].values())
    assert z["wiederholungen"] == C.ZEIT_WIEDERHOLUNGEN and z["takte"] == C.SCHRITTE


def test_zeile_zaehlt_von_hand():
    zelle = D.laeufe("pibt", "sackgassen", 16)
    zeile = D.zeile("pibt", "sackgassen", 16)
    assert zeile["laeufe"] == 40 == len(zelle)
    assert zeile["durchsatz"] == pytest.approx(sum(w[0] for w in zelle) / (40 * 600))
    assert zeile["lang"] == len([w for w in zelle if w[1] >= 500]) and zeile["laengste"] == max(w[1] for w in zelle)


def test_kurve_nimmt_bei_16_nur_die_ersten_zwanzig_laeufe():
    assert all(z["laeufe"] == C.SEEDS_KURVE for z in D.kurve("pibt", "gaenge"))


def test_zeitmessung_liefert_positive_millisekunden():
    ms, fehl = L.zeit_je_takt("fenster", 8, "gaenge", 1, 20)
    assert ms > 0 and fehl == 0


@pytest.mark.parametrize("karte,n", [("gaenge", 32), ("sackgassen", 16)])
def test_pdf_entsteht_und_traegt_die_zahlen(karte, n):
    kenn, _ = L.rechne(n, karte, 1)
    d = L.durchmesser(karte)
    _, text = ev.verdikt_lauf(karte, n, kenn, d)
    blatt = pdf.build_pdf(n, karte, 1, kenn, d, text)
    assert blatt.startswith(b"%PDF") and len(blatt) > 800
    reihen = dict(pdf.zeilen(n, kenn, d))
    assert reihen["Ziele je Takt (Takte 200 bis 799)"] == ev.zahl(kenn.durchsatz, 3)
    assert str(kenn.laengste) in reihen["längste Zeit, die ein Ziel offen war (Takte)"]


def test_pdf_ersetzt_zeichen_ausserhalb_von_latin1():
    assert pdf.latin1("„A“ – **B** … ≥") == '"A" - B ... >='
