"""Konstanten: Regler-Grenzen, Raster der Vorrechnung, Farben und Presets."""

N_MIN, N_MAX, DEFAULT_N = 4, 100, 32               # Fahrzeuge
KARTEN = ("gaenge", "sackgassen")
KARTEN_NAMEN = {"gaenge": "Gänge", "sackgassen": "Gänge mit Sackgassen"}
DEFAULT_KARTE = "gaenge"
SEED_MAX, DEFAULT_SEED = 999999, 1

SCHRITTE, WARM = 800, 200                          # Lauflänge; Durchsatz zählt ab Takt WARM
SCHWELLE = 500                                     # ab so vielen Takten nennt die App ein offenes Ziel „sehr lange offen“
SCHWELLE_BILD = 200                                # ab so vielen Takten zeigt die Draufsicht die Stelle mit diesem Fahrzeug
SZENE_TAKTE, SZENE_VORLAUF = 200, 40               # Länge des Ausschnitts der Draufsicht, Vorlauf vor dem Hängenbleiben

LIVE_TAKTE = 100                                   # Takte der Zeitmessung bei jedem Klick
N_FENSTER_LIVE = 48                                # bis hierhin läuft die Fensterplanung bei jedem Klick mit

# Kleinstkarten (die einmalige Aufgabe)
KLEIN_FOLGEN, KLEIN_TAKTE, KLEIN_SZENE = 100, 200, 30

# Raster der Vorrechnung (data/messung.json, tools/vorrechnen.py)
SEED_AB = 31400
N_RASTER = (4, 8, 12, 16, 24, 32, 48, 64, 80, 100, 120, 140, 160, 200)
SEEDS_KURVE = 20                                   # Läufe je Punkt bei PIBT
N_SCHWELLE, SEEDS_SCHWELLE = 16, 40                # bei 16 Fahrzeugen 40 Läufe (vorab festgelegte Frage nach den Sackgassen)
N_FENSTER = (4, 8, 16, 32, 48, 64)
SEEDS_FENSTER = 10
N_ZEIT_PIBT = (4, 8, 16, 25, 32, 48, 50, 64, 75, 80, 100)
N_ZEIT_FENSTER = (4, 8, 16, 32, 48, 64)
ZEIT_WIEDERHOLUNGEN = 5

FARBE_PIBT = "#0b5cc4"
FARBE_SACKGASSEN = "#b86e00"
FARBE_FENSTER = "#00785c"

PRESETS = {
    "32 Fahrzeuge (Voreinstellung)": {"n": DEFAULT_N, "karte": "gaenge", "seed": DEFAULT_SEED},
    "Voll: 100 Fahrzeuge": {"n": 100, "karte": "gaenge", "seed": DEFAULT_SEED},
    "16 Fahrzeuge in Gängen": {"n": 16, "karte": "gaenge", "seed": DEFAULT_SEED},
    "16 Fahrzeuge, Sackgassen": {"n": 16, "karte": "sackgassen", "seed": DEFAULT_SEED},
}
PRESET_HELP = {
    "32 Fahrzeuge (Voreinstellung)": "32 Fahrzeuge auf den Gängen; jeder Gang ist Teil eines Kreises.",
    "Voll: 100 Fahrzeuge": "Fast die Hälfte der 216 Felder belegt: PIBT fährt weiter, der Durchsatz liegt unter dem bei 80.",
    "16 Fahrzeuge in Gängen": "Zum Vergleich mit dem nächsten Beispiel: dieselbe Zahl und derselbe Zufalls-Seed, ohne Sackgassen.",
    "16 Fahrzeuge, Sackgassen": "Dieselbe Zahl mit zugestellten Gangstellen: Die Voraussetzung der Zusage ist verletzt.",
}
