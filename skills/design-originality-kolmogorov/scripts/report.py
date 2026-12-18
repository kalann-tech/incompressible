#!/usr/bin/env python3
"""
report.py — Étapes 4 et 5 : score final, historique, rapports HTML / PDF / PNG.

  python report.py SCORES.json --grids DOSSIER_GRILLES --out DOSSIER [--target NOM ...] [--history FICHIER.jsonl]

Produit, pour chaque page ciblée :  <nom>/report.html, report.pdf, report.png
et pour le corpus entier :         benchmark.html, benchmark.pdf, benchmark.png
"""
import argparse, base64, hashlib, html, io, json, math, time
from pathlib import Path

from PIL import Image

import grid as gridmod

INK, MUTED, LINE, BG2 = "#1d2433", "#5b6475", "#e4e6eb", "#f6f5f1"
TEAL, AMBER, RED, GREEN = "#0f766e", "#b45309", "#b91c1c", "#15803d"
LAYER_FR = {"structure": "Structure", "style": "Style", "visual": "Visuel", "copy": "Texte"}

E = html.escape


# ----------------------------------------------------------------------------- utilitaires
def img_uri(path, width=560, max_h=1500, q=78):
    p = Path(path)
    if not p.exists():
        return ""
    im = Image.open(p).convert("RGB")
    r = width / im.width
    im = im.resize((width, max(1, int(im.height * r))), Image.LANCZOS)
    if im.height > max_h:
        im = im.crop((0, 0, width, max_h))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=q)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def fmt(v, d=1):
    return "—" if v is None else f"{v:.{d}f}".replace(".", ",")


def color_for(v, good=70, ok=50):
    if v is None:
        return MUTED
    return GREEN if v >= good else AMBER if v >= ok else RED


def svg_hbars(items, vmax=100, width=640, unit="", label_w=190, bar_h=22, gap=8, ref=None, ref_label="", vmin=0):
    """items = [(label, value, highlight)]"""
    h = len(items) * (bar_h + gap) + 30
    plot = width - label_w - 60
    out = [f'<svg viewBox="0 0 {width} {h}" width="100%" role="img" style="font-family:inherit">']
    for i, (lab, v, hi) in enumerate(items):
        y = 10 + i * (bar_h + gap)
        w = max(1, plot * ((v - vmin) / (vmax - vmin) if vmax > vmin else 0))
        fill = TEAL if hi else "#c9ced8"
        out.append(f'<text x="{label_w - 10}" y="{y + bar_h / 2 + 4}" text-anchor="end" font-size="12.5" fill="{INK if hi else MUTED}" font-weight="{600 if hi else 400}">{E(lab)}</text>')
        out.append(f'<rect x="{label_w}" y="{y}" width="{w:.1f}" height="{bar_h}" rx="3" fill="{fill}"/>')
        out.append(f'<text x="{label_w + w + 6}" y="{y + bar_h / 2 + 4}" font-size="12.5" fill="{INK}" font-family="ui-monospace,Menlo,monospace">{fmt(v)}{unit}</text>')
    if ref is not None:
        x = label_w + plot * (ref - vmin) / (vmax - vmin)
        out.append(f'<line x1="{x:.1f}" y1="4" x2="{x:.1f}" y2="{h - 22}" stroke="{AMBER}" stroke-dasharray="4 3" stroke-width="1.2"/>')
        out.append(f'<text x="{x:.1f}" y="{h - 8}" text-anchor="middle" font-size="11" fill="{AMBER}">{E(ref_label)}</text>')
    if vmin:
        out.append(f'<text x="{label_w}" y="{h - 8}" font-size="10.5" fill="{MUTED}">axe de {fmt(vmin, 0)} à {fmt(vmax, 0)}</text>')
    out.append("</svg>")
    return "".join(out)


def svg_layers(target, mean, width=640):
    layers = list(LAYER_FR)
    h, label_w, plot = 4 * 52 + 30, 110, width - 110 - 70
    out = [f'<svg viewBox="0 0 {width} {h}" width="100%" role="img">']
    for i, L in enumerate(layers):
        y = 8 + i * 52
        out.append(f'<text x="{label_w - 10}" y="{y + 20}" text-anchor="end" font-size="13" fill="{INK}">{LAYER_FR[L]}</text>')
        for k, (v, col, tag) in enumerate([(target[L], TEAL, "cette page"), (mean[L], "#c9ced8", "moyenne du corpus")]):
            w = plot * v / 100
            yy = y + k * 20
            out.append(f'<rect x="{label_w}" y="{yy}" width="{max(1, w):.1f}" height="16" rx="3" fill="{col}"/>')
            out.append(f'<text x="{label_w + w + 6}" y="{yy + 12}" font-size="11.5" fill="{INK if k == 0 else MUTED}" font-family="ui-monospace,Menlo,monospace">{fmt(v)}</text>')
    out.append(f'<rect x="{label_w}" y="{h - 16}" width="12" height="10" fill="{TEAL}"/><text x="{label_w + 18}" y="{h - 7}" font-size="11" fill="{MUTED}">cette page</text>')
    out.append(f'<rect x="{label_w + 110}" y="{h - 16}" width="12" height="10" fill="#c9ced8"/><text x="{label_w + 128}" y="{h - 7}" font-size="11" fill="{MUTED}">moyenne des autres pages</text>')
    out.append("</svg>")
    return "".join(out)


