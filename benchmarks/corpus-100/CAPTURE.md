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
