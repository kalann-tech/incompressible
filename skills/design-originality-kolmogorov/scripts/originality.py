#!/usr/bin/env python3
"""
originality.py — Étapes 1 (score qualité) et 2 (maths d'originalité) du skill.

Entrée : les dossiers produits par probe.py (un par page).
Sortie : scores.json — qualité, similarités par couche, atypicité,
plus proche voisin, Vendi score, surprisal des choix de style, clichés.

Toutes les formules sont documentées dans references/method.md.
scores.json ne contient que des codes neutres (« section:hero », « theme:dark »…) :
la langue est appliquée à l'affichage par report.py (--lang), jamais au calcul.

Usage :
  python originality.py RUNS_DIR [AUTRE_DOSSIER ...] --out scores.json [--lang fr]
Chaque sous-dossier contenant un probe.json est une page.
Toutes les pages sont comparées entre elles (le corpus = les autres pages).
"""
from urllib.parse import urlparse
import argparse, json, lzma, math, re, sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

import i18n

SCHEMA = 2  # 2 = codes neutres (tokens, sections, problèmes de qualité) ; 1 = libellés rédigés en français
SKILL = Path(__file__).resolve().parent.parent
CLICHES = [l.strip().lower() for l in (SKILL / "references" / "cliches.txt").read_text(encoding="utf-8").splitlines()
           if l.strip() and not l.startswith("#")]

LAYER_WEIGHTS = {"structure": 0.35, "style": 0.30, "visual": 0.15, "copy": 0.20}

# ----------------------------------------------------------------------------
# Outils mathématiques
# ----------------------------------------------------------------------------
_F = [{"id": lzma.FILTER_LZMA2, "preset": 9 | lzma.PRESET_EXTREME}]


def C(s: str) -> int:
    """Taille compressée (octets) : approximation de la complexité de Kolmogorov."""
    return len(lzma.compress(s.encode("utf-8"), format=lzma.FORMAT_RAW, filters=_F))


def ncd(x: str, y: str) -> float:
    """Normalized Compression Distance : 0 = identiques, ~1 = rien en commun."""
    cx, cy, cxy = C(x), C(y), C(x + "\n" + y)
    return max(0.0, min(1.0, (cxy - min(cx, cy)) / max(cx, cy)))


def conditional_novelty(x: str, corpus: list) -> float:
    """Part de x qui reste « à décrire » quand on connaît déjà le corpus :
       (C(K+x) - C(K)) / C(x).  0 = entièrement prévisible, 1 = entièrement neuf."""
    K = "\n".join(corpus)
    return max(0.0, min(1.0, (C(K + "\n" + x) - C(K)) / max(1, C(x))))


def levenshtein(a: list, b: list) -> int:
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (x != y))
    return d[len(b)]


def cosine(u, v) -> float:
    nu, nv = np.linalg.norm(u), np.linalg.norm(v)
    return float(np.dot(u, v) / (nu * nv)) if nu > 0 and nv > 0 else 0.0


def hist_intersection(p: dict, q: dict) -> float:
    return float(sum(min(p.get(k, 0.0), q.get(k, 0.0)) for k in set(p) | set(q)))


def vendi(K: np.ndarray) -> float:
    """Vendi score (Friedman & Dieng, 2022) : nombre effectif de designs distincts.
       VS = exp( -Σ λ_i log λ_i ), λ = valeurs propres de K/n."""
    n = K.shape[0]
    if n == 0:
        return 0.0
    w = np.linalg.eigvalsh((K + K.T) / 2 / n)
    w = np.clip(w, 0, None)
    w = w / w.sum() if w.sum() > 0 else w
    w = w[w > 1e-12]
    return float(np.exp(-(w * np.log(w)).sum()))


def srgb_to_lab(rgb):
    c = np.array(rgb[:3], dtype=float) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = M @ c / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return 116 * f[1] - 16, 500 * (f[0] - f[1]), 200 * (f[1] - f[2])


