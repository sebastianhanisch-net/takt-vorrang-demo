"""Vorrang je Takt - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Stück der Linie „Viele Fahrzeuge, eine Fläche“: PIBT (Priority Inheritance with Backtracking, Okumura u. a.) plant keine Wege im Voraus, sondern
entscheidet jeden Takt neu. Wer am längsten auf sein Ziel wartet, wählt zuerst; wer im Weg steht, erbt den Vorrang und versucht auszuweichen.

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

import pib_constants as C
import pib_daten as D
import pib_live as L
from agv_szene import seite
from pib_evaluation import ganz, verdikt_klein, verdikt_kurve, verdikt_lauf, verdikt_sackgassen, verdikt_zeit, zahl
from pib_layout import dunkles_design, kopf_css
from pib_pdf_export import build_pdf
from pib_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)
from pib_visualization import build_kurve, build_lang, build_zeit

st.set_page_config(page_title="Vorrang je Takt – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner="Der Lauf wird gerechnet ...", max_entries=48)
def _lauf(n, kartenname, seed):
    kenn, spur = L.rechne(n, kartenname, seed)
    sz, von, bis = L.bild(kartenname, spur, kenn)
    return kenn, sz, von, bis


@st.cache_data(show_spinner="Rechenzeit je Takt wird gemessen ...", max_entries=48)
def _zeiten(n, kartenname, seed):
    pibt = L.zeit_je_takt("pibt", n, kartenname, seed, C.LIVE_TAKTE)
    fenster = L.zeit_je_takt("fenster", n, kartenname, seed, C.LIVE_TAKTE) if n <= C.N_FENSTER_LIVE else None
    return pibt[0], fenster


@st.cache_data(show_spinner="Kleinstkarten werden gerechnet ...")
def _klein():
    return L.klein_zaehlung("nische"), L.klein_zaehlung("ring")


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in pib_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🔀 Vorrang je Takt")
st.markdown(
    """
Viele Fahrzeuge auf einer Fläche mit schmalen Gängen: statt ganze Wege im Voraus zu planen, entscheidet das Verfahren **PIBT** jeden Takt neu.
Wer am längsten auf sein Ziel wartet, hat den **höchsten Vorrang** und wählt zuerst. Wer ihm im Weg steht, **erbt den Vorrang** und versucht auszuweichen.
Das ist billig genug für viele Fahrzeuge, aber die Zusage, dass jedes sein Ziel erreicht, hat eine **Voraussetzung**: Jeder muss ausweichen können.

