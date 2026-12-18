# Incompressible

**English** · [Français](README.fr.md)

**An original design doesn't compress.**

Incompressible is a skill for Claude (Claude Code, claude.ai, and any agent that works with `npx skills`) that measures
how original a web page is with reproducible mathematics instead of a gut feeling.
The skill is called `design-originality-kolmogorov`, after the algorithm at the heart of the computation:
Kolmogorov complexity, approximated by compression.

It answers a simple question: **does your landing page look like a template?** And it backs the answer with numbers,
screenshots and explained formulas.

![Audit report for realize-me-landing](benchmarks/img/rapport-realize-me.png)

## What the skill does

| Step | Measure | Nature |
|---|---|---|
| 1. Quality | Real rendering in Chrome at 375, 768, 1280 and 1920 px: horizontal overflow, meta viewport, JS errors, broken images, touch targets, small text, WCAG contrast | Deterministic, blocking |
| 2. Maths | Similarity to every page of a corpus on 4 layers (structure, style, visual, text), then atypicality, nearest neighbour, Vendi score, surprisal, compression | Deterministic, relative to the corpus |
| 3. AI rubric | 19 yes / no / uncertain questions, versioned, evidence required | Framed judgement |
| 4. Final score | Average of the maths score and the rubric, computed only if step 1 passes | — |
| 5. History | One JSON line per audit, to follow a site from version to version | — |

Output: a formatted HTML report, exported to PDF and PNG, plus a benchmark of the whole corpus.

Why two halves: the maths are stable but blind to meaning; a language model is finer but varies from one run to the
next. Both are kept side by side, and a site that breaks on mobile gets no score.

## Installation

**With `npx skills` (Claude Code, Cursor, Codex and other compatible agents)**

```bash
npx skills add kalann-tech/incompressible --skill design-originality-kolmogorov
```

**As a Claude Code plugin**

```bash
claude plugin marketplace add kalann-tech/incompressible
claude plugin install incompressible@kalann
```

**On claude.ai**: download [`dist/design-originality-kolmogorov.skill`](dist/design-originality-kolmogorov.skill)
and add it to your account's skills.

**Requirements**: Python 3 with `playwright`, `numpy` and `Pillow`, and a Chrome or Chromium.

```bash
pip install playwright numpy pillow
python -m playwright install chromium   # if no Chrome is installed
```

## Usage

In Claude, just ask:

> Does my landing page look like a template? Compare it with the shadcn and Vercel templates.

