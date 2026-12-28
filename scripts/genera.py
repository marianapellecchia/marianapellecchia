"""Genera i grafici SVG del profilo.

- assets/progetti.svg:   ogni area è un cluster, ogni progetto un punto (da progetti.json)
- assets/contributi.svg: ogni settimana è un livello della rete, ogni giorno attivo
                         un neurone (dati reali, dall'API GraphQL di GitHub)
"""

import json
import math
import os
import urllib.request
from datetime import date
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

RADICE = Path(__file__).resolve().parent.parent
FONT = {
    peso: TTFont(RADICE / f"scripts/font/bricolage-grotesque-latin-{peso}-normal.woff2")
    for peso in (500, 800)
}

# Per aggiungere un'area: nome -> (colore, x, y del centro)
AREE = {
    "Software Python": ("#ffffff", 150, 215),
    "Data Engineering": ("#ff7b86", 400, 215),
    "Machine Learning": ("#8fb4ff", 650, 215),
    "Deep Learning": ("#ffd27a", 275, 465),
    "Agentic AI": ("#c9a6ff", 525, 465),
}
STATI = ("su GitHub", "in lavorazione")
MESI = ("gennaio febbraio marzo aprile maggio giugno luglio agosto "
        "settembre ottobre novembre dicembre").split()

CSS_BASE = """
@keyframes appare{from{opacity:0}}.appare{animation:appare .9s ease-out both}
@keyframes linea{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
.linea{stroke-dasharray:1;animation:linea .8s ease-out both}
@media (prefers-reduced-motion:reduce){*{animation:none!important}.impulso{display:none}}
"""


def testo(s, x, y, corpo, colore="#fff", peso=500, ancora="inizio"):
    """Converte il testo in tracciato, così appare uguale su ogni dispositivo."""
    font = FONT[peso]
    glifi, mappa = font.getGlyphSet(), font.getBestCmap()
    scala = corpo / font["head"].unitsPerEm
    nomi = [mappa.get(ord(c), ".notdef") for c in s]
    larghezza = sum(glifi[n].width for n in nomi) * scala
    x -= {"inizio": 0, "centro": larghezza / 2, "fine": larghezza}[ancora]
    penna = SVGPathPen(glifi, lambda v: f"{v:.1f}")
    for n in nomi:
        glifi[n].draw(TransformPen(penna, (scala, 0, 0, -scala, x, y)))
        x += glifi[n].width * scala
    return f'<path d="{penna.getCommands()}" fill="{colore}"/>'


def svg(altezza, etichetta, css, sfumatura, corpo):
    x2, y2, c1, c2 = sfumatura
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 {altezza}" width="800" '
        f'height="{altezza}" role="img" aria-label="{etichetta}"><style>{CSS_BASE}{css}</style>'
        f'<defs><linearGradient id="sfondo" x2="{x2}" y2="{y2}"><stop stop-color="{c1}"/>'
        f'<stop offset="1" stop-color="{c2}"/></linearGradient></defs>'
        f'<rect width="800" height="{altezza}" rx="20" fill="url(#sfondo)"/>{corpo}</svg>'
    )


# ------------------------------------------------------------------ progetti


def leggi_progetti():
    progetti = json.loads((RADICE / "progetti.json").read_text(encoding="utf-8"))
    for p in progetti:
        if p["area"] not in AREE:
            raise SystemExit(f'{p["nome"]}: area "{p["area"]}" sconosciuta. Aree: {", ".join(AREE)}')
        if p["stato"] not in STATI:
            raise SystemExit(f'{p["nome"]}: stato "{p["stato"]}" non valido. Usa: {", ".join(STATI)}')
    return progetti


