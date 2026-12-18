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

## État (18/12/2026)

Les 60 pages en ligne ont été capturées le 18/12/2026 puis mesurées hors ligne. Cinq pages SaaS (Notion, Airtable,
Superhuman, 1Password, PayFit) ont été recapturées avec un script de refus des cookies plus robuste.

Onze captures de sites primés restent dans `manifest.json` mais sont écartées du benchmark (`"usable": false`). La règle
est mécanique : une capture est écartée quand elle s'est arrêtée sur un écran d'intro ou de chargement (noté à la
capture), ou quand moins de 10 % de la capture pleine page est peinte (champ `painted`), ce qui arrive quand le contenu
n'est dessiné que par des animations liées au défilement.

| Page | Raison | Peint |
|---|---|---:|
| award-quynh-cao, award-merci-michel, award-yogi-suria, award-griflan-labs, award-continuance, award-arc-marumo | Écran d'intro / de chargement | 0,02 – 0,84 |
| award-monument, award-premotio, award-monet-100, award-walton-opportunity, award-pragen-hatlen | Défilement animé, presque vide | 0,05 – 0,09 |

Ce que ça dit de la méthode : une capture statique ne voit pas les sites construits comme une expérience de
défilement. Les sites primés y sont les plus exposés, d'où un groupe `award` plus petit que prévu (9 pages
exploitables). Les pages dont le document tient en un seul écran (conteneur de défilement interne : PostHog, PDA,
Garcy, Yehor Herasymenko) restent dans la matrice ; celles qui ont moins de 3 sections n'ont pas de score final, comme
pour tout audit.