def svg_heatmap(names, M, highlight=None, cell=40, short=None):
    n = len(names)
    short = short or names
    lw = 170
    W, H = lw + n * cell + 10, lw - 40 + n * cell + 10
    top = lw - 40
    out = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img">']
    for j, nm in enumerate(short):
        x = lw + j * cell + cell / 2
        out.append(f'<text transform="translate({x + 4},{top - 6}) rotate(-50)" font-size="11" fill="{INK if names[j] == highlight else MUTED}" font-weight="{600 if names[j] == highlight else 400}">{E(nm)}</text>')
    for i in range(n):
        y = top + i * cell
        out.append(f'<text x="{lw - 8}" y="{y + cell / 2 + 4}" text-anchor="end" font-size="11" fill="{INK if names[i] == highlight else MUTED}" font-weight="{600 if names[i] == highlight else 400}">{E(short[i])}</text>')
        for j in range(n):
            v = M[i][j]
            if i == j:
                fill, txt = "#eef0f3", ""
            else:
                a = max(0.0, min(1.0, (v - 0.15) / 0.6))
                r = int(246 + (15 - 246) * a); g = int(245 + (118 - 245) * a); b = int(241 + (110 - 241) * a)
                fill, txt = f"rgb({r},{g},{b})", str(round(100 * v))
            out.append(f'<rect x="{lw + j * cell}" y="{y}" width="{cell - 2}" height="{cell - 2}" rx="3" fill="{fill}"/>')
            if txt:
                out.append(f'<text x="{lw + j * cell + cell / 2 - 1}" y="{y + cell / 2 + 4}" text-anchor="middle" font-size="11" fill="{"#fff" if (v - 0.15) / 0.6 > 0.55 else INK}" font-family="ui-monospace,Menlo,monospace">{txt}</text>')
    out.append("</svg>")
    return "".join(out)


def svg_history(rows, width=640, h=190):
    if len(rows) < 2:
        return ""
    keys = [("combined", INK, "score final"), ("math", TEAL, "maths"), ("grid", AMBER, "grille IA"), ("quality", "#8b93a3", "qualité")]
    lw, plot_w, plot_h = 40, width - 60, h - 50
    out = [f'<svg viewBox="0 0 {width} {h}" width="100%" role="img">']
    for t in (0, 50, 100):
        y = 10 + plot_h * (1 - t / 100)
        out.append(f'<line x1="{lw}" x2="{lw + plot_w}" y1="{y}" y2="{y}" stroke="{LINE}"/><text x="{lw - 6}" y="{y + 4}" text-anchor="end" font-size="10" fill="{MUTED}">{t}</text>')
    n = len(rows)
    for k, col, lab in keys:
        pts = [(lw + plot_w * i / (n - 1), 10 + plot_h * (1 - (r.get(k) or 0) / 100)) for i, r in enumerate(rows) if r.get(k) is not None]
        if len(pts) >= 2:
            out.append(f'<polyline fill="none" stroke="{col}" stroke-width="2" points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}"/>')
    for i, r in enumerate(rows):
        x = lw + plot_w * i / (n - 1)
        out.append(f'<text x="{x}" y="{h - 26}" text-anchor="middle" font-size="10" fill="{MUTED}">{E(r["date"][5:10])}</text>')
    x = lw
    for k, col, lab in keys:
        out.append(f'<rect x="{x}" y="{h - 14}" width="10" height="10" fill="{col}"/><text x="{x + 14}" y="{h - 5}" font-size="11" fill="{MUTED}">{lab}</text>')
        x += 110
    out.append("</svg>")
    return "".join(out)


# ----------------------------------------------------------------------------- formules (MathML + vulgarisation)
def mrow(s):
    return f'<math display="block">{s}</math>'


