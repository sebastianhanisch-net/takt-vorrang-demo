# Vorrang je Takt – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-takt-vorrang-demo.streamlit.app/)**

Stück der Linie **„Viele Fahrzeuge, eine Fläche“** (Multi-Agent-Wegeplanung) in der „Konzepte“-Reihe von Sebastian Hanisch – Operations Research
und Machine Learning. Vehikel und Fläche wie in den anderen Stücken der Linie: fahrerlose Fahrzeuge auf einem Raster aus schmalen Gängen, immer
neue Ziele.

Die früheren Stücke planen Wege: jedes für sich (`jeder-fuer-sich-demo`) oder gemeinsam im Voraus mit Reservierungen (`wege-reservieren-demo`).
Hier steht **PIBT** (Priority Inheritance with Backtracking, Okumura u. a.): kein Plan im Voraus, sondern **je Takt** eine Entscheidung. Alle
Zahlen zu den beiden Flächen gelten für 800 Takte je Lauf, Durchsatz ab Takt 200 und Zufalls-Seeds ab 31400; die Zahlen zu den Kleinstkarten
für 200 Takte und die Zufalls-Seeds 0 bis 99.

## Kernfrage

Trägt eine Entscheidung je Takt viele Fahrzeuge, und was setzt die Zusage voraus, dass jedes sein Ziel erreicht?

## Modell

* **Fläche „Gänge“:** 26 mal 16 Felder, 216 befahrbar, Quer- und Längsgänge jeweils ein Fahrzeug breit; längster kürzester Weg (Durchmesser) 40
  Schritte. **Mit Sackgassen:** an zehn Stellen ein zugestellter Gang, 206 Felder, Durchmesser 42, 30 Übergänge ohne Kreis (Brücken).
* **Takt:** höchstens ein Feld je Fahrzeug, keine Doppelbelegung, kein Platztausch; ein geschlossener Kreis aus drei oder mehr Fahrzeugen rückt
  gemeinsam weiter.
* **PIBT:** Zuerst entscheidet, wer am längsten auf sein Ziel wartet (bei Gleichstand eine feste Zufallszahl). Wer auf dem Wunschfeld steht, erbt
  den Vorrang und entscheidet sofort; findet er kein anderes Feld, meldet er das zurück. Formeln im Ausklapper „📐 Mathematische Formulierung“.

## Die Zusage der Autoren und ihre Voraussetzung

Satz 1 bei Okumura u. a. (arXiv 1901.11282, HTML-Fassung v5, Abschnitt 4.3.1): Liegt jedes Paar benachbarter Felder auf einem einfachen Kreis
(etwa in einem zweifach zusammenhängenden Graphen) und gibt es höchstens so viele Fahrzeuge wie Felder, erreicht **jedes** Fahrzeug sein Ziel
innerhalb von Durchmesser mal Fahrzeugzahl Takten. Zugesichert ist das Erreichen, **nicht** das gleichzeitige Ankommen aller und kein Durchsatz.
Satz 1 ist für feste Ziele formuliert; die Autoren übertragen die Erreichbarkeit auf laufend neue Aufträge (Abschnitt 4.4.2, Aufgabe MAPD, dort
mit eigener Vorrangregel). Für die Zufallsziele dieser Demo ist sie auf kleinen Karten ohne Brücke nachgerechnet
(`tests/test_oracle_takt_vorrang.py`).

## Befunde (gemessen, keine Behauptungen)

PIBT, Mittel aus 20 Läufen je Punkt (nur beim Sackgassen-Vergleich mit 16 Fahrzeugen 40), Fensterplanung 10 Läufe.

