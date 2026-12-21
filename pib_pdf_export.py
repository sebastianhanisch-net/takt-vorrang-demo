"""PDF-Zusammenfassung des eingestellten Laufs (fpdf2, Standardschrift: nur Zeichen aus Latin-1)."""

from fpdf import FPDF

import pib_constants as C
import pib_evaluation as ev

_ERSATZ = {"–": "-", "—": "-", "„": '"', "“": '"', "‚": "'", "‘": "'", "…": "...", "≥": ">=", "≤": "<="}


def latin1(text: str) -> str:
    """Zeichen ersetzen, die die Standardschrift nicht kennt; Fettdruck-Sternchen entfernen."""
    for alt, neu in _ERSATZ.items():
        text = text.replace(alt, neu)
    return text.replace("**", "").encode("latin-1", "replace").decode("latin-1")


def zeilen(n: int, kenn, durchmesser: int) -> list:
    """Tabellenzeilen (Kennzahl, Wert) für den Bericht. Rechenzeiten stehen nicht darin, sie hängen vom Rechner ab."""
    return [
        ("Ziele je Takt (Takte %d bis %d)" % (C.WARM, C.SCHRITTE - 1), ev.zahl(kenn.durchsatz, 3)),
        ("erreichte Ziele in %d Takten" % C.SCHRITTE, ev.ganz(kenn.erreicht_gesamt)),
        ("längste Zeit, die ein Ziel offen war (Takte)", "%d%s" % (kenn.laengste, " (am Ende noch offen)" if kenn.offen else "")),
        ("Fahrzeuge mit einem Ziel ab %d Takten offen" % C.SCHWELLE, "%d von %d" % (kenn.lange, n)),
        ("Zusage bei erfüllter Voraussetzung: höchstens (Takte)", ev.ganz(durchmesser * n)),
    ]


def build_pdf(n: int, kartenname: str, seed: int, kenn, durchmesser: int, verdikt: str) -> bytes:
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, latin1("Vorrang je Takt: PIBT"), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 11)
    pdf.multi_cell(0, 6, latin1("Karte: %s, %d Fahrzeuge, Zufalls-Seed %d, %d Takte. Ausgedachtes Modell, keine Betriebsdaten."
                                % (C.KARTEN_NAMEN[kartenname], n, seed, C.SCHRITTE)), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(3)
    pdf.set_font("Helvetica", "", 10)
    for text, wert in zeilen(n, kenn, durchmesser):
        pdf.cell(120, 7, latin1(text), border=1)
        pdf.cell(60, 7, latin1(wert), border=1)
        pdf.ln()
    pdf.ln(3)
    pdf.multi_cell(0, 6, latin1(verdikt), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