FORMULAS = [
    ("Similarité entre deux pages",
     mrow('<mi>S</mi><mo>(</mo><mi>x</mi><mo>,</mo><mi>y</mi><mo>)</mo><mo>=</mo><mn>0,35</mn><msub><mi>S</mi><mtext>structure</mtext></msub><mo>+</mo><mn>0,30</mn><msub><mi>S</mi><mtext>style</mtext></msub><mo>+</mo><mn>0,15</mn><msub><mi>S</mi><mtext>visuel</mtext></msub><mo>+</mo><mn>0,20</mn><msub><mi>S</mi><mtext>texte</mtext></msub>'),
     "On compare deux pages comme deux maisons : le plan (ordre des sections + carte des blocs), la déco (palette, polices, arrondis, ombres), la photo de la façade (capture d'écran réduite) et ce qui est écrit dessus (le texte). Chaque couche donne un nombre entre 0 (rien en commun) et 1 (identique). La structure pèse le plus, parce qu'un simple changement de couleurs ne crée pas un nouveau design.",
     "Découpage en couches inspiré du Design Creativity Bench (structure mesurée à part du style)."),
    ("Atypicité (originalité relative)",
     mrow('<mi>A</mi><mo>(</mo><mi>x</mi><mo>)</mo><mo>=</mo><mn>100</mn><mo>×</mo><mo>(</mo><mn>1</mn><mo>−</mo><mfrac><mn>1</mn><mrow><mi>n</mi><mo>−</mo><mn>1</mn></mrow></mfrac><munder><mo>∑</mo><mrow><mi>y</mi><mo>≠</mo><mi>x</mi></mrow></munder><mi>S</mi><mo>(</mo><mi>x</mi><mo>,</mo><mi>y</mi><mo>)</mo><mo>)</mo>'),
     "C'est la distance moyenne entre ta page et toutes les autres du corpus. Si ta page ressemble en moyenne à 40 % aux autres, son atypicité vaut 60. Ce n'est pas un jugement de goût : c'est « à quel point tu sors du lot ».",
     "Même définition que l'étude « One Tool, One Taste? » (73 sites faits avec Lovable)."),
    ("Nombre effectif de designs (Vendi score)",
     mrow('<mi>VS</mi><mo>=</mo><mi>exp</mi><mo>(</mo><mo>−</mo><munder><mo>∑</mo><mi>i</mi></munder><msub><mi>λ</mi><mi>i</mi></msub><mi>log</mi><msub><mi>λ</mi><mi>i</mi></msub><mo>)</mo><mspace width="1em"/><mtext>avec</mtext><mspace width="0.5em"/><msub><mi>λ</mi><mi>i</mi></msub><mtext> valeurs propres de </mtext><mi>K</mi><mo>/</mo><mi>n</mi>'),
     "Combien de designs vraiment différents contient le corpus. Dix pages qui sont des copies l'une de l'autre = 1 design effectif ; dix pages toutes différentes = 10. La « contribution » d'une page, c'est ce que le corpus perd en diversité si on la retire.",
     "Friedman & Dieng (2022), utilisé comme mesure principale de diversité dans l'étude Lovable."),
    ("Distance par compression (texte)",
     mrow('<mi>NCD</mi><mo>(</mo><mi>x</mi><mo>,</mo><mi>y</mi><mo>)</mo><mo>=</mo><mfrac><mrow><mi>C</mi><mo>(</mo><mi>x</mi><mi>y</mi><mo>)</mo><mo>−</mo><mi>min</mi><mo>(</mo><mi>C</mi><mo>(</mo><mi>x</mi><mo>)</mo><mo>,</mo><mi>C</mi><mo>(</mo><mi>y</mi><mo>)</mo><mo>)</mo></mrow><mrow><mi>max</mi><mo>(</mo><mi>C</mi><mo>(</mo><mi>x</mi><mo>)</mo><mo>,</mo><mi>C</mi><mo>(</mo><mi>y</mi><mo>)</mo><mo>)</mo></mrow></mfrac>'),
     "C(·) = la taille une fois compressé (comme un .zip). Un compresseur repère les répétitions : si zipper A et B ensemble ne coûte presque rien de plus que A seul, c'est que B répète A. C'est une approximation calculable de la complexité de Kolmogorov, qui, elle, est incalculable.",
     "Cilibrasi & Vitányi (2005)."),
    ("Nouveauté du texte face au corpus",
     mrow('<mi>N</mi><mo>(</mo><mi>x</mi><mo>|</mo><mi>K</mi><mo>)</mo><mo>=</mo><mfrac><mrow><mi>C</mi><mo>(</mo><mi>K</mi><mi>x</mi><mo>)</mo><mo>−</mo><mi>C</mi><mo>(</mo><mi>K</mi><mo>)</mo></mrow><mrow><mi>C</mi><mo>(</mo><mi>x</mi><mo>)</mo></mrow></mfrac>'),
     "La part de ton texte qui reste « à apprendre » quand on a déjà lu tous les autres sites. 0 = tout était prévisible, 1 = tout est neuf.",
     "Complexité conditionnelle approchée par compression."),
    ("Surprise d'un choix de design (surprisal)",
     mrow('<mi>I</mi><mo>(</mo><mi>t</mi><mo>)</mo><mo>=</mo><mo>−</mo><msub><mi>log</mi><mn>2</mn></msub><mi>p</mi><mo>(</mo><mi>t</mi><mo>)</mo><mspace width="1em"/><mi>p</mi><mo>(</mo><mi>t</mi><mo>)</mo><mo>=</mo><mfrac><mrow><mi>k</mi><mo>+</mo><mn>1</mn></mrow><mrow><mi>n</mi><mo>−</mo><mn>1</mn><mo>+</mo><mn>2</mn></mrow></mfrac>'),
     "Une info rare surprend, une info banale ne surprend pas. Un choix présent sur presque toutes les autres pages (même police, hero centré) vaut presque 0 bit ; un choix que personne d'autre n'a fait vaut le maximum. k = nombre d'autres pages qui font le même choix (+1 et +2 : lissage de Laplace, pour ne jamais diviser par zéro).",
     "Théorie de l'information de Shannon (1948)."),
    ("Score maths calibré (T-score)",
     mrow('<mi>T</mi><mo>=</mo><mn>50</mn><mo>+</mo><mn>10</mn><mo>×</mo><mfrac><mrow><mi>r</mi><mo>−</mo><mi>μ</mi></mrow><mi>σ</mi></mfrac><mspace width="1em"/><mi>r</mi><mo>=</mo><mn>0,7</mn><mfrac><mi>A</mi><mn>100</mn></mfrac><mo>+</mo><mn>0,3</mn><mfrac><mover><mi>I</mi><mo>¯</mo></mover><msub><mi>I</mi><mi>max</mi></msub></mfrac>'),
     "Une note normalisée, comme à un concours : 50 = la moyenne du groupe, 60 = un écart-type au-dessus, 40 = un écart-type en dessous. Elle est donc toujours relative au corpus choisi.",
     "Même présentation que le classement du Design Creativity Bench."),
    ("Lisibilité (contraste WCAG)",
     mrow('<mi>CR</mi><mo>=</mo><mfrac><mrow><msub><mi>L</mi><mn>1</mn></msub><mo>+</mo><mn>0,05</mn></mrow><mrow><msub><mi>L</mi><mn>2</mn></msub><mo>+</mo><mn>0,05</mn></mrow></mfrac><mspace width="1em"/><mo>≥</mo><mn>4,5</mn>'),
     "L = luminance relative du texte et de son fond. En dessous de 4,5:1 (3:1 pour un gros titre), une partie des lecteurs ne lit pas correctement le texte.",
     "W3C, WCAG 2.2 — critère 1.4.3."),
    ("Grille IA fixe",
     mrow('<mi>G</mi><mo>=</mo><mn>100</mn><mo>×</mo><mo>(</mo><mn>1</mn><mo>−</mo><mfrac><mrow><mo>∑</mo><msub><mi>w</mi><mi>i</mi></msub><msub><mi>v</mi><mi>i</mi></msub></mrow><mrow><mo>∑</mo><msub><mi>w</mi><mi>i</mi></msub></mrow></mfrac><mo>)</mo><mspace width="1em"/><msub><mi>v</mi><mi>i</mi></msub><mo>∈</mo><mo>{</mo><mn>0</mn><mo>;</mo><mn>0,5</mn><mo>;</mo><mn>1</mn><mo>}</mo>'),
     "Les mêmes 19 questions à chaque fois, en oui / non / incertain, avec une preuve obligatoire. Chaque motif générique présent fait perdre des points selon son poids w. Des questions binaires sont beaucoup plus stables qu'une note globale « au feeling ».",
     "Questions inspirées de unslop-ui, audit-ai-design-slop et design-anti-slop."),
    ("Score final",
     mrow('<mi>O</mi><mo>=</mo><mfrac><mrow><mi>T</mi><mo>+</mo><mi>G</mi></mrow><mn>2</mn></mfrac><mspace width="1em"/><mtext>seulement si le contrôle qualité est validé</mtext>'),
     "L'originalité n'a de valeur que sur un site qui marche : si la page déborde sur mobile ou plante, on ne calcule pas de score final. Les maths sont stables mais aveugles au sens ; l'IA est plus fine mais variable. On garde les deux côte à côte.",
     "Hybride justifié par le Design Creativity Bench : le meilleur juge LLM était plus précis mais pas assez stable pour un classement."),
]