Weiter unten: die **⚠️ Voraussetzung** an zwei Kleinstkarten, drei **🔬 Experimente** über viele Läufe, **🚧 Wo die Annahmen enden** und der
Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/vorrang-je-takt-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Viele fahrerlose Fahrzeuge teilen sich schmale Gänge. Statt ganze Wege im Voraus zu planen, wird in jedem Zeitschritt neu entschieden, wer wohin rückt. Wer schon am längsten auf sein Ziel wartet, wählt zuerst. Wer ihm im Weg steht, <strong>erbt seinen Vorrang</strong> und muss ausweichen. Kann er das nicht, probiert der Wartende ein anderes Feld. Dass damit jedes Fahrzeug sein Ziel erreicht, ist nur unter einer Voraussetzung zugesagt: Je zwei benachbarte Felder liegen auf einem <strong>Rundweg</strong>. In einer Sackgasse fehlt der, und zwei Fahrzeuge können sich dauerhaft gegenüberstehen. Die Demo zeigt beides an ausgedachten Flächen: wie weit die Regel trägt und wo sie hängen bleibt.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/vorrang-je-takt-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert PIBT", expanded=True):
    st.markdown(
        """
1. **Die Fläche** ist ein Raster von 26 mal 16 Feldern mit 216 befahrbaren Feldern: Quer- und Längsgänge, jeweils ein Fahrzeug breit. Die Variante
   **mit Sackgassen** hat an zehn Stellen einen zugestellten Gang.
2. **Ein Takt:** Jedes Fahrzeug fährt höchstens ein Feld, nie stehen zwei auf demselben, und zwei dürfen nicht die Plätze tauschen. Ein geschlossener
   Kreis aus drei oder mehr Fahrzeugen rückt gemeinsam weiter.
3. **Vorrang:** Zuerst wählt, wer am längsten auf sein Ziel wartet; bei Gleichstand entscheidet eine feste Zufallszahl. Am Ziel fällt der Vorrang
   auf null, und das Fahrzeug bekommt sofort ein neues (zufälliges) Ziel.
4. **Wunsch:** Von seinem Feld und den Nachbarfeldern, die in diesem Takt noch niemand gewählt hat, probiert ein Fahrzeug zuerst das, von dem der
   Weg zum Ziel am kürzesten ist.
5. **Vererbung:** Steht auf diesem Feld ein Fahrzeug, das noch nicht entschieden hat, entscheidet es **sofort**, mit dem geerbten Vorrang, und muss
   ein anderes Feld finden (nicht das des Schiebenden).
6. **Zurücknehmen:** Findet es keines, meldet es das zurück, und der Schiebende probiert sein nächstbestes Feld.
        """
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    n = st.slider("Fahrzeuge", *bounds("n_slider"), key="n_slider", help="Wie viele Fahrzeuge gleichzeitig auf der Fläche sind.")
    kartenname = st.radio("Karte", C.KARTEN, format_func=C.KARTEN_NAMEN.get, key="karte_radio",
                          help="Ohne Sackgassen liegt jedes Paar benachbarter Felder auf einem Kreis, mit Sackgassen nicht.")
    seed = st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1,
                           help="Legt Startfelder, die Folge der Ziele und die Gleichstände fest.")
    st.button("🎲 Neuer Zufalls-Seed", width="stretch", on_click=randomize_seed)

sync_query_params({"n_slider": int(n), "karte_radio": kartenname, "seed_input": int(seed)})

n, seed = int(n), int(seed)
kenn, bild, von, bis = _lauf(n, kartenname, seed)
ms_pibt, fenster_live = _zeiten(n, kartenname, seed)
durchmesser = L.durchmesser(kartenname)

# --- Ergebnis ------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Ziele je Takt", zahl(kenn.durchsatz, 3))
m2.metric("Längste Zeit, die ein Ziel offen war", "%d Takte" % kenn.laengste, delta="noch offen" if kenn.offen else "erreicht",
          delta_color="off", delta_arrow="off")
m3.metric("Rechenzeit je Takt, PIBT", "%s ms" % zahl(ms_pibt, 2))
if fenster_live is None:
    m4.metric("Rechenzeit je Takt, Fensterplanung", "nicht live", delta="vorgerechnet in Experiment 3", delta_color="off", delta_arrow="off")
else:
    ms_fenster, fehl = fenster_live
    m4.metric("Rechenzeit je Takt, Fensterplanung", "%s ms" % zahl(ms_fenster, 2), delta="%s-fach PIBT" % zahl(ms_fenster / ms_pibt),
              delta_color="off", delta_arrow="off")
erklaerung = ("Ein PIBT-Lauf über %d Takte mit den Einstellungen links; „Ziele je Takt“ zählt die Takte %d bis %d, alle Fahrzeuge zusammen. Die Rechenzeit "
              "je Takt ist bei diesem Klick auf diesem Rechner über die ersten %d Takte gemessen und schwankt." % (
                  C.SCHRITTE, C.WARM, C.SCHRITTE - 1, C.LIVE_TAKTE))
if fenster_live is None:
    erklaerung += " Die Fensterplanung läuft nur bis %d Fahrzeuge bei jedem Klick mit." % C.N_FENSTER_LIVE
