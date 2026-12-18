#!/usr/bin/env python3
"""
report.py — Étapes 4 et 5 : score final, historique, rapports HTML / PDF / PNG.

  python report.py SCORES.json --grids DOSSIER_GRILLES --out DOSSIER [--target NOM ...] [--history FICHIER.jsonl] [--lang fr]

Produit, pour chaque page ciblée :  <nom>/report.html, report.pdf, report.png
et pour le corpus entier :         benchmark.html, benchmark.pdf, benchmark.png

Tous les textes viennent de references/i18n/<langue>.json : --lang choisit la langue du rendu,
sans rien changer aux scores (scores.json ne contient que des codes neutres).
"""
import argparse, base64, hashlib, html, io, json, math, os, time
from pathlib import Path

from PIL import Image

import grid as gridmod
import i18n

INK, MUTED, LINE, BG2 = "#1d2433", "#5b6475", "#e4e6eb", "#f6f5f1"
TEAL, AMBER, RED, GREEN = "#0f766e", "#b45309", "#b91c1c", "#15803d"
LAYERS = ["structure", "style", "visual", "copy"]

E = html.escape
T = i18n.Tr(warn=False)  # remplacé dans main() par la langue demandée


def t(key, **kw):
    """Texte traduit inséré tel quel : réservé aux clés *_html (l'appelant échappe les paramètres dynamiques)."""
    return T.t(key, **kw)


def te(key, **kw):
    """Texte traduit, puis échappé pour le HTML."""
    return E(T.t(key, **kw))


def layer(k):
    return T.t(f"layers.{k}")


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
    return T.num(v, d)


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
        out.append(f'<text x="{label_w}" y="{h - 8}" font-size="10.5" fill="{MUTED}">{te("report.axis", lo=fmt(vmin, 0), hi=fmt(vmax, 0))}</text>')
    out.append("</svg>")
    return "".join(out)


def svg_layers(target, mean, width=640):
    h, label_w, plot = 4 * 52 + 30, 110, width - 110 - 70
    out = [f'<svg viewBox="0 0 {width} {h}" width="100%" role="img">']
    for i, L in enumerate(LAYERS):
        y = 8 + i * 52
        out.append(f'<text x="{label_w - 10}" y="{y + 20}" text-anchor="end" font-size="13" fill="{INK}">{E(layer(L))}</text>')
        for k, (v, col) in enumerate([(target[L], TEAL), (mean[L], "#c9ced8")]):
            w = plot * v / 100
            yy = y + k * 20
            out.append(f'<rect x="{label_w}" y="{yy}" width="{max(1, w):.1f}" height="16" rx="3" fill="{col}"/>')
            out.append(f'<text x="{label_w + w + 6}" y="{yy + 12}" font-size="11.5" fill="{INK if k == 0 else MUTED}" font-family="ui-monospace,Menlo,monospace">{fmt(v)}</text>')
    out.append(f'<rect x="{label_w}" y="{h - 16}" width="12" height="10" fill="{TEAL}"/><text x="{label_w + 18}" y="{h - 7}" font-size="11" fill="{MUTED}">{te("report.legend_this")}</text>')
    out.append(f'<rect x="{label_w + 110}" y="{h - 16}" width="12" height="10" fill="#c9ced8"/><text x="{label_w + 128}" y="{h - 7}" font-size="11" fill="{MUTED}">{te("report.legend_others")}</text>')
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
    keys = [("combined", INK, te("report.series_final")), ("math", TEAL, te("report.series_math")),
            ("grid", AMBER, te("report.series_grid")), ("quality", "#8b93a3", te("report.series_quality"))]
    lw, plot_w, plot_h = 40, width - 60, h - 50
    out = [f'<svg viewBox="0 0 {width} {h}" width="100%" role="img">']
    for tick in (0, 50, 100):
        y = 10 + plot_h * (1 - tick / 100)
        out.append(f'<line x1="{lw}" x2="{lw + plot_w}" y1="{y}" y2="{y}" stroke="{LINE}"/><text x="{lw - 6}" y="{y + 4}" text-anchor="end" font-size="10" fill="{MUTED}">{tick}</text>')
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