CSS = f"""
:root{{color-scheme:light}} *{{box-sizing:border-box;min-width:0}} html{{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
body{{margin:0;background:{BG2};color:{INK};font:15px/1.6 -apple-system,BlinkMacSystemFont,"Segoe UI",system-ui,sans-serif}}
.wrap{{max-width:920px;margin:0 auto;padding:40px 28px 60px}}
h1,h2,h3{{font-family:"Iowan Old Style","Palatino Linotype",Georgia,serif;font-weight:600;letter-spacing:-.01em;margin:0}}
h1{{font-size:34px;line-height:1.15}} h2,h3{{break-after:avoid}} h2{{font-size:23px;margin:0 0 6px}} h3{{font-size:17px;margin:0 0 6px}}
.kicker{{font-weight:600;font-size:13px;color:{TEAL}}}
.muted{{color:{MUTED}}} .mono{{font-family:ui-monospace,Menlo,monospace}}
.card{{background:#fff;border:1px solid {LINE};border-radius:14px;padding:22px 24px;margin:18px 0;break-inside:avoid}}
.grid3{{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}} .grid2{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}
.score{{background:#fff;border:1px solid {LINE};border-radius:14px;padding:16px 18px}}
.score .v{{font:600 40px/1 ui-monospace,Menlo,monospace;margin:8px 0 4px}} .score .l{{font-size:13px;color:{MUTED}}}
.final{{display:flex;align-items:center;gap:22px;background:{INK};color:#fff;border-radius:16px;padding:22px 26px;margin:18px 0}}
.final .v{{font:600 56px/1 ui-monospace,Menlo,monospace}} .final p{{margin:0;color:#c9ced8}}
.pill{{display:inline-block;font-size:12px;padding:2px 9px;border-radius:99px;border:1px solid {LINE};margin:2px 4px 2px 0;background:#fff}}
.ok{{color:{GREEN}}} .ko{{color:{RED}}} .warn{{color:{AMBER}}}
table{{width:100%;border-collapse:collapse;font-size:13.5px}} th,td{{text-align:left;padding:7px 8px;border-bottom:1px solid {LINE};vertical-align:top}}
th{{font-weight:600;color:{MUTED};font-size:12px;text-transform:uppercase;letter-spacing:.04em}}
.shots{{display:grid;grid-template-columns:2.2fr 1fr;gap:14px;align-items:start}} .shots img{{width:100%;border:1px solid {LINE};border-radius:10px;display:block}}
.formula{{border-top:1px solid {LINE};padding:16px 0 12px;break-inside:avoid}} .formula:first-of-type{{border-top:0}}
math{{font-size:17px;margin:8px 0;overflow-x:auto}} .src{{font-size:12px;color:{MUTED};font-style:italic}}
.seq{{display:flex;flex-wrap:wrap;gap:6px;align-items:center;font-size:12.5px}} .seq span{{background:{BG2};border:1px solid {LINE};border-radius:6px;padding:2px 8px}}
.bits{{display:inline-block;width:64px;height:8px;background:{LINE};border-radius:4px;overflow:hidden;vertical-align:middle;margin-right:6px}} .bits i{{display:block;height:100%;background:{TEAL}}}
.foot{{font-size:12px;color:{MUTED};margin-top:30px}}
@media print{{body{{background:#fff}} .wrap{{padding:0 6px}} .card{{border-color:#ddd}} @page{{margin:14mm 12mm}}}}
@media (max-width:700px){{.grid3,.grid2,.shots{{grid-template-columns:1fr}} h1{{font-size:27px}}}}
"""


