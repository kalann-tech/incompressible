#!/usr/bin/env python3
"""
probe.py — Étape 1 du skill : rendre la page dans un vrai Chrome et mesurer.

  1. Qualité & responsive (4 largeurs d'écran) : débordement horizontal,
     meta viewport, erreurs JS, images cassées, cibles tactiles, petits textes,
     contraste WCAG.
  2. Extraction des « empreintes » utilisées par les maths (originality.py) :
     structure (sections + carte des blocs), style (polices, palette, rayons,
     ombres, dégradés), texte (copywriting), captures d'écran.

Usage :
  python probe.py URL --name NOM --out DOSSIER [--allow-external] [--locale en-US] [--lang fr]

Par défaut, toutes les requêtes hors localhost / 127.0.0.1 / file:// sont
bloquées : la mesure est reproductible et ne dépend pas du réseau.

--locale est la langue du NAVIGATEUR pendant la mesure (celle que le site reçoit) : elle fait partie
de la mesure, donc on garde la même pour tout le corpus. --lang ne change que les messages affichés.
"""
import argparse, json, os, sys, time
from pathlib import Path
from urllib.parse import urlparse

VIEWPORTS = [  # (nom, largeur, hauteur, mobile ?)
    ("mobile", 375, 812, True),
    ("tablet", 768, 1024, True),
    ("desktop", 1280, 800, False),
    ("wide", 1920, 1080, False),
]
MAX_SHOT_HEIGHT = 9000  # px, pour éviter des captures géantes
DEFAULT_LOCALE = "fr-FR"  # inchangé depuis la v0.1, pour que les anciens audits restent comparables

QUALITY_JS = r"""
(isMobile) => {
  const vw = window.innerWidth;
  const out = {};
  const de = document.documentElement;
  out.scrollWidth = Math.max(de.scrollWidth, document.body ? document.body.scrollWidth : 0);
  out.viewportWidth = vw;
  out.metaViewport = !!document.querySelector('meta[name="viewport"]');
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return false;
    const cs = getComputedStyle(el);
    return cs.visibility !== 'hidden' && cs.display !== 'none' && parseFloat(cs.opacity) > 0.05;
  };
  const clipped = (el) => {
    let p = el.parentElement;
    while (p && p !== document.body) {
      const ox = getComputedStyle(p).overflowX;
      if (ox === 'hidden' || ox === 'clip' || ox === 'auto' || ox === 'scroll') return true;
      p = p.parentElement;
    }
    return false;
  };
  const sel = (el) => {
    let s = el.tagName.toLowerCase();
    if (el.id) s += '#' + el.id;
    const c = (typeof el.className === 'string') ? el.className.trim().split(/\s+/).slice(0, 3).join('.') : '';
    if (c) s += '.' + c;
    return s.slice(0, 90);
  };
  // éléments qui dépassent à droite (et ne sont pas rognés par un parent)
  const offenders = [];
  for (const el of document.body.querySelectorAll('*')) {
    const r = el.getBoundingClientRect();
    if (r.right > vw + 1 && r.width > 0 && visible(el)) {
      const pos = getComputedStyle(el).position;
      if (pos === 'fixed') continue;
      if (!clipped(el)) offenders.push({sel: sel(el), right: Math.round(r.right)});
    }
    if (offenders.length > 40) break;
  }
  // garde seulement les plus « hauts » dans l'arbre
  out.overflowOffenders = offenders.slice(0, 8);
  // images cassées
  out.brokenImages = [...document.images].filter(i => i.complete && i.naturalWidth === 0 && visible(i)).map(i => (i.currentSrc || i.src || '').slice(0, 120)).slice(0, 10);
  // cibles tactiles
  const small = [];
  let nTargets = 0;
  if (isMobile) {
    for (const el of document.querySelectorAll('a[href], button, input, select, textarea, [role="button"]')) {
      if (!visible(el)) continue;
      const parent = el.parentElement;
      const inline = el.tagName === 'A' && parent && (parent.textContent || '').trim().length > (el.textContent || '').trim().length + 25;
      if (inline) continue;  // exception WCAG : lien dans une phrase
      nTargets++;
      const r = el.getBoundingClientRect();
      const m = Math.min(r.width, r.height);
      if (m < 24) small.push({sel: sel(el), w: Math.round(r.width), h: Math.round(r.height)});
    }
  }
  out.tapTargets = nTargets;
  out.tapTooSmall = small.slice(0, 10);
  out.tapTooSmallCount = small.length;
  // petits textes
  let tiny = 0, texts = 0;
  for (const el of document.body.querySelectorAll('*')) {
    const hasText = [...el.childNodes].some(n => n.nodeType === 3 && n.textContent.trim().length > 2);
    if (!hasText || !visible(el)) continue;
    texts++;
    if (parseFloat(getComputedStyle(el).fontSize) < 12) tiny++;
  }
  out.textNodes = texts;
  out.tinyText = tiny;
  out.pageHeight = Math.max(de.scrollHeight, document.body ? document.body.scrollHeight : 0);
  return out;
}
"""

