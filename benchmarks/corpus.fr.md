# Corpus du benchmark (décembre 2026)

[English](corpus.md) · **Français**

33 pages d'accueil (notre landing, groupe `target`, et 32 templates, groupe `template`), rendues en local dans Chrome
(serveur de développement de chaque framework, ou fichiers statiques), le 18/12/2026.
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
| startbootstrap-agency | [StartBootstrap/startbootstrap-agency](https://github.com/StartBootstrap/startbootstrap-agency) | b2d5d5c | MIT | `dist/` statique |
| startbootstrap-business-frontpage | [StartBootstrap/startbootstrap-business-frontpage](https://github.com/StartBootstrap/startbootstrap-business-frontpage) | b330ff6 | MIT | `dist/` statique |
| startbootstrap-creative | [StartBootstrap/startbootstrap-creative](https://github.com/StartBootstrap/startbootstrap-creative) | b1762d8 | MIT | `dist/` statique |
| startbootstrap-freelancer | [StartBootstrap/startbootstrap-freelancer](https://github.com/StartBootstrap/startbootstrap-freelancer) | 5bc65b4 | MIT | `dist/` statique |
| startbootstrap-grayscale | [StartBootstrap/startbootstrap-grayscale](https://github.com/StartBootstrap/startbootstrap-grayscale) | d974402 | MIT | `dist/` statique |
| startbootstrap-modern-business | [StartBootstrap/startbootstrap-modern-business](https://github.com/StartBootstrap/startbootstrap-modern-business) | 7d29710 | MIT | `dist/` statique |
| startbootstrap-new-age | [StartBootstrap/startbootstrap-new-age](https://github.com/StartBootstrap/startbootstrap-new-age) | 5f61977 | MIT | `dist/` statique |
| startbootstrap-resume | [StartBootstrap/startbootstrap-resume](https://github.com/StartBootstrap/startbootstrap-resume) | c6fbe5e | MIT | `dist/` statique |
| startbootstrap-small-business | [StartBootstrap/startbootstrap-small-business](https://github.com/StartBootstrap/startbootstrap-small-business) | 9c5ef57 | MIT | `dist/` statique |
| tailgrids-play | [TailGrids/play-tailwind](https://github.com/TailGrids/play-tailwind) | 05f872b | MIT | statique, CSS Tailwind compilé localement |
| flowbite-landwind | [themesberg/landwind](https://github.com/themesberg/landwind) | f8be851 | MIT | statique, CSS Tailwind compilé localement |
| nextjstemplates-startup | [NextJSTemplates/startup-nextjs](https://github.com/NextJSTemplates/startup-nextjs) | 857b08b | MIT | `next dev` |
| nextjstemplates-play | [NextJSTemplates/play-nextjs](https://github.com/NextJSTemplates/play-nextjs) | f0a5c55 | MIT | `next dev`, variables factices |
| magicui-portfolio | [magicuidesign/portfolio](https://github.com/magicuidesign/portfolio) | 5ef12e4 | MIT | `next dev` |
| astro-paper | [satnaing/astro-paper](https://github.com/satnaing/astro-paper) | 217c4e3 | MIT | `astro dev` |
| astro-landing-page | [mhyfritz/astro-landing-page](https://github.com/mhyfritz/astro-landing-page) | 987617a | MIT | `astro dev` |
| astro-portfolio | [withastro/astro](https://github.com/withastro/astro) `examples/portfolio` | a2fe33e | MIT | `astro dev` |
| astro-starlog | [withastro/astro](https://github.com/withastro/astro) `examples/starlog` | a2fe33e | MIT | `astro dev` |
| nuxt-ui-landing | [nuxt-ui-templates/landing](https://github.com/nuxt-ui-templates/landing) | f47332b | MIT | `nuxi dev` |
| nuxt-ui-saas | [nuxt-ui-templates/saas](https://github.com/nuxt-ui-templates/saas) | ebe1cd2 | MIT | `nuxi dev` |
| docusaurus-classic | [facebook/docusaurus](https://github.com/facebook/docusaurus) `examples/classic` | 6ad49f5 | MIT | `docusaurus start` |
| vite-react | [vitejs/vite](https://github.com/vitejs/vite) `packages/create-vite/template-react` | e89f649 | MIT | `vite` |
| gatsby-default | [gatsbyjs/gatsby-starter-default](https://github.com/gatsbyjs/gatsby-starter-default) | e75499f | BSD | `gatsby develop` |

Non retenus : AstroWind et le modèle de documentation Nextra (le serveur de développement ne démarrait pas sans accès réseau).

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