SEARCH_META = ("Rapport d'audit d'originalité d'une page web : scores de qualité, d'originalité mathématique et de grille IA, "
               "captures du rendu, graphiques de comparaison avec un corpus de templates et formules expliquées. "
               "Ressemble à un rapport d'audit ou un benchmark de design imprimable.")


def page_shell(title, body):
    return (f'<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{E(title)}</title><meta name="claude:search" content="{E(SEARCH_META)}"><style>{CSS}</style></head>'
            f'<body><div class="wrap">{body}</div></body></html>')


def axis_lo(S):
    return max(0, 5 * math.floor((min(S["pages"][x]["atypicality"]["total"] for x in S["names"]) - 8) / 5))


def axis_hi(S):
    return min(100, 5 * math.ceil((max(S["pages"][x]["atypicality"]["total"] for x in S["names"]) + 3) / 5))


def short_name(n, k=22):
    return n if len(n) <= k else n[:k - 1] + "…"


# ----------------------------------------------------------------------------- calcul du score final
def combine(p, g):
    q = p["quality"]
    G = g["score"] if g else None
    T = p["math_score"]
    short = len(p.get("sequence", [])) < 3  # moins de 3 sections : pas assez de matière pour juger
    O = round((T + G) / 2, 1) if (q["gate"] and G is not None and not short) else None
    return {"quality": q["score"], "gate": q["gate"], "math": T, "grid": G, "combined": O, "too_short": short}


def verdict(c):
    if not c["gate"]:
        return "Contrôle qualité non validé : on corrige d'abord, on mesure l'originalité ensuite."
    O = c["combined"]
    if c.get("too_short"):
        return "Page trop courte (moins de 3 sections) : une page presque vide n'est pas « originale », score final non calculé."
    if O is None:
        return "Grille IA non remplie : score final non calculé."
    if O >= 65:
        return "Se démarque nettement du corpus, avec peu de motifs génériques."
    if O >= 50:
        return "Au-dessus de la moyenne du corpus, mais plusieurs motifs génériques restent visibles."
    if O >= 35:
        return "Proche de la moyenne : la page ressemble fortement à ce qui existe déjà."
    return "Très proche des templates du corpus : la page passe pour générique."


