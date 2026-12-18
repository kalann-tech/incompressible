#!/usr/bin/env python3
"""
snapshot.py — capture des pages en ligne dans des fichiers .mhtml autonomes.

Un .mhtml contient la page telle que Chrome l'affiche (HTML, CSS, polices, images)
dans un seul fichier. On capture une fois, sur une machine qui a accès au web,
puis probe.py mesure ces fichiers hors ligne : la mesure est fidèle (vraies polices,
vraies images) et reproductible (le fichier ne change plus, même si le site évolue).

Usage :
  python snapshot.py urls.csv --out snapshots/
  python probe.py --manifest snapshots/manifest.json --out runs/

urls.csv : une page par ligne, « name,group,url » (en-tête facultatif).
  name  : identifiant court (lettres, chiffres, tirets)
  group : template | saas | award | target | autre étiquette libre
  url   : adresse de la page

Sortie : <out>/<name>.mhtml, <out>/<name>.png (aperçu) et <out>/manifest.json
(url, groupe, date, taille, empreinte sha256 de chaque capture).

Les bannières de cookies sont refusées quand un bouton « Refuser / Reject » existe,
puis retirées de la page avant la capture, pour ne pas polluer la mesure.
Les fichiers .mhtml restent privés : ce sont des copies de sites de tiers.
Ne publier que le manifest (url, date, sha256).
"""
import argparse, csv, hashlib, json, os, re, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from probe import _slow_scroll, DEFAULT_LOCALE  # noqa: E402

REJECT_RE = (r"^(tout refuser|refuser( tout)?|continuer sans accepter|reject( all)?|decline( all)?|deny( all)?|"
             r"only (necessary|essential)|necessary only|use necessary cookies only|alle ablehnen|ablehnen|rechazar( todo)?)$")

CONSENT_JS = r"""
(rejectRe) => {
  const re = new RegExp(rejectRe, 'i');
  const vis = e => { const r = e.getBoundingClientRect(); const s = getComputedStyle(e); return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  let clicked = null;
  for (const b of document.querySelectorAll('button, [role="button"], a')) {
    const txt = (b.innerText || b.getAttribute('aria-label') || '').replace(/\s+/g, ' ').trim();
    if (txt && txt.length < 45 && re.test(txt) && vis(b)) { b.click(); clicked = txt; break; }
  }
  return clicked;
}
"""

REMOVE_OVERLAYS_JS = r"""
() => {
  const kw = /(cookie|consent|gdpr|rgpd|privacy|confidentialit|tracking|traceurs)/i;
  let n = 0;
  for (const e of document.querySelectorAll('body *')) {
    const s = getComputedStyle(e);
    if (!['fixed', 'sticky'].includes(s.position)) continue;
    const id = (e.id || '') + ' ' + (typeof e.className === 'string' ? e.className : '');
    const txt = (e.innerText || '').slice(0, 600);
    if (kw.test(id) || (kw.test(txt) && txt.length < 1500)) { e.remove(); n++; }
  }
  for (const sel of ['#onetrust-consent-sdk', '#CybotCookiebotDialog', '#didomi-host', '.cky-consent-container', '#axeptio_overlay', '#tarteaucitronRoot', '.osano-cm-window', '#usercentrics-root']) {
    document.querySelectorAll(sel).forEach(e => { e.remove(); n++; });
  }
  document.documentElement.style.overflow = ''; document.body.style.overflow = '';
  return n;
}
"""


def read_list(path):
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        for r in csv.reader(fh):
            r = [c.strip() for c in r]
            if not r or not r[0] or r[0].startswith("#") or r[0].lower() == "name":
                continue
            if len(r) < 3:
                sys.exit(f"Ligne invalide (attendu name,group,url) : {r}")
            name = re.sub(r"[^a-z0-9-]+", "-", r[0].lower()).strip("-")
            rows.append({"name": name, "group": r[1] or "other", "url": r[2]})
    return rows


def capture(rows, out, chrome=None, timeout=60, locale=DEFAULT_LOCALE, keep_going=True):
    from playwright.sync_api import sync_playwright
    out.mkdir(parents=True, exist_ok=True)
    manifest_path = out / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {"pages": []}
    done = {p["name"]: p for p in manifest["pages"]}
    chrome = chrome or os.environ.get("CHROME_PATH") or ("/usr/bin/google-chrome" if Path("/usr/bin/google-chrome").exists() else None)
    with sync_playwright() as pw:
        launch = {"headless": True, "args": ["--disable-gpu"]}
        if chrome:
            launch["executable_path"] = chrome
        browser = pw.chromium.launch(**launch)
        for row in rows:
            entry = {**row, "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S")}
            ctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale=locale,
                                      user_agent=None)
            page = ctx.new_page()
            try:
                resp = page.goto(row["url"], wait_until="load", timeout=timeout * 1000)
                entry["http_status"] = resp.status if resp else None
                try:
                    page.wait_for_load_state("networkidle", timeout=15000)
                except Exception:
                    pass
                entry["consent_clicked"] = page.evaluate(CONSENT_JS, REJECT_RE)
                page.wait_for_timeout(800)
                _slow_scroll(page)
                page.wait_for_timeout(1500)
                entry["overlays_removed"] = page.evaluate(REMOVE_OVERLAYS_JS)
                entry["final_url"] = page.url
                entry["title"] = page.title()[:160]
                cdp = ctx.new_cdp_session(page)
                data = cdp.send("Page.captureSnapshot", {"format": "mhtml"})["data"]
                f = out / f"{row['name']}.mhtml"
                f.write_text(data, encoding="utf-8")
                raw = f.read_bytes()
                entry.update({"file": f.name, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "status": "ok"})
                page.screenshot(path=str(out / f"{row['name']}.png"), full_page=False)
            except Exception as e:
                entry.update({"status": "error", "error": str(e)[:300]})
                if not keep_going:
                    raise
            finally:
                ctx.close()
            done[row["name"]] = entry
            print(json.dumps({k: entry.get(k) for k in ("name", "group", "status", "bytes", "consent_clicked", "overlays_removed", "error")}, ensure_ascii=False), flush=True)
            manifest = {"created_with": "snapshot.py", "pages": list(done.values())}
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
        browser.close()
    return manifest


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Capture des pages en ligne en .mhtml pour une mesure hors ligne.")
    ap.add_argument("urls", help="fichier CSV name,group,url")
    ap.add_argument("--out", required=True, help="dossier de sortie")
    ap.add_argument("--timeout", type=int, default=60, help="secondes par page (défaut 60)")
    ap.add_argument("--locale", default=DEFAULT_LOCALE)
    ap.add_argument("--only", nargs="*", default=None, help="ne capturer que ces noms")
    ap.add_argument("--skip-done", action="store_true", help="ne pas recapturer les pages déjà en « ok » dans le manifest")
    a = ap.parse_args()
    rows = read_list(a.urls)
    if a.only:
        rows = [r for r in rows if r["name"] in a.only]
    out = Path(a.out)
    if a.skip_done and (out / "manifest.json").exists():
        ok = {p["name"] for p in json.loads((out / "manifest.json").read_text(encoding="utf-8"))["pages"] if p.get("status") == "ok"}
        rows = [r for r in rows if r["name"] not in ok]
    m = capture(rows, out, timeout=a.timeout, locale=a.locale)
    n_ok = sum(1 for p in m["pages"] if p.get("status") == "ok")
    print(f"{n_ok}/{len(m['pages'])} captures réussies -> {out / 'manifest.json'}")