else:
    erklaerung += (" Die Fensterplanung plant Wege über 10 Takte mit Reservierungen, spätestens alle 5 Takte neu und früher, wenn ab dem "
                   "2. Takt eines Plans ein Fahrzeug ankommt.")
    if fenster_live[1]:
        erklaerung += " In diesen Takten fand sie %d-mal keinen Plan; dann stehen alle einen Takt." % fenster_live[1]
st.caption(erklaerung)

# --- Draufsicht ----------------------------------------------------------------------------------------------------------------------------

st.iframe(seite([("PIBT: " + C.KARTEN_NAMEN[kartenname], bild)], dunkles_design()), height="content")
bildtext = ("Takt %d bis %d. Der dicke Ring markiert das Fahrzeug mit dem höchsten Vorrang, der zweite Ring ein Fahrzeug, das in diesem Takt einen "
            "Vorrang geerbt hat; die Zahl im Fahrzeug ist sein Vorrang (1 = zuerst). Ein Tipp auf ein Fahrzeug zeigt sein Ziel." % (von, bis))
if von:
    bildtext = "Gezeigt wird ein Ausschnitt aus der Zeit, in der das Ziel von Fahrzeug %d offen war (das längste dieses Laufs). " % (kenn.fahrzeug + 1) + bildtext
st.caption(bildtext)

kind, text = verdikt_lauf(kartenname, n, kenn, durchmesser)
st.download_button(
    "📄 Ergebnis als PDF", data=lambda: build_pdf(n, kartenname, seed, kenn, durchmesser, text),
    file_name="vorrang-je-takt.pdf", mime="application/pdf", key="pdf_button", on_click="ignore",
)

# --- Kernfrage -----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Kommt jedes Fahrzeug ans Ziel?")
getattr(st, kind)(text)

st.markdown("---")

# --- Voraussetzung -------------------------------------------------------------------------------------------------------------------------

st.markdown("## ⚠️ Die Voraussetzung: jeder muss ausweichen können")
st.markdown(
    """
Die Autoren sichern zu: Liegt **jedes Paar benachbarter Felder auf einem Kreis** (etwa bei einer Karte, die nach Wegnahme eines beliebigen Feldes
noch zusammenhängt) und gibt es nicht mehr Fahrzeuge als Felder, dann erreicht **jedes** Fahrzeug sein Ziel in endlicher Zeit. Zugesichert ist nur das
Erreichen, **nicht**, dass alle gleichzeitig auf ihren Zielen stehen. Zwei Fahrzeuge, die ihre Plätze tauschen sollen:
"""
)
st.iframe(seite(L.klein_bilder(seed), dunkles_design()), height="content")
st.caption("Die ersten %d Takte mit dem Zufalls-Seed links; beide Fahrzeuge haben ein festes Ziel und bleiben nach der Ankunft in der Planung. "
           "Ein Tipp auf ein Fahrzeug zeigt sein Ziel." % C.KLEIN_SZENE)
kind, text = verdikt_klein(*_klein())
getattr(st, kind)(text)

st.markdown("---")

# --- Experimente ---------------------------------------------------------------------------------------------------------------------------

raster_n = D.naechstes_n(n)
if raster_n != n:
    st.caption("Die Experimente sind für bestimmte Fahrzeugzahlen vorgerechnet; für Ihre %d zeigen die Sätze den nächsten Wert, %d." % (n, raster_n))

st.subheader("🔬 Experiment 1: Wie weit trägt der Vorrang?")
st.caption("Mittel aus %d Läufen je Punkt bei PIBT und %d bei der Fensterplanung (Zufalls-Seeds ab %d), %d Takte, gezählt ab Takt %d, vorgerechnet. "
           "Offene Kreise: In mindestens einem dieser Läufe war ein Ziel %d Takte oder länger offen." % (
               C.SEEDS_KURVE, C.SEEDS_FENSTER, C.SEED_AB, C.SCHRITTE, C.WARM, C.SCHWELLE))
