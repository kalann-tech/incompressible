#!/usr/bin/env python3
"""
i18n.py — langue des rendus (rapports, grille, messages console).

Les scores (scores.json, history.jsonl, grilles) ne contiennent que des codes neutres :
la langue n'est appliquée qu'au moment de l'affichage. Un même audit peut donc être
rendu en plusieurs langues sans rien recalculer.

Choix de la langue, par ordre de priorité :
  1. l'option --lang (ex. --lang en)
  2. la variable d'environnement ORIGINALITY_LANG
  3. la langue du système (LC_ALL, LC_MESSAGES, LANG)
  4. l'anglais

Ajouter une langue : copier references/i18n/en.json vers references/i18n/<code>.json
et traduire les valeurs. Une clé absente retombe sur l'anglais.
"""
import json, os, sys, time
from pathlib import Path

I18N_DIR = Path(__file__).resolve().parent.parent / "references" / "i18n"
FALLBACK = "en"


def available():
    return sorted(p.stem for p in I18N_DIR.glob("*.json"))


def _candidates(code):
    """« fr_FR.UTF-8 » -> [« fr-fr », « fr »]"""
    c = (code or "").split(".")[0].split("@")[0].strip().lower().replace("_", "-")
    if not c or c in ("auto", "c", "posix"):
        return []
    return [c, c.split("-")[0]] if "-" in c else [c]


def resolve(lang=None):
    """Renvoie (code de langue retenu, code demandé mais introuvable ou None)."""
    have = set(available())
    for i, src in enumerate([lang, os.environ.get("ORIGINALITY_LANG"), os.environ.get("LC_ALL"),
                             os.environ.get("LC_MESSAGES"), os.environ.get("LANG")]):
        cands = _candidates(src)
        for c in cands:
            if c in have:
                return c, None
        if cands and i < 2:  # demande explicite (option ou variable dédiée) sans fichier de langue
            return FALLBACK, cands[0]
    return FALLBACK, None


def peek_lang(argv=None):
    """Lit --lang avant argparse, pour que l'aide (--help) soit aussi dans la bonne langue."""
    argv = sys.argv[1:] if argv is None else argv
    for i, a in enumerate(argv):
        if a == "--lang" and i + 1 < len(argv):
            return argv[i + 1]
        if a.startswith("--lang="):
            return a.split("=", 1)[1]
    return None


def _merge(base, over):
    out = dict(base)
    for k, v in over.items():
        out[k] = _merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


class Tr:
    """Traducteur : Tr("fr").t("report.final_title")."""

    def __init__(self, lang=None, warn=True):
        self.lang, missing = resolve(lang)
        data = json.loads((I18N_DIR / f"{FALLBACK}.json").read_text(encoding="utf-8"))
        if self.lang != FALLBACK:
            data = _merge(data, json.loads((I18N_DIR / f"{self.lang}.json").read_text(encoding="utf-8")))
        self.d = data
        self.meta = data["_meta"]
        if missing and warn:
            print(self.t("cli.lang_missing", lang=missing, have=", ".join(available())), file=sys.stderr)

    def get(self, key, default=None):
        node = self.d
        for part in key.split("."):
            if not isinstance(node, dict) or part not in node:
                return default
            node = node[part]
        return node

    def has(self, key):
        return self.get(key) is not None

    def t(self, key, **kw):
        s = self.get(key)
        if s is None:
            return key
        return s.format(**kw) if kw else s

    # ---- nombres et dates
    def num(self, v, d=1):
        return "—" if v is None else f"{v:.{d}f}".replace(".", self.meta["decimal"])

    def pct(self, v, d=1):
        return "—" if v is None else self.meta["percent"].format(v=self.num(v, d))

    def date(self, with_time=False):
        return time.strftime(self.meta["datetime" if with_time else "date"])

    # ---- codes neutres -> libellés
    def section(self, code):
        return self.get(f"sections.{code}", code)

    def value(self, code):
        return self.get(f"values.{code}", code)

    def token(self, code):
        """« flow:hero>logos » -> « enchaînement : hero → bande de logos ».
        Un libellé déjà rédigé (ancien scores.json) est renvoyé tel quel."""
        kind, sep, val = code.partition(":")
        if kind == "font" and sep:
            return self.t("tokens.font", v=val)
        if kind == "radius" and sep:
            return self.t("tokens.radius", v=self.get(f"tokens.radius_values.{val}", val))
        if kind == "accent" and sep:
            return self.t("tokens.accent", v=self.get(f"hues.{val}", val))
        if kind == "section" and sep:
            return self.t("tokens.section", v=self.section(val))
        if kind == "flow" and ">" in val:
            a, b = val.split(">", 1)
            return self.t("tokens.flow", a=self.section(a), b=self.section(b))
        return self.get(f"tokens.fixed.{code}", code)

    def issue(self, it):
        """Problème de qualité : {"code": ..., paramètres} -> phrase. Une chaîne (ancien format) passe telle quelle."""
        if isinstance(it, str):
            return it
        p = {k: v for k, v in it.items() if k != "code"}
        if "pct" in p:
            p["pct"] = self.pct(p["pct"], 1)
        if it["code"] == "overflow" and not p.get("sel"):
            p["sel"] = self.t("issues.unknown_element")
        return self.t(f"issues.{it['code']}", **p)


if __name__ == "__main__":
    tr = Tr(peek_lang(), warn=True)
    print(json.dumps({"lang": tr.lang, "available": available()}, ensure_ascii=False))