| Frage | Befund |
|---|---|
| Wie weit trägt der Vorrang auf den Gängen? | 0,262 Ziele je Takt bei 4 Fahrzeugen, 0,874 bei 16, 1,415 bei 32, 1,889 bei 64, **1,932 bei 80** (größter Wert der gerechneten Punkte), 1,827 bei 100, 1,742 bei 120, 1,017 bei 200 |
| Bleibt auf den Gängen ein Ziel lang offen? | In keinem der 300 PIBT-Läufe auf den Gängen war ein Ziel 500 Takte oder länger offen; bis 100 Fahrzeuge höchstens 138 Takte, bei 200 höchstens 403 |
| Und mit Sackgassen (16 Fahrzeuge)? | In **28 von 40** Läufen war ein Ziel 500 Takte oder länger offen, auf den Gängen in 0 von 40; im Mittel 0,206 gegen 0,877 Ziele je Takt |
| Ab wann trifft es jeden Lauf? | Mit Sackgassen bei 4, 8, 12 Fahrzeugen in 2, 6 und 14 von 20 Läufen, ab 24 Fahrzeugen in 20 von 20; Durchsatz bei 4, 8, 32, 48 Fahrzeugen 0,185, 0,315, 0,063 und 0,024, bei 80 bis 160 unter 0,001 |
| Woran hängt es? | In jedem der 30 Läufe mit 4 oder 16 Fahrzeugen, in denen am Ende ein Ziel seit mindestens 500 Takten offen war, standen zwei benachbarte Fahrzeuge seit mindestens 300 Takten an einem Übergang ohne Kreis |
| Kann die Fensterplanung dort fahren? | In den 60 Läufen mit Sackgassen (4 bis 64 Fahrzeuge) war kein Ziel 500 Takte offen (längstes 336); 0,745 Ziele je Takt bei 16, 1,310 bei 48. Zugesichert ist bei ihr nichts |
| Fensterplanung gegen PIBT auf den Gängen | Bei 4 bis 64 Fahrzeugen liegen beide Mittel (gleiche zehn Seeds) höchstens 4,0 % auseinander, je dreimal liegt das eine oder das andere vorn |
| Zeit je Takt | PIBT braucht bei 25 Fahrzeugen 0,14 ms, bei 100 Fahrzeugen 0,59 ms (4,2-fach bei 4-facher Zahl); die Fensterplanung braucht bei 48 Fahrzeugen das 15-Fache, bei 64 das 25-Fache von PIBT (Median aus 5 Messungen auf einem Rechner) |
| Kleinstkarte ohne Kreis (Gang aus 3 Feldern mit Nische) | Zwei Fahrzeuge sollen tauschen: in 100 von 100 Zufallsfolgen erreicht **keines** je sein Ziel (200 Takte), obwohl es eine Lösung gibt |
| Kleinstkarte mit Kreis (Ring aus 8 Feldern) | In 100 von 100 Folgen erreicht jedes sein Ziel (spätestens in Takt 5), aber in keiner stehen beide gleichzeitig dort |

`tests/test_claims.py` rechnet die Zahlen dieser Tabelle aus `data/` nach (offene Paare und Kleinstkarten aus neu gerechneten Läufen) und sucht sie
in diesem Text; Stichproben der gespeicherten Läufe rechnet `tests/test_daten_und_pdf.py` neu. Die Zeiten sind Messwerte eines Rechners.

## Befunde und Korrekturen gegenüber dem Plan

Vorab festgelegt waren fünf Fragen.

* **Widerlegt (knapp):** „Ab 80 bis 120 Fahrzeugen fällt der Durchsatz um mindestens 10 %.“ Gemessen: von 80 auf 120 Fahrzeuge 9,9 % weniger (in 20
  von 20 Läufen weniger, in 10 von 20 um mindestens 10 %). Ein Abfall ist da, bis 200 Fahrzeuge sind es 47 % unter dem Wert bei 80.
* **Bestätigt:** mit Sackgassen bleibt bei 16 Fahrzeugen in mindestens einem von 40 Läufen ein Ziel 500 Takte offen (es sind 28).
* **Bestätigt:** die Zeit je Takt wächst bis 100 Fahrzeuge etwa linear (4,2-fach bei 4-facher Fahrzeugzahl, von 25 auf 100; vorab zugelassen war
  höchstens das 5-Fache).
* **Bestätigt:** auf den Gängen kommt in jedem Takt das Fahrzeug mit höchstem Vorrang seinem Ziel um ein Feld näher (nachgerechnet für alle 300
  PIBT-Läufe; die Tests rechnen vier Läufe nach).
* Die Mini-Instanz des Plans ist schärfer als angekündigt: nicht nur nie beide gleichzeitig, sondern keines je. Der Ring zeigt zusätzlich, dass die
  Zusage kein gleichzeitiges Ankommen heißt.

## Ehrliche Grenzen