def rel_luminance(rgb):
    c = np.array(rgb[:3], dtype=float) / 255.0
    c = np.where(c <= 0.03928, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return float(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2])


def contrast_ratio(fg, bg) -> float:
    """Ratio de contraste WCAG 2.x : (L1 + 0.05) / (L2 + 0.05)."""
    a = fg[3] if len(fg) > 3 else 1
    mix = [fg[i] * a + bg[i] * (1 - a) for i in range(3)]  # couleur du texte posée sur le fond
    l1, l2 = sorted([rel_luminance(mix), rel_luminance(bg)], reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)


def hue_name(rgb):
    r, g, b = [x / 255 for x in rgb[:3]]
    mx, mn = max(r, g, b), min(r, g, b)
    if mx - mn < 0.12:
        return "neutral"
    if mx == r:
        h = (60 * ((g - b) / (mx - mn)) + 360) % 360
    elif mx == g:
        h = 60 * ((b - r) / (mx - mn)) + 120
    else:
        h = 60 * ((r - g) / (mx - mn)) + 240
    for lim, name in [(15, "red"), (45, "orange"), (70, "yellow"), (160, "green"), (200, "cyan"),
                      (245, "blue"), (290, "violet"), (335, "pink"), (360, "red")]:
        if h < lim:
            return name
    return "red"


