---
name: design-originality-kolmogorov
description: "Reproducibly measures how original a web page or landing page (Next.js, React, HTML…) is against a corpus of reference pages: quality and responsive checks in Chrome, mathematical scores (atypicality, Vendi score, compression, surprisal), a fixed versioned AI rubric, history, and a formatted HTML/PDF/PNG report. Use whenever someone asks whether a site “looks like a template”, “looks AI-generated”, is generic or original, or stands out from shadcn / Vercel / Tailwind, or to compare several sites and track a design over time. Reports are rendered in the user's language (English, French, extensible). Aussi en français : quand on demande si un site « fait template », « fait IA », est générique ou original."
---

# design-originality-kolmogorov — web originality audit (maths + AI rubric)

This skill answers "is this site original?" with **reproducible numbers**, not an impression.
It combines three measures, shown separately and then combined:

| Step | What | Nature |
|---|---|---|
| 1. Quality | Overflow, meta viewport, JS errors, touch targets, small text, WCAG contrast, at 4 widths | Deterministic, **blocking** |
| 2. Maths | Per-layer similarity (structure, style, visual, text) to every corpus page → atypicality, nearest neighbour, Vendi score, surprisal, clichés | Deterministic, relative to the corpus |
| 3. AI rubric | 19 yes / no / uncertain questions, versioned, evidence required | Framed judgement |
| 4. Final score | O = (T + G) / 2, **only if step 1 passes** | — |
| 5. History | One JSON line per audit (`history.jsonl`) | — |

Why both: the maths are stable but blind to meaning; the AI is finer but varies from one run to the next.
The formulas, explained plainly, are in `references/method.md` (French copy: `references/method.fr.md`): read it if the
user asks "how is this computed".

## Output language

Everything the user reads (HTML / PDF / PNG reports, rubric questions, messages) must be **in their language**.
- Pass `--lang <code>` to `grid.py` and `report.py` with the language of the conversation (`en`, `fr`…). Without `--lang`,
  the scripts use `ORIGINALITY_LANG`, then the system language, then English.
- Write the rubric evidence (`evidence`, `distinctive`) and your final summary in that same language.
- Bundled languages: `references/i18n/en.json` and `fr.json`. For another language, copy `en.json` to
  `references/i18n/<code>.json`, translate the values (not the keys or the `{parameters}`), then pass `--lang <code>`.
  An untranslated key falls back to English.
- Language changes **no score**: `scores.json`, the rubrics and the history only hold neutral codes
  (`section:hero`, `present`…). The same audit can be rendered in several languages without recomputing anything.
- Don't confuse it with `probe.py --locale`: that is the **browser** language during the measurement (what the site receives).
  It is part of the measurement: pick the language of the site's audience and keep it the same across the corpus (default: `fr-FR`).

## Requirements

- Python 3 with `playwright`, `numpy`, `Pillow` (`pip install playwright numpy pillow`), and a Chrome/Chromium
  (`/usr/bin/google-chrome` is used if it exists; otherwise `CHROME_PATH=...` or `python -m playwright install chromium`).
- Pages must be served locally (`npm run dev`, `npx serve dist`, `python -m http.server`…).
  By default the probe **blocks every request outside localhost** so the measurement is reproducible;
  `--allow-external` lifts that block (avoid it when comparing audits with each other).

## Workflow

### 0. Build the corpus
Originality is **relative**: you need the page to audit + comparison pages.
- At least 3 pages, **8 or more recommended** (the T-score relies on a standard deviation).
- Choose the corpus to fit the question: templates from the same ecosystem (shadcn, Vercel, Cruip, Tailwind UI…),
  direct competitors, or earlier versions of the same site.
- For a repository: clone, `npm install`, start the dev server on a free port, probe, stop it.
  Missing environment variables can be replaced with dummy values if the public page doesn't depend on them.
