# Incompressible

**English** · [Français](README.fr.md)

**An original design doesn't compress.**

Incompressible is a skill for Claude (Claude Code, claude.ai, and any agent that works with `npx skills`) that measures
how original a web page is with reproducible mathematics instead of a gut feeling.
The skill is called `design-originality-kolmogorov`, after the algorithm at the heart of the computation:
Kolmogorov complexity, approximated by compression.

It answers a simple question: **does your landing page look like a template?** And it backs the answer with numbers,
screenshots and explained formulas.

![Audit report for realize-me-landing (rendered in French)](benchmarks/img/rapport-realize-me.png)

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

## Benchmark 1 — 33 pages head to head

Corpus: our landing page `realize-me-landing` and **32 open-source templates** (Start Bootstrap, shadcn, Vercel, Cruip,
TailGrids, NextJSTemplates, Flowbite, Magic UI, Astro, Nuxt UI, Docusaurus, Vite, Gatsby, ixartz).
Commits and licences: [`benchmarks/corpus.md`](benchmarks/corpus.md). Next phase: 100 pages, with 40 real SaaS
landing pages and 20 award-winning sites captured live (see [`benchmarks/corpus-100/CAPTURE.md`](benchmarks/corpus-100/CAPTURE.md)).

**Our landing page**: maths (T) **60.7**, 5th out of 33; atypicality 74.3; nearest neighbour cruip-landing at 36%;
quality 100; AI rubric 60; **final score 60**.

![Similarity between the 33 pages](benchmarks/img/similarite.png)

**What the numbers show**

- **The computation finds copies on its own.** The closest pair in the corpus is at **90%**: "Play" (TailGrids,
  HTML + Tailwind) and "Play Next.js" (NextJSTemplates), the same design ported to two stacks and published in two
  different repositories. Next come two Start Bootstrap themes (business-frontpage and modern-business, 65%) and the two
  Cruip templates (50%). Nobody told the computation about these links.
- **33 pages, 18.6 designs.** The Vendi score is 18.58: nearly half of the corpus is redundant. Structure and style
  repeat the most (13.1 effective designs each); text the least (27.9).
- **The score is relative.** A page is compared with this corpus of templates: a style that is simply different from
  templates (a CV page, a blog page) can rank high without being "beautiful". That is why the AI rubric and, soon, the
  SaaS and award groups exist.
- **Maths and rubric complement each other.** Both Cruip templates have average atypicality but the worst rubric
  (11 generic patterns out of 19): the rubric spots clichés that distance alone doesn't see.

<details>
<summary>Full ranking (maths)</summary>