# ----------------------------------------------------------------------------- rapport d'une page
def page_report(S, name, g, hist_rows, out_dir):
    p = S["pages"][name]
    q = p["quality"]
    c = combine(p, g)
    others = [x for x in S["names"] if x != name]
    mean_layers = {L: sum(S["pages"][x]["atypicality"][L] for x in others) / len(others) for L in LAYER_FR}
    run = Path(p["run_dir"])
    nn = p["nearest"]
    nn_run = Path(S["pages"][nn["name"]]["run_dir"])
    b = []
    b.append(f'<div class="kicker">Audit d\'originalité · grille v{E(g["version"] if g else "—")} · corpus de {S["n"]} pages</div>')
    b.append(f'<h1 style="margin:10px 0 6px">{E(name)}</h1><div class="muted mono" style="font-size:13px">{E(p["url"])} · {time.strftime("%d/%m/%Y %H:%M")}</div>')
    O = c["combined"]
    b.append(f'<div class="final"><div class="v">{fmt(O, 0) if O is not None else "—"}</div><div><div style="font-weight:600;font-size:17px">Score final d\'originalité</div><p>{E(verdict(c))}</p></div></div>')
    b.append('<div class="grid3">')
    b.append(f'<div class="score"><div class="kicker">1 · Qualité</div><div class="v" style="color:{color_for(q["score"], 85, 60)}">{fmt(q["score"], 0)}</div><div class="l">{"✓ contrôle validé" if q["gate"] else "✗ contrôle bloquant"} · contraste {fmt(100 * q["contrast"]["pass_rate"], 1)} %</div></div>')
    b.append(f'<div class="score"><div class="kicker">2 · Maths</div><div class="v" style="color:{color_for(p["math_score"], 60, 45)}">{fmt(p["math_score"], 0)}</div><div class="l">T-score · rang {p["rank"]}/{S["n"]} · atypicité {fmt(p["atypicality"]["total"])}</div></div>')
    gs = g["score"] if g else None
    b.append(f'<div class="score"><div class="kicker">3 · Grille IA</div><div class="v" style="color:{color_for(gs, 70, 50)}">{fmt(gs, 0)}</div><div class="l">{(str(g["present"]) + " motif(s) générique(s) sur " + str(g["total"])) if g else "non remplie"}</div></div>')
    b.append('</div>')
    # captures
    b.append(f'<div class="card"><h2>Captures du rendu</h2><p class="muted" style="margin:0 0 12px">Rendu réel dans Chrome, 1280 px (desktop) et 375 px (mobile).</p><div class="shots"><img src="{img_uri(run / "desktop_full.png", 620, 560)}" alt="desktop"><img src="{img_uri(run / "mobile_full.png", 300, 600)}" alt="mobile"></div></div>')
    # qualité
    rows = []
    for vp in ("mobile", "tablet", "desktop", "wide"):
        v = q["per_viewport"].get(vp, {})
        if not v:
            continue
        over = (v.get("scrollWidth") or 0) - (v.get("viewportWidth") or 0)
        rows.append(f'<tr><td>{vp} ({v.get("viewportWidth")} px)</td><td class="{"ko" if over > 1 else "ok"}">{"débordement " + str(over) + " px" if over > 1 else "aucun débordement"}</td>'
                    f'<td class="{"warn" if v.get("tapTooSmallCount") else "ok"}">{v.get("tapTooSmallCount") or 0}</td><td class="{"warn" if v.get("tinyText") else "ok"}">{v.get("tinyText") or 0}</td></tr>')
    issues = "".join(f'<li class="ko">{E(x)}</li>' for x in q["blocking"]) + "".join(f'<li class="warn">{E(x)}</li>' for x in q["issues"])
    b.append(f'<div class="card"><div class="kicker">Étape 1</div><h2>Le site est-il correct et responsive ?</h2>'
             f'<p class="muted">Inspiré de <i>responsiveness-check</i> (largeurs testées) et de <i>design-auditor</i> (contraste WCAG). Une erreur bloquante empêche le calcul du score final.</p>'
             f'<table><tr><th>Largeur</th><th>Défilement horizontal</th><th>Cibles tactiles &lt; 24 px</th><th>Textes &lt; 12 px</th></tr>{"".join(rows)}</table>'
             f'<ul style="margin:14px 0 0">{issues or "<li class=ok>Aucun problème détecté.</li>"}</ul>'
             f'<p class="muted" style="font-size:12.5px;margin-top:10px">Contraste vérifié sur {q["contrast"]["checked_chars"]} caractères ; {q["contrast"]["unverifiable_chars"]} non vérifiables (texte sur image ou en dégradé).'
             f'{" Ressources externes bloquées pendant la mesure : " + E(", ".join(q["blocked_external"][:6])) + "." if q["blocked_external"] else ""}</p></div>')
    # maths
    bars = [(short_name(x), S["pages"][x]["atypicality"]["total"], x == name) for x in sorted(S["names"], key=lambda x: -S["pages"][x]["atypicality"]["total"])]
    b.append(f'<div class="card"><div class="kicker">Étape 2</div><h2>Atypicité face au corpus</h2><p class="muted">Plus la barre est longue, plus la page s\'éloigne des autres (100 − similarité moyenne).</p>{svg_hbars(bars, vmin=axis_lo(S), vmax=axis_hi(S), ref=S["atypicality_mean"], ref_label="moyenne " + fmt(S["atypicality_mean"]))}</div>')
    b.append(f'<div class="card"><h3>Par couche</h3><p class="muted">Où la page se distingue, et où elle ressemble aux autres.</p>{svg_layers(p["atypicality"], mean_layers)}</div>')
    nl = nn["layers"]
    b.append(f'<div class="card"><h3>Son plus proche voisin : {E(nn["name"])} — {fmt(nn["similarity"])} % de similarité</h3>'
             f'<div class="grid2" style="margin-top:10px"><img style="width:100%;border:1px solid {LINE};border-radius:10px" src="{img_uri(nn_run / "desktop_viewport.png", 440, 300)}"><div>'
             f'<table>{"".join(f"<tr><td>{LAYER_FR[k]}</td><td class=mono>{fmt(v)} %</td></tr>" for k, v in nl.items())}</table>'
             f'<p class="muted" style="font-size:13px">Au-dessus de 70 %, deux pages sont considérées comme très proches (seuil utilisé dans l\'étude Lovable).</p></div></div>'
             f'<p style="margin:14px 0 4px"><b>Enchaînement des sections détecté :</b></p><div class="seq">{" ".join(f"<span>{E(s)}</span>" for s in p["sequence"])}</div></div>')
    toks = p["surprisal"]["tokens"]
    trs = "".join(f'<tr><td>{E(t["token"])}</td><td class="mono">{t["pages"]}/{t["of"]}</td><td><span class="bits"><i style="width:{100 * t["bits"] / p["surprisal"]["max_bits"]:.0f}%"></i></span><span class="mono">{fmt(t["bits"], 2)} bit</span></td></tr>' for t in toks[:16])
    b.append(f'<div class="card"><h3>Surprise de chaque choix de design</h3><p class="muted">En haut, les choix les plus partagés avec les autres pages (peu de bits = générique) ; en bas, les plus rares. Moyenne : <b class="mono">{fmt(p["surprisal"]["mean_bits"], 2)} bit</b> sur un maximum de {fmt(p["surprisal"]["max_bits"], 2)}.</p><table><tr><th>Choix</th><th>Autres pages qui le font</th><th>Surprise</th></tr>{trs}</table></div>')
    cl = p["cliches"]
    b.append(f'<div class="card"><h3>Texte</h3><p>Nouveauté du texte face au corpus : <b class="mono">{fmt(100 * p["copy_novelty"], 1) if p["copy_novelty"] is not None else "—"} %</b> du texte reste « à apprendre » après avoir lu les autres sites.</p>'
             f'<p style="margin-bottom:4px">Formules toutes faites repérées ({len(cl)}) :</p><div>{"".join(f"<span class=pill>{E(x)}</span>" for x in cl) or "<span class=muted>aucune</span>"}</div>'
             f'<p class="muted" style="font-size:13px;margin-top:10px">Contribution à la diversité du corpus (Vendi) : <b class="mono">{fmt(p["vendi_contribution"], 2)}</b> design effectif · corpus = {fmt(S["vendi"], 2)} designs effectifs pour {S["n"]} pages.</p></div>')
    # grille
    if g:
        rows = "".join(f'<tr><td><span class="muted" style="font-size:12px">{E(r["cat"])}</span><br>{E(r["q"])}</td><td class="{"ko" if r["value"] == "présent" else "warn" if r["value"] == "incertain" else "ok"}" style="white-space:nowrap">{E(r["value"])} <span class="muted mono" style="font-size:11px">×{r["w"]}</span></td><td style="font-size:12.5px">{E(r["evidence"])}</td></tr>' for r in g["rows"])
        dist = "".join(f'<li><b>{E(d.get("choice", ""))}</b> — <span class="muted">{E(d.get("evidence", ""))}</span></li>' for d in g["distinctive"]) or "<li class=muted>aucun relevé</li>"
        b.append(f'<div class="card"><div class="kicker">Étape 3</div><h2>Grille IA fixe (v{E(g["version"])})</h2><p class="muted">Mêmes questions à chaque audit, réponse oui / non / incertain avec preuve obligatoire (principe repris de <i>audit-ai-design-slop</i>). Remplie sans regarder les scores mathématiques.</p>'
                 f'<table><tr><th>Motif générique</th><th>Réponse</th><th>Preuve</th></tr>{rows}</table><h3 style="margin-top:18px">Choix distinctifs relevés</h3><ul>{dist}</ul></div>')
    # historique
    hs = svg_history(hist_rows)
    if hs:
        b.append(f'<div class="card"><div class="kicker">Étape 5</div><h2>Historique</h2><p class="muted">Chaque audit est ajouté au fichier d\'historique ; deux audits du même commit doivent donner le même résultat.</p>{hs}</div>')
    # formules
    fx = "".join(f'<div class="formula"><h3>{E(t)}</h3>{m}<p style="margin:6px 0 4px">{E(v)}</p><div class="src">{E(s)}</div></div>' for t, m, v, s in FORMULAS)
    b.append(f'<div class="card"><div class="kicker">Méthode</div><h2>Comment c\'est calculé</h2>{fx}</div>')
    b.append(LIMITS)
    out = Path(out_dir) / name
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.html").write_text(page_shell(f"Audit d'originalité — {name}", "".join(b)))
    return out / "report.html", c


