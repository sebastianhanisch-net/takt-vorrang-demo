"""Verdikte als reine Funktionen: Kennzahlen oder Zeilen hinein, (Art, Text) heraus. Die App ruft st.<Art>(Text)."""

import pib_constants as C


def zahl(x: float, stellen: int = 1) -> str:
    """Deutsche Dezimalschreibweise; ganze Zahlen ohne Nachkommastellen, wenn stellen=1."""
    text = f"{x:.{stellen}f}"
    if stellen == 1 and text.endswith(".0"):
        text = text[:-2]
    return text.replace(".", ",")


def ganz(x: int) -> str:
    """Ganze Zahl mit Tausenderpunkt."""
    return f"{x:,}".replace(",", ".")


def verdikt_lauf(kartenname: str, n: int, kenn, durchmesser: int) -> tuple:
    """Kernfrage zum eingestellten Lauf: Wie lange blieb ein Ziel höchstens offen, gemessen an der Zusage diam · N?"""
    schranke = durchmesser * n
    if kenn.offen:
        dazu = "am Ende des Laufs noch nicht erreicht"
    else:
        dazu = "dann erreicht"
    if kartenname == "gaenge":
        text = ("Auf diesen Gängen liegt jedes Paar benachbarter Felder auf einem Kreis, die Voraussetzung der Zusage ist erfüllt. Die Zusage nennt "
                "als Grenze %s Takte (Durchmesser %d mal %d Fahrzeuge). In diesem Lauf war **kein Ziel länger als %d Takte** offen (am längsten das "
                "von Fahrzeug %d, %s)." % (ganz(schranke), durchmesser, n, kenn.laengste, kenn.fahrzeug + 1, dazu))
        if kenn.laengste >= C.SCHWELLE:
            return "info", text + " Die Zusage nennt nur eine späte Grenze, keinen kurzen Weg und keinen Durchsatz."
        return "success", text
    text = "Auf der Karte mit Sackgassen ist die Voraussetzung der Zusage **verletzt**: Am Ende einer Sackgasse gibt es keinen Kreis. "
    if kenn.laengste >= C.SCHWELLE:
        text += "In diesem Lauf war ein Ziel **%d Takte** offen (Fahrzeug %d, %s). " % (kenn.laengste, kenn.fahrzeug + 1, dazu)
        text += "Insgesamt hatten %d von %d Fahrzeugen ein Ziel, das mindestens %d Takte offen war." % (kenn.lange, n, C.SCHWELLE)
        return "warning", text
    return "info", text + ("In diesem Lauf blieb trotzdem kein Ziel %d Takte offen (höchstens %d, Fahrzeug %d). Das ist dieser eine Lauf; wie oft es "
                           "anders ausgeht, zählt Experiment 2." % (C.SCHWELLE, kenn.laengste, kenn.fahrzeug + 1))


def verdikt_kurve(zeile_n: dict, beste: dict, ende: dict, achtzig: dict, hundertzwanzig: dict) -> tuple:
    """Experiment 1: Durchsatz der PIBT-Kurve auf den Gängen; vorab festgelegt war ein Abfall um mindestens 10 % von 80 auf 120 Fahrzeuge."""
    text = "Bei **%d Fahrzeugen** erreicht PIBT auf den Gängen im Mittel %s Ziele je Takt. " % (zeile_n["n"], zahl(zeile_n["durchsatz"], 3))
    aenderung = 100 * (hundertzwanzig["durchsatz"] - achtzig["durchsatz"]) / achtzig["durchsatz"]
    text += "Das größte Mittel der gerechneten Punkte liegt bei %d Fahrzeugen (%s), bei %d sind es %s. " % (
        beste["n"], zahl(beste["durchsatz"], 3), ende["n"], zahl(ende["durchsatz"], 3))
    richtung = "mehr" if aenderung >= 0 else "weniger"
    text += "Von 80 auf 120 Fahrzeuge sind es %s Prozent %s Durchsatz." % (zahl(abs(aenderung)), richtung)
    if hundertzwanzig["durchsatz"] <= 0.9 * achtzig["durchsatz"]:
        return "warning", text + " Der vorab erwartete Abfall um mindestens 10 Prozent ist eingetreten."
    return "info", text + " Der vorab erwartete Abfall um mindestens 10 Prozent ist **nicht** eingetreten."


def verdikt_sackgassen(gaenge: dict, sack: dict, fenster: dict = None) -> tuple:
    """Experiment 2: Läufe mit lang offenem Ziel bei der gewählten Fahrzeugzahl (Rasterpunkt), beide Karten; wahlweise die Fensterplanung."""
    text = ("Bei **%d Fahrzeugen** war bei PIBT mit Sackgassen in %d von %d Läufen mindestens ein Ziel %d Takte oder länger offen, auf den Gängen "
            "in %d von %d Läufen. Im Mittel erreicht PIBT mit Sackgassen %s Ziele je Takt, auf den Gängen %s." % (
                sack["n"], sack["lang"], sack["laeufe"], C.SCHWELLE, gaenge["lang"], gaenge["laeufe"], zahl(sack["durchsatz"], 3),
                zahl(gaenge["durchsatz"], 3)))
    if fenster is not None:
        text += " Die Fensterplanung auf derselben Karte mit Sackgassen: %d von %d Läufen, %s Ziele je Takt." % (
            fenster["lang"], fenster["laeufe"], zahl(fenster["durchsatz"], 3))
    if sack["lang"] > gaenge["lang"]:
        return "warning", text + " Die Zusage setzt voraus, dass jeder ausweichen kann; mit Sackgassen ist das nicht erfüllt."
    if sack["lang"] == 0:
        return "info", text + " Das ist kein Beweis, dass es nie vorkommt: Mit Sackgassen gibt es keine Zusage."
    return "info", text


def verdikt_zeit(pibt: dict, fenster: dict) -> tuple:
    """Experiment 3: Wachstum der Zeit je Takt; vorab festgelegt: bei 100 höchstens das 5-Fache der Zeit bei 25 Fahrzeugen (linear wäre 4)."""
    faktor = pibt["100"] / pibt["25"]
    n = max(int(k) for k in fenster)
    abstand = fenster[str(n)] / pibt[str(n)]
    text = ("Von 25 auf 100 Fahrzeuge wächst die Zeit je Takt bei PIBT auf das %s-Fache (linear wäre das 4-Fache). Bei %d Fahrzeugen braucht die "
            "Fensterplanung je Takt das %s-Fache von PIBT." % (zahl(faktor), n, zahl(abstand, 0)))
    if faktor <= 5:
        return "success", text + " Gemessen auf einem Rechner; absolute Zeiten hängen von ihm ab."
    return "warning", text + " Das ist mehr als linear; gemessen auf einem Rechner."


def verdikt_klein(nische: dict, ring: dict) -> tuple:
    """Die Voraussetzung auf zwei Kleinstkarten: Zählungen über die Zufallsfolgen."""
    text = ("**Gang mit Nische:** In %d von %d Zufallsfolgen erreicht in %d Takten **keines** der beiden Fahrzeuge je sein Ziel, obwohl es eine "
            "Lösung gibt. **Ring:** In %d von %d Folgen erreicht jedes sein Ziel (spätestens in Takt %d), aber in %d von %d stehen beide "
            "gleichzeitig dort." % (nische["keines"], nische["folgen"], nische["takte"], ring["jedes"], ring["folgen"], ring["spaetestens"],
                                    ring["beide"], ring["folgen"]))
    return "info", text
