"""Genera assets/progetti.svg: ogni area è un cluster, ogni progetto un punto."""

import json
import math
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

RADICE = Path(__file__).resolve().parent.parent
FONT = {
    peso: TTFont(RADICE / f"scripts/font/outfit-latin-{peso}-normal.woff2")
    for peso in (400, 500)
}

# Per aggiungere un'area: nome -> (colore, x, y del centro)
AREE = {
    "Software Python": ("#ffffff", 120, 145),
    "Data Engineering": ("#ff7b86", 310, 145),
    "Machine Learning": ("#8fb4ff", 500, 145),
    "Deep Learning": ("#ffd27a", 690, 145),
    "Agentic AI": ("#c9a6ff", 880, 145),
}
STATI = ("su GitHub", "in lavorazione")

CSS_BASE = """
@keyframes appare{from{opacity:0}}.appare{animation:appare .9s ease-out both}
@keyframes linea{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}
.linea{stroke-dasharray:1;animation:linea .8s ease-out both}
@media (prefers-reduced-motion:reduce){*{animation:none!important}}
"""


def testo(s, x, y, corpo, colore="#fff", peso=400, ancora="inizio"):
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
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 {altezza}" width="1000" '
        f'height="{altezza}" role="img" aria-label="{etichetta}"><style>{CSS_BASE}{css}</style>'
        f'<defs><linearGradient id="sfondo" x2="{x2}" y2="{y2}"><stop stop-color="{c1}"/>'
        f'<stop offset="1" stop-color="{c2}"/></linearGradient></defs>'
        f'<rect width="1000" height="{altezza}" rx="16" fill="url(#sfondo)"/>{corpo}</svg>'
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
    o = testo("Projects", 36, 50, 28, peso=500)
    for i, (area, (colore, x, y)) in enumerate(AREE.items()):
        suoi = [p for p in progetti if p["area"] == area]
        n = len(suoi)
        raggio = 32 + min(n, 7) * 5
        o += (f'<circle class="respira" style="animation-delay:-{i}s" cx="{x}" cy="{y}" '
              f'r="{raggio + 10 if n else 30}" fill="{colore}" opacity="{.15 if n else .07}"/>')
        punti = ""
        for k, p in enumerate(suoi):
            angolo = -0.7 + i * 0.9 + k * 2.4  # angolo aureo: i punti non si sovrappongono
            distanza = 25 if n == 1 else 18 + (raggio - 20) * math.sqrt((k + 1) / n)
            u, v = x + distanza * math.cos(angolo), y + distanza * math.sin(angolo)
            dimensione = 8 if n <= 8 else 6
            o += (f'<path class="linea" pathLength="1" style="animation-delay:1s" '
                  f'd="M{x} {y}L{u:.0f} {v:.0f}" stroke="{colore}" stroke-width="1.8" opacity=".6"/>')
            stile = (f'fill="{colore}"' if p["stato"] == "su GitHub" else
                     f'fill="#1b2660" stroke="{colore}" stroke-width="2" stroke-dasharray="4 3"')
            punti += (f'<circle class="nasce" style="animation-delay:{.3 + k * .15:.2f}s" '
                      f'cx="{u:.0f}" cy="{v:.0f}" r="{dimensione}" {stile}/>')
        o += punti
        o += (f'<path d="M{x - 6} {y}h12M{x} {y - 6}v12" stroke="{colore}" stroke-width="2.5" '
              f'stroke-linecap="round" opacity="{1 if n else .7}"/>')
        sotto = suoi[0]["nome"] if n == 1 else f"{n} progetti" if n else "in arrivo"
        o += testo(area, x, y + 104, 20, "#fff" if n else "#b9c5ee", 500 if n else 400, "centro")
        o += testo(sotto, x, y + 129, 17, "#b9c5ee", ancora="centro")
    o += '<circle cx="712" cy="41" r="6" fill="#fff"/>' + testo("su GitHub", 726, 47, 17, "#dfe6ff")
    o += ('<circle cx="838" cy="41" r="6" fill="none" stroke="#fff" stroke-width="1.8" '
          'stroke-dasharray="3 2.5"/>') + testo("in lavorazione", 852, 47, 17, "#dfe6ff")
    return svg(300, "Projects", css, (1, 1, "#0c1233", "#2c3a86"), o)


def main():
    grafico = RADICE / "assets/progetti.svg"
    grafico.write_text(disegna_progetti(leggi_progetti()), encoding="utf-8")


if __name__ == "__main__":
    main()