def disegna_progetti(progetti):
    css = """
@keyframes nasce{0%{transform:scale(0)}70%{transform:scale(1.25)}}
.nasce{transform-box:fill-box;transform-origin:center;animation:nasce .7s ease-out both}
@keyframes respira{50%{transform:scale(1.07)}}
.respira{transform-box:fill-box;transform-origin:center;animation:respira 5s ease-in-out infinite}
"""
    o = testo("Projects", 40, 68, 43, peso=800)
    for i, (area, (colore, x, y)) in enumerate(AREE.items()):
        suoi = [p for p in progetti if p["area"] == area]
        n = len(suoi)
        raggio = 46 + min(n, 7) * 6
        o += (f'<circle class="respira" style="animation-delay:-{i}s" cx="{x}" cy="{y}" '
              f'r="{raggio + 12 if n else 40}" fill="{colore}" opacity="{.15 if n else .07}"/>')
        punti = ""
        for k, p in enumerate(suoi):
            angolo = -0.7 + i * 0.9 + k * 2.4  # angolo aureo: i punti non si sovrappongono
            distanza = 38 if n == 1 else 26 + (raggio - 28) * math.sqrt((k + 1) / n)
            u, v = x + distanza * math.cos(angolo), y + distanza * math.sin(angolo)
            dimensione = 12 if n <= 8 else 8
            o += (f'<path class="linea" pathLength="1" style="animation-delay:1s" '
                  f'd="M{x} {y}L{u:.0f} {v:.0f}" stroke="{colore}" stroke-width="2.5" opacity=".6"/>')
            stile = (f'fill="{colore}"' if p["stato"] == "su GitHub" else
                     f'fill="#1b2660" stroke="{colore}" stroke-width="3" stroke-dasharray="5 4"')
            punti += (f'<circle class="nasce" style="animation-delay:{.3 + k * .15:.2f}s" '
                      f'cx="{u:.0f}" cy="{v:.0f}" r="{dimensione}" {stile}/>')
        o += punti
        o += (f'<path d="M{x - 9} {y}h18M{x} {y - 9}v18" stroke="{colore}" stroke-width="4" '
              f'stroke-linecap="round" opacity="{1 if n else .7}"/>')
        sotto = suoi[0]["nome"] if n == 1 else f"{n} progetti" if n else "in arrivo"
        o += testo(area, x, y + 122, 26, "#fff" if n else "#b9c5ee", 800 if n else 500, "centro")
        o += testo(sotto, x, y + 151, 22, "#b9c5ee", ancora="centro")
    o += '<circle cx="52" cy="682" r="10" fill="#fff"/>' + testo("su GitHub", 74, 689, 22, "#dfe6ff")
    o += ('<circle cx="222" cy="682" r="10" fill="none" stroke="#fff" stroke-width="2.5" '
          'stroke-dasharray="4 3"/>') + testo("in lavorazione", 244, 689, 22, "#dfe6ff")
    return svg(715, "Projects", css, (1, 1, "#0c1233", "#2c3a86"), o)


# ---------------------------------------------------------------- contributi


