#!/usr/bin/env python3
"""
grid.py — Étape 3 : la grille IA fixe (versionnée).

  python grid.py template NOM [--lang fr]     -> écrit un gabarit vide à remplir (JSON)
  python grid.py score FICHIER.json [--lang fr] -> vérifie le remplissage et calcule G

G = 100 × (1 − Σ wᵢ·vᵢ / Σ wᵢ)   avec v = 1 (present), 0.5 (uncertain), 0 (absent)

Les réponses sont des codes neutres (present / uncertain / absent), quelle que soit la langue.
Le texte des questions vient de references/i18n/<langue>.json.
"""
import json, sys
from pathlib import Path

import i18n

RUBRIC = json.loads((Path(__file__).resolve().parent.parent / "references" / "rubric.json").read_text(encoding="utf-8"))


def _aliases():
    """Libellés acceptés pour chaque réponse : le code neutre, et sa traduction dans chaque langue
    (une grille remplie avec « présent » ou « incertain » reste donc valide)."""
    al = {k: k for k in RUBRIC["scale"]}
    for p in sorted(i18n.I18N_DIR.glob("*.json")):
        for code, label in json.loads(p.read_text(encoding="utf-8")).get("values", {}).items():
            if code in RUBRIC["scale"]:
                al.setdefault(label.strip().casefold(), code)
    return al


ALIASES = _aliases()


def norm_value(v):
    return ALIASES.get(str(v).strip().casefold())


def template(name, tr=None):
    tr = tr or i18n.Tr()
    return {"rubric_version": RUBRIC["version"], "page": name,
            "values": list(RUBRIC["scale"]), "rules": tr.get("rubric.rules"),
            "answers": {it["id"]: {"q": tr.t(f"rubric.items.{it['id']}"), "value": "", "evidence": ""} for it in RUBRIC["items"]},
            "distinctive_help": tr.t("rubric.distinctive"), "distinctive": []}


def score(grid, tr=None):
    tr = tr or i18n.Tr()
    errs = []
    if grid.get("rubric_version") != RUBRIC["version"]:
        errs.append(tr.t("grid.err_version", got=grid.get("rubric_version"), want=RUBRIC["version"]))
    tot = acc = 0.0
    rows = []
    for it in RUBRIC["items"]:
        a = grid["answers"].get(it["id"], {})
        v = norm_value(a.get("value", ""))
        if v is None:
            errs.append(tr.t("grid.err_value", id=it["id"], value=a.get("value", "")))
            continue
        if v == "present" and len(a.get("evidence", "").strip()) < 8:
            errs.append(tr.t("grid.err_evidence", id=it["id"]))
        tot += it["w"]
        acc += it["w"] * RUBRIC["scale"][v]
        rows.append({**it, "value": v, "evidence": a.get("evidence", "")})
    G = round(100 * (1 - acc / tot), 1) if tot else None
    return {"score": G, "errors": errs, "rows": rows, "distinctive": grid.get("distinctive", []),
            "version": RUBRIC["version"], "present": sum(1 for r in rows if r["value"] == "present"),
            "uncertain": sum(1 for r in rows if r["value"] == "uncertain"), "total": len(RUBRIC["items"])}


if __name__ == "__main__":
    tr = i18n.Tr(i18n.peek_lang())
    args, skip = [], False
    for a in sys.argv[1:]:
        if skip:
            skip = False
        elif a == "--lang":
            skip = True
        elif not a.startswith("--lang="):
            args.append(a)
    if len(args) >= 2 and args[0] == "template":
        print(json.dumps(template(args[1], tr), ensure_ascii=False, indent=1))
    elif len(args) >= 2 and args[0] == "score":
        r = score(json.loads(Path(args[1]).read_text(encoding="utf-8")), tr)
        print(json.dumps({k: r[k] for k in ("score", "errors", "present", "uncertain", "total")}, ensure_ascii=False))
        sys.exit(1 if r["errors"] else 0)
    else:
        print(tr.t("cli.grid_usage"))