LIMITS = f'''<div class="card"><h3>Limites à garder en tête</h3><ul style="font-size:13.5px">
<li>Le score maths est <b>relatif au corpus</b> : changer les pages de comparaison change la note. Avec moins d'une dizaine de pages, les écarts-types sont fragiles.</li>
<li>Les ressources externes (Google Fonts, CDN) sont bloquées pendant la mesure pour qu'elle soit reproductible : la police affichée peut être la police de secours, mais la police <i>déclarée</i> est bien celle comparée.</li>
<li>Les similarités n'ont pas encore été validées contre un jugement humain sur ce corpus : c'est la prochaine étape (corrélation de Spearman avec un classement humain).</li>
<li>La grille IA réduit la variabilité, sans la supprimer : relancer l'audit sur le même commit et comparer dans l'historique.</li></ul>
<p class="foot">Inspirations : unslop-ui (motifs pondérés par les données), audit-ai-design-slop (preuve obligatoire, pas de jugement isolé), design-auditor (notes séparées, contraste, suivi), responsiveness-check (largeurs testées) ; études « One Tool, One Taste? » (atypicité, Vendi) et Design Creativity Bench (structure ≠ style, hybride maths + IA).</p></div>'''


# ----------------------------------------------------------------------------- benchmark du corpus
def benchmark(S, grids, combos, out_dir, targets):
    names = S["names"]
    b = [f'<div class="kicker">Benchmark · {S["n"]} pages · {time.strftime("%d/%m/%Y")}</div>',
         f'<h1 style="margin:10px 0 8px">{E(", ".join(targets)) + " face à " + str(S["n"] - len(targets)) + " autres pages" if targets else "Originalité mesurée sur " + str(S["n"]) + " pages"}</h1>',
         f'<p class="muted" style="font-size:16px;max-width:720px">Chaque page a été rendue dans un vrai Chrome à 4 largeurs, puis comparée à toutes les autres sur 4 couches (structure, style, visuel, texte). Corpus : {S["n"]} pages = <b>{fmt(S["vendi"], 2)} designs effectifs</b> (Vendi score).</p>']
    order = sorted(names, key=lambda x: -(combos[x]["combined"] if combos[x]["combined"] is not None else -1))
    rows = []
    for x in order:
        c = combos[x]
        p = S["pages"][x]
        rows.append(f'<tr style="{"background:#eef7f5" if x in targets else ""}"><td><b>{E(x)}</b></td><td class="mono {"ok" if c["gate"] else "ko"}">{fmt(c["quality"], 0)}{"" if c["gate"] else " ✗"}</td>'
                    f'<td class="mono">{fmt(p["atypicality"]["total"])}</td><td class="mono">{fmt(c["math"], 0)}</td><td class="mono">{fmt(c["grid"], 0)}</td><td class="mono" style="font-weight:700">{fmt(c["combined"], 0)}</td>'
                    f'<td style="font-size:12.5px">{E(p["nearest"]["name"])} <span class="mono muted">{fmt(p["nearest"]["similarity"], 0)} %</span></td></tr>')
    b.append(f'<div class="card"><h2>Classement</h2><table><tr><th>Page</th><th>Qualité</th><th>Atypicité</th><th>Maths (T)</th><th>Grille IA</th><th>Final</th><th>Plus proche voisin</th></tr>{"".join(rows)}</table>'
             f'<p class="muted" style="font-size:12.5px">✗ = contrôle qualité bloquant. « — » en score final = contrôle bloquant ou page de moins de 3 sections (starter quasi vide) : ces pages servent de points de comparaison mais ne sont pas notées. T-score : 50 = moyenne du corpus.</p></div>')
    bars = [(short_name(x), S["pages"][x]["atypicality"]["total"], x in targets) for x in sorted(names, key=lambda x: -S["pages"][x]["atypicality"]["total"])]
    b.append(f'<div class="card"><h2>Atypicité</h2><p class="muted">100 − similarité moyenne avec les autres pages.</p>{svg_hbars(bars, vmin=axis_lo(S), vmax=axis_hi(S), ref=S["atypicality_mean"], ref_label="moyenne")}</div>')
    hl = targets[0] if targets else None
    b.append(f'<div class="card"><h2>Qui ressemble à qui ?</h2><p class="muted">Similarité globale (%) entre chaque paire de pages. Plus la case est foncée, plus les deux pages se ressemblent.</p>{svg_heatmap(names, S["matrix"]["total"], hl, short=[short_name(n, 20) for n in names])}</div>')
    vl = S["vendi_layers"]
    b.append(f'<div class="card"><h2>Diversité réelle du corpus</h2><p>Sur {S["n"]} pages, il n\'y a que <b class="mono">{fmt(S["vendi"], 2)}</b> designs effectivement différents. Par couche : '
             + ", ".join(f'{LAYER_FR[k].lower()} <b class="mono">{fmt(v, 2)}</b>' for k, v in vl.items()) + '.</p>'
             f'<p class="muted" style="font-size:13px">Choix les plus répandus dans le corpus : ' + ", ".join(f'{E(t)} ({k}/{S["n"]})' for t, k in list(S["token_df"].items())[:8]) + '.</p></div>')
    fx = "".join(f'<div class="formula"><h3>{E(t)}</h3>{m}<p style="margin:6px 0 4px">{E(v)}</p><div class="src">{E(s)}</div></div>' for t, m, v, s in FORMULAS[:3] + FORMULAS[5:7] + FORMULAS[8:])
    b.append(f'<div class="card"><h2>La méthode en bref</h2>{fx}</div>')
    b.append(LIMITS)
    p = Path(out_dir) / "benchmark.html"
    p.write_text(page_shell("Benchmark d'originalité", "".join(b)))
    return p