def formulas():
    """[(clé, titre, MathML, explication, source)] dans la langue du rendu (y compris le séparateur décimal)."""
    n = lambda v, d=2: T.num(v, d)
    w = lambda k: E(T.t(f"formulas.{k}"))
    sub = lambda k: f'<msub><mi>S</mi><mtext>{E(layer(k).lower())}</mtext></msub>'
    M = {
        "similarity": f'<mi>S</mi><mo>(</mo><mi>x</mi><mo>,</mo><mi>y</mi><mo>)</mo><mo>=</mo><mn>{n(0.35)}</mn>{sub("structure")}<mo>+</mo><mn>{n(0.30)}</mn>{sub("style")}<mo>+</mo><mn>{n(0.15)}</mn>{sub("visual")}<mo>+</mo><mn>{n(0.20)}</mn>{sub("copy")}',
        "atypicality": '<mi>A</mi><mo>(</mo><mi>x</mi><mo>)</mo><mo>=</mo><mn>100</mn><mo>×</mo><mo>(</mo><mn>1</mn><mo>−</mo><mfrac><mn>1</mn><mrow><mi>n</mi><mo>−</mo><mn>1</mn></mrow></mfrac><munder><mo>∑</mo><mrow><mi>y</mi><mo>≠</mo><mi>x</mi></mrow></munder><mi>S</mi><mo>(</mo><mi>x</mi><mo>,</mo><mi>y</mi><mo>)</mo><mo>)</mo>',
        "vendi": f'<mi>VS</mi><mo>=</mo><mi>exp</mi><mo>(</mo><mo>−</mo><munder><mo>∑</mo><mi>i</mi></munder><msub><mi>λ</mi><mi>i</mi></msub><mi>log</mi><msub><mi>λ</mi><mi>i</mi></msub><mo>)</mo><mspace width="1em"/><mtext>{w("math_with")}</mtext><mspace width="0.5em"/><msub><mi>λ</mi><mi>i</mi></msub><mspace width="0.35em"/><mtext>{w("math_eigen")}</mtext><mspace width="0.35em"/><mi>K</mi><mo>/</mo><mi>n</mi>',
        "ncd": '<mi>NCD</mi><mo>(</mo><mi>x</mi><mo>,</mo><mi>y</mi><mo>)</mo><mo>=</mo><mfrac><mrow><mi>C</mi><mo>(</mo><mi>x</mi><mi>y</mi><mo>)</mo><mo>−</mo><mi>min</mi><mo>(</mo><mi>C</mi><mo>(</mo><mi>x</mi><mo>)</mo><mo>,</mo><mi>C</mi><mo>(</mo><mi>y</mi><mo>)</mo><mo>)</mo></mrow><mrow><mi>max</mi><mo>(</mo><mi>C</mi><mo>(</mo><mi>x</mi><mo>)</mo><mo>,</mo><mi>C</mi><mo>(</mo><mi>y</mi><mo>)</mo><mo>)</mo></mrow></mfrac>',
        "novelty": '<mi>N</mi><mo>(</mo><mi>x</mi><mo>|</mo><mi>K</mi><mo>)</mo><mo>=</mo><mfrac><mrow><mi>C</mi><mo>(</mo><mi>K</mi><mi>x</mi><mo>)</mo><mo>−</mo><mi>C</mi><mo>(</mo><mi>K</mi><mo>)</mo></mrow><mrow><mi>C</mi><mo>(</mo><mi>x</mi><mo>)</mo></mrow></mfrac>',
        "surprisal": '<mi>I</mi><mo>(</mo><mi>t</mi><mo>)</mo><mo>=</mo><mo>−</mo><msub><mi>log</mi><mn>2</mn></msub><mi>p</mi><mo>(</mo><mi>t</mi><mo>)</mo><mspace width="1em"/><mi>p</mi><mo>(</mo><mi>t</mi><mo>)</mo><mo>=</mo><mfrac><mrow><mi>k</mi><mo>+</mo><mn>1</mn></mrow><mrow><mi>n</mi><mo>−</mo><mn>1</mn><mo>+</mo><mn>2</mn></mrow></mfrac>',
        "tscore": f'<mi>T</mi><mo>=</mo><mn>50</mn><mo>+</mo><mn>10</mn><mo>×</mo><mfrac><mrow><mi>r</mi><mo>−</mo><mi>μ</mi></mrow><mi>σ</mi></mfrac><mspace width="1em"/><mi>r</mi><mo>=</mo><mn>{n(0.7, 1)}</mn><mfrac><mi>A</mi><mn>100</mn></mfrac><mo>+</mo><mn>{n(0.3, 1)}</mn><mfrac><mover><mi>I</mi><mo>¯</mo></mover><msub><mi>I</mi><mi>max</mi></msub></mfrac>',
        "contrast": f'<mi>CR</mi><mo>=</mo><mfrac><mrow><msub><mi>L</mi><mn>1</mn></msub><mo>+</mo><mn>{n(0.05)}</mn></mrow><mrow><msub><mi>L</mi><mn>2</mn></msub><mo>+</mo><mn>{n(0.05)}</mn></mrow></mfrac><mspace width="1em"/><mo>≥</mo><mn>{n(4.5, 1)}</mn>',
        "grid": f'<mi>G</mi><mo>=</mo><mn>100</mn><mo>×</mo><mo>(</mo><mn>1</mn><mo>−</mo><mfrac><mrow><mo>∑</mo><msub><mi>w</mi><mi>i</mi></msub><msub><mi>v</mi><mi>i</mi></msub></mrow><mrow><mo>∑</mo><msub><mi>w</mi><mi>i</mi></msub></mrow></mfrac><mo>)</mo><mspace width="1em"/><msub><mi>v</mi><mi>i</mi></msub><mo>∈</mo><mo>{{</mo><mn>0</mn><mo>;</mo><mn>{n(0.5, 1)}</mn><mo>;</mo><mn>1</mn><mo>}}</mo>',
        "final": f'<mi>O</mi><mo>=</mo><mfrac><mrow><mi>T</mi><mo>+</mo><mi>G</mi></mrow><mn>2</mn></mfrac><mspace width="1em"/><mtext>{w("math_only_if")}</mtext>',
    }
    return [(k, T.t(f"formulas.{k}.title"), mrow(m), T.t(f"formulas.{k}.text"), T.t(f"formulas.{k}.source")) for k, m in M.items()]


