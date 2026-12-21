"""Szenen und Seite der Draufsicht; die Zeichenlogik der Seite läuft in Node durch (tests/draufsicht_pruefen.js)."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import pib_live as L
from agv_szene import seite

PRUEFER = Path(__file__).with_name("draufsicht_pruefen.js")


def _szene(n=32, name="gaenge", seed=1):
    kenn, spur = L.rechne(n, name, seed)
    sz, von, bis = L.bild(name, spur, kenn)
    return sz, spur, kenn, von, bis


def test_marken_sind_der_hoechste_vorrang_und_die_geerbten():
    sz, spur, _, von, bis = _szene()
    for t in range(0, bis - von + 1, 17):
        marken = {(i, art) for i, art in sz["marken"][t]}
        assert (spur["vorrang"][von + t].index(1), "hervor") in marken
        assert {i for i, art in marken if art == "erbt"} == set(spur["geerbt"][von + t])
        assert sz["vorrang"][t] == spur["vorrang"][von + t] and sz["pos"][t] == spur["pos"][von + t]


def test_zaehler_aelteste_anfahrt():
    """Unabhängig aus den Anfahrten: in Zustand t ist das älteste offene Ziel das mit der frühesten Vergabe."""
    sz, spur, _, von, bis = _szene(16, "sackgassen", 2)
    name, werte = sz["zaehler"][0]
    alle = L.anfahrten(spur["ziel"])
    for t in (von, von + 50, bis):
        offen = [t - ab for _, ab, dauer, noch in alle if ab <= t < ab + dauer or (noch and ab <= t)]
        assert werte[t - von] == max(offen), t


def test_kleinstkarten_szenen():
    (t1, a), (t2, b) = L.klein_bilder(1)
    assert t1.startswith("Gang mit Nische") and t2.startswith("Ring")
    assert len(a["karte"]["frei"]) == 4 and len(b["karte"]["frei"]) == 8 and a["n"] == b["n"] == 2
    assert a["hervor"] == 1


@pytest.mark.parametrize("dunkel", [False, True])
def test_seite_ist_vollstaendig(dunkel):
    felder = [("PIBT", _szene()[0])]
    html = seite(felder, dunkel)
    assert "__DATEN__" not in html
    daten = json.loads(re.search(r'<script id="daten" type="application/json">(.*?)</script>', html, re.S).group(1))
    assert daten["dunkel"] is dunkel and [f["titel"] for f in daten["felder"]] == ["PIBT"]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node ist nicht installiert")
@pytest.mark.parametrize("fall", [(32, "gaenge", 1), (100, "gaenge", 3), (16, "sackgassen", 2), (4, "gaenge", 5), "klein"])
def test_seite_laeuft_in_node(tmp_path, fall):
    felder = L.klein_bilder(1) if fall == "klein" else [("PIBT", _szene(*fall)[0])]
    pfad = tmp_path / "seite.html"
    pfad.write_text(seite(felder), encoding="utf-8")
    aus = subprocess.run(["node", str(PRUEFER), str(pfad)], capture_output=True, text=True, encoding="utf-8", timeout=150)
    assert aus.returncode == 0 and re.search(r"GESAMT: \d+ Prüfungen, 0 Fehler", aus.stdout), aus.stdout[-2000:] + aus.stderr[-2000:]