The skill starts the page locally, probes it, computes the scores, fills in the rubric and produces the report,
in the language of the conversation.
The commands are detailed in [`benchmarks/corpus.md`](benchmarks/corpus.md#reproduce) and in
[`SKILL.md`](skills/design-originality-kolmogorov/SKILL.md).

**Comparing with live sites** (competitors, real landing pages): capture them once as `.mhtml`, a single file that
holds the page with its fonts and images, then measure them offline. The measurement stays the same even if the site
changes later.

```bash
python scripts/snapshot.py urls.csv --out snapshots/        # urls.csv: name,group,url
python scripts/probe.py --manifest snapshots/manifest.json --out runs/
```

The `.mhtml` files are copies of third-party sites: keep them private and publish only `manifest.json`
(address, date, sha256 fingerprint).

## Languages

Reports, the rubric and messages follow the user's language: `--lang en`, `--lang fr`, or else
`ORIGINALITY_LANG`, then the system language, then English.

```bash
python skills/design-originality-kolmogorov/scripts/report.py benchmarks/scores.json --grids benchmarks/grids --out report --lang en
```

- Scores don't depend on the language: `scores.json`, the rubrics and the history only hold neutral codes
  (`section:hero`, `present`…), translated at render time. This repository's benchmark renders as is in English.
- Adding a language is one file: copy [`references/i18n/en.json`](skills/design-originality-kolmogorov/references/i18n/en.json)
  to `<code>.json` and translate the values. A missing key falls back to English.
- `probe.py --locale` is something else: the browser language during the measurement (default `fr-FR`), to keep
  identical across the whole corpus.

## Benchmark 1 — 82 pages, three groups

Corpus measured on 18/12/2026:

| Group | Pages | What |
|---|---:|---|
| `template` | 32 | Open-source templates run locally from their source (Start Bootstrap, shadcn, Vercel, Cruip, TailGrids, NextJSTemplates, Flowbite, Magic UI, Astro, Nuxt UI, Docusaurus, Vite, Gatsby, ixartz) |
| `saas` | 40 | Real home pages of SaaS products (Stripe, Linear, Vercel, Notion, Figma, Qonto, Alan, Mistral…), captured as `.mhtml` |
| `award` | 9 | Awwwards "Site of the Day" winners, captured as `.mhtml` |
| `target` | 1 | Our landing page, `realize-me-landing` |

20 award sites were captured; 11 are left out because the capture shows only an intro screen or a blank scroll
animation (rule and list: [`benchmarks/corpus-100/CAPTURE.md`](benchmarks/corpus-100/CAPTURE.md#status-18122026)).
Template commits and licences: [`benchmarks/corpus.md`](benchmarks/corpus.md).

![Known-groups validation](benchmarks/img/groupes.png)

**What the numbers show**

- **The maths recognise award-winning sites without being told.** An award-winning site gets a higher maths score
  than a template in **92%** of pairs (AUC 0.92), and than a SaaS page in 93%. With the AI rubric, the final score
  separates them almost perfectly (AUC 0.99).
- **Big SaaS sites look as alike as templates.** Templates and SaaS pages have the same average maths score
  (48.1 vs 48.0, AUC 0.50), and SaaS pages are even slightly *less* atypical (70.4 vs 72.8): the same layout (hero +
  product window + logo strip + bento), the same grey logos, the same dark sections. Only the AI rubric tells them
  apart (79 vs 66): SaaS sites avoid the visible clichés (lorem ipsum, "Get started", icon cards) while sharing the
  same structure.
- **The computation finds copies on its own.** The closest pair is still at **90%**: TailGrids "Play" and
  NextJSTemplates "Play", the same design ported to two stacks. Among real companies, the closest pair is
  **Dub ↔ Supabase (55%)**, then Dub ↔ Mintlify (49%).
- **82 pages, 36.7 designs.** The Vendi score is 36.67: more than half of the corpus is redundant. Style repeats the
  most (18.8 effective designs), then structure (23.0); text the least (70.2).
- **Our landing page, honestly.** Against 32 templates it ranked 5th (T 60.7). Against the whole corpus it falls to
  T **53.4** (17th of 82 on atypicality, 27th on the maths score) and a final score of **57**, 58th of 76 scored
  pages: original among templates, ordinary among real products. Nearest neighbour: cruip-landing (36%), close on
  style (64%) but not on structure (35%).

![Similarity between the 82 pages](benchmarks/img/similarite.png)

<details>
<summary>Full ranking (82 pages)</summary>

| Page | Group | Quality | Atypicality | Maths (T) | AI rubric | Final | Nearest neighbour |
|---|---|---:|---:|---:|---:|---:|---|
| award-daddy-yankee | award | 67* | 78.1 | 69.3 | 100 | **85** | mistral (32%) |
| award-garcy-studio | award | 93* | 79.5 | 72.7 | 94 | **83** | award-pda-architecture (39%) |
| award-fine-acts | award | 78* | 78.4 | 65.3 | 96 | **81** | award-pda-architecture (34%) |
| award-casa-momo | award | 74* | 75.4 | 58.4 | 100 | **79** | railway (37%) |
| award-pda-architecture | award | 74* | 73.9 | 61.5 | 96 | **79** | award-garcy-studio (39%) |
| award-chande-bootcamp | award | 16* | 72.3 | 56.8 | 100 | **78** | neon (41%) |
| startbootstrap-resume | template | 94 | 76.7 | 67.6 | 88 | **78** | astro-starlog (37%) |
| cursor | saas | 68* | 75.6 | 68.1 | 86 | **77** | zapier (40%) |
| award-ethiack | award | 80* | 75.3 | 64.3 | 88 | **76** | framer (41%) |
| zapier | saas | 60* | 72.4 | 59.7 | 92 | **76** | supabase (40%) |
| award-content-architecture | award | 83* | 71.4 | 51.7 | 96 | **74** | framer (42%) |
| magicui-portfolio | template | 75 | 75.6 | 58.0 | 88 | **73** | supabase (34%) |
| startbootstrap-freelancer | template | 83 | 75.0 | 57.8 | 88 | **73** | startbootstrap-creative (37%) |
| resend | saas | 25* | 73.3 | 60.0 | 84 | **72** | framer (43%) |
| framer | saas | 55* | 71.2 | 51.8 | 92 | **72** | neon (45%) |
| mistral | saas | 74* | 74.2 | 49.1 | 94 | **72** | ixartz-landing (39%) |
| raycast | saas | 50* | 72.0 | 53.8 | 88 | **71** | railway (44%) |
| intercom | saas | 77* | 69.9 | 53.7 | 88 | **71** | dub (44%) |
| payfit | saas | 63* | 70.8 | 52.4 | 88 | **70** | qonto (43%) |
| vercel | saas | 86* | 71.3 | 51.3 | 88 | **70** | sentry (37%) |
| linear | saas | 65* | 70.7 | 51.2 | 86 | **69** | miro (39%) |
| pennylane | saas | 68* | 72.4 | 49.2 | 88 | **69** | qonto (39%) |
| webflow | saas | 71* | 69.9 | 47.0 | 90 | **68** | notion (46%) |
| vite-react | template | 99 | 75.9 | 56.2 | 80 | **68** | astro-paper (39%) |
| retool | saas | 62* | 72.1 | 55.3 | 80 | **68** | framer (42%) |
| brevo | saas | 74* | 71.6 | 51.4 | 84 | **68** | qonto (41%) |
| astro-paper | template | 100 | 71.1 | 37.3 | 98 | **68** | shadcn-taxonomy (44%) |
| stripe | saas | 54* | 70.2 | 47.2 | 88 | **68** | mintlify (42%) |
| startbootstrap-grayscale | template | 86 | 70.5 | 44.0 | 90 | **67** | startbootstrap-new-age (48%) |
| neon | saas | 90* | 69.0 | 41.7 | 92 | **67** | railway (47%) |
| clerk | saas | 51* | 71.6 | 56.7 | 76 | **66** | attio (41%) |
| qonto | saas | 64* | 67.3 | 36.6 | 96 | **66** | figma (46%) |
| startbootstrap-creative | template | 90 | 71.6 | 54.1 | 78 | **66** | startbootstrap-business-frontpage (46%) |
| figma | saas | 70* | 68.9 | 41.9 | 90 | **66** | qonto (46%) |
| miro | saas | 35* | 70.0 | 51.4 | 80 | **66** | qonto (43%) |
| docusaurus-classic | template | 100 | 75.3 | 51.3 | 80 | **66** | startbootstrap-small-business (48%) |
| sentry | saas | 85* | 68.3 | 37.7 | 92 | **65** | clickup (42%) |
| alan | saas | 70* | 70.5 | 44.8 | 82 | **63** | mintlify (40%) |
| vercel-saas-starter | template | 91 | 74.9 | 53.7 | 72 | **63** | shadcn-taxonomy (40%) |
| astro-landing-page | template | 90 | 69.6 | 44.6 | 80 | **62** | startbootstrap-business-frontpage (41%) |
| cal-com | saas | 75* | 68.3 | 47.7 | 76 | **62** | attio (45%) |
| 1password | saas | 85* | 69.5 | 38.5 | 84 | **61** | figma (42%) |
| loom | saas | 50* | 68.5 | 51.5 | 70 | **61** | figma (43%) |
| astro-starlog | template | 88 | 72.9 | 49.4 | 72 | **61** | astro-paper (38%) |
| pitch | saas | 63* | 71.7 | 47.3 | 74 | **61** | airtable (42%) |
| startbootstrap-agency | template | 94 | 69.7 | 52.6 | 68 | **60** | startbootstrap-business-frontpage (45%) |
| tailscale | saas | 96* | 69.6 | 41.9 | 78 | **60** | mintlify (45%) |
| vercel-blog-starter | template | 100 | 70.2 | 35.6 | 84 | **60** | startbootstrap-new-age (40%) |
| mintlify | saas | 20* | 67.0 | 35.5 | 84 | **60** | dub (49%) |
| startbootstrap | template | 87 | 72.7 | 51.0 | 68 | **60** | startbootstrap-business-frontpage (46%) |
| calendly | saas | 84* | 72.7 | 58.7 | 60 | **59** | superhuman (39%) |
| notion | saas | 59* | 68.4 | 40.3 | 78 | **59** | webflow (46%) |
| ixartz-landing | template | 70 | 74.7 | 49.8 | 68 | **59** | flowbite-landwind (45%) |
| nuxt-ui-landing | template | 88 | 74.1 | 55.1 | 62 | **58** | railway (40%) |
| railway | saas | 55* | 70.8 | 40.3 | 76 | **58** | neon (47%) |
| attio | saas | 76* | 66.9 | 37.3 | 78 | **58** | supabase (47%) |
| startbootstrap-new-age | template | 95 | 70.2 | 44.9 | 70 | **58** | startbootstrap-grayscale (48%) |
| **realize-me-landing** | target | 100 | 74.9 | 53.4 | 60 | **57** | cruip-landing (36%) |
| supabase | saas | 64* | 67.8 | 39.4 | 68 | **54** | dub (55%) |
| superhuman | saas | 85* | 70.0 | 46.8 | 60 | **53** | sentry (41%) |
| astro-portfolio | template | 91 | 70.8 | 42.4 | 64 | **53** | nuxt-ui-saas (40%) |
| shadcn-taxonomy | template | 100 | 71.2 | 35.2 | 70 | **53** | astro-paper (44%) |
| clickup | saas | 50* | 67.6 | 47.0 | 58 | **52** | supabase (44%) |
| render | saas | 75* | 68.7 | 43.2 | 56 | **50** | mintlify (46%) |
| dub | saas | 75* | 67.6 | 43.1 | 56 | **50** | supabase (55%) |
| airtable | saas | 84* | 69.8 | 40.3 | 58 | **49** | notion (44%) |
| startbootstrap-modern-business | template | 99 | 69.6 | 38.1 | 60 | **49** | startbootstrap-business-frontpage (65%) |
| flowbite-landwind | template | 85 | 69.2 | 43.3 | 50 | **47** | plausible (47%) |
| plausible | saas | 85* | 71.1 | 43.3 | 44 | **44** | flowbite-landwind (47%) |
| startbootstrap-business-frontpage | template | 100 | 69.5 | 41.5 | 40 | **41** | startbootstrap-modern-business (65%) |
| nuxt-ui-saas | template | 85 | 69.9 | 35.7 | 40 | **38** | cal-com (42%) |
| nextjstemplates-startup | template | 80 | 73.0 | 50.8 | 24 | **37** | tailgrids-play (44%) |
| cruip-landing | template | 85 | 71.9 | 38.8 | 32 | **35** | cruip-open-react (50%) |
| cruip-open-react | template | 85 | 70.7 | 38.3 | 30 | **34** | cruip-landing (50%) |
| nextjstemplates-play | template | 75 | 68.8 | 44.1 | 20 | **32** | tailgrids-play (90%) |
| tailgrids-play | template | 80 | 68.4 | 41.7 | 20 | **31** | nextjstemplates-play (90%) |
| award-yehor-herasymenko | award | 96* | 84.3 | 87.8 | 96 | — | award-garcy-studio (23%) |
| gatsby-default | template | 94 | 83.2 | 69.7 | 80 | — | astro-paper (34%) |
| posthog | saas | 63* | 75.9 | 66.2 | 82 | — | vercel-create-next-app (34%) |
| vercel-create-next-app | template | 95 | 79.1 | 56.6 | 88 | — | posthog (34%) |
| shadcn-next-template | template | 100 | 79.3 | 52.2 | 84 | — | shadcn-taxonomy (41%) |
| startbootstrap-small-business | template | 100 | 73.8 | 47.3 | 84 | — | startbootstrap-modern-business (48%) |

Final score: average of the maths score (T) and the AI rubric, only when the quality check passes and the page has at
least 3 sections. `*`: `.mhtml` capture, quality shown for information only (scripts don't run, the layout is frozen
at capture time and only images loaded at that moment are in the file). T-score: 50 = corpus average.

</details>

![Actual diversity of the corpus](benchmarks/img/diversite.png)

## Benchmark 2 — reliability of the skill

| Test | Result |
|---|---|
| Two maths runs on the same captures | Byte-identical on 82 pages (`scores.json` compared with `cmp`) |
| WCAG contrast | Background read twice (DOM and screenshot pixels) to avoid false alarms; real failures found on ixartz (grey #718096 on white, 4.02:1) and Start Bootstrap (blue #0d6efd, 4.39:1) |
| `.mhtml` capture of a page, then offline measurement | Same segmentation as the page served live (Start Bootstrap: 7 sections and 30 text blocks in both cases) |
| Known-groups validation (templates < SaaS < award) | Award > template: AUC 0.92 (maths), 0.99 (final). SaaS ≈ template on maths (AUC 0.50). Spearman with the expected order: 0.27 (maths), 0.52 (final) |
| Stability of the AI rubric between two runs | To be measured: target, less than 5 points apart on the same commit |
| Correlation with a human ranking | To be measured: Spearman correlation on 20 to 30 pages ranked by 2 or 3 people |

The AI rubric of this benchmark was filled in by Claude, page by page from the screenshots and without looking at
the maths scores, but knowing each page's group: the rubric's AUC is therefore less telling than the maths AUC, which
is blind. The last two rows are the next step; until they are done, the score is an indicator, not a verdict.

## Benchmark 3 — what already exists

Based on their public pages (December 2026). "?": the page doesn't say.

| Capability | [audit-ai-design-slop](https://github.com/MengTo/Skills) | unslop-ui | [design-auditor](https://github.com/borghei/Claude-Skills) | [responsiveness-check](https://github.com/jezweb/claude-skills) | Incompressible |
|---|---|---|---|---|---|
| Checks responsive rendering | yes | no | ? | yes | yes |
| Gives a numeric score | refuses | formula not published | A to F, formula not published | no | yes, formulas published |
| Detects known generic patterns | yes | yes | yes | no | yes (rubric) |
| Compares with a corpus using statistics | no | no | ? | no | yes |
| Adapts when trends change | ? | no mechanism described | ? | no | yes (change the corpus) |
| Audit history | no | no | tracking against a previous audit | no | yes |

Incompressible borrows what each does best: the tested widths of responsiveness-check, the contrast check and separate
scores of design-auditor, the mandatory evidence of audit-ai-design-slop, and the pattern list of unslop-ui. What it
adds: statistical comparison with a corpus and public formulas.

## The method, plainly

**Similarity between two pages**: compare the floor plan, the decoration, the photo and the text of two pages.
Structure weighs the most, because a simple colour change doesn't make a new design.

$$S(x,y) = 0.35\,S_\text{structure} + 0.30\,S_\text{style} + 0.15\,S_\text{visual} + 0.20\,S_\text{text}$$

**Atypicality**: the average distance between your page and all the others. If it is 40% similar to the others, it scores 60.

$$A(x) = 100 \times \Big(1 - \frac{1}{n-1}\sum_{y \neq x} S(x,y)\Big)$$

**Compression (Kolmogorov)**: the Kolmogorov complexity of an object is the size of the smallest program that
produces it. It is uncomputable, but a compressor approximates it. If zipping A and B together costs almost nothing
more than A alone, B repeats A.

$$\mathrm{NCD}(x,y) = \frac{C(xy) - \min(C(x), C(y))}{\max(C(x), C(y))} \qquad N(x \mid K) = \frac{C(Kx) - C(K)}{C(x)}$$

**Vendi score**: the number of truly different designs in the corpus. Ten copies count as 1, ten pages that are all
different count as 10.

$$\mathrm{VS} = \exp\Big(-\sum_i \lambda_i \log \lambda_i\Big), \quad \lambda_i \text{ eigenvalues of } K/n$$

**Surprisal (Shannon)**: a choice everyone shares (same font, centred hero) is no surprise and is worth almost
0 bits; a choice nobody made is worth the maximum.

$$I(t) = -\log_2 p(t), \qquad p(t) = \frac{k+1}{n-1+2}$$

**Maths score**: an exam-style grade, where 50 is the group average and 60 is one standard deviation above.

$$T = 50 + 10\,\frac{r-\mu}{\sigma}, \qquad r = 0.7\,\frac{A}{100} + 0.3\,\frac{\bar I}{I_\text{max}}$$

**AI rubric and final score**

$$G = 100\Big(1 - \frac{\sum w_i v_i}{\sum w_i}\Big), \qquad O = \frac{T+G}{2} \text{ if the quality check passes}$$

All the formulas, with their details, are in
[`references/method.md`](skills/design-originality-kolmogorov/references/method.md).

## Limitations

- The score depends on the corpus. With fewer than about ten pages, the standard deviations are fragile.
- While measuring a local page, external resources (Google Fonts, CDNs) are blocked so that the result is
  reproducible: the displayed font may be the fallback, but the font declared in the code is the one being compared.
  `.mhtml` captures don't have this problem: they contain the real fonts.
- In an `.mhtml` file, the page's scripts don't run: the quality check is shown for information only and doesn't
  block the final score (layout frozen at capture time, images limited to those loaded during the capture).
- A static capture doesn't see sites built as a scroll experience (intro screen, content drawn by scroll
  animations): 11 of the 20 award-winning sites had to be left out.
- The benchmark projects ran in dev mode, with dummy environment variables.
- The layer weights are not yet validated against human judgement (see Benchmark 2).

## References

- *One Tool, One Taste? How Vibe Coding Trades Collective Diversity for Individual Creativity*, arXiv:2609.38183 — atypicality and Vendi score on 73 sites.
- *Design Creativity Bench: Measuring creativity in LLM-Generated UI*, arXiv:2610.11539 — structure measured separately from style, maths + LLM-judge hybrid.
- D. Friedman, A. B. Dieng, *The Vendi Score: A Diversity Evaluation Metric for Machine Learning*, 2022.
- R. Cilibrasi, P. Vitányi, *Clustering by Compression*, IEEE Transactions on Information Theory, 2005.
- C. E. Shannon, *A Mathematical Theory of Communication*, 1948.
- W3C, *Web Content Accessibility Guidelines 2.2*, success criteria 1.4.3 and 2.5.8.

## Repository layout

```
.claude-plugin/          plugin.json, marketplace.json, icon
skills/
  design-originality-kolmogorov/
    SKILL.md
    scripts/             snapshot.py, probe.py, originality.py, grid.py, report.py, i18n.py
    references/          method.md (+ method.fr.md), rubric.json, cliches.txt
      i18n/              en.json, fr.json (report text, one file per language)
benchmarks/              corpus, scores, rubrics, history, images
```

Documentation is in English, with a French copy next to each file (`*.fr.md`).

## Licence

MIT — see [LICENSE](LICENSE). A [Kalann](https://github.com/kalann-tech) project.