EXTRACT_JS = r"""
() => {
  const vw = window.innerWidth, vh = window.innerHeight;
  const de = document.documentElement;
  const pageH = Math.max(de.scrollHeight, document.body.scrollHeight);
  const sx = window.scrollX, sy = window.scrollY;
  const R = (el) => { const r = el.getBoundingClientRect(); return {x: r.left + sx, y: r.top + sy, w: r.width, h: r.height}; };
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    if (r.width < 1 || r.height < 1) return false;
    const cs = getComputedStyle(el);
    return cs.visibility !== 'hidden' && cs.display !== 'none' && parseFloat(cs.opacity) > 0.05;
  };
  // couleurs CSS (rgb, oklch, lab, color(display-p3)…) -> [r, g, b, a] via un canvas 1×1
  const _cv = document.createElement('canvas'); _cv.width = _cv.height = 1;
  const _cx = _cv.getContext('2d', {willReadFrequently: true});
  const COLOR_RE = /(rgba?|oklch|oklab|lab|lch|hsla?|hwb|color)\([^()]*(\([^()]*\)[^()]*)*\)|#[0-9a-fA-F]{3,8}\b/;
  const parseRGBA = (s) => {
    if (!s || s === 'none') return null;
    if (s === 'transparent') return [0, 0, 0, 0];
    const m = s.match(COLOR_RE);
    const c = m ? m[0] : s;
    _cx.fillStyle = '#010203';
    _cx.fillStyle = c;
    if (_cx.fillStyle === '#010203' && !/^#010203$/i.test(c)) return null;
    _cx.clearRect(0, 0, 1, 1);
    _cx.fillRect(0, 0, 1, 1);
    const d = _cx.getImageData(0, 0, 1, 1).data;
    return [d[0], d[1], d[2], Math.round(d[3] / 255 * 1000) / 1000];
  };
  const firstGradientColor = (bgImg) => {
    const m = bgImg.match(COLOR_RE);
    return m ? parseRGBA(m[0]) : null;
  };
  // fond effectif : on remonte jusqu'au premier fond opaque
  const effectiveBg = (el) => {
    let e = el;
    while (e) {
      const cs = getComputedStyle(e);
      if (cs.backgroundImage && cs.backgroundImage.includes('gradient')) {
        const c = firstGradientColor(cs.backgroundImage);
        if (c) return {c, gradient: true};
      }
      if (cs.backgroundImage && cs.backgroundImage.includes('url(')) return {c: null, image: true};
      const c = parseRGBA(cs.backgroundColor);
      if (c && c[3] > 0.6) return {c};
      e = e.parentElement;
    }
    return {c: [255, 255, 255, 1]};
  };
  const fam = (s) => (s || '').split(',')[0].replace(/["']/g, '').trim();

  // ---------- textes : polices, tailles, contraste ----------
  const texts = [];
  for (const el of document.body.querySelectorAll('*')) {
    const own = [...el.childNodes].filter(n => n.nodeType === 3).map(n => n.textContent).join(' ').replace(/\s+/g, ' ').trim();
    if (own.length < 2 || !visible(el)) continue;
    const cs = getComputedStyle(el);
    const bg = effectiveBg(el);
    const r = R(el);
    texts.push({
      tag: el.tagName.toLowerCase(), len: own.length,
      family: fam(cs.fontFamily), size: parseFloat(cs.fontSize), weight: parseInt(cs.fontWeight) || 400,
      color: parseRGBA(cs.color), bg: bg.c, bgGradient: !!bg.gradient, bgImage: !!bg.image,
      align: cs.textAlign, x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.w), h: Math.round(r.h), transform: cs.textTransform,
      clipText: (cs.webkitBackgroundClip === 'text' || cs.backgroundClip === 'text')
    });
    if (texts.length > 3000) break;
  }

  // ---------- surfaces : palette, rayons, ombres, dégradés ----------
  const surfaces = [];
  let gradients = 0, gradientArea = 0, shadows = 0, blurs = 0;
  for (const el of document.body.querySelectorAll('*')) {
    if (!visible(el)) continue;
    const cs = getComputedStyle(el);
    const r = R(el);
    const area = r.w * Math.min(r.h, 3 * vh);
    const bgc = parseRGBA(cs.backgroundColor);
    const hasBg = bgc && bgc[3] > 0.05;
    const hasBorder = parseFloat(cs.borderTopWidth) > 0 && (parseRGBA(cs.borderTopColor) || [0,0,0,0])[3] > 0.05;
    if (cs.backgroundImage.includes('gradient')) { gradients++; gradientArea += area; }
    if (cs.boxShadow && cs.boxShadow !== 'none') shadows++;
    if ((cs.backdropFilter && cs.backdropFilter !== 'none') || (cs.filter && cs.filter.includes('blur'))) blurs++;
    if (hasBg || hasBorder) {
      surfaces.push({
        color: hasBg ? bgc : null, area: Math.round(area),
        radius: parseFloat(cs.borderTopLeftRadius) || 0, w: Math.round(r.w), h: Math.round(r.h),
        border: hasBorder, shadow: cs.boxShadow !== 'none'
      });
    }
    if (surfaces.length > 4000) break;
  }

  // ---------- carte des blocs (structure visuelle) ----------
  const blocks = [];
  const push = (el, kind) => { const r = R(el); if (r.w > 4 && r.h > 4) blocks.push({k: kind, x: r.x / vw, y: r.y / pageH, w: r.w / vw, h: r.h / pageH}); };
  for (const el of document.body.querySelectorAll('h1,h2,h3,h4,p,li,blockquote,label')) if (visible(el)) push(el, 'text');
  for (const el of document.body.querySelectorAll('img,svg,video,canvas,picture')) if (visible(el) && !el.closest('button,a svg')) push(el, 'media');
  for (const el of document.body.querySelectorAll('button,input,select,textarea,a[class*="btn"],a[class*="button"],[role="button"]')) if (visible(el)) push(el, 'control');

  // ---------- segmentation en sections ----------
  const significant = (el) => {
    if (!visible(el)) return false;
    const cs = getComputedStyle(el);
    if (cs.position === 'absolute' && !(el.innerText || '').trim()) return false;  // calques décoratifs
    if (['SCRIPT', 'STYLE', 'NOSCRIPT'].includes(el.tagName)) return false;
    const r = el.getBoundingClientRect(); return r.height >= 60 && r.width >= minW * vw;
  };
  const isWrapper = (el, sub) => sub.length >= 2 && (el.getBoundingClientRect().height > 1.6 * vh || ['MAIN', 'ARTICLE'].includes(el.tagName) || sub.filter(c => c.tagName === 'SECTION').length >= 2);
  let minW = 0.5;
  let segs = [];
  // Les conteneurs « display: contents » n'ont pas de boîte (0 × 0) : on les traverse pour voir leurs enfants.
  const flat = (el) => [...el.children].flatMap(c => getComputedStyle(c).display === 'contents' ? flat(c) : [c]);
  const walk = (el, depth) => {
    const kids = flat(el).filter(significant);
    if (kids.length === 0) { if (el !== document.body) segs.push(el); return; }
    if (kids.length === 1 && depth < 8) return walk(kids[0], depth + 1);
    for (const k of kids) {
      const r = k.getBoundingClientRect();
      const sub = flat(k).filter(significant);
      if (isWrapper(k, sub) && depth < 8) walk(k, depth + 1); else segs.push(k);
    }
  };
  walk(document.body, 0);
  // Mise en page en colonne étroite (portfolios, sites éditoriaux) : moins de 3 blocs trouvés sur une page
  // haute -> on recommence en acceptant des blocs plus étroits (30 % de la largeur).
  if (segs.length < 3 && pageH > 1.5 * vh) { minW = 0.3; segs = []; walk(document.body, 0); }
  // Enveloppe géante (layout Next.js / Nuxt qui emballe toute la page dans un seul conteneur, sous une bannière) :
  // un bloc qui couvre plus de la moitié d'une page haute n'est pas une section ; on descend dans ses enfants
  // (en sautant les chaînes à enfant unique) tant qu'on trouve au moins 2 blocs.
  const children = (el) => { let k = flat(el).filter(significant), d = 0;
    while (k.length === 1 && d++ < 12) { el = k[0]; k = flat(el).filter(significant); } return k; };
  for (let pass = 0; pass < 6 && pageH > 2 * vh; pass++) {
    const i = segs.findIndex(s => s.getBoundingClientRect().height > 0.5 * pageH);
    if (i < 0) break;
    const k = children(segs[i]);
    if (k.length < 2) break;
    segs.splice(i, 1, ...k);
  }
  const sections = segs.map((s, i) => {
    const r = R(s);
    const q = (x) => s.querySelectorAll(x).length;
    const txt = (s.innerText || '').replace(/\s+/g, ' ').trim();
    // colonnes : plus grand nombre d'enfants alignés sur une même ligne
    let cols = 1;
    for (const c of s.querySelectorAll('*')) {
      const ch = [...c.children].filter(visible);
      if (ch.length < 2 || ch.length > 12) continue;
      const tops = ch.map(e => Math.round(e.getBoundingClientRect().top / 8));
      const same = tops.filter(t => t === tops[0]).length;
      if (same === ch.length && ch.every(e => e.getBoundingClientRect().width < 0.6 * vw && e.getBoundingClientRect().height > 40)) cols = Math.max(cols, same);
    }
    const cs = getComputedStyle(s);
    const centered = [...s.querySelectorAll('h1,h2,h3,p')].filter(e => getComputedStyle(e).textAlign === 'center').length;
    const nText = q('h1,h2,h3,p');
    return {
      i, tag: s.tagName.toLowerCase(), y: r.y / pageH, h: r.h / pageH, hpx: Math.round(r.h),
      h1: q('h1'), h2: q('h2'), h3: q('h3,h4'), p: q('p'), img: q('img,picture,video,canvas'), svg: q('svg'),
      buttons: q('button,a[class*="btn"],a[class*="button"],[role="button"]'), links: q('a[href]'), inputs: q('input,textarea,select'),
      li: q('li'), details: q('details,[aria-expanded]'), quotes: q('blockquote,q,figure figcaption'),
      cols, centered: nText ? centered / nText : 0, chars: txt.length,
      money: /[$€£]\s?\d|\d\s?[$€£]|\/mo|per month|par mois/i.test(txt),
      gradient: cs.backgroundImage.includes('gradient'),
      text: txt.slice(0, 220)
    };
  });

  const headings = [...document.querySelectorAll('h1,h2,h3')].filter(visible).map(h => ({tag: h.tagName.toLowerCase(), text: (h.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 160)}));
  const ctas = [...document.querySelectorAll('button,a[class*="btn"],a[class*="button"],[role="button"]')].filter(visible).map(b => (b.innerText || b.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim()).filter(Boolean).slice(0, 40);
  return {
    title: document.title, lang: de.lang || '', pageHeight: pageH, viewport: [vw, vh],
    copy: (document.body.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 30000),
    headings, ctas, texts, surfaces, blocks, sections,
    counts: {gradients, gradientArea: Math.round(gradientArea), shadows, blurs, elements: document.body.querySelectorAll('*').length}
  };
}
"""