gaenge, sack = D.kurve("pibt", "gaenge"), D.kurve("pibt", "sackgassen")
fenster, fenster_sack = D.kurve("fenster", "gaenge"), D.kurve("fenster", "sackgassen")
st.plotly_chart(build_kurve(gaenge, sack, fenster, fenster_sack, n), width="stretch", key="kurve_chart")
je_n = {z["n"]: z for z in gaenge}
kind, text = verdikt_kurve(je_n[raster_n], D.bestes(gaenge), gaenge[-1], je_n[80], je_n[120])
getattr(st, kind)(text)

st.subheader("🔬 Experiment 2: Wo bleibt ein Ziel offen?")
st.caption("Anteil der Läufe mit einem Ziel, das %d Takte oder länger offen war (PIBT, %d Takte). %d Läufe je Punkt, bei %d Fahrzeugen %d." % (
    C.SCHWELLE, C.SCHRITTE, C.SEEDS_KURVE, C.N_SCHWELLE, C.SEEDS_SCHWELLE))
lang_g = [D.zeile("pibt", "gaenge", m) for m in C.N_RASTER]
lang_s = [D.zeile("pibt", "sackgassen", m) for m in C.N_RASTER]
st.plotly_chart(build_lang(lang_g, lang_s, n), width="stretch", key="lang_chart")
fenster_dabei = D.zeile("fenster", "sackgassen", raster_n) if raster_n in C.N_FENSTER else None
kind, text = verdikt_sackgassen(D.zeile("pibt", "gaenge", raster_n), D.zeile("pibt", "sackgassen", raster_n), fenster_dabei)
getattr(st, kind)(text)

st.subheader("🔬 Experiment 3: Was kostet ein Takt?")
st.caption("Millisekunden je Takt auf den Gängen, Median aus %d Messungen über %d Takte, vorab auf einem Rechner gemessen (%s). Die logarithmische "
           "Achse staucht große Unterschiede." % (C.ZEIT_WIEDERHOLUNGEN, C.SCHRITTE, D.zeiten()["rechner"]))
st.plotly_chart(build_zeit(D.zeiten()["pibt"], D.zeiten()["fenster"], n), width="stretch", key="zeit_chart")
kind, text = verdikt_zeit(D.zeiten()["pibt"], D.zeiten()["fenster"])
getattr(st, kind)(text)

st.markdown("---")