def formulas_html(keys=None):
    return "".join(f'<div class="formula"><h3>{E(ti)}</h3>{m}<p style="margin:6px 0 4px">{E(tx)}</p><div class="src">{E(src)}</div></div>'
                   for k, ti, m, tx, src in formulas() if keys is None or k in keys)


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


def page_shell(title, body):
    return (f'<!DOCTYPE html><html lang="{E(T.meta["html_lang"])}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{E(title)}</title><meta name="claude:search" content="{te("report.search_meta")}"><style>{CSS}</style></head>'
            f'<body><div class="wrap">{body}</div></body></html>')


def axis_lo(S):
    return max(0, 5 * math.floor((min(S["pages"][x]["atypicality"]["total"] for x in S["names"]) - 8) / 5))


def axis_hi(S):
    return min(100, 5 * math.ceil((max(S["pages"][x]["atypicality"]["total"] for x in S["names"]) + 3) / 5))


def short_name(n, k=22):
    return n if len(n) <= k else n[:k - 1] + "…"


def limits_html():
    lis = "".join(f"<li>{x}</li>" for x in T.get("report.limits_html"))
    return (f'<div class="card"><h3>{te("report.limits_title")}</h3><ul style="font-size:13.5px">{lis}</ul>'
            f'<p class="foot">{te("report.foot")}</p></div>')


# ----------------------------------------------------------------------------- calcul du score final
def combine(p, g):
    q = p["quality"]
    G = g["score"] if g else None
    Tm = p["math_score"]
    short = len(p.get("sequence", [])) < 3  # moins de 3 sections : pas assez de matière pour juger
    O = round((Tm + G) / 2, 1) if (q["gate"] and G is not None and not short) else None
    return {"quality": q["score"], "gate": q["gate"], "math": Tm, "grid": G, "combined": O, "too_short": short}


