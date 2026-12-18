# Incompressible

**Un design original ne se compresse pas.**

Incompressible est un skill pour Claude (Claude Code, claude.ai, et tout agent compatible `npx skills`) qui mesure
l'originalité d'une page web avec des mathématiques reproductibles, au lieu d'une impression.
Le skill s'appelle `design-originality-kolmogorov`, d'après l'algorithme au cœur du calcul :
la complexité de Kolmogorov, approchée par compression.

Il répond à une question simple : **ta landing ressemble-t-elle à un template ?** Et il le prouve avec des chiffres,
des captures et des formules expliquées.

![Rapport d'audit de realize-me-landing](benchmarks/img/rapport-realize-me.png)

## Ce que fait le skill

| Étape | Mesure | Nature |
|---|---|---|
| 1. Qualité | Rendu réel dans Chrome à 375, 768, 1280 et 1920 px : débordement horizontal, meta viewport, erreurs JS, images cassées, cibles tactiles, petits textes, contraste WCAG | Déterministe, bloquante |
| 2. Maths | Similarité avec chaque page d'un corpus sur 4 couches (structure, style, visuel, texte), puis atypicité, plus proche voisin, Vendi score, surprisal, compression | Déterministe, relative au corpus |
| 3. Grille IA | 19 questions oui / non / incertain, versionnées, avec preuve obligatoire | Jugement cadré |
| 4. Score final | Moyenne du score maths et de la grille, calculée seulement si l'étape 1 est validée | — |
| 5. Historique | Une ligne JSON par audit, pour suivre un site de version en version | — |

Sortie : un rapport HTML mis en forme, exporté en PDF et en PNG, plus un benchmark de tout le corpus.

Pourquoi deux moitiés : les maths sont stables mais aveugles au sens ; un modèle de langage est plus fin mais varie
d'un passage à l'autre. On garde les deux côte à côte, et un site qui casse sur mobile n'obtient pas de score.

## Installation

**Avec `npx skills` (Claude Code, Cursor, Codex, et les autres agents compatibles)**

```bash
npx skills add kalann-tech/incompressible --skill design-originality-kolmogorov
```

**Comme plugin Claude Code**

```bash
claude plugin marketplace add kalann-tech/incompressible
claude plugin install incompressible@kalann
```

**Sur claude.ai** : télécharger [`dist/design-originality-kolmogorov.skill`](dist/design-originality-kolmogorov.skill)
et l'ajouter aux skills de ton compte.

**Prérequis** : Python 3 avec `playwright`, `numpy` et `Pillow`, et un Chrome ou Chromium.

```bash
pip install playwright numpy pillow
python -m playwright install chromium   # si aucun Chrome n'est installé
```

## Utilisation

Dans Claude, il suffit de demander :

> Est-ce que ma landing fait template ? Compare-la aux templates shadcn et Vercel.

Le skill lance la page en local, la sonde, calcule les scores, remplit la grille et produit le rapport,
dans la langue de la conversation.
Les commandes sont détaillées dans [`benchmarks/corpus.md`](benchmarks/corpus.md#reproduire) et dans le
[`SKILL.md`](skills/design-originality-kolmogorov/SKILL.md).

## Langues

Les rapports, la grille et les messages suivent la langue de l'utilisateur : `--lang fr`, `--lang en`, ou à défaut
`ORIGINALITY_LANG`, puis la langue du système, puis l'anglais.

```bash
python skills/design-originality-kolmogorov/scripts/report.py benchmarks/scores.json --grids benchmarks/grids --out rapport --lang en
```

- Les scores ne dépendent pas de la langue : `scores.json`, les grilles et l'historique ne contiennent que des codes
  neutres (`section:hero`, `present`…), traduits au moment du rendu. Le benchmark de ce dépôt se régénère tel quel en anglais.
- Ajouter une langue = un fichier : copier [`references/i18n/en.json`](skills/design-originality-kolmogorov/references/i18n/en.json)
  vers `<code>.json` et traduire les valeurs. Une clé manquante retombe sur l'anglais.
- `probe.py --locale` est autre chose : la langue du navigateur pendant la mesure (défaut `fr-FR`), à garder identique
  pour tout le corpus.

## Benchmark 1 — 10 landings face à face

Corpus : notre landing `realize-me-landing` et 9 templates open source (shadcn, Vercel, Cruip, ixartz, Start Bootstrap).
Détails, commits et licences : [`benchmarks/corpus.md`](benchmarks/corpus.md).

| Page | Qualité | Atypicité | Maths (T) | Grille IA | Final | Plus proche voisin |
|---|---:|---:|---:|---:|---:|---|
| startbootstrap | 87 | 71,5 | 59 | 68 | **63** | shadcn-taxonomy (41 %) |
| realize-me-landing | 100 | 74,6 | 64 | 60 | **62** | cruip-landing (36 %) |
| vercel-saas-starter | 91 | 71,0 | 53 | 72 | **62** | shadcn-taxonomy (41 %) |
| ixartz-landing | 70 | 73,3 | 54 | 68 | **61** | vercel-blog-starter (36 %) |
| shadcn-taxonomy | 100 | 65,6 | 30 | 70 | **50** | shadcn-next-template (41 %) |
| cruip-open-react | 85 | 72,7 | 58 | 30 | **44** | cruip-landing (50 %) |
| cruip-landing | 85 | 70,1 | 51 | 32 | **41** | cruip-open-react (50 %) |
| shadcn-next-template | 100 | 73,8 | 42 | 84 | — | shadcn-taxonomy (41 %) |
| vercel-blog-starter | 100 | 69,5 | 37 | 84 | — | vercel-create-next-app (37 %) |
| vercel-create-next-app | 95 | 76,1 | 52 | 88 | — | vercel-blog-starter (37 %) |

« — » : page de moins de 3 sections (starter presque vide). Elle sert de point de comparaison mais n'est pas notée :
une page vide n'est pas « originale ». T-score : 50 = moyenne du corpus.

![Similarité entre les pages](benchmarks/img/similarite.png)

**Ce que montrent les chiffres**

- **Les familles se retrouvent toutes seules.** Sans qu'on lui dise d'où viennent les pages, le calcul désigne les
  deux templates Cruip comme plus proches voisins l'un de l'autre (50 %), et de même pour les deux templates shadcn (41 %).
- **10 pages, 7,66 designs.** Le Vendi score du corpus vaut 7,66 : un peu plus de deux pages sur dix sont redondantes.
  Par couche, c'est le style qui se répète le plus (5,72 designs effectifs) et le texte le moins (9,40).
- **Le score est relatif, et c'est voulu.** Le template Bootstrap arrive premier parce que, au milieu de templates
  Tailwind récents, son style plus ancien est le plus éloigné des autres. Changer de corpus change la note.
- **Maths et grille ne disent pas la même chose.** Les deux Cruip ont une atypicité moyenne mais la pire grille
  (11 motifs génériques sur 19) : la grille repère les clichés que la distance seule ne voit pas.

![Atypicité](benchmarks/img/atypicite.png)

## Benchmark 2 — fiabilité du skill

| Test | Résultat |
|---|---|
| Deux calculs maths sur les mêmes captures | Identiques à l'octet près (`scores.json` comparé avec `cmp`) |
| Contraste WCAG | Fond lu deux fois (DOM et pixels de la capture) pour éviter les fausses alertes ; vraies fautes repérées sur ixartz (gris #718096 sur blanc, 4,02:1) et Start Bootstrap (bleu #0d6efd, 4,39:1) |
| Stabilité de la grille IA entre deux passages | À mesurer : objectif, moins de 5 points d'écart sur le même commit |
| Corrélation avec un classement humain | À mesurer : corrélation de Spearman sur 20 à 30 pages classées par 2 ou 3 personnes |

Les deux dernières lignes sont la prochaine étape. Tant qu'elles ne sont pas faites, le score doit être lu comme
un indicateur, pas comme un verdict.

## Benchmark 3 — ce qui existe déjà

D'après leurs pages publiques (décembre 2026). « ? » : la page n'en parle pas.

| Capacité | [audit-ai-design-slop](https://github.com/MengTo/Skills) | unslop-ui | [design-auditor](https://github.com/borghei/Claude-Skills) | [responsiveness-check](https://github.com/jezweb/claude-skills) | Incompressible |
|---|---|---|---|---|---|
| Vérifie le rendu responsive | oui | non | ? | oui | oui |
| Donne un score chiffré | refuse | formule non publiée | A à F, formule non publiée | non | oui, formules publiées |
| Détecte des motifs génériques connus | oui | oui | oui | non | oui (grille) |
| Compare à un corpus avec des statistiques | non | non | ? | non | oui |
| S'adapte quand les modes changent | ? | pas de mécanisme décrit | ? | non | oui (on change le corpus) |
| Historique des audits | non | non | suivi par rapport à un audit précédent | non | oui |

Incompressible reprend ce que chacun fait de mieux : les largeurs testées de responsiveness-check, le contraste et les
notes séparées de design-auditor, la preuve obligatoire de audit-ai-design-slop, et la liste de motifs
d'unslop-ui. Ce qu'il ajoute : la comparaison statistique à un corpus et des formules publiques.

## La méthode, en clair

**Similarité entre deux pages** : on compare le plan, la déco, la photo et le texte de deux pages.
La structure pèse le plus, parce qu'un simple changement de couleurs ne crée pas un nouveau design.

$$S(x,y) = 0{,}35\,S_\text{structure} + 0{,}30\,S_\text{style} + 0{,}15\,S_\text{visuel} + 0{,}20\,S_\text{texte}$$

**Atypicité** : la distance moyenne entre ta page et toutes les autres. Si elle ressemble à 40 % aux autres, elle vaut 60.

$$A(x) = 100 \times \Big(1 - \frac{1}{n-1}\sum_{y \neq x} S(x,y)\Big)$$

**Compression (Kolmogorov)** : la complexité de Kolmogorov d'un objet est la taille du plus petit programme qui le
produit. Elle est incalculable, mais un compresseur l'approche. Si zipper A et B ensemble ne coûte presque rien de
plus que A seul, B répète A.

$$\mathrm{NCD}(x,y) = \frac{C(xy) - \min(C(x), C(y))}{\max(C(x), C(y))} \qquad N(x \mid K) = \frac{C(Kx) - C(K)}{C(x)}$$

**Vendi score** : le nombre de designs vraiment différents dans le corpus. Dix copies valent 1, dix pages toutes
différentes valent 10.

$$\mathrm{VS} = \exp\Big(-\sum_i \lambda_i \log \lambda_i\Big), \quad \lambda_i \text{ valeurs propres de } K/n$$

**Surprisal (Shannon)** : un choix partagé par tout le monde (même police, hero centré) ne surprend pas et vaut
presque 0 bit ; un choix que personne n'a fait vaut le maximum.

$$I(t) = -\log_2 p(t), \qquad p(t) = \frac{k+1}{n-1+2}$$

**Score maths** : une note de concours, où 50 est la moyenne du groupe et 60 un écart-type au-dessus.

$$T = 50 + 10\,\frac{r-\mu}{\sigma}, \qquad r = 0{,}7\,\frac{A}{100} + 0{,}3\,\frac{\bar I}{I_\text{max}}$$

**Grille IA et score final**

$$G = 100\Big(1 - \frac{\sum w_i v_i}{\sum w_i}\Big), \qquad O = \frac{T+G}{2} \text{ si le contrôle qualité passe}$$

Toutes les formules, avec leurs détails, sont dans
[`references/method.md`](skills/design-originality-kolmogorov/references/method.md).

## Limites

- Le score dépend du corpus. Avec moins d'une dizaine de pages, les écarts-types sont fragiles.
- Pendant la mesure, les ressources externes (Google Fonts, CDN) sont bloquées pour que le résultat soit reproductible :
  la police affichée peut être celle de secours. La police déclarée dans le code est bien celle qui est comparée.
- Les projets du benchmark ont tourné en mode dev, avec des variables d'environnement factices.
- Les poids des couches ne sont pas encore validés contre un jugement humain (voir Benchmark 2).

## Références

- *One Tool, One Taste? How Vibe Coding Trades Collective Diversity for Individual Creativity*, arXiv:2609.38183 — atypicité et Vendi score sur 73 sites.
- *Design Creativity Bench: Measuring creativity in LLM-Generated UI*, arXiv:2610.11539 — structure mesurée à part du style, hybride maths + juge LLM.
- D. Friedman, A. B. Dieng, *The Vendi Score: A Diversity Evaluation Metric for Machine Learning*, 2022.
- R. Cilibrasi, P. Vitányi, *Clustering by Compression*, IEEE Transactions on Information Theory, 2005.
- C. E. Shannon, *A Mathematical Theory of Communication*, 1948.
- W3C, *Web Content Accessibility Guidelines 2.2*, critères 1.4.3 et 2.5.8.

## Structure du dépôt

```
.claude-plugin/          plugin.json, marketplace.json, icône
skills/
  design-originality-kolmogorov/
    SKILL.md
    scripts/             probe.py, originality.py, grid.py, report.py, i18n.py
    references/          method.md, rubric.json, cliches.txt
      i18n/              fr.json, en.json (textes des rendus, un fichier par langue)
benchmarks/              corpus, scores, grilles, historique, images
```

## Licence

MIT — voir [LICENSE](LICENSE). Projet de [Kalann](https://github.com/kalann-tech).