# --- Grenzen -------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Jedes Paar benachbarter Felder liegt auf einem Kreis** | In einer Sackgasse kann ein Fahrzeug nicht ausweichen; ein Ziel kann bis zum Ende des Laufs offen bleiben (Experiment 2). | `wege-reservieren-demo` (im Voraus planen) |
| **Zugesichert ist nur das Erreichen** | Über Durchsatz und Wartezeit sagt der Satz wenig: Die Grenze Durchmesser mal Fahrzeugzahl ist sehr groß. | Experiment 1 |
| **Entschieden wird nur für den nächsten Takt** | Gegenverkehr in einem langen Gang wird erst aufgelöst, wenn er sich trifft. Erweiterungen der Forschung (LaCAM, Verkehrsgewichte) sind hier **nicht** gebaut. | `einbahn-gaenge-demo` (Richtungen vorgeben) |
| **Ein Takt ist ein Feld; alle fahren gleich schnell und pünktlich** | Beschleunigen, Drehen, Laden und Verspätungen gibt es hier nicht. | `verzoegerte-fahrzeuge-demo` |
| **Ziele sind zufällig und gleichmäßig verteilt** | Häufig angefahrene Stellen (etwa Übergabeplätze) sind nicht nachgebildet und nicht gemessen. | `fahrzeug-auftraege-demo` |
"""
)

st.markdown("---")

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/vorrang-je-takt-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind eine Fläche aus befahrbaren Feldern, Fahrzeuge mit ihren Standorten und je ein Ziel. Gesucht ist in jedem Takt für jedes Fahrzeug das nächste Feld, so dass nie zwei auf demselben stehen und keine zwei die Plätze tauschen.

| Symbol | Bedeutung |
|---|---|
| $G=(V,E)$ | Fläche als Graph: befahrbare Felder und Verbindungen zwischen Nachbarfeldern |
| $A$ | Menge der Fahrzeuge |
| $i$, $j$, $k$ | Fahrzeuge: das entscheidende, ein anderes, das schiebende |
| $p_i(t)$, $z_i(t)$ | Feld und Ziel des Fahrzeugs $i$ in Takt $t$ |
| $q_i(t)$ | Takte seit dem letzten erreichten Ziel, also der Vorrang |
| $\varepsilon_i$ | feste Zufallszahl für Gleichstände im Vorrang |
| $c$ | Feld, das ein Fahrzeug gerade ausprobiert |
| $\mathrm{diam}(G)$ | längster kürzester Weg zwischen zwei Feldern |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/vorrang-je-takt-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Fläche.** Ein Graph $G = (V, E)$ aus den befahrbaren Feldern; benachbarte Felder sind durch eine Kante verbunden. Fahrzeug $i$ aus $A$ steht in
Takt $t$ auf $p_i(t) \in V$ und hat das Ziel $z_i(t)$.

**Ein Takt.** $p_i(t+1)$ ist $p_i(t)$ oder ein Nachbarfeld. Verboten sind $p_i(t+1) = p_j(t+1)$ und der Tausch
$p_i(t+1) = p_j(t),\ p_j(t+1) = p_i(t)$ für $i \ne j$.

**Vorrang.** $q_i(t)$ = Takte seit dem letzten erreichten Ziel, $\varepsilon_i$ eine feste Zufallszahl. Zuerst wählt das größte $q_i(t)$, bei
Gleichstand das kleinere $\varepsilon_i$.

**PIBT($i$, Schiebender $k$).** Kandidaten sind $p_i(t)$ und seine Nachbarfelder, sortiert nach der Weglänge zu $z_i(t)$ (Gleichstände zufällig).
Ein Kandidat $c$ entfällt, wenn er schon vergeben ist oder $c = p_k(t)$. Sonst wird $p_i(t+1) = c$ gesetzt. Steht auf $c$ ein Fahrzeug $j$ ohne
Entscheidung, wird PIBT($j$, $i$) aufgerufen; schlägt das fehl, versucht $i$ den nächsten Kandidaten. Bleibt keiner, bleibt $i$ stehen und meldet
„gescheitert“. Jedes Fahrzeug entscheidet je Takt genau einmal.

**Zusage** (Okumura u. a., Satz 1). Gibt es für jedes Paar benachbarter Felder einen einfachen Kreis in $G$ und ist $|A| \le |V|$, erreicht jedes
Fahrzeug sein Ziel innerhalb von $\mathrm{diam}(G) \cdot |A|$ Takten. Der Kern der Begründung: Das Fahrzeug mit höchstem Vorrang kommt seinem Ziel in
jedem Takt um ein Feld näher.

| Zeichen | Bedeutung |
|---|---|
| $p_i(t)$, $z_i(t)$ | Feld und Ziel des Fahrzeugs $i$ in Takt $t$ |
| $q_i(t)$ | Takte seit dem letzten Ziel (Vorrang) |
| $\varepsilon_i$ | feste Zufallszahl für Gleichstände |
| $\mathrm{diam}(G)$ | längster kürzester Weg zwischen zwei Feldern |

**Einordnung.** Viele Fahrzeuge ohne Zusammenstoß zu Zielen zu bringen, heißt in der Forschung *Multi-Agent Path Finding*. PIBT ist ein Verfahren
dafür, das Schritt für Schritt entscheidet.

**Literatur.** K. Okumura, M. Machida, X. Défago, Y. Tamura: Priority Inheritance with Backtracking for Iterative Multi-agent Path Finding.
[arXiv:1901.11282](https://arxiv.org/abs/1901.11282), erschienen in Artificial Intelligence (2022), Vorfassung IJCAI 2019.
        """
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
