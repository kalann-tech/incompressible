# Benchmark corpus (December 2026)

**English** · [Français](corpus.fr.md)

33 home pages (our landing page, group `target`, and 32 templates, group `template`), rendered locally in Chrome
(each framework's development server, or static files), on 18/12/2026.
All requests outside localhost were blocked during the measurement (see "Limitations" in the README).

| Page | Repository | Commit | Licence | How it was run |
|---|---|---|---|---|
| realize-me-landing | [kalann-tech/realize-me-landing](https://github.com/kalann-tech/realize-me-landing) | a5bc683 | Kalann project | `next dev`, dummy Supabase variables |
| shadcn-next-template | [shadcn-ui/next-template](https://github.com/shadcn-ui/next-template) | d117bd0 | MIT (README) | `next dev` |
| shadcn-taxonomy | [shadcn-ui/taxonomy](https://github.com/shadcn-ui/taxonomy) | 298a885 | MIT | `next dev`, dummy `.env.local`, `npm install --ignore-scripts` |
| vercel-saas-starter | [nextjs/saas-starter](https://github.com/nextjs/saas-starter) | 6e33e58 | MIT | `next dev`, dummy database |
| vercel-blog-starter | [vercel/next.js](https://github.com/vercel/next.js) `examples/blog-starter` | f931961 | MIT | `next dev` |
| vercel-create-next-app | [vercel/next.js](https://github.com/vercel/next.js) `packages/create-next-app/templates/app-tw/ts` | f931961 | MIT | `next dev` (create-next-app default page) |
| cruip-landing | [cruip/tailwind-landing-page-template](https://github.com/cruip/tailwind-landing-page-template) | 909e38e | GPL-3.0 (README) | `next dev` |
| cruip-open-react | [cruip/open-react-template](https://github.com/cruip/open-react-template) | 9da3676 | GPL-3.0 (README) | `next dev` |
| ixartz-landing | [ixartz/Next-JS-Landing-Page-Starter-Template](https://github.com/ixartz/Next-JS-Landing-Page-Starter-Template) | cd6694e | MIT | `next dev` |
| startbootstrap | [StartBootstrap/startbootstrap-landing-page](https://github.com/StartBootstrap/startbootstrap-landing-page) | 247a46a | MIT | `dist/` served by `python -m http.server` |
| startbootstrap-agency | [StartBootstrap/startbootstrap-agency](https://github.com/StartBootstrap/startbootstrap-agency) | b2d5d5c | MIT | static `dist/` |
| startbootstrap-business-frontpage | [StartBootstrap/startbootstrap-business-frontpage](https://github.com/StartBootstrap/startbootstrap-business-frontpage) | b330ff6 | MIT | static `dist/` |
| startbootstrap-creative | [StartBootstrap/startbootstrap-creative](https://github.com/StartBootstrap/startbootstrap-creative) | b1762d8 | MIT | static `dist/` |
| startbootstrap-freelancer | [StartBootstrap/startbootstrap-freelancer](https://github.com/StartBootstrap/startbootstrap-freelancer) | 5bc65b4 | MIT | static `dist/` |
| startbootstrap-grayscale | [StartBootstrap/startbootstrap-grayscale](https://github.com/StartBootstrap/startbootstrap-grayscale) | d974402 | MIT | static `dist/` |
| startbootstrap-modern-business | [StartBootstrap/startbootstrap-modern-business](https://github.com/StartBootstrap/startbootstrap-modern-business) | 7d29710 | MIT | static `dist/` |
| startbootstrap-new-age | [StartBootstrap/startbootstrap-new-age](https://github.com/StartBootstrap/startbootstrap-new-age) | 5f61977 | MIT | static `dist/` |
| startbootstrap-resume | [StartBootstrap/startbootstrap-resume](https://github.com/StartBootstrap/startbootstrap-resume) | c6fbe5e | MIT | static `dist/` |
| startbootstrap-small-business | [StartBootstrap/startbootstrap-small-business](https://github.com/StartBootstrap/startbootstrap-small-business) | 9c5ef57 | MIT | static `dist/` |
| tailgrids-play | [TailGrids/play-tailwind](https://github.com/TailGrids/play-tailwind) | 05f872b | MIT | static, Tailwind CSS compiled locally |
| flowbite-landwind | [themesberg/landwind](https://github.com/themesberg/landwind) | f8be851 | MIT | static, Tailwind CSS compiled locally |
| nextjstemplates-startup | [NextJSTemplates/startup-nextjs](https://github.com/NextJSTemplates/startup-nextjs) | 857b08b | MIT | `next dev` |
| nextjstemplates-play | [NextJSTemplates/play-nextjs](https://github.com/NextJSTemplates/play-nextjs) | f0a5c55 | MIT | `next dev`, dummy variables |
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

Not kept: AstroWind and the Nextra documentation template (the development server wouldn't start without network access).

The captures and measurements are used for comparison only; each template remains the property of its authors,
under its own licence.

## Files

- `scores.json`: full output of `originality.py` (similarity matrices per layer, atypicality, neighbours, surprisal, quality),
  in neutral codes (schema 2): it renders in any language with `report.py --lang`.
- `grids/*.json`: AI rubric v1.0 filled in for each page, with evidence (written in French).
- `history.jsonl`: audit history of realize-me-landing.
- `img/`: report and benchmark images.

## Reproduce

```bash
# 1. probe each page (once the local server is running)
python skills/design-originality-kolmogorov/scripts/probe.py http://127.0.0.1:3000/ --name my-page --out runs/my-page
# 2. maths
python skills/design-originality-kolmogorov/scripts/originality.py runs --out runs/scores.json
# 3. AI rubric (filled in by hand or by Claude)
python skills/design-originality-kolmogorov/scripts/grid.py template my-page --lang en > grids/my-page.json
# 4. HTML / PDF / PNG reports
python skills/design-originality-kolmogorov/scripts/report.py runs/scores.json --grids grids --out report --target my-page --lang en
```
