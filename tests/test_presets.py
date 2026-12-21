"""Presets: Vollständigkeit, gültige Werte und je Preset die Verdikt-Zeile, die der Lauf erzeugt."""

import pytest

import pib_constants as C
import pib_evaluation as ev
import pib_live as L
import pib_presets as P

NAMEN = list(C.PRESETS)


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_slider_bounds():
    for preset in C.PRESETS.values():
        assert C.N_MIN <= preset["n"] <= C.N_MAX and preset["karte"] in C.KARTEN and 0 <= preset["seed"] <= C.SEED_MAX


def test_default_preset_equals_the_default_settings():
    assert C.PRESETS[NAMEN[0]] == {"n": C.DEFAULT_N, "karte": C.DEFAULT_KARTE, "seed": C.DEFAULT_SEED}
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


@pytest.mark.parametrize("name,art,teile", [
    (NAMEN[0], "success", ["Voraussetzung der Zusage ist erfüllt", "**kein Ziel länger als 65 Takte**", "1.280 Takte"]),
    (NAMEN[1], "success", ["**kein Ziel länger als 120 Takte**", "4.000 Takte"]),
    (NAMEN[2], "success", ["**kein Ziel länger als 51 Takte**", "640 Takte"]),
    (NAMEN[3], "warning", ["**verletzt**", "**697 Takte**", "noch nicht erreicht", "10 von 16 Fahrzeugen"]),
])
def test_je_preset_die_erwartete_verdikt_zeile(name, art, teile):
    p = C.PRESETS[name]
    kenn, _ = L.rechne(p["n"], p["karte"], p["seed"])
    bekommen, text = ev.verdikt_lauf(p["karte"], p["n"], kenn, L.durchmesser(p["karte"]))
    assert bekommen == art, text
    for teil in teile:
        assert teil in text, teil