def scarica_contributi(utente, token):
    query = """query($utente:String!){user(login:$utente){contributionsCollection{
      contributionCalendar{totalContributions weeks{contributionDays{
        date weekday contributionCount}}}}}}"""
    richiesta = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": query, "variables": {"utente": utente}}).encode(),
        {"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(richiesta, timeout=30) as risposta:
        dati = json.load(risposta)
    if dati.get("errors"):
        raise SystemExit(f'Errore da GitHub: {dati["errors"]}')
    return dati["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def colore_nel_tempo(t):
    """Dal blu (inizio anno) al giallo al corallo (oggi)."""
    tappe = [(143, 180, 255), (255, 210, 122), (255, 123, 134)]
    i = min(int(t * 2), 1)
    f = t * 2 - i
    return "#" + "".join(f"{int(a + (b - a) * f):02x}" for a, b in zip(tappe[i], tappe[i + 1]))


def curva(p, q):
    m = (p[0] + q[0]) / 2
    return f"C{m:.0f} {p[1]:.0f} {m:.0f} {q[1]:.0f} {q[0]:.0f} {q[1]:.0f}"


def disegna_contributi(calendario):
    o = testo("Contributions", 40, 64, 41, peso=800)
    settimane = calendario["weeks"] if calendario else []
    ultima = max(len(settimane) - 1, 1)

    def posizione(s, g):
        return 48 + s * 702 / ultima, 120 + g * 29

    attivi = {}
    for s, settimana in enumerate(settimane):
        for giorno in settimana["contributionDays"]:
            g, n = giorno["weekday"], giorno["contributionCount"]
            if n:
                attivi.setdefault(s, {})[g] = n
            else:
                x, y = posizione(s, g)
                o += f'<circle cx="{x:.0f}" cy="{y}" r="1.7" fill="#8f9fe0" opacity=".35"/>'

    livelli = sorted(attivi)
    fitto = len(livelli) > 20
    for a, b in zip(livelli, livelli[1:]):  # collega ogni livello al successivo
        for ga in attivi[a]:
            for gb in attivi[b]:
                p, q = posizione(a, ga), posizione(b, gb)
                o += (f'<path class="linea" pathLength="1" style="animation-delay:{.2 + a * .045:.2f}s" '
                      f'd="M{p[0]:.0f} {p[1]:.0f}{curva(p, q)}" fill="none" '
                      f'stroke="{colore_nel_tempo(a / ultima)}" stroke-width="{1.3 if fitto else 2.2}" '
                      f'opacity="{.4 if fitto else .65}"/>')
    for s in livelli:
        for g, n in attivi[s].items():
            x, y = posizione(s, g)
            c, r = colore_nel_tempo(s / ultima), (3 if fitto else 5.5) + min(n, 5) * 0.9
            o += (f'<g class="appare" style="animation-delay:{.2 + s * .045:.2f}s">'
                  f'<circle cx="{x:.0f}" cy="{y}" r="{r * 2:.1f}" fill="{c}" opacity=".25"/>'
                  f'<circle cx="{x:.0f}" cy="{y}" r="{r:.1f}" fill="{c}"/></g>')

    if len(livelli) > 1:  # la luce con la scia passa dal giorno più attivo di ogni settimana
        via = [posizione(s, max(attivi[s], key=attivi[s].get)) for s in livelli]
        d = f"M{via[0][0]:.0f} {via[0][1]:.0f}" + "".join(curva(p, q) for p, q in zip(via, via[1:]))
        for k in range(9):
            inizio = 3 + k * 0.055
            o += (f'<circle class="impulso" r="{7 - k * .6:.1f}" fill="#fff" opacity="0">'
                  f'<animateMotion path="{d}" dur="7s" begin="{inizio:.2f}s" repeatCount="indefinite"/>'
                  f'<set attributeName="opacity" to="{.95 - k * .1:.2f}" begin="{inizio:.2f}s"/></circle>')

    if settimane:
        estremi = settimane[0]["contributionDays"][0], settimane[-1]["contributionDays"][-1]
        da, a = (date.fromisoformat(e["date"]) for e in estremi)
        o += testo(f"{MESI[da.month - 1]} {da.year}", 40, 364, 22, "#b9c5ee")
        o += testo(f'{calendario["totalContributions"]} nell\'ultimo anno', 400, 364, 22, peso=800, ancora="centro")
        o += testo(f"{MESI[a.month - 1]} {a.year}", 760, 364, 22, "#b9c5ee", ancora="fine")
    else:
        o += testo("in aggiornamento", 400, 225, 26, "#b9c5ee", ancora="centro")
    return svg(400, "Contributions", "", (0, 1, "#0c1233", "#3a2f78"), o)


def main():
    assets = RADICE / "assets"
    assets.mkdir(exist_ok=True)
    (assets / "progetti.svg").write_text(disegna_progetti(leggi_progetti()), encoding="utf-8")

    token, utente = os.environ.get("GITHUB_TOKEN"), os.environ.get("GITHUB_USER", "marianapellecchia")
    contributi = assets / "contributi.svg"
    if token:
        contributi.write_text(disegna_contributi(scarica_contributi(utente, token)), encoding="utf-8")
    elif not contributi.exists():
        contributi.write_text(disegna_contributi(None), encoding="utf-8")


if __name__ == "__main__":
    main()
