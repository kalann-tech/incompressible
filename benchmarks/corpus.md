# Corpus du benchmark (décembre 2026)

10 pages d'accueil, rendues en local dans Chrome (mode dev pour les projets Next.js), le 18/12/2026.
Toutes les requêtes hors localhost étaient bloquées pendant la mesure (voir « Limites » dans le README).

| Page | Dépôt | Commit | Licence | Lancement |
|---|---|---|---|---|
| realize-me-landing | [kalann-tech/realize-me-landing](https://github.com/kalann-tech/realize-me-landing) | a5bc683 | projet Kalann | `next dev`, variables Supabase factices |
| shadcn-next-template | [shadcn-ui/next-template](https://github.com/shadcn-ui/next-template) | d117bd0 | MIT (README) | `next dev` |
| shadcn-taxonomy | [shadcn-ui/taxonomy](https://github.com/shadcn-ui/taxonomy) | 298a885 | MIT | `next dev`, `.env.local` factice, `npm install --ignore-scripts` |
| vercel-saas-starter | [nextjs/saas-starter](https://github.com/nextjs/saas-starter) | 6e33e58 | MIT | `next dev`, base de données factice |
| vercel-blog-starter | [vercel/next.js](https://github.com/vercel/next.js) `examples/blog-starter` | f931961 | MIT | `next dev` |
| vercel-create-next-app | [vercel/next.js](https://github.com/vercel/next.js) `packages/create-next-app/templates/app-tw/ts` | f931961 | MIT | `next dev` (page par défaut de create-next-app) |
| cruip-landing | [cruip/tailwind-landing-page-template](https://github.com/cruip/tailwind-landing-page-template) | 909e38e | GPL-3.0 (README) | `next dev` |
| cruip-open-react | [cruip/open-react-template](https://github.com/cruip/open-react-template) | 9da3676 | GPL-3.0 (README) | `next dev` |
| ixartz-landing | [ixartz/Next-JS-Landing-Page-Starter-Template](https://github.com/ixartz/Next-JS-Landing-Page-Starter-Template) | cd6694e | MIT | `next dev` |
| startbootstrap | [StartBootstrap/startbootstrap-landing-page](https://github.com/StartBootstrap/startbootstrap-landing-page) | 247a46a | MIT | `dist/` servi par `python -m http.server` |

Les captures et mesures servent uniquement à la comparaison ; chaque template reste la propriété de ses auteurs,
sous sa propre licence.

## Fichiers

- `scores.json` : sortie complète de `originality.py` (matrices de similarité par couche, atypicité, voisins, surprisal, qualité),
  en codes neutres (schéma 2) : elle se rend dans n'importe quelle langue avec `report.py --lang`.
- `grids/*.json` : grille IA v1.0 remplie pour chaque page, avec preuves (rédigées en français).
- `history.jsonl` : historique des audits de realize-me-landing.
- `img/` : images du rapport et du benchmark.

## Reproduire

```bash
# 1. sonder chaque page (une fois le serveur local lancé)
python skills/design-originality-kolmogorov/scripts/probe.py http://127.0.0.1:3000/ --name ma-page --out runs/ma-page
# 2. maths
python skills/design-originality-kolmogorov/scripts/originality.py runs --out runs/scores.json
# 3. grille IA (à remplir à la main ou par Claude)
python skills/design-originality-kolmogorov/scripts/grid.py template ma-page --lang fr > grids/ma-page.json
# 4. rapports HTML / PDF / PNG
python skills/design-originality-kolmogorov/scripts/report.py runs/scores.json --grids grids --out rapport --target ma-page --lang fr
```