* Taktmodell ohne Drehen, Beschleunigen, Laden, Entladen und Verspätungen; zufällige, gleichverteilte Ziele; nur diese zwei Flächen.
* Die Sackgassen sind eine konstruierte Variante, keine wirkliche Halle. Wie häufig Ziele offen bleiben, dürfte an Zahl und Lage der Stichgänge hängen; variiert wurde das hier nicht.
* Der Durchsatz auf den Gängen sagt nichts über andere Karten; bei zwei Spuren je Gang ist nichts gemessen (in dieser Demo).
* Gleichstände (welches gleich gute Feld zuerst, welches gleich lange wartende Fahrzeug zuerst) sind eigene Wahlen.
* PIBT kennt Weiterentwicklungen der Forschung (LaCAM, Verkehrsgewichte); sie sind hier nur genannt, nicht gebaut.

## Verifikation

* **Orakel** (`tests/test_oracle_takt_vorrang.py`): PIBT ein zweites Mal geschrieben (eigener Stapel statt Rekursion, eigene SplitMix64, eigene
  Breitensuche) und Feld für Feld verglichen, auf beiden Flächen und 60 Zufallskarten; die Voraussetzung der Zusage mit `networkx` (keine Brücke);
  Kleinstkarte ohne Kreis mit allen Zufallsentscheidungen durchgesucht; Lösbarkeit mit gemeinsamer Zustandssuche.
* **Jeder Takt** wird geprüft (Doppelbelegung, Sprung, Platztausch), dazu eine eigene Prüfung im Orakel-Test.
* **Kern der Linie:** unverändert kopiert, Prüfsummen in `tests/test_kern_kopie.py`.
* **Draufsicht:** Skriptprüfung mit Node (`tests/draufsicht_pruefen.js`).

## Tests

138 Tests (`pytest tests`): Zahlen der README, Verdikte und Presets, Orakel, Randfälle, Draufsicht, AppTest (Standard, Knöpfe, Regler, Permalink),
Layout, Footer, Laufzeit-Importe. Die Läufe der Experimente 1 und 2 rechnet `python tools/vorrechnen.py --check` vollständig nach; die Zeiten (Experiment 3)
sind Messwerte.

## Dateistruktur

| Datei | Inhalt |
|---|---|
| `app.py` | Streamlit-App |
| `agv_rng.py`, `agv_karte.py`, `agv_bewegung.py`, `agv_verfahren.py`, `agv_szene.py`, `agv_draufsicht.html`, `ANIMATION.md` | gemeinsamer Rechenkern und Draufsicht der Linie (unverändert kopiert) |
| `pib_live.py` | Lauf eines Klicks, offene Ziele, Zeitmessung, Kleinstkarten |
| `pib_daten.py` | vorgerechnete Läufe lesen und zusammenfassen |
| `pib_evaluation.py` | Verdikte |
| `pib_visualization.py` | Plotly-Abbildungen |
| `pib_presets.py`, `pib_constants.py`, `pib_layout.py`, `pib_pdf_export.py` | Regler, Presets, fester Kopf, PDF |
| `tools/vorrechnen.py`, `data/` | Vorrechnung: `messung.json` (nachrechenbar), `zeiten.json` (gemessen) |
| `tests/` | Testsuite |

## Bewusst nicht enthalten

* Planung über mehrere Takte, LaCAM, Verkehrsgewichte und Lenkung: nur genannt.
* Fahrtrichtungen je Gang (`einbahn-gaenge-demo`), optimale Wege (`optimale-wege-demo`), Verspätungen (`verzoegerte-fahrzeuge-demo`), Wahl des
  Verfahrens (`wege-absprache-demo`), Auftragsvergabe (`fahrzeug-auftraege-demo`).
* Keine Aussage über wirkliche Lager und keine Neuheit.

## Literatur

K. Okumura, M. Machida, X. Défago, Y. Tamura: Priority Inheritance with Backtracking for Iterative Multi-agent Path Finding.
[arXiv:1901.11282](https://arxiv.org/abs/1901.11282) (gelesen: Kurzfassung und HTML-Fassung v5 bis einschließlich Abschnitt 4.3.1, dazu Abschnitt 4.4.2); laut Verlagsangabe
auf arXiv erschienen in Artificial Intelligence (2022, DOI 10.1016/j.artint.2022.103752), Vorfassung IJCAI 2019 (nicht gelesen).

## Lokal ausführen

```bash
pip install -r requirements.txt
streamlit run app.py
```

Gebaut mit Streamlit, Plotly und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