def verdict(c):
    if not c["gate"]:
        return T.t("report.verdict_gate")
    O = c["combined"]
    if c.get("too_short"):
        return T.t("report.verdict_short")
    if O is None:
        return T.t("report.verdict_nogrid")
    if O >= 65:
        return T.t("report.verdict_65")
    if O >= 50:
        return T.t("report.verdict_50")
    if O >= 35:
        return T.t("report.verdict_35")
    return T.t("report.verdict_low")


# ----------------------------------------------------------------------------- rapport d'une page
def page_report(S, name, g, hist_rows, out_dir):
    p = S["pages"][name]
    q = p["quality"]
    c = combine(p, g)
    others = [x for x in S["names"] if x != name]
    mean_layers = {L: sum(S["pages"][x]["atypicality"][L] for x in others) / len(others) for L in LAYERS}
    run = Path(p["run_dir"])
    nn = p["nearest"]
    nn_run = Path(S["pages"][nn["name"]]["run_dir"])
    b = []
    b.append(f'<div class="kicker">{te("report.kicker", version=g["version"] if g else "—", n=S["n"])}</div>')
    b.append(f'<h1 style="margin:10px 0 6px">{E(name)}</h1><div class="muted mono" style="font-size:13px">{E(p["url"])} · {T.date(with_time=True)}</div>')
    O = c["combined"]
    b.append(f'<div class="final"><div class="v">{fmt(O, 0) if O is not None else "—"}</div><div><div style="font-weight:600;font-size:17px">{te("report.final_title")}</div><p>{E(verdict(c))}</p></div></div>')
    b.append('<div class="grid3">')
    b.append(f'<div class="score"><div class="kicker">{te("report.card_quality")}</div><div class="v" style="color:{color_for(q["score"], 85, 60)}">{fmt(q["score"], 0)}</div>'
             f'<div class="l">{te("report.gate_snapshot" if q.get("snapshot") else ("report.gate_ok" if q["gate"] else "report.gate_ko"))} · {te("report.card_contrast", v=T.pct(100 * q["contrast"]["pass_rate"], 1))}</div></div>')
    b.append(f'<div class="score"><div class="kicker">{te("report.card_math")}</div><div class="v" style="color:{color_for(p["math_score"], 60, 45)}">{fmt(p["math_score"], 0)}</div>'
             f'<div class="l">{te("report.card_math_sub", rank=p["rank"], n=S["n"], a=fmt(p["atypicality"]["total"]))}</div></div>')
    gs = g["score"] if g else None
    b.append(f'<div class="score"><div class="kicker">{te("report.card_grid")}</div><div class="v" style="color:{color_for(gs, 70, 50)}">{fmt(gs, 0)}</div>'
             f'<div class="l">{te("report.card_grid_sub", present=g["present"], total=g["total"]) if g else te("report.card_grid_empty")}</div></div>')
    b.append('</div>')
    # captures
    b.append(f'<div class="card"><h2>{te("report.shots_title")}</h2><p class="muted" style="margin:0 0 12px">{te("report.shots_sub")}</p><div class="shots"><img src="{img_uri(run / "desktop_full.png", 620, 560)}" alt="desktop"><img src="{img_uri(run / "mobile_full.png", 300, 600)}" alt="mobile"></div></div>')
    # qualité
    rows = []
    for vp in ("mobile", "tablet", "desktop", "wide"):
        v = q["per_viewport"].get(vp, {})
        if not v:
            continue
        over = (v.get("scrollWidth") or 0) - (v.get("viewportWidth") or 0)
        rows.append(f'<tr><td>{vp} ({v.get("viewportWidth")} px)</td><td class="{"ko" if over > 1 else "ok"}">{te("report.overflow_yes", px=over) if over > 1 else te("report.overflow_no")}</td>'
                    f'<td class="{"warn" if v.get("tapTooSmallCount") else "ok"}">{v.get("tapTooSmallCount") or 0}</td><td class="{"warn" if v.get("tinyText") else "ok"}">{v.get("tinyText") or 0}</td></tr>')
    issues = "".join(f'<li class="ko">{E(T.issue(x))}</li>' for x in q["blocking"]) + "".join(f'<li class="warn">{E(T.issue(x))}</li>' for x in q["issues"])
    blocked = (" " + te("report.blocked_note", hosts=", ".join(q["blocked_external"][:6]))) if q["blocked_external"] else ""
    b.append(f'<div class="card"><div class="kicker">{te("report.step", n=1)}</div><h2>{te("report.quality_title")}</h2>'
             f'<p class="muted">{t("report.quality_sub_html")}</p>'
             f'<table><tr><th>{te("report.th_width")}</th><th>{te("report.th_overflow")}</th><th>{te("report.th_tap")}</th><th>{te("report.th_tiny")}</th></tr>{"".join(rows)}</table>'
             f'<ul style="margin:14px 0 0">{issues or "<li class=ok>" + te("report.no_issue") + "</li>"}</ul>'
             f'<p class="muted" style="font-size:12.5px;margin-top:10px">{te("report.contrast_note", checked=q["contrast"]["checked_chars"], unk=q["contrast"]["unverifiable_chars"])}{blocked}</p></div>')
    # maths
    bars = [(short_name(x), S["pages"][x]["atypicality"]["total"], x == name) for x in sorted(S["names"], key=lambda x: -S["pages"][x]["atypicality"]["total"])]
    b.append(f'<div class="card"><div class="kicker">{te("report.step", n=2)}</div><h2>{te("report.atyp_title")}</h2><p class="muted">{te("report.atyp_sub")}</p>'
             f'{svg_hbars(bars, vmin=axis_lo(S), vmax=axis_hi(S), ref=S["atypicality_mean"], ref_label=T.t("report.mean_value", v=fmt(S["atypicality_mean"])))}</div>')
    b.append(f'<div class="card"><h3>{te("report.layers_title")}</h3><p class="muted">{te("report.layers_sub")}</p>{svg_layers(p["atypicality"], mean_layers)}</div>')
    nl = nn["layers"]
    b.append(f'<div class="card"><h3>{te("report.nn_title", name=nn["name"], sim=T.pct(nn["similarity"], 1))}</h3>'
             f'<div class="grid2" style="margin-top:10px"><img style="width:100%;border:1px solid {LINE};border-radius:10px" src="{img_uri(nn_run / "desktop_viewport.png", 440, 300)}"><div>'
             f'<table>{"".join(f"<tr><td>{E(layer(k))}</td><td class=mono>{T.pct(v, 1)}</td></tr>" for k, v in nl.items())}</table>'
             f'<p class="muted" style="font-size:13px">{te("report.nn_note", threshold=T.pct(70, 0))}</p></div></div>'
             f'<p style="margin:14px 0 4px"><b>{te("report.seq_label")}</b></p><div class="seq">{" ".join(f"<span>{E(T.section(x))}</span>" for x in p["sequence"])}</div></div>')
    toks = p["surprisal"]["tokens"]
    trs = "".join(f'<tr><td>{E(T.token(k["token"]))}</td><td class="mono">{k["pages"]}/{k["of"]}</td><td><span class="bits"><i style="width:{100 * k["bits"] / p["surprisal"]["max_bits"]:.0f}%"></i></span><span class="mono">{fmt(k["bits"], 2)} bit</span></td></tr>' for k in toks[:16])
    b.append(f'<div class="card"><h3>{te("report.surprise_title")}</h3><p class="muted">{t("report.surprise_sub_html", mean=fmt(p["surprisal"]["mean_bits"], 2), max=fmt(p["surprisal"]["max_bits"], 2))}</p>'
             f'<table><tr><th>{te("report.th_choice")}</th><th>{te("report.th_shared")}</th><th>{te("report.th_surprise")}</th></tr>{trs}</table></div>')
    cl = p["cliches"]
    nov = T.pct(100 * p["copy_novelty"], 1) if p["copy_novelty"] is not None else "—"
    b.append(f'<div class="card"><h3>{te("report.copy_title")}</h3><p>{t("report.copy_novelty_html", v=nov)}</p>'
             f'<p style="margin-bottom:4px">{te("report.cliches_label", n=len(cl))}</p><div>{"".join(f"<span class=pill>{E(x)}</span>" for x in cl) or "<span class=muted>" + te("report.cliches_none") + "</span>"}</div>'
             f'<p class="muted" style="font-size:13px;margin-top:10px">{t("report.vendi_note_html", c=fmt(p["vendi_contribution"], 2), vs=fmt(S["vendi"], 2), n=S["n"])}</p></div>')
    # grille
    if g:
        cls = {"present": "ko", "uncertain": "warn", "absent": "ok"}
        rows = "".join(f'<tr><td><span class="muted" style="font-size:12px">{E(T.get("rubric.cats." + r["cat"], r["cat"]))}</span><br>{E(T.t("rubric.items." + r["id"]))}</td>'
                       f'<td class="{cls[r["value"]]}" style="white-space:nowrap">{E(T.value(r["value"]))} <span class="muted mono" style="font-size:11px">×{r["w"]}</span></td>'
                       f'<td style="font-size:12.5px">{E(r["evidence"])}</td></tr>' for r in g["rows"])
        dist = "".join(f'<li><b>{E(d.get("choice", ""))}</b> — <span class="muted">{E(d.get("evidence", ""))}</span></li>' for d in g["distinctive"]) or "<li class=muted>" + te("report.distinctive_none") + "</li>"
        b.append(f'<div class="card"><div class="kicker">{te("report.step", n=3)}</div><h2>{te("report.grid_title", version=g["version"])}</h2><p class="muted">{t("report.grid_sub_html")}</p>'
                 f'<table><tr><th>{te("report.th_pattern")}</th><th>{te("report.th_answer")}</th><th>{te("report.th_evidence")}</th></tr>{rows}</table>'
                 f'<h3 style="margin-top:18px">{te("report.distinctive_title")}</h3><ul>{dist}</ul></div>')
    # historique
    hs = svg_history(hist_rows)
    if hs:
        b.append(f'<div class="card"><div class="kicker">{te("report.step", n=5)}</div><h2>{te("report.history_title")}</h2><p class="muted">{te("report.history_sub")}</p>{hs}</div>')
    # formules
    b.append(f'<div class="card"><div class="kicker">{te("report.method_kicker")}</div><h2>{te("report.method_title")}</h2>{formulas_html()}</div>')
    b.append(limits_html())
    out = Path(out_dir) / name
    out.mkdir(parents=True, exist_ok=True)
    (out / "report.html").write_text(page_shell(T.t("report.page_title", name=name), "".join(b)), encoding="utf-8")
    return out / "report.html", c


