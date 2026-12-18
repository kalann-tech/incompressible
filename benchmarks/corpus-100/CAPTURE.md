# Capturing the 60 live pages (corpus 100)

**English** · [Français](CAPTURE.fr.md)

The 100-page corpus mixes three groups:

| Group | Pages | Measurement |
|---|---:|---|
| `template` | 40 | Open-source templates run locally (see `../corpus.md`) |
| `saas` | 40 | Real home pages, captured as `.mhtml` |
| `award` | 20 | Award-winning sites (Awwwards "Site of the Day"), captured as `.mhtml` |

Live pages are captured once with `snapshot.py` on a machine with web access,
then measured offline by `probe.py`. The `.mhtml` files stay private (copies of third-party sites):
only `manifest.json` (url, date, size, sha256) is published.

## 1. Complete the list

`urls-live.csv` already contains the 40 SaaS pages. Append 20 `award` lines:

- open https://www.awwwards.com/websites/sites_of_the_day/;
- take the 20 most recent "Site of the Day" winners whose site is still online;
- one line per site: `award-<short-name>,award,<url of the site itself>` (not the Awwwards page).

## 2. Capture

```bash
pip install playwright numpy pillow
python -m playwright install chromium          # if no Chrome is installed
cd skills/design-originality-kolmogorov/scripts
python snapshot.py ../../../benchmarks/corpus-100/urls-live.csv --out ~/incompressible-snapshots --timeout 60
```

- Rerun with `--skip-done` to redo only the failures.
- If a SaaS page fails twice (anti-bot block, empty page), replace it with one of the commented replacements in the CSV.
- Check a few `.png` previews: the page must be visible, with no cookie banner.

## 3. Measure

```bash
python probe.py --manifest ~/incompressible-snapshots/manifest.json --out ~/incompressible-runs
```

Then send back the `~/incompressible-runs` folder (or the `.mhtml` files + `manifest.json`) to compute the full benchmark.

## Status (18/12/2026)

All 60 live pages were captured on 18/12/2026 and measured offline. Five SaaS pages (Notion, Airtable, Superhuman,
1Password, PayFit) were captured again with a stronger cookie-refusal script.

Eleven award captures are kept in `manifest.json` but left out of the benchmark (`"usable": false`). The rule is
mechanical: a capture is left out when it stopped on an intro/loading screen (noted at capture time), or when less than
10 % of the full-page screenshot is painted (`painted` field), which happens when the content is drawn only by
scroll-driven animation.

| Page | Reason | Painted |
|---|---|---:|
| award-quynh-cao, award-merci-michel, award-yogi-suria, award-griflan-labs, award-continuance, award-arc-marumo | Intro / loading screen | 0.02 – 0.84 |
| award-monument, award-premotio, award-monet-100, award-walton-opportunity, award-pragen-hatlen | Scroll-driven, mostly blank | 0.05 – 0.09 |

What this says about the method: a static capture does not see sites built as a scroll experience. Award-winning
sites are the most exposed, so the `award` group is smaller than planned (9 usable pages). Pages whose document is a
single screen (inner scroll container: PostHog, PDA, Garcy, Yehor Herasymenko) stay in the matrix; those with fewer
than 3 sections get no final score, as for any audit.