- Keep the same corpus from one audit to the next so they can be compared in the history (the corpus id is recorded).
- **Live sites** (competitors, real landing pages, award-winning sites): capture them once as `.mhtml` with `snapshot.py`,
  on a machine with web access, then probe the files offline. The measurement is faithful (real fonts, real images)
  and reproducible (the file no longer changes). Keep the `.mhtml` files private: publish only `manifest.json`.
  ```bash
  python scripts/snapshot.py urls.csv --out snapshots/          # urls.csv: name,group,url
  python scripts/probe.py --manifest snapshots/manifest.json --out runs/
  ```
  In an `.mhtml` file the page's scripts don't run: the quality check is shown for information only and does not
  block the final score (layout frozen as it was at capture time, only the images loaded then are in the file).
  Before measuring, look at each capture's `.png` preview: leave out captures stuck on an intro/loading screen or
  mostly blank (content drawn by scroll animations), and say so in the report — they would look alike only because
  they are empty.
- **Groups**: give each page a `--group` label (`target` for the audited page, `template`, `saas`, `award`…).
  With several groups, the benchmark adds a known-groups validation (means, AUC award vs templates,
  Spearman correlation with the expected order template < SaaS < award).

### 1. Probe each page
```bash
python scripts/probe.py http://127.0.0.1:3000/ --name my-page --out runs/my-page --group target [--locale en-US]
```
Produces `probe.json` (quality measures + fingerprints) and screenshots (`desktop_full.png`, `mobile_full.png`, `*_viewport.png`).
Look at `desktop_viewport.png` to check the page rendered properly (no error screen, no blank page).
If the page is broken because of the environment (missing variable, missing local API), fix the environment rather than scoring the site.

### 2. Compute the maths
```bash
python scripts/originality.py runs --out runs/scores.json
```
Prints, for each page: quality, atypicality, T-score, nearest neighbour, detected section sequence.

### 3. Fill in the AI rubric (you)
For each page to score:
```bash
python scripts/grid.py template my-page --lang en > grids/my-page.json
```
The template holds the questions and rules in the requested language. Fill in `grids/my-page.json` by looking at `desktop_full.png` and `mobile_full.png` (Read the images) and, if needed, the code.
Rules, to follow strictly so the rubric stays stable from one audit to the next:
- **Fill in the rubric before reading `scores.json`**, so the numbers don't influence you.
- Allowed values, identical in every language: `present`, `absent`, `uncertain`. `present` requires precise evidence (section, exact text, CSS class).
- A pattern only counts if it looks like an **unchosen default**. A deliberate gradient, serif or dark theme consistent with the brand = `absent`.
- What you can't see = `uncertain`, never guessed.
- `distinctive`: 0 to 3 deliberate, distinctive choices, with evidence (shown, not scored).
Check: `python scripts/grid.py score grids/my-page.json --lang en` (exit code 1 = incomplete rubric).

### 4–5. Reports and history
```bash
python scripts/report.py runs/scores.json --grids grids --out report --target my-page --lang en
```
- `report/my-page/report.html` + `.pdf` + `.png`: detailed report (screenshots, quality, atypicality, layers, nearest neighbour, surprisal of each choice, clichés, rubric, plain-language formulas, history).
- `report/benchmark.html` + `.pdf` + `.png`: ranking of the whole corpus, similarity map, diversity (Vendi).
- `report/history.jsonl`: one line per audit. To follow a project over time, pass `--history path/to/project/.originality/history.jsonl`.

Deliver the report to the user (publish the HTML as an artifact if the tool exists, otherwise send the PDF/PNG) and summarise in 2-3 sentences, in their language:
final score, what makes the page generic (low-surprisal tokens + rubric patterns present), and the action that would help most.

## Reading the results

- **Atypicality** = 100 − mean similarity to the other pages. It is not a judgement of taste.
- **Maths T-score**: 50 = corpus average, 60 = one standard deviation above.
- **Nearest neighbour ≥ 70%**: the two pages are very close.
- **Surprisal (bits)**: a choice shared by almost the whole corpus is worth ~0 bits → that is where the page is generic.
- **Quality < 60 or a blocking error**: no final score. Fix it first.

## Limitations (tell the user when relevant)

- The score depends on the corpus: a small corpus gives fragile standard deviations.
- Without external network access, the displayed font may be the fallback; the declared font is the one compared.
- The layer weights are not yet validated against a human ranking: to do so, have humans rank 20–30 pages and compute a Spearman correlation with the score.
