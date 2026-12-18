# Method — the formulas, explained simply

**English** · [Français](method.fr.md)

Each formula below is computed by `scripts/originality.py` (steps 1–2), `scripts/grid.py` (step 3)
and `scripts/report.py` (step 4). For each one: the formula, the idea in one sentence, where it comes from.

## 1. Similarity between two pages (4 layers)

S(x, y) = 0.35·S_structure + 0.30·S_style + 0.15·S_visual + 0.20·S_text   (each term between 0 and 1)

- **Structure** = ½ · (1 − normalised edit distance between the section sequences)
  + ½ · cosine between the "block maps" (48×16 grid × 3 channels: text, media, control, slightly blurred).
  The section sequence comes from a deterministic classification: navigation, hero, logos, feature grid,
  text + visual, testimonials, pricing, FAQ, form, call to action, content, footer.
- **Style** = 0.4 · intersection of the palettes (colours in quantised Lab, weighted by area)
  + 0.3 · typography (intersection of font families weighted by amount of text, and heading/body ratio)
  + 0.3 · cosine of the "shapes" (distribution of border radii, share of shadows, gradients, blur, dark/light theme).
- **Visual** = ½ · correlation of downscaled screenshots (32×96, greyscale) + ½ · intersection of HSV histograms.
- **Text** = 1 − NCD (see §4).

*Idea:* compare the floor plan, the decoration, the photo and the text of two houses. Structure weighs the most,
because a simple colour change doesn't make a new design (finding of the Design Creativity Bench: raw image embeddings
confuse a restyle with a genuinely new layout).

## 2. Atypicality

A(x) = 100 × (1 − mean_{y≠x} S(x, y))

*Idea:* the average distance between your page and all the others. If it is 40% similar to the others on average → 60.
*Source:* same definition as "One Tool, One Taste?" (73 Lovable sites: originality = 100 − mean similarity).

## 3. Vendi score — effective number of designs

VS = exp(−Σ λᵢ log λᵢ), λᵢ = eigenvalues of K/n, K = similarity matrix (diagonal = 1).
Contribution of a page = VS(corpus) − VS(corpus without it).

*Idea:* 10 copies = 1 effective design; 10 pages that are all different = 10.
*Source:* Friedman & Dieng (2022).

## 4. Compression distance

NCD(x, y) = (C(xy) − min(C(x), C(y))) / max(C(x), C(y)), C = compressed size (LZMA).

*Idea:* a compressor spots repetition. If zipping A+B costs almost nothing more than A alone, B repeats A.
It is a computable approximation of Kolmogorov complexity (which is uncomputable).
*Source:* Cilibrasi & Vitányi (2005).

## 5. Text novelty

N(x | K) = (C(K·x) − C(K)) / C(x)

*Idea:* the share of the text that is still "to be learned" once the whole corpus has been read. 0 = predictable, 1 = new.

## 6. Surprise of a choice (surprisal)

I(t) = −log₂ p(t), p(t) = (k + 1) / (n − 1 + 2), k = number of OTHER pages that make the same choice t.

The "choices" are: font (≥ 10% of the text), dominant radius, light/dark theme, accent hue, gradients, blur,
centred hero or not, section types present, section sequences.

*Idea:* a choice everyone shares is no surprise (≈ 0 bits); a choice nobody made is the most surprising.
The +1/+2 is Laplace smoothing (never a division by zero).
*Source:* Shannon (1948).

## 7. Calibrated maths score (T-score)

r = 0.7 · A/100 + 0.3 · (mean surprisal / max surprisal)
T = 50 + 10 · (r − μ) / σ   (μ, σ: mean and standard deviation of r over the corpus), clamped to [0, 100]

*Idea:* an exam-style grade. 50 = group average; 60 = one standard deviation above.
*Source:* same presentation as the Design Creativity Bench ranking.

## 8. Quality (step 1, blocking)

Q = 100 − penalties:
- horizontal overflow: −25 per width (blocking); missing meta viewport: −20 (blocking); page that doesn't load: −50 (blocking)
- JS/console errors: −5 each (max −15); broken images: −5 per width
- touch targets < 24 px (WCAG 2.5.8): −3 each (max −15); text < 12 px on mobile: −1 each (max −10)
- contrast: −20 × share of text below the WCAG threshold

WCAG contrast: CR = (L₁ + 0.05) / (L₂ + 0.05) ≥ 4.5 (≥ 3 for text ≥ 24 px or ≥ 18.66 px bold),
L = relative luminance; the text colour is first blended with its background according to its opacity.
The background is read in two ways: in the DOM (first opaque background walking up the parents) and in the screenshot
(dominant colour of a 3 px ring around the text). The more favourable reading is kept: each has its blind spots
(pseudo-elements for the DOM, buttons for pixels), and a real contrast failure fails both.
Transparent text (gradient via background-clip) and text over an image are counted as "not verifiable".
Pass: no blocking error **and** Q ≥ 60.

## 9. AI rubric (step 3)

G = 100 × (1 − Σ wᵢ·vᵢ / Σ wᵢ), v = 1 (`present`), 0.5 (`uncertain`), 0 (`absent`).
Identifiers and weights: `rubric.json`; question text, per language: `i18n/<language>.json` (key `rubric`).
Translating a question doesn't change the rubric version; changing its meaning or weight does.

## 10. Final score

O = (T + G) / 2, only if step 1 passes.

## Language

The computations only produce neutral codes (`section:hero`, `flow:hero>logos`, `theme:dark`, `present`…).
Language only comes in at display time (`--lang`), from `references/i18n/<language>.json`: two renderings of the same
`scores.json` in two languages show exactly the same numbers.

## Validating the method (to do on your own corpus)

1. Have 2–3 people rank 20–30 pages, from the most generic to the most original.
2. Compute the Spearman correlation between that ranking and T, G and O.
3. ρ > 0.6: the measure holds; 0.3–0.6: keep the hybrid and adjust the weights; < 0.3: rethink the layers.
4. Run the audit twice on the same commit: the maths must be identical; the rubric must vary by less than 5 points.

## Known-groups validation (benchmark)

When pages carry a group (`template`, `saas`, `award`), the benchmark checks that the measure ranks the groups
in the expected order, without needing a human ranking:

- **AUC award vs templates**: probability that a randomly drawn award-winning site scores higher than a randomly drawn
  template (Mann-Whitney statistic; 0.5 = chance, 1 = perfect separation). Computed for the maths score, the rubric and
  the final score.
- **Spearman**: rank correlation between the expected order (template = 0, SaaS = 1, award = 2) and the final score.

This is a "construct validity" check: it doesn't replace a human ranking, but it quickly shows
whether a score measures something other than originality.