| Page | Quality | Atypicality | Maths (T) | AI rubric | Final | Nearest neighbour |
|---|---:|---:|---:|---:|---:|---|
| magicui-portfolio | 75 | 75.0 | 70.1 | — | — | astro-starlog (37%) |
| nuxt-ui-landing | 88 | 77.0 | 66.0 | — | — | vercel-blog-starter (37%) |
| startbootstrap-resume | 94 | 74.4 | 65.8 | — | — | astro-starlog (37%) |
| gatsby-default | 94 | 79.1 | 61.9 | — | — | astro-paper (34%) |
| **realize-me-landing** | 100 | 74.3 | 60.7 | 60 | **60** | cruip-landing (36%) |
| nextjstemplates-startup | 80 | 72.2 | 58.6 | — | — | tailgrids-play (44%) |
| astro-landing-page | 90 | 69.7 | 58.3 | — | — | startbootstrap-business-frontpage (41%) |
| startbootstrap-agency | 94 | 67.6 | 57.9 | — | — | startbootstrap-business-frontpage (45%) |
| startbootstrap-creative | 90 | 69.2 | 57.0 | — | — | startbootstrap-business-frontpage (46%) |
| cruip-open-react | 85 | 73.3 | 56.9 | 30 | **43** | cruip-landing (50%) |
| vercel-saas-starter | 91 | 71.7 | 54.3 | 72 | **63** | shadcn-taxonomy (40%) |
| vite-react | 99 | 73.2 | 52.6 | — | — | astro-paper (39%) |
| astro-starlog | 88 | 72.0 | 52.4 | — | — | astro-paper (38%) |
| cruip-landing | 85 | 72.2 | 51.8 | 32 | **42** | cruip-open-react (50%) |
| startbootstrap-new-age | 95 | 69.3 | 51.7 | — | — | startbootstrap-grayscale (48%) |
| startbootstrap-grayscale | 86 | 70.3 | 51.6 | — | — | startbootstrap-new-age (48%) |
| startbootstrap-freelancer | 83 | 71.3 | 50.8 | — | — | startbootstrap-creative (37%) |
| vercel-create-next-app | 95 | 76.2 | 50.3 | 88 | — | vercel-blog-starter (37%) |
| flowbite-landwind | 85 | 67.6 | 49.3 | — | — | ixartz-landing (45%) |
| nextjstemplates-play | 75 | 67.3 | 49.3 | — | — | tailgrids-play (90%) |
| ixartz-landing | 70 | 73.0 | 49.2 | 68 | **59** | flowbite-landwind (45%) |
| tailgrids-play | 80 | 67.0 | 48.0 | — | — | nextjstemplates-play (90%) |
| astro-portfolio | 91 | 69.7 | 46.3 | — | — | flowbite-landwind (39%) |
| startbootstrap | 87 | 68.7 | 46.1 | 68 | **57** | startbootstrap-business-frontpage (46%) |
| shadcn-next-template | 100 | 75.2 | 44.1 | 84 | — | shadcn-taxonomy (41%) |
| nuxt-ui-saas | 85 | 70.7 | 42.6 | — | — | shadcn-taxonomy (41%) |
| startbootstrap-business-frontpage | 100 | 65.9 | 41.5 | — | — | startbootstrap-modern-business (65%) |
| docusaurus-classic | 100 | 70.4 | 39.7 | — | — | startbootstrap-small-business (48%) |
| startbootstrap-modern-business | 99 | 66.1 | 35.5 | — | — | startbootstrap-business-frontpage (65%) |
| startbootstrap-small-business | 100 | 68.8 | 35.2 | — | — | startbootstrap-modern-business (48%) |
| astro-paper | 100 | 67.7 | 35.1 | — | — | shadcn-taxonomy (44%) |
| vercel-blog-starter | 100 | 69.0 | 32.9 | 84 | — | startbootstrap-small-business (45%) |
| shadcn-taxonomy | 100 | 65.7 | 26.7 | 70 | **48** | astro-paper (44%) |

AI rubric: filled in for the 10 pages of the first benchmark; it will be filled in for the 100 pages of the next phase.
"—" as final score: rubric not filled in yet, or a page with fewer than 3 sections (nearly empty starter, not scored).
T-score: 50 = corpus average.

</details>

![Atypicality](benchmarks/img/atypicite.png)

## Benchmark 2 — reliability of the skill

| Test | Result |
|---|---|
| Two maths runs on the same captures | Byte-identical (`scores.json` compared with `cmp`) |
| WCAG contrast | Background read twice (DOM and screenshot pixels) to avoid false alarms; real failures found on ixartz (grey #718096 on white, 4.02:1) and Start Bootstrap (blue #0d6efd, 4.39:1) |
| `.mhtml` capture of a page, then offline measurement | Same segmentation as the page served live (Start Bootstrap: 7 sections and 30 text blocks in both cases) |
| Known-groups validation (templates < SaaS < award) | Ready in the benchmark (AUC and Spearman); to be measured on the 100 pages |
| Stability of the AI rubric between two runs | To be measured: target, less than 5 points apart on the same commit |
| Correlation with a human ranking | To be measured: Spearman correlation on 20 to 30 pages ranked by 2 or 3 people |

The last three rows are the next step. Until they are done, the score should be read as an indicator, not a verdict.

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
- In an `.mhtml` file, the page's scripts don't run: the quality check is partial there (no JS errors, layout frozen
  at capture time).
- The benchmark projects ran in dev mode, with dummy environment variables.
- The layer weights are not yet validated against human judgement (see Benchmark 2).
- The images in this README are reports rendered in French; the same data renders in English with `--lang en`.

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