# ----------------------------------------------------------------------------- benchmark du corpus
GROUP_ORDER = {"template": 0, "saas": 1, "award": 2}


def _auc(pos, neg):
    """Probabilité qu'une valeur de « pos » dépasse une valeur de « neg » (Mann-Whitney, ex aequo = 0,5)."""
    pos, neg = [v for v in pos if v is not None], [v for v in neg if v is not None]
    if not pos or not neg:
        return None
    return sum(1.0 if a > b else 0.5 if a == b else 0.0 for a in pos for b in neg) / (len(pos) * len(neg))


def _ranks(v):
    o = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(o):
        j = i
        while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
            j += 1
        for k in range(i, j + 1):
            r[o[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def _spearman(x, y):
    if len(x) < 3:
        return None
    rx, ry = _ranks(x), _ranks(y)
    mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = math.sqrt(sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry))
    return num / den if den else None


def groups_card(S, combos):
    """Validation par groupes connus : moyennes par groupe, AUC primés vs templates, Spearman sur l'ordre attendu."""
    groups = {}
    for x in S["names"]:
        g = S["pages"][x].get("group")
        if g:
            groups.setdefault(g, []).append(x)
    if len(groups) < 2:
        return ""
    def mean(vals):
        vals = [v for v in vals if v is not None]
        return sum(vals) / len(vals) if vals else None
    order = sorted(groups, key=lambda g: (GROUP_ORDER.get(g, 9), g))
    rows, bars = [], []
    for g in order:
        xs = groups[g]
        m = mean([combos[x]["math"] for x in xs]); gr = mean([combos[x]["grid"] for x in xs]); o = mean([combos[x]["combined"] for x in xs])
        rows.append(f'<tr><td>{te("groups." + g) if T.has("groups." + g) else E(g)}</td><td class="mono">{len(xs)}</td>'
                    f'<td class="mono">{fmt(m, 1)}</td><td class="mono">{fmt(gr, 1)}</td><td class="mono">{fmt(o, 1)}</td></tr>')
        bars.append((T.t("groups." + g) if T.has("groups." + g) else g, m or 0, g == "award"))
    ths = "".join(f"<th>{te('benchmark.' + k)}</th>" for k in ("th_group", "th_n", "th_mean_math", "th_mean_grid", "th_mean_final"))
    extra = ""
    if "award" in groups and "template" in groups:
        auc = {k: _auc([combos[x][k] for x in groups["award"]], [combos[x][k] for x in groups["template"]]) for k in ("math", "grid", "combined")}
        extra += f'<p>{t("benchmark.auc_html", auc_m=fmt(auc["math"], 2), auc_g=fmt(auc["grid"], 2), auc_o=fmt(auc["combined"], 2))}</p>'
    pts = [(GROUP_ORDER[S["pages"][x]["group"]], combos[x]["combined"]) for x in S["names"]
           if S["pages"][x].get("group") in GROUP_ORDER and combos[x]["combined"] is not None]
    if len({a for a, _ in pts}) >= 2:
        rho = _spearman([a for a, _ in pts], [b for _, b in pts])
        extra += f'<p>{t("benchmark.spearman_html", rho=fmt(rho, 2))}</p>'
    return (f'<div class="card"><h2>{te("benchmark.groups_title")}</h2><p class="muted">{te("benchmark.groups_sub")}</p>'
            f'<table><tr>{ths}</tr>{"".join(rows)}</table>{svg_hbars(bars, vmin=0, vmax=100)}{extra}</div>')


def benchmark(S, grids, combos, out_dir, targets):
    names = S["names"]
    h1 = te("benchmark.h1_targets", targets=", ".join(targets), k=S["n"] - len(targets)) if targets else te("benchmark.h1_all", n=S["n"])
    b = [f'<div class="kicker">{te("benchmark.kicker", n=S["n"], date=T.date())}</div>',
         f'<h1 style="margin:10px 0 8px">{h1}</h1>',
         f'<p class="muted" style="font-size:16px;max-width:720px">{t("benchmark.intro_html", n=S["n"], vs=fmt(S["vendi"], 2))}</p>']
    order = sorted(names, key=lambda x: -(combos[x]["combined"] if combos[x]["combined"] is not None else -1))
    rows = []
    for x in order:
        c = combos[x]
        p = S["pages"][x]
        rows.append(f'<tr style="{"background:#eef7f5" if x in targets else ""}"><td><b>{E(x)}</b></td><td class="mono {"ok" if c["gate"] else "ko"}">{fmt(c["quality"], 0)}{"" if c["gate"] else " ✗"}</td>'
                    f'<td class="mono">{fmt(p["atypicality"]["total"])}</td><td class="mono">{fmt(c["math"], 0)}</td><td class="mono">{fmt(c["grid"], 0)}</td><td class="mono" style="font-weight:700">{fmt(c["combined"], 0)}</td>'
                    f'<td style="font-size:12.5px">{E(p["nearest"]["name"])} <span class="mono muted">{T.pct(p["nearest"]["similarity"], 0)}</span></td></tr>')
    ths = "".join(f"<th>{te('benchmark.' + k)}</th>" for k in ("th_page", "th_quality", "th_atyp", "th_math", "th_grid", "th_final", "th_nearest"))
    b.append(f'<div class="card"><h2>{te("benchmark.ranking_title")}</h2><table><tr>{ths}</tr>{"".join(rows)}</table>'
             f'<p class="muted" style="font-size:12.5px">{te("benchmark.ranking_note")}</p></div>')
    b.append(groups_card(S, combos))
    bars = [(short_name(x), S["pages"][x]["atypicality"]["total"], x in targets) for x in sorted(names, key=lambda x: -S["pages"][x]["atypicality"]["total"])]
    b.append(f'<div class="card"><h2>{te("benchmark.atyp_title")}</h2><p class="muted">{te("benchmark.atyp_sub")}</p>{svg_hbars(bars, vmin=axis_lo(S), vmax=axis_hi(S), ref=S["atypicality_mean"], ref_label=T.t("report.mean"))}</div>')
    hl = targets[0] if targets else None
    b.append(f'<div class="card"><h2>{te("benchmark.heatmap_title")}</h2><p class="muted">{te("benchmark.heatmap_sub")}</p>{svg_heatmap(names, S["matrix"]["total"], hl, short=[short_name(n, 20) for n in names])}</div>')
    vl = S["vendi_layers"]
    per_layer = ", ".join(f'{E(layer(k).lower())} <b class="mono">{fmt(v, 2)}</b>' for k, v in vl.items())
    common = ", ".join(f'{T.token(tok)} ({k}/{S["n"]})' for tok, k in list(S["token_df"].items())[:8])
    b.append(f'<div class="card"><h2>{te("benchmark.diversity_title")}</h2><p>{t("benchmark.diversity_html", n=S["n"], vs=fmt(S["vendi"], 2), layers=per_layer)}</p>'
             f'<p class="muted" style="font-size:13px">{te("benchmark.common_choices", list=common)}</p></div>')
    b.append(f'<div class="card"><h2>{te("benchmark.method_title")}</h2>{formulas_html(("similarity", "atypicality", "vendi", "surprisal", "tscore", "grid", "final"))}</div>')
    b.append(limits_html())
    p = Path(out_dir) / "benchmark.html"
    p.write_text(page_shell(T.t("benchmark.page_title"), "".join(b)), encoding="utf-8")
    return p


def chrome_path():
    """Même règle que probe.py : CHROME_PATH, sinon le Chrome système, sinon le Chromium de Playwright."""
    return os.environ.get("CHROME_PATH") or ("/usr/bin/google-chrome" if Path("/usr/bin/google-chrome").exists() else None)


def export(html_path, pdf=True, png=True):
    from playwright.sync_api import sync_playwright
    exe = chrome_path()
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
    global T
    T = i18n.Tr(i18n.peek_lang())
    ap = argparse.ArgumentParser()
    ap.add_argument("scores")
    ap.add_argument("--grids", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--target", nargs="*", default=[], help=T.t("cli.help_target"))
    ap.add_argument("--history", default=None, help=T.t("cli.help_history"))
    ap.add_argument("--no-export", action="store_true", help=T.t("cli.help_no_export"))
    ap.add_argument("--lang", default=None, help=T.t("cli.help_lang"))
    a = ap.parse_args()
    S = json.loads(Path(a.scores).read_text(encoding="utf-8"))
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    hist_path = Path(a.history) if a.history else out / "history.jsonl"
    corpus_id = hashlib.sha1(",".join(sorted(S["names"])).encode()).hexdigest()[:10]
    grids, combos = {}, {}
    for x in S["names"]:
        gp = Path(a.grids) / f"{x}.json"
        grids[x] = gridmod.score(json.loads(gp.read_text(encoding="utf-8")), T) if gp.exists() else None
        if grids[x] and grids[x]["errors"]:
            print(T.t("cli.grid_errors", name=x, errors=" ; ".join(grids[x]["errors"])))
        combos[x] = combine(S["pages"][x], grids[x])
    targets = a.target or S["names"]
    # historique : on ajoute une ligne par page ciblée (codes et nombres uniquement, aucune langue)
    with hist_path.open("a", encoding="utf-8") as fh:
        for x in targets:
            c = combos[x]
            fh.write(json.dumps({"date": time.strftime("%Y-%m-%dT%H:%M:%S"), "page": x, "url": S["pages"][x]["url"],
                                 "rubric_version": grids[x]["version"] if grids[x] else None, "corpus_id": corpus_id, "corpus_n": S["n"],
                                 "atypicality": S["pages"][x]["atypicality"]["total"], **c}, ensure_ascii=False) + "\n")
    hist = [json.loads(l) for l in hist_path.read_text(encoding="utf-8").splitlines() if l.strip()]
    for x in targets:
        rows = [h for h in hist if h["page"] == x]
        path, _ = page_report(S, x, grids[x], rows, out)
        if not a.no_export:
            export(path)
        print(T.t("cli.report_done", path=path))
    bp = benchmark(S, grids, combos, out, a.target or [])
    if not a.no_export:
        export(bp)
    print(T.t("cli.benchmark_done", path=bp))


if __name__ == "__main__":
    main()