def _is_local(url: str) -> bool:
    p = urlparse(url)
    return p.scheme in ("file", "data", "blob", "about") or (p.hostname or "") in ("localhost", "127.0.0.1", "0.0.0.0", "::1")


def _slow_scroll(page):
    # Défilement piloté depuis Python : dans un .mhtml les scripts de la page (et leurs minuteries)
    # ne tournent pas, donc une boucle setTimeout côté page ne se terminerait jamais.
    vh = (page.viewport_size or {"height": 800})["height"]
    step, y = max(300, int(vh * 0.8)), 0
    while y < min(page.evaluate("document.documentElement.scrollHeight"), 20000):
        page.evaluate(f"window.scrollTo(0, {y})")
        page.wait_for_timeout(120)
        y += step
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(300)
    # force les animations « reveal on scroll » à leur état final
    # (insertion directe plutôt que add_style_tag, qui attend un événement de chargement jamais émis dans un .mhtml)
    page.evaluate("""css => { const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st); }""",
                  "*,*::before,*::after{animation-duration:0s!important;animation-delay:0s!important;transition:none!important}"
                  "[data-aos],[data-animate],.aos-init,.reveal,.wow{opacity:1!important;transform:none!important;visibility:visible!important}")


def probe(url, name, out_dir, allow_external=False, chrome=None, locale=DEFAULT_LOCALE, group=None, source=None):
    """url : adresse http(s), ou chemin d'un fichier local (.html, .mhtml capturé par snapshot.py).
    group : étiquette du corpus (template, saas, award, target…), reprise dans scores.json.
    source : métadonnées de la capture (url d'origine, date, sha256) quand on mesure un .mhtml."""
    from playwright.sync_api import sync_playwright
    if os.path.exists(url):
        url = Path(url).resolve().as_uri()
    out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    result = {"name": name, "url": (source or {}).get("url", url), "rendered_from": url, "group": group, "source": source,
              "probed_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "locale": locale,
              "viewports": {}, "blocked_external": []}
    chrome = chrome or os.environ.get("CHROME_PATH") or ("/usr/bin/google-chrome" if Path("/usr/bin/google-chrome").exists() else None)
    with sync_playwright() as pw:
        launch = {"headless": True, "args": ["--no-proxy-server", "--disable-gpu", "--font-render-hinting=none"]}
        if chrome:
            launch["executable_path"] = chrome
        browser = pw.chromium.launch(**launch)
        for vname, w, h, mobile in VIEWPORTS:
            # Fichier local (.html / .mhtml) : tout est dans le fichier, on coupe le réseau.
            # Pas d'interception de requêtes : Chrome sert les ressources archivées d'un .mhtml lui-même.
            is_file = url.startswith("file:")
            ctx = browser.new_context(viewport={"width": w, "height": h}, device_scale_factor=1,
                                      is_mobile=mobile, has_touch=mobile, locale=locale, offline=is_file)
            page = ctx.new_page()
            errors, failed = [], []
            page.on("pageerror", lambda e: errors.append(str(e)[:300]))
            page.on("console", lambda m: errors.append("console: " + m.text[:300]) if m.type == "error" else None)

            def on_failed(req):
                if _is_local(req.url):
                    failed.append(req.url[:160])
            page.on("requestfailed", on_failed)
            page.on("response", lambda r: failed.append(f"{r.status} {r.url[:150]}") if (r.status >= 400 and _is_local(r.url) and not r.url.endswith("favicon.ico")) else None)
            if not allow_external and not is_file:
                def route(r):
                    if _is_local(r.request.url):
                        r.continue_()
                    else:
                        result["blocked_external"].append(urlparse(r.request.url).hostname)
                        r.abort()
                page.route("**/*", route)
            try:
                page.goto(url, wait_until="load", timeout=90000)
                try:
                    page.wait_for_load_state("networkidle", timeout=15000)
                except Exception:
                    pass
            except Exception as e:
                result["viewports"][vname] = {"load_error": str(e)[:300]}
                ctx.close(); continue
            _slow_scroll(page)
            # retire les badges / overlays des serveurs de dev (Next.js, Vite…) qui ne font pas partie du site
            page.evaluate("() => document.querySelectorAll('nextjs-portal, vite-error-overlay, #__next-build-watcher').forEach(e => e.remove())")
            page.wait_for_timeout(500)
            q = page.evaluate(QUALITY_JS, mobile)
            # les erreurs console liées aux ressources externes bloquées ne comptent pas
            q["errors"] = [e for e in errors if not any(k in e for k in ("ERR_FAILED", "net::", "Failed to load resource", "fonts.g", "ERR_BLOCKED"))][:15]
            q["failedRequests"] = sorted(set(failed))[:15]
            result["viewports"][vname] = q
            shot_h = min(q.get("pageHeight", h), MAX_SHOT_HEIGHT)
            page.set_viewport_size({"width": w, "height": h})
            page.screenshot(path=str(out / f"{vname}_viewport.png"), full_page=False)
            if vname in ("mobile", "desktop"):
                page.screenshot(path=str(out / f"{vname}_full.png"), full_page=True, clip={"x": 0, "y": 0, "width": w, "height": shot_h})
            if vname == "desktop":
                result["features"] = page.evaluate(EXTRACT_JS)
            ctx.close()
        browser.close()
    result["blocked_external"] = sorted(set(h for h in result["blocked_external"] if h))
    (out / "probe.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return result


if __name__ == "__main__":
    import i18n
    tr = i18n.Tr(i18n.peek_lang())
    ap = argparse.ArgumentParser()
    ap.add_argument("url", nargs="?", help="adresse ou fichier local ; omis avec --manifest")
    ap.add_argument("--name")
    ap.add_argument("--out", required=True, help="dossier de la sonde (ou dossier parent avec --manifest)")
    ap.add_argument("--group", default=None, help="étiquette du corpus : template, saas, award, target…")
    ap.add_argument("--manifest", default=None, help="manifest.json de snapshot.py : sonde toutes les captures « ok »")
    ap.add_argument("--allow-external", action="store_true", help=tr.t("cli.help_allow_external"))
    ap.add_argument("--locale", default=DEFAULT_LOCALE, help=tr.t("cli.help_locale"))
    ap.add_argument("--lang", default=None, help=tr.t("cli.help_lang"))
    a = ap.parse_args()
    if a.manifest:
        mpath = Path(a.manifest)
        pages = [p for p in json.loads(mpath.read_text(encoding="utf-8"))["pages"] if p.get("status") == "ok"]
        for p in pages:
            src = {k: p.get(k) for k in ("url", "final_url", "captured_at", "sha256", "bytes", "file")}
            try:
                r = probe(str(mpath.parent / p["file"]), p["name"], Path(a.out) / p["name"], a.allow_external,
                          locale=a.locale, group=p.get("group"), source=src)
                print(json.dumps({"name": p["name"], "group": p.get("group"), "sections": len(r.get("features", {}).get("sections", []))}, ensure_ascii=False), flush=True)
            except Exception as e:
                print(json.dumps({"name": p["name"], "error": str(e)[:200]}, ensure_ascii=False), flush=True)
        sys.exit(0)
    if not a.url or not a.name:
        ap.error("url et --name sont requis sans --manifest")
    r = probe(a.url, a.name, a.out, a.allow_external, locale=a.locale, group=a.group)
    f = r.get("features", {})
    print(json.dumps({"name": a.name, "locale": a.locale, "sections": len(f.get("sections", [])), "texts": len(f.get("texts", [])),
                      "viewports": {k: {kk: v.get(kk) for kk in ("scrollWidth", "viewportWidth", "tapTooSmallCount", "tinyText")} for k, v in r["viewports"].items()},
                      "blocked": r["blocked_external"][:5]}, ensure_ascii=False))
