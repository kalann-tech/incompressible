# Capture des 60 pages en ligne (corpus 100)

[English](CAPTURE.md) · **Français**

Le corpus de 100 pages mélange trois groupes :

| Groupe | Pages | Mesure |
|---|---:|---|
| `template` | 40 | Templates open source lancés en local (voir `../corpus.fr.md`) |
| `saas` | 40 | Pages d'accueil réelles, capturées en `.mhtml` |
| `award` | 20 | Sites récompensés (Awwwards « Site of the Day »), capturés en `.mhtml` |

Les pages en ligne sont capturées une fois avec `snapshot.py` sur une machine qui a accès au web,
puis mesurées hors ligne par `probe.py`. Les fichiers `.mhtml` restent privés (copies de sites de tiers) :
seul `manifest.json` (url, date, taille, sha256) est publié.

## 1. Compléter la liste

`urls-live.csv` contient déjà les 40 pages SaaS. Ajouter à la fin 20 lignes `award` :

- ouvrir https://www.awwwards.com/websites/sites_of_the_day/ ;
- prendre les 20 « Site of the Day » les plus récents dont l'adresse du site est encore en ligne ;
- une ligne par site : `award-<nom-court>,award,<url du site lui-même>` (pas la page Awwwards).

## 2. Capturer

```bash
pip install playwright numpy pillow
python -m playwright install chromium          # si aucun Chrome n'est installé
cd skills/design-originality-kolmogorov/scripts
python snapshot.py ../../../benchmarks/corpus-100/urls-live.csv --out ~/incompressible-snapshots --timeout 60
```

- Relancer avec `--skip-done` pour ne refaire que les échecs.
- Si une page SaaS échoue deux fois (blocage anti-robot, page vide), la remplacer par un remplaçant commenté dans le CSV.
- Vérifier quelques aperçus `.png` : la page doit être visible, sans bannière de cookies.

## 3. Mesurer

```bash
python probe.py --manifest ~/incompressible-snapshots/manifest.json --out ~/incompressible-runs
```

Puis renvoyer le dossier `~/incompressible-runs` (ou les `.mhtml` + `manifest.json`) pour le calcul du benchmark complet.