# ----------------------------------------------------------------------------
# Étape 1 — score qualité (déterministe)
# ----------------------------------------------------------------------------
def quality(probe: dict, run_dir=None) -> dict:
    """Les problèmes sont des codes + paramètres ({"code": "overflow", "vp": "mobile", "px": 12, …}) :
    i18n.Tr.issue() en fait une phrase dans la langue du rapport."""
    vps = probe.get("viewports", {})
    issues, blocking = [], []
    pen = 0.0
    # Capture .mhtml : les scripts ne tournent pas, la mise en page est figée dans l'état desktop de la capture et
    # seules les images chargées à ce moment-là sont dans le fichier. Débordements, images manquantes et erreurs JS
    # y sont surtout des artefacts : le score qualité reste affiché, mais il ne bloque pas le score final.
    snapshot = str(probe.get("rendered_from") or probe.get("url", "")).lower().endswith(".mhtml")
    for name, q in vps.items():
        if "load_error" in q:
            blocking.append({"code": "load_error", "vp": name, "error": q["load_error"][:80]})
            pen += 50
            continue
        over = q["scrollWidth"] - q["viewportWidth"]
        if over > 1:
            blocking.append({"code": "overflow", "vp": name, "px": over, "sel": ", ".join(o["sel"] for o in q["overflowOffenders"][:2])})
            pen += 25
        # une image hébergée ailleurs et bloquée pendant la mesure n'est pas une image cassée du site
        blocked = set(probe.get("blocked_external", []))
        broken = [u for u in q.get("brokenImages", []) if (urlparse(u).hostname or "") not in blocked]
        if broken:
            issues.append({"code": "broken_images", "vp": name, "n": len(broken)})
            pen += 5
        if name == "mobile":
            if not q.get("metaViewport"):
                blocking.append({"code": "no_meta_viewport"})
                pen += 20
            n = q.get("tapTooSmallCount", 0)
            if n:
                issues.append({"code": "tap_targets", "n": n})
                pen += min(15, 3 * n)
            if q.get("tinyText", 0):
                issues.append({"code": "tiny_text", "n": q["tinyText"]})
                pen += min(10, q["tinyText"])
    errs = sorted(set(e for q in vps.values() for e in q.get("errors", [])))
    if errs:
        issues.append({"code": "js_errors", "n": len(errs)})
        pen += min(15, 5 * len(errs))
    # contraste WCAG sur les textes du rendu desktop
    texts = probe.get("features", {}).get("texts", [])
    # Le fond réel est lu dans la capture d'écran (couleur dominante du rectangle du texte) :
    # le DOM ne voit pas les fonds posés par des pseudo-éléments ou des calques absolus.
    shot = None
    if run_dir is not None and (Path(run_dir) / "desktop_full.png").exists():
        shot = np.asarray(Image.open(Path(run_dir) / "desktop_full.png").convert("RGB"))
    ok = bad = unk = 0.0
    worst = []
    for t in texts:
        w = t["len"]
        # texte transparent = texte en dégradé (background-clip: text) : non vérifiable
        if t.get("bgImage") or t.get("clipText") or not t.get("color") or not t.get("bg") or t["color"][3] < 0.1:
            unk += w
            continue
        large = t["size"] >= 24 or (t["size"] >= 18.66 and t["weight"] >= 700)
        bg = t["bg"]
        if shot is not None and "w" in t and t["h"] > 2 and t["y"] + t["h"] < shot.shape[0]:
            # anneau de 3 px autour du rectangle du texte : on y voit le fond, pas les lettres
            H, W = shot.shape[:2]
            x0, y0 = max(0, t["x"] - 3), max(0, t["y"] - 3)
            x1, y1 = min(W, t["x"] + t["w"] + 3), min(H, t["y"] + t["h"] + 3)
            box = shot[y0:y1, x0:x1]
            if box.size == 0:
                box = shot[max(0, t["y"]):t["y"] + t["h"], max(0, t["x"]):t["x"] + t["w"]]
            ring = np.concatenate([box[:3].reshape(-1, 3), box[-3:].reshape(-1, 3), box[:, :3].reshape(-1, 3), box[:, -3:].reshape(-1, 3)])
            patch = ring
            if len(patch):
                q8 = (patch // 8).astype(np.int32)
                keys = q8[:, 0] * 1024 + q8[:, 1] * 32 + q8[:, 2]
                k = np.bincount(keys).argmax()
                bg = [int((k // 1024) * 8 + 4), int((k // 32 % 32) * 8 + 4), int((k % 32) * 8 + 4), 1]
        # deux lectures du fond (DOM et pixels) : chacune a ses angles morts (pseudo-éléments / boutons),
        # on retient la plus favorable pour ne pas accuser à tort ; une vraie faute échoue aux deux.
        cr = max(contrast_ratio(t["color"], bg), contrast_ratio(t["color"], t["bg"]))
        if cr >= (3.0 if large else 4.5):
            ok += w
        else:
            bad += w
            worst.append((round(cr, 2), t["tag"], t["size"]))
    checked = ok + bad
    pass_rate = ok / checked if checked else 1.0
    if pass_rate < 0.999:
        issues.append({"code": "contrast", "pct": round(100 * (1 - pass_rate), 1)})
    pen += 20 * (1 - pass_rate)
    score = max(0.0, 100.0 - pen)
    return {
        "score": round(score, 1), "gate": True if snapshot else (not blocking and score >= 60), "snapshot": snapshot,
        "blocking": blocking, "issues": issues, "errors": errs[:10],
        "contrast": {"pass_rate": round(pass_rate, 4), "checked_chars": int(checked), "unverifiable_chars": int(unk),
                     "worst": sorted(worst)[:5]},
        "per_viewport": {k: {kk: v.get(kk) for kk in ("scrollWidth", "viewportWidth", "tapTooSmallCount", "tinyText", "metaViewport")}
                         for k, v in vps.items()},
        "blocked_external": probe.get("blocked_external", []),
    }


# ----------------------------------------------------------------------------
# Étape 2 — empreintes par couche
# ----------------------------------------------------------------------------
def classify_section(s: dict, idx: int, n: int) -> str:
    t = s.get("text", "").lower()
    if idx == 0 and s["hpx"] < 140 and (s["links"] >= 2 or s["buttons"] >= 1) and s["chars"] < 500:
        return "nav"
    if s["tag"] == "footer" or (idx == n - 1 and s["links"] >= 3 and s["h1"] == 0 and s["hpx"] < 600):
        return "footer"
    if s["tag"] == "nav" or (s["tag"] == "header" and s["hpx"] < 140):
        return "nav"
    if s["h1"] >= 1:
        return "hero"
    if s["money"] and s["cols"] >= 2:
        return "pricing"
    if s["details"] >= 3 or ("faq" in t or "questions" in t) and (s["h3"] >= 3 or s["details"] >= 2):
        return "faq"
    if s["quotes"] >= 2 or (t.count("“") + t.count('"') >= 4 and s["cols"] >= 2):
        return "testimonials"
    if s["inputs"] >= 1:
        return "form"
    if s["img"] + s["svg"] >= 4 and s["chars"] < 220:
        return "logos"
    if s["cols"] >= 3 and (s["h3"] >= 3 or s["p"] >= 3):
        return "features-grid"
    if s["cols"] == 2 and (s["img"] >= 1 or s["svg"] >= 1):
        return "split"
    if s["buttons"] >= 1 and s["chars"] < 320:
        return "cta"
    return "content"


def block_grid(blocks, rows=48, cols=16):
    g = np.zeros((3, rows, cols))
    ch = {"text": 0, "media": 1, "control": 2}
    for b in blocks:
        c = ch.get(b["k"])
        if c is None:
            continue
        x0, x1 = max(0, b["x"]), min(1, b["x"] + b["w"])
        y0, y1 = max(0, b["y"]), min(1, b["y"] + b["h"])
        if x1 <= x0 or y1 <= y0:
            continue
        g[c, int(y0 * rows):max(int(y0 * rows) + 1, int(math.ceil(y1 * rows))),
             int(x0 * cols):max(int(x0 * cols) + 1, int(math.ceil(x1 * cols)))] += 1
    g = np.minimum(g, 3)
    # flou 3x3 pour tolérer les petits décalages
    p = np.pad(g, ((0, 0), (1, 1), (1, 1)), mode="edge")
    g = sum(p[:, i:i + rows, j:j + cols] for i in range(3) for j in range(3)) / 9
    return g.flatten()


def norm_family(f: str) -> str:
    f = f.lower().strip()
    f = re.sub(r"^__", "", f)
    f = re.sub(r"_(fallback_)?[0-9a-f]{5,}$", "", f)
    f = re.sub(r"\s*fallback$", "", f)
    f = f.replace("_", " ").strip()
    return f or "?"


def fingerprint(run_dir: Path) -> dict:
    probe = json.loads((run_dir / "probe.json").read_text(encoding="utf-8"))
    f = probe.get("features", {})
    secs = f.get("sections", [])
    seq = [classify_section(s, i, len(secs)) for i, s in enumerate(secs)]
    # typographie
    fam = Counter()
    sizes = []
    for t in f.get("texts", []):
        fam[norm_family(t["family"])] += t["len"]
        sizes.append((t["size"], t["len"], t["tag"]))
    tot = sum(fam.values()) or 1
    fam = {k: v / tot for k, v in fam.items()}
    body = [s for s, l, tag in sizes if tag in ("p", "li", "span", "div", "a")]
    body_size = float(np.median(body)) if body else 16.0
    head_size = max([s for s, l, tag in sizes if tag in ("h1", "h2")] or [body_size])
    # palette (Lab quantifié, pondéré par la surface)
    pal = Counter()
    surf = f.get("surfaces", [])
    for s in surf:
        if s["color"] and s["color"][3] > 0.3:
            L, a, b = srgb_to_lab(s["color"])
            pal[(int(L // 20), int((a + 128) // 40), int((b + 128) // 40))] += s["area"]
    for t in f.get("texts", []):
        if t.get("color"):
            L, a, b = srgb_to_lab(t["color"])
            pal[(int(L // 20), int((a + 128) // 40), int((b + 128) // 40))] += t["len"] * t["size"] ** 2 * 0.6
    ptot = sum(pal.values()) or 1
    palette = {str(k): v / ptot for k, v in pal.items()}
    # couleur d'accent = la plus saturée parmi les surfaces / textes significatifs
    accent, best = None, 0
    for s in surf:
        if s["color"] and s["area"] > 3000:
            r, g, b = s["color"][:3]
            sat = (max(r, g, b) - min(r, g, b)) / 255
            if sat * math.log1p(s["area"]) > best and sat > 0.25:
                best, accent = sat * math.log1p(s["area"]), s["color"][:3]
    # formes
    rad = Counter()
    for s in surf:
        r = s["radius"]
        bucket = "0" if r < 1 else "1-4" if r <= 4 else "5-8" if r <= 8 else "9-16" if r <= 16 else "17+"
        rad[bucket] += 1
    nsurf = sum(rad.values()) or 1
    rad = {k: v / nsurf for k, v in rad.items()}
    counts = f.get("counts", {})
    bgL = 1.0
    big = sorted([s for s in surf if s["color"]], key=lambda s: -s["area"])[:3]
    if big:
        bgL = float(np.mean([rel_luminance(s["color"]) for s in big]))
    shape_vec = np.array([rad.get(k, 0) for k in ("0", "1-4", "5-8", "9-16", "17+")] +
                         [min(1, counts.get("shadows", 0) / max(10, nsurf)), min(1, counts.get("gradients", 0) / 5),
                          1.0 if counts.get("blurs", 0) else 0.0, 1 - bgL])
    # visuel (capture pleine page)
    thumb, chist = None, {}
    shot = run_dir / "desktop_full.png"
    if shot.exists():
        im = Image.open(shot).convert("RGB")
        g = np.asarray(im.convert("L").resize((32, 96), Image.BILINEAR), dtype=float).flatten()
        thumb = (g - g.mean()) / (g.std() + 1e-6)
        hsv = np.asarray(im.resize((160, 480)).convert("HSV"), dtype=int).reshape(-1, 3)
        keys = (hsv[:, 0] * 12 // 256) * 16 + (hsv[:, 1] * 4 // 256) * 4 + hsv[:, 2] * 4 // 256
        cnt = np.bincount(keys, minlength=12 * 16)
        chist = {int(i): float(c) / cnt.sum() for i, c in enumerate(cnt) if c}
    copy = re.sub(r"\s+", " ", f.get("copy", "").lower()).strip()
    hero = next((s for s, k in zip(secs, seq) if k == "hero"), None)
    # « choix de design » : des codes neutres, traduits à l'affichage (i18n.Tr.token)
    tokens = set()
    for k, v in fam.items():
        if v >= 0.10:
            tokens.add(f"font:{k}")
    if rad:
        tokens.add(f"radius:{max(rad, key=rad.get)}")
    tokens.add("theme:dark" if bgL < 0.25 else "theme:light")
    if accent:
        tokens.add(f"accent:{hue_name(accent)}")
    tokens.add("gradients:yes" if counts.get("gradients", 0) >= 2 else "gradients:few")
    if counts.get("blurs", 0):
        tokens.add("blur")
    if hero is not None:
        tokens.add("hero:centered" if hero["centered"] >= 0.6 else "hero:left")
    for k in set(seq):
        tokens.add(f"section:{k}")
    for a, b in zip(seq, seq[1:]):
        if a != b:
            tokens.add(f"flow:{a}>{b}")
    cl = sorted({c for c in CLICHES if c in copy})
    return {
        "name": probe["name"], "url": probe["url"], "probe": probe, "seq": seq,
        "grid": block_grid(f.get("blocks", [])), "fam": fam, "scale": head_size / max(1, body_size),
        "palette": palette, "shape": shape_vec, "thumb": thumb, "chist": chist, "copy": copy,
        "tokens": sorted(tokens), "cliches": cl, "accent": accent, "bgL": bgL,
        "headings": f.get("headings", [])[:12], "ctas": f.get("ctas", [])[:12], "pageHeight": f.get("pageHeight"),
    }


# ----------------------------------------------------------------------------
# Similarités par couche (toutes dans [0, 1])
# ----------------------------------------------------------------------------
def sim_layers(a: dict, b: dict) -> dict:
    seq_sim = 1 - levenshtein(a["seq"], b["seq"]) / max(1, len(a["seq"]), len(b["seq"]))
    grid_sim = max(0.0, cosine(a["grid"], b["grid"]))
    structure = 0.5 * seq_sim + 0.5 * grid_sim
    typo = 0.7 * hist_intersection(a["fam"], b["fam"]) + 0.3 * math.exp(-abs(math.log(a["scale"] / b["scale"])))
    style = 0.4 * hist_intersection(a["palette"], b["palette"]) + 0.3 * typo + 0.3 * max(0.0, cosine(a["shape"], b["shape"]))
    if a["thumb"] is not None and b["thumb"] is not None:
        r = float(np.corrcoef(a["thumb"], b["thumb"])[0, 1])
        visual = 0.5 * max(0.0, r) + 0.5 * hist_intersection(a["chist"], b["chist"])
    else:
        visual = 0.0
    copy = 1 - ncd(a["copy"][:20000], b["copy"][:20000]) if a["copy"] and b["copy"] else 0.0
    out = {"structure": structure, "style": style, "visual": visual, "copy": copy,
           "_seq": seq_sim, "_grid": grid_sim, "_typo": typo}
    out["total"] = sum(LAYER_WEIGHTS[k] * out[k] for k in LAYER_WEIGHTS)
    return out


def analyse(fps: list) -> dict:
    n = len(fps)
    names = [f["name"] for f in fps]
    pair = {}
    for i in range(n):
        for j in range(i + 1, n):
            pair[(i, j)] = pair[(j, i)] = sim_layers(fps[i], fps[j])
    layers = list(LAYER_WEIGHTS) + ["total"]
    M = {L: np.eye(n) for L in layers}
    for (i, j), s in pair.items():
        for L in layers:
            M[L][i, j] = s[L]
    vs_all = vendi(M["total"])
    # fréquence documentaire des « choix » (tokens)
    df = Counter(t for f in fps for t in f["tokens"])
    pages = {}
    atyp = []
    for i, f in enumerate(fps):
        others = [j for j in range(n) if j != i]
        A = {L: 100 * (1 - float(np.mean([M[L][i, j] for j in others]))) for L in layers}
        nn = max(others, key=lambda j: M["total"][i, j])
        keep = [j for j in range(n) if j != i]
        vs_wo = vendi(M["total"][np.ix_(keep, keep)])
        # surprisal (bits) de chaque choix, estimée sur les AUTRES pages (lissage de Laplace)
        sur = []
        for t in f["tokens"]:
            k = df[t] - 1
            p = (k + 1) / (n - 1 + 2)
            sur.append({"token": t, "pages": k, "of": n - 1, "p": round(p, 3), "bits": round(-math.log2(p), 2)})
        sur.sort(key=lambda d: d["bits"])
        mean_bits = float(np.mean([s["bits"] for s in sur])) if sur else 0.0
        max_bits = -math.log2(1 / (n - 1 + 2))
        novelty = conditional_novelty(f["copy"][:15000], [fps[j]["copy"][:15000] for j in others]) if f["copy"] else None
        pages[f["name"]] = {
            "atypicality": {k: round(v, 1) for k, v in A.items()},
            "nearest": {"name": names[nn], "similarity": round(100 * M["total"][i, nn], 1),
                        "layers": {k: round(100 * pair[(i, nn)][k], 1) for k in LAYER_WEIGHTS}},
            "similar_to": sorted([{"name": names[j], "similarity": round(100 * M["total"][i, j], 1)} for j in others],
                                 key=lambda d: -d["similarity"]),
            "vendi_contribution": round(vs_all - vs_wo, 3),
            "surprisal": {"mean_bits": round(mean_bits, 2), "max_bits": round(max_bits, 2),
                          "normalized": round(mean_bits / max_bits, 3) if max_bits else 0, "tokens": sur},
            "copy_novelty": round(novelty, 3) if novelty is not None else None,
            "cliches": f["cliches"], "sequence": list(f["seq"]),
            "accent": hue_name(f["accent"]) if f["accent"] else None,
            "headings": f["headings"], "ctas": f["ctas"],
        }
        atyp.append(A["total"])
    mu, sd = float(np.mean(atyp)), float(np.std(atyp)) or 1.0
    order = sorted(names, key=lambda x: -pages[x]["atypicality"]["total"])
    for x in names:
        a = pages[x]["atypicality"]["total"]
        z = (a - mu) / sd
        pages[x]["z"] = round(z, 2)
        pages[x]["rank"] = order.index(x) + 1
        # score maths 0-100 : moyenne de l'atypicité brute et de la surprisal normalisée,
        # remise à l'échelle sur le corpus (min-max) pour être lisible
    # Score maths : T-score (comme le Design Creativity Bench) — 50 = moyenne du corpus, ±10 = un écart-type.
    # On combine l'atypicité (70 %) et la surprisal normalisée de ses choix de style (30 %).
    raw = {x: 0.7 * pages[x]["atypicality"]["total"] / 100 + 0.3 * pages[x]["surprisal"]["normalized"] for x in names}
    rm, rs = float(np.mean(list(raw.values()))), float(np.std(list(raw.values()))) or 1.0
    for x in names:
        pages[x]["math_raw"] = round(raw[x], 4)
        pages[x]["math_score"] = round(max(0.0, min(100.0, 50 + 10 * (raw[x] - rm) / rs)), 1)
    return {
        "schema": SCHEMA, "names": names, "n": n, "weights": LAYER_WEIGHTS, "vendi": round(vs_all, 3),
        "vendi_layers": {L: round(vendi(M[L]), 3) for L in LAYER_WEIGHTS},
        "matrix": {L: [[round(float(v), 4) for v in row] for row in M[L]] for L in layers},
        "atypicality_mean": round(mu, 2), "atypicality_sd": round(sd, 2),
        "token_df": dict(df.most_common()), "pages": pages,
    }


def main():
    tr = i18n.Tr(i18n.peek_lang())
    ap = argparse.ArgumentParser()
    ap.add_argument("runs", nargs="+", help=tr.t("cli.help_runs"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--lang", default=None, help=tr.t("cli.help_lang"))
    a = ap.parse_args()
    dirs = []
    for r in a.runs:
        for p in sorted(Path(r).iterdir()):
            if (p / "probe.json").exists():
                dirs.append(p)
    if len(dirs) < 3:
        sys.exit(tr.t("cli.need_3"))
    fps = [fingerprint(d) for d in dirs]
    res = analyse(fps)
    for f, d in zip(fps, dirs):
        res["pages"][f["name"]]["quality"] = quality(f["probe"], d)
        res["pages"][f["name"]]["run_dir"] = str(d.resolve())
        res["pages"][f["name"]]["url"] = f["url"]
        res["pages"][f["name"]]["group"] = f["probe"].get("group")
        if f["probe"].get("source"):
            res["pages"][f["name"]]["source"] = f["probe"]["source"]
        res["pages"][f["name"]]["locale"] = f["probe"].get("locale", "fr-FR")  # sondes d'avant --locale : fr-FR
    Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    for x in res["names"]:
        p = res["pages"][x]
        print(tr.t("cli.row", name=x, q=p["quality"]["score"], gate="OK " if p["quality"]["gate"] else "KO ",
                   a=p["atypicality"]["total"], m=p["math_score"], nn=p["nearest"]["name"], sim=p["nearest"]["similarity"],
                   seq=" > ".join(p["sequence"])))
    print(tr.t("cli.vendi", vs=res["vendi"], n=res["n"]))
    locales = sorted({res["pages"][x]["locale"] for x in res["names"]})
    if len(locales) > 1:
        print(tr.t("cli.mixed_locales", locales=", ".join(locales)), file=sys.stderr)


if __name__ == "__main__":
    main()
