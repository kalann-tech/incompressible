#!/usr/bin/env python3
"""
grid.py — Étape 3 : la grille IA fixe (versionnée).

  python grid.py template NOM            -> écrit un gabarit vide à remplir (JSON)
  python grid.py score FICHIER.json      -> vérifie le remplissage et calcule G

G = 100 × (1 − Σ wᵢ·vᵢ / Σ wᵢ)   avec v = 1 (présent), 0.5 (incertain), 0 (absent)
"""
import json, sys
from pathlib import Path

RUBRIC = json.loads((Path(__file__).resolve().parent.parent / "references" / "rubric.json").read_text())


def template(name):
    return {"rubric_version": RUBRIC["version"], "page": name,
            "answers": {it["id"]: {"value": "", "evidence": ""} for it in RUBRIC["items"]},
            "distinctive": []}


def score(grid):
    errs = []
    if grid.get("rubric_version") != RUBRIC["version"]:
        errs.append(f"version de grille {grid.get('rubric_version')} ≠ {RUBRIC['version']}")
    tot = acc = 0.0
    rows = []
    for it in RUBRIC["items"]:
        a = grid["answers"].get(it["id"], {})
        v = a.get("value", "")
        if v not in RUBRIC["scale"]:
            errs.append(f"{it['id']} : valeur « {v} » invalide")
            continue
        if v == "présent" and len(a.get("evidence", "").strip()) < 8:
            errs.append(f"{it['id']} : « présent » sans preuve")
        tot += it["w"]
        acc += it["w"] * RUBRIC["scale"][v]
        rows.append({**it, "value": v, "evidence": a.get("evidence", "")})
    G = round(100 * (1 - acc / tot), 1) if tot else None
    return {"score": G, "errors": errs, "rows": rows, "distinctive": grid.get("distinctive", []),
            "version": RUBRIC["version"], "present": sum(1 for r in rows if r["value"] == "présent"),
            "uncertain": sum(1 for r in rows if r["value"] == "incertain"), "total": len(RUBRIC["items"])}


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "template":
        print(json.dumps(template(sys.argv[2]), ensure_ascii=False, indent=1))
    elif len(sys.argv) >= 3 and sys.argv[1] == "score":
        r = score(json.loads(Path(sys.argv[2]).read_text()))
        print(json.dumps({k: r[k] for k in ("score", "errors", "present", "uncertain", "total")}, ensure_ascii=False))
        sys.exit(1 if r["errors"] else 0)
    else:
        print(__doc__)
