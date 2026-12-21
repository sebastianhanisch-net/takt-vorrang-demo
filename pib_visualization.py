"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import plotly.graph_objects as go

import pib_constants as C


def lock_axes(fig):
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def _base(fig, height=360):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=30, b=10), legend=dict(orientation="h", y=-0.25), plot_bgcolor="rgba(0,0,0,0)")
    return lock_axes(fig)


def _marke(fig, x):
    fig.add_vline(x=x, line=dict(color="rgba(128,128,128,0.7)", width=1, dash="dot"), annotation_text="eingestellt", annotation_position="top")


def build_kurve(gaenge, sackgassen, fenster, fenster_sack, n_jetzt):
    """Durchsatz gegen die Fahrzeugzahl; offene Punkte: in mindestens einem Lauf blieb ein Ziel sehr lange offen. Gestrichelt: mit Sackgassen."""
    fig = go.Figure()
    for zeilen, name, farbe, strich in ((gaenge, "PIBT, Gänge", C.FARBE_PIBT, "solid"),
                                        (sackgassen, "PIBT, mit Sackgassen", C.FARBE_SACKGASSEN, "dash"),
                                        (fenster, "Fensterplanung, Gänge", C.FARBE_FENSTER, "solid"),
                                        (fenster_sack, "Fensterplanung, mit Sackgassen", C.FARBE_FENSTER, "dash")):
        fig.add_trace(go.Scatter(
            x=[z["n"] for z in zeilen], y=[z["durchsatz"] for z in zeilen], mode="lines+markers", name=name,
            line=dict(color=farbe, width=3, dash=strich),
            marker=dict(size=9, symbol=["circle" if z["lang"] == 0 else "circle-open" for z in zeilen]),
            customdata=[[z["lang"], z["laeufe"]] for z in zeilen],
            hovertemplate="%{x} Fahrzeuge: %{y:.3f} Ziele je Takt, lang offenes Ziel in %{customdata[0]} von %{customdata[1]} Läufen<extra></extra>"))
    _marke(fig, n_jetzt)
    fig.update_xaxes(title_text="Fahrzeuge")
    fig.update_yaxes(title_text="Ziele je Takt", rangemode="tozero")
    return _base(fig)


def build_lang(gaenge, sackgassen, n_jetzt):
    """Anteil der Läufe, in denen ein Ziel mindestens SCHWELLE Takte offen war."""
    fig = go.Figure()
    for zeilen, name, farbe in ((gaenge, "Gänge", C.FARBE_PIBT), (sackgassen, "mit Sackgassen", C.FARBE_SACKGASSEN)):
        fig.add_trace(go.Bar(
            x=[str(z["n"]) for z in zeilen], y=[100 * z["lang"] / z["laeufe"] for z in zeilen], name=name, marker_color=farbe,
            customdata=[[z["lang"], z["laeufe"]] for z in zeilen],
            hovertemplate="%{x} Fahrzeuge: in %{customdata[0]} von %{customdata[1]} Läufen<extra></extra>"))
    fig.update_xaxes(title_text="Fahrzeuge", type="category")
    fig.update_yaxes(title_text="Läufe mit lang offenem Ziel (%)", range=[0, 105])
    fig.update_layout(barmode="group")
    return _base(fig, 320)


def build_zeit(pibt: dict, fenster: dict, n_jetzt):
    """Millisekunden je Takt (vorab auf einem Rechner gemessen), logarithmisch."""
    fig = go.Figure()
    for werte, name, farbe in ((pibt, "PIBT", C.FARBE_PIBT), (fenster, "Fensterplanung", C.FARBE_FENSTER)):
        x = sorted(int(n) for n in werte)
        fig.add_trace(go.Scatter(x=x, y=[werte[str(n)] for n in x], mode="lines+markers", name=name, line=dict(color=farbe, width=3),
                                 hovertemplate="%{x} Fahrzeuge: %{y:.3f} ms je Takt<extra></extra>"))
    _marke(fig, n_jetzt)
    fig.update_xaxes(title_text="Fahrzeuge")
    fig.update_yaxes(title_text="Millisekunden je Takt", type="log")
    return _base(fig, 340)