def export(html_path, pdf=True, png=True):
    from playwright.sync_api import sync_playwright
    exe = "/usr/bin/google-chrome" if Path("/usr/bin/google-chrome").exists() else None
    with sync_playwright() as pw:
        br = pw.chromium.launch(headless=True, executable_path=exe, args=["--no-proxy-server"]) if exe else pw.chromium.launch(headless=True)
        pg = br.new_page(viewport={"width": 1000, "height": 1250}, device_scale_factor=2)
        pg.goto(Path(html_path).resolve().as_uri(), wait_until="load")
        if png:
            pg.screenshot(path=str(Path(html_path).with_suffix(".png")), full_page=False)
        if pdf:
            pg.emulate_media(media="print")
            pg.pdf(path=str(Path(html_path).with_suffix(".pdf")), format="A4", print_background=True,
                   margin={"top": "12mm", "bottom": "12mm", "left": "10mm", "right": "10mm"})
        br.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scores")
    ap.add_argument("--grids", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--target", nargs="*", default=[], help="pages pour lesquelles produire un rapport détaillé (défaut : toutes)")
    ap.add_argument("--history", default=None, help="fichier history.jsonl (défaut : OUT/history.jsonl)")
    ap.add_argument("--no-export", action="store_true")
    a = ap.parse_args()
    S = json.loads(Path(a.scores).read_text())
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    hist_path = Path(a.history) if a.history else out / "history.jsonl"
    corpus_id = hashlib.sha1(",".join(sorted(S["names"])).encode()).hexdigest()[:10]
    grids, combos = {}, {}
    for x in S["names"]:
        gp = Path(a.grids) / f"{x}.json"
        grids[x] = gridmod.score(json.loads(gp.read_text())) if gp.exists() else None
        if grids[x] and grids[x]["errors"]:
            print(f"[grille {x}] " + " ; ".join(grids[x]["errors"]))
        combos[x] = combine(S["pages"][x], grids[x])
    targets = a.target or S["names"]
    # historique : on ajoute une ligne par page ciblée
    with hist_path.open("a") as fh:
        for x in targets:
            c = combos[x]
            fh.write(json.dumps({"date": time.strftime("%Y-%m-%dT%H:%M:%S"), "page": x, "url": S["pages"][x]["url"],
                                 "rubric_version": grids[x]["version"] if grids[x] else None, "corpus_id": corpus_id, "corpus_n": S["n"],
                                 "atypicality": S["pages"][x]["atypicality"]["total"], **c}, ensure_ascii=False) + "\n")
    hist = [json.loads(l) for l in hist_path.read_text().splitlines() if l.strip()]
    for x in targets:
        rows = [h for h in hist if h["page"] == x]
        path, _ = page_report(S, x, grids[x], rows, out)
        if not a.no_export:
            export(path)
        print("rapport :", path)
    bp = benchmark(S, grids, combos, out, a.target or [])
    if not a.no_export:
        export(bp)
    print("benchmark :", bp)


if __name__ == "__main__":
    main()
