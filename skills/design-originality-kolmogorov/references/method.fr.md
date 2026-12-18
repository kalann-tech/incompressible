# Méthode — les formules, expliquées simplement

[English](method.md) · **Français**

Chaque formule ci-dessous est calculée par `scripts/originality.py` (étapes 1–2), `scripts/grid.py` (étape 3)
et `scripts/report.py` (étape 4). Pour chacune : la formule, l'idée en une phrase, d'où elle vient.

## 1. Similarité entre deux pages (4 couches)

S(x, y) = 0,35·S_structure + 0,30·S_style + 0,15·S_visuel + 0,20·S_texte   (chaque terme entre 0 et 1)

- **Structure** = ½ · (1 − distance d'édition normalisée entre les séquences de sections)
  + ½ · cosinus entre les « cartes de blocs » (grille 48×16 × 3 canaux : texte, média, contrôle, légèrement floutée).
  La séquence de sections vient d'une classification déterministe : navigation, hero, logos, grille de fonctionnalités,
  texte + visuel, témoignages, tarifs, FAQ, formulaire, appel à l'action, contenu, pied de page.
- **Style** = 0,4 · intersection des palettes (couleurs en Lab quantifiées, pondérées par la surface)
  + 0,3 · typographie (intersection des familles pondérées par la quantité de texte, et rapport titre/corps)
  + 0,3 · cosinus des « formes » (répartition des arrondis, part d'ombres, dégradés, flou, thème sombre/clair).
- **Visuel** = ½ · corrélation des captures réduites (32×96, niveaux de gris) + ½ · intersection d'histogrammes HSV.
- **Texte** = 1 − NCD (voir §4).

*Idée :* comparer le plan, la déco, la photo et le texte de deux maisons. La structure pèse le plus, parce qu'un simple
changement de couleurs ne fait pas un nouveau design (constat du Design Creativity Bench : les embeddings d'image bruts
confondent restyle et vraie nouvelle mise en page).

## 2. Atypicité

A(x) = 100 × (1 − moyenne_{y≠x} S(x, y))

*Idée :* la distance moyenne entre ta page et toutes les autres. Si elle ressemble à 40 % aux autres en moyenne → 60.
*Source :* même définition que « One Tool, One Taste? » (73 sites Lovable : originalité = 100 − similarité moyenne).

## 3. Vendi score — nombre effectif de designs

VS = exp(−Σ λᵢ log λᵢ), λᵢ = valeurs propres de K/n, K = matrice des similarités (diagonale = 1).
Contribution d'une page = VS(corpus) − VS(corpus sans elle).

*Idée :* 10 copies = 1 design effectif ; 10 pages toutes différentes = 10.
*Source :* Friedman & Dieng (2022).

## 4. Distance par compression

NCD(x, y) = (C(xy) − min(C(x), C(y))) / max(C(x), C(y)), C = taille compressée (LZMA).

*Idée :* un compresseur repère les répétitions. Si zipper A+B ne coûte presque rien de plus que A seul, B répète A.
C'est une approximation calculable de la complexité de Kolmogorov (qui est incalculable).
*Source :* Cilibrasi & Vitányi (2005).

## 5. Nouveauté du texte

N(x | K) = (C(K·x) − C(K)) / C(x)

*Idée :* la part du texte qui reste « à apprendre » quand on a déjà lu tout le corpus. 0 = prévisible, 1 = neuf.

## 6. Surprise d'un choix (surprisal)

I(t) = −log₂ p(t), p(t) = (k + 1) / (n − 1 + 2), k = nombre d'AUTRES pages qui font le même choix t.

Les « choix » sont : police (≥ 10 % du texte), rayon dominant, thème clair/sombre, teinte d'accent, dégradés, flou,
hero centré ou non, types de sections présents, enchaînements de sections.

*Idée :* un choix partagé par tout le monde ne surprend pas (≈ 0 bit) ; un choix que personne n'a fait surprend au maximum.
Le +1/+2 est un lissage de Laplace (jamais de division par zéro).
*Source :* Shannon (1948).

## 7. Score maths calibré (T-score)

r = 0,7 · A/100 + 0,3 · (surprise moyenne / surprise max)
T = 50 + 10 · (r − μ) / σ   (μ, σ : moyenne et écart-type de r sur le corpus), borné à [0, 100]

*Idée :* une note de concours. 50 = moyenne du groupe ; 60 = un écart-type au-dessus.
*Source :* présentation identique au classement du Design Creativity Bench.

## 8. Qualité (étape 1, bloquante)

Q = 100 − pénalités :
- débordement horizontal : −25 par largeur (bloquant) ; meta viewport absente : −20 (bloquant) ; page qui ne charge pas : −50 (bloquant)
- erreurs JS/console : −5 chacune (max −15) ; images cassées : −5 par largeur
- cibles tactiles < 24 px (WCAG 2.5.8) : −3 chacune (max −15) ; textes < 12 px sur mobile : −1 chacun (max −10)
- contraste : −20 × part du texte sous le seuil WCAG

Contraste WCAG : CR = (L₁ + 0,05) / (L₂ + 0,05) ≥ 4,5 (≥ 3 pour un texte ≥ 24 px ou ≥ 18,66 px gras),
L = luminance relative ; la couleur du texte est d'abord fusionnée avec son fond selon son opacité.
Le fond est lu de deux façons : dans le DOM (premier fond opaque en remontant les parents) et dans la capture
(couleur dominante d'un anneau de 3 px autour du texte). On garde la lecture la plus favorable : chacune a ses angles
morts (pseudo-éléments pour le DOM, boutons pour les pixels), une vraie faute de contraste échoue aux deux.
Le texte transparent (dégradé via background-clip) et le texte sur image sont comptés « non vérifiables ».
Validation : aucune erreur bloquante **et** Q ≥ 60.

## 9. Grille IA (étape 3)

G = 100 × (1 − Σ wᵢ·vᵢ / Σ wᵢ), v = 1 (`present`), 0,5 (`uncertain`), 0 (`absent`).
Identifiants et poids : `rubric.json` ; texte des questions, par langue : `i18n/<langue>.json` (clé `rubric`).
Traduire une question ne change pas la version de la grille ; changer son sens ou son poids, si.

## 10. Score final

O = (T + G) / 2, uniquement si l'étape 1 est validée.

## Langue

Les calculs ne produisent que des codes neutres (`section:hero`, `flow:hero>logos`, `theme:dark`, `present`…).
La langue n'intervient qu'à l'affichage (`--lang`), à partir de `references/i18n/<langue>.json` : deux rendus du même
`scores.json` dans deux langues affichent exactement les mêmes nombres.

## Valider la méthode (à faire sur ton propre corpus)

1. Faire classer 20–30 pages par 2–3 personnes, de la plus générique à la plus originale.
2. Calculer la corrélation de Spearman entre ce classement et T, G et O.
3. ρ > 0,6 : la mesure tient ; 0,3–0,6 : garder l'hybride et ajuster les poids ; < 0,3 : revoir les couches.
4. Relancer deux fois l'audit sur le même commit : les maths doivent être identiques ; la grille doit varier de moins de 5 points.

## Validation par groupes connus (benchmark)

Quand les pages portent un groupe (`template`, `saas`, `award`), le benchmark vérifie que la mesure range les groupes
dans l'ordre attendu, sans avoir besoin d'un classement humain :

- **AUC primés vs templates** : probabilité qu'un site primé, tiré au hasard, ait un score plus haut qu'un template tiré au hasard
  (statistique de Mann-Whitney ; 0,5 = hasard, 1 = séparation parfaite). Calculée pour le score maths, la grille et le score final.
- **Spearman** : corrélation de rang entre l'ordre attendu (template = 0, SaaS = 1, primé = 2) et le score final.

C'est une validation de « validité de construit » : elle ne remplace pas un classement humain, mais elle montre vite
si un score mesure autre chose que l'originalité.
