# Incompressible

[English](README.md) · **Français**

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
Les commandes sont détaillées dans [`benchmarks/corpus.fr.md`](benchmarks/corpus.fr.md#reproduire) et dans le
[`SKILL.md`](skills/design-originality-kolmogorov/SKILL.md).

**Comparer à des sites en ligne** (concurrents, vraies landings) : on les capture une fois en `.mhtml`, un fichier qui
contient la page avec ses polices et ses images, puis on les mesure hors ligne. La mesure reste identique même si le site
change ensuite.

```bash
python scripts/snapshot.py urls.csv --out snapshots/        # urls.csv : name,group,url
python scripts/probe.py --manifest snapshots/manifest.json --out runs/
```

Les `.mhtml` sont des copies de sites tiers : on les garde en privé et on ne publie que `manifest.json`
(adresse, date, empreinte sha256).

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

## Benchmark 1 — 82 pages, trois groupes

Corpus mesuré le 18/12/2026 :

| Groupe | Pages | Contenu |
|---|---:|---|
| `template` | 32 | Templates open source lancés en local depuis leur code (Start Bootstrap, shadcn, Vercel, Cruip, TailGrids, NextJSTemplates, Flowbite, Magic UI, Astro, Nuxt UI, Docusaurus, Vite, Gatsby, ixartz) |
| `saas` | 40 | Vraies pages d'accueil de produits SaaS (Stripe, Linear, Vercel, Notion, Figma, Qonto, Alan, Mistral…), capturées en `.mhtml` |
| `award` | 9 | Lauréats « Site of the Day » d'Awwwards, capturés en `.mhtml` |
| `target` | 1 | Notre landing page, `realize-me-landing` |

20 sites primés ont été capturés ; 11 sont écartés parce que la capture ne montre qu'un écran d'intro ou une animation
de défilement vide (règle et liste : [`benchmarks/corpus-100/CAPTURE.fr.md`](benchmarks/corpus-100/CAPTURE.fr.md)).
Commits et licences des templates : [`benchmarks/corpus.fr.md`](benchmarks/corpus.fr.md).

![Validation par groupes connus](benchmarks/img/groupes.png)

**Ce que montrent les chiffres**

- **Les maths reconnaissent les sites primés sans qu'on le leur dise.** Un site primé a un score maths plus élevé
  qu'un template dans **92 %** des paires (AUC 0,92), et qu'une page SaaS dans 93 %. Avec la grille IA, le score
  final les sépare presque parfaitement (AUC 0,99).
- **Les grands SaaS se ressemblent autant que des templates.** Templates et pages SaaS ont le même score maths moyen
  (48,1 contre 48,0, AUC 0,50), et les SaaS sont même un peu *moins* atypiques (70,4 contre 72,8) : même plan (hero +
  fenêtre produit + bandeau de logos + bento), mêmes logos gris, mêmes sections sombres. Seule la grille IA les
  distingue (79 contre 66) : les SaaS évitent les clichés visibles (lorem ipsum, « Get started », cartes à icônes) tout
  en partageant la même structure.
- **Le calcul trouve les copies tout seul.** La paire la plus proche est toujours à **90 %** : « Play » de TailGrids
  et « Play » de NextJSTemplates, le même design porté sur deux stacks. Entre vraies entreprises, la plus proche est
  **Dub ↔ Supabase (55 %)**, puis Dub ↔ Mintlify (49 %).
- **82 pages, 36,7 designs.** Le Vendi score vaut 36,67 : plus de la moitié du corpus est redondante. Le style se
  répète le plus (18,8 designs effectifs), puis la structure (23,0) ; le texte le moins (70,2).
- **Notre landing page, honnêtement.** Face à 32 templates, elle était 5ᵉ (T 60,7). Face au corpus complet, elle
  tombe à T **53,4** (17ᵉ sur 82 en atypicité, 27ᵉ au score maths) et à un score final de **57**, 58ᵉ sur 76 pages
  notées : originale parmi les templates, ordinaire parmi les vrais produits. Plus proche voisin : cruip-landing
  (36 %), proche en style (64 %) mais pas en structure (35 %).

![Similarité entre les 82 pages](benchmarks/img/similarite.png)

<details>
<summary>Classement complet (82 pages)</summary>

| Page | Groupe | Qualité | Atypicité | Maths (T) | Grille IA | Final | Plus proche voisin |
|---|---|---:|---:|---:|---:|---:|---|
| award-daddy-yankee | award | 67* | 78,1 | 69,3 | 100 | **85** | mistral (32%) |
| award-garcy-studio | award | 93* | 79,5 | 72,7 | 94 | **83** | award-pda-architecture (39%) |
| award-fine-acts | award | 78* | 78,4 | 65,3 | 96 | **81** | award-pda-architecture (34%) |
| award-casa-momo | award | 74* | 75,4 | 58,4 | 100 | **79** | railway (37%) |
| award-pda-architecture | award | 74* | 73,9 | 61,5 | 96 | **79** | award-garcy-studio (39%) |
| award-chande-bootcamp | award | 16* | 72,3 | 56,8 | 100 | **78** | neon (41%) |
| startbootstrap-resume | template | 94 | 76,7 | 67,6 | 88 | **78** | astro-starlog (37%) |
| cursor | saas | 68* | 75,6 | 68,1 | 86 | **77** | zapier (40%) |
| award-ethiack | award | 80* | 75,3 | 64,3 | 88 | **76** | framer (41%) |
| zapier | saas | 60* | 72,4 | 59,7 | 92 | **76** | supabase (40%) |
| award-content-architecture | award | 83* | 71,4 | 51,7 | 96 | **74** | framer (42%) |
| magicui-portfolio | template | 75 | 75,6 | 58,0 | 88 | **73** | supabase (34%) |
| startbootstrap-freelancer | template | 83 | 75,0 | 57,8 | 88 | **73** | startbootstrap-creative (37%) |
| resend | saas | 25* | 73,3 | 60,0 | 84 | **72** | framer (43%) |
| framer | saas | 55* | 71,2 | 51,8 | 92 | **72** | neon (45%) |
| mistral | saas | 74* | 74,2 | 49,1 | 94 | **72** | ixartz-landing (39%) |
| raycast | saas | 50* | 72,0 | 53,8 | 88 | **71** | railway (44%) |
| intercom | saas | 77* | 69,9 | 53,7 | 88 | **71** | dub (44%) |
| payfit | saas | 63* | 70,8 | 52,4 | 88 | **70** | qonto (43%) |
| vercel | saas | 86* | 71,3 | 51,3 | 88 | **70** | sentry (37%) |
| linear | saas | 65* | 70,7 | 51,2 | 86 | **69** | miro (39%) |
| pennylane | saas | 68* | 72,4 | 49,2 | 88 | **69** | qonto (39%) |
| webflow | saas | 71* | 69,9 | 47,0 | 90 | **68** | notion (46%) |
| vite-react | template | 99 | 75,9 | 56,2 | 80 | **68** | astro-paper (39%) |
| retool | saas | 62* | 72,1 | 55,3 | 80 | **68** | framer (42%) |
| brevo | saas | 74* | 71,6 | 51,4 | 84 | **68** | qonto (41%) |
| astro-paper | template | 100 | 71,1 | 37,3 | 98 | **68** | shadcn-taxonomy (44%) |
| stripe | saas | 54* | 70,2 | 47,2 | 88 | **68** | mintlify (42%) |
| startbootstrap-grayscale | template | 86 | 70,5 | 44,0 | 90 | **67** | startbootstrap-new-age (48%) |
| neon | saas | 90* | 69,0 | 41,7 | 92 | **67** | railway (47%) |
| clerk | saas | 51* | 71,6 | 56,7 | 76 | **66** | attio (41%) |
| qonto | saas | 64* | 67,3 | 36,6 | 96 | **66** | figma (46%) |
| startbootstrap-creative | template | 90 | 71,6 | 54,1 | 78 | **66** | startbootstrap-business-frontpage (46%) |
| figma | saas | 70* | 68,9 | 41,9 | 90 | **66** | qonto (46%) |
| miro | saas | 35* | 70,0 | 51,4 | 80 | **66** | qonto (43%) |
| docusaurus-classic | template | 100 | 75,3 | 51,3 | 80 | **66** | startbootstrap-small-business (48%) |
| sentry | saas | 85* | 68,3 | 37,7 | 92 | **65** | clickup (42%) |
| alan | saas | 70* | 70,5 | 44,8 | 82 | **63** | mintlify (40%) |
| vercel-saas-starter | template | 91 | 74,9 | 53,7 | 72 | **63** | shadcn-taxonomy (40%) |
| astro-landing-page | template | 90 | 69,6 | 44,6 | 80 | **62** | startbootstrap-business-frontpage (41%) |
| cal-com | saas | 75* | 68,3 | 47,7 | 76 | **62** | attio (45%) |
| 1password | saas | 85* | 69,5 | 38,5 | 84 | **61** | figma (42%) |
| loom | saas | 50* | 68,5 | 51,5 | 70 | **61** | figma (43%) |
| astro-starlog | template | 88 | 72,9 | 49,4 | 72 | **61** | astro-paper (38%) |
| pitch | saas | 63* | 71,7 | 47,3 | 74 | **61** | airtable (42%) |
| startbootstrap-agency | template | 94 | 69,7 | 52,6 | 68 | **60** | startbootstrap-business-frontpage (45%) |
| tailscale | saas | 96* | 69,6 | 41,9 | 78 | **60** | mintlify (45%) |
| vercel-blog-starter | template | 100 | 70,2 | 35,6 | 84 | **60** | startbootstrap-new-age (40%) |
| mintlify | saas | 20* | 67,0 | 35,5 | 84 | **60** | dub (49%) |
| startbootstrap | template | 87 | 72,7 | 51,0 | 68 | **60** | startbootstrap-business-frontpage (46%) |
| calendly | saas | 84* | 72,7 | 58,7 | 60 | **59** | superhuman (39%) |
| notion | saas | 59* | 68,4 | 40,3 | 78 | **59** | webflow (46%) |
| ixartz-landing | template | 70 | 74,7 | 49,8 | 68 | **59** | flowbite-landwind (45%) |
| nuxt-ui-landing | template | 88 | 74,1 | 55,1 | 62 | **58** | railway (40%) |
| railway | saas | 55* | 70,8 | 40,3 | 76 | **58** | neon (47%) |
| attio | saas | 76* | 66,9 | 37,3 | 78 | **58** | supabase (47%) |
| startbootstrap-new-age | template | 95 | 70,2 | 44,9 | 70 | **58** | startbootstrap-grayscale (48%) |
| **realize-me-landing** | target | 100 | 74,9 | 53,4 | 60 | **57** | cruip-landing (36%) |
| supabase | saas | 64* | 67,8 | 39,4 | 68 | **54** | dub (55%) |
| superhuman | saas | 85* | 70,0 | 46,8 | 60 | **53** | sentry (41%) |
| astro-portfolio | template | 91 | 70,8 | 42,4 | 64 | **53** | nuxt-ui-saas (40%) |
| shadcn-taxonomy | template | 100 | 71,2 | 35,2 | 70 | **53** | astro-paper (44%) |
| clickup | saas | 50* | 67,6 | 47,0 | 58 | **52** | supabase (44%) |
| render | saas | 75* | 68,7 | 43,2 | 56 | **50** | mintlify (46%) |
| dub | saas | 75* | 67,6 | 43,1 | 56 | **50** | supabase (55%) |
| airtable | saas | 84* | 69,8 | 40,3 | 58 | **49** | notion (44%) |
| startbootstrap-modern-business | template | 99 | 69,6 | 38,1 | 60 | **49** | startbootstrap-business-frontpage (65%) |
| flowbite-landwind | template | 85 | 69,2 | 43,3 | 50 | **47** | plausible (47%) |
| plausible | saas | 85* | 71,1 | 43,3 | 44 | **44** | flowbite-landwind (47%) |
| startbootstrap-business-frontpage | template | 100 | 69,5 | 41,5 | 40 | **41** | startbootstrap-modern-business (65%) |
| nuxt-ui-saas | template | 85 | 69,9 | 35,7 | 40 | **38** | cal-com (42%) |
| nextjstemplates-startup | template | 80 | 73,0 | 50,8 | 24 | **37** | tailgrids-play (44%) |
| cruip-landing | template | 85 | 71,9 | 38,8 | 32 | **35** | cruip-open-react (50%) |
| cruip-open-react | template | 85 | 70,7 | 38,3 | 30 | **34** | cruip-landing (50%) |
| nextjstemplates-play | template | 75 | 68,8 | 44,1 | 20 | **32** | tailgrids-play (90%) |
| tailgrids-play | template | 80 | 68,4 | 41,7 | 20 | **31** | nextjstemplates-play (90%) |
| award-yehor-herasymenko | award | 96* | 84,3 | 87,8 | 96 | — | award-garcy-studio (23%) |
| gatsby-default | template | 94 | 83,2 | 69,7 | 80 | — | astro-paper (34%) |
| posthog | saas | 63* | 75,9 | 66,2 | 82 | — | vercel-create-next-app (34%) |
| vercel-create-next-app | template | 95 | 79,1 | 56,6 | 88 | — | posthog (34%) |
| shadcn-next-template | template | 100 | 79,3 | 52,2 | 84 | — | shadcn-taxonomy (41%) |
| startbootstrap-small-business | template | 100 | 73,8 | 47,3 | 84 | — | startbootstrap-modern-business (48%) |

Score final : moyenne du score maths (T) et de la grille IA, seulement si le contrôle qualité passe et que la page a au
moins 3 sections. `*` : capture `.mhtml`, qualité indicative (les scripts ne tournent pas, la mise en page est figée au
moment de la capture et seules les images chargées à ce moment-là sont dans le fichier). T-score : 50 = moyenne du
corpus.

</details>

![Diversité réelle du corpus](benchmarks/img/diversite.png)

## Benchmark 2 — fiabilité du skill

| Test | Résultat |
|---|---|
| Deux calculs maths sur les mêmes captures | Identiques à l'octet près sur 82 pages (`scores.json` comparé avec `cmp`) |
| Contraste WCAG | Fond lu deux fois (DOM et pixels de la capture) pour éviter les fausses alertes ; vraies fautes repérées sur ixartz (gris #718096 sur blanc, 4,02:1) et Start Bootstrap (bleu #0d6efd, 4,39:1) |
| Capture `.mhtml` d'une page puis mesure hors ligne | Même découpage que la page servie en direct (Start Bootstrap : 7 sections et 30 blocs de texte dans les deux cas) |
| Validation par groupes connus (templates < SaaS < primés) | Primé > template : AUC 0,92 (maths), 0,99 (final). SaaS ≈ template en maths (AUC 0,50). Spearman avec l'ordre attendu : 0,27 (maths), 0,52 (final) |
| Stabilité de la grille IA entre deux passages | À mesurer : objectif, moins de 5 points d'écart sur le même commit |
| Corrélation avec un classement humain | À mesurer : corrélation de Spearman sur 20 à 30 pages classées par 2 ou 3 personnes |

La grille IA de ce benchmark a été remplie par Claude, page par page à partir des captures et sans regarder les
scores maths, mais en connaissant le groupe de chaque page : l'AUC de la grille est donc moins parlante que celle des
maths, qui est aveugle. Les deux dernières lignes sont la prochaine étape ; d'ici là, le score est un indicateur, pas un
verdict.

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
[`references/method.fr.md`](skills/design-originality-kolmogorov/references/method.fr.md).

## Limites

- Le score dépend du corpus. Avec moins d'une dizaine de pages, les écarts-types sont fragiles.
- Pendant la mesure d'une page locale, les ressources externes (Google Fonts, CDN) sont bloquées pour que le résultat
  soit reproductible : la police affichée peut être celle de secours, mais la police déclarée dans le code est bien celle
  qui est comparée. Les captures `.mhtml` n'ont pas ce problème : elles contiennent les vraies polices.
- Dans un `.mhtml`, les scripts de la page ne tournent pas : le contrôle qualité y est indicatif et ne bloque pas le
  score final (mise en page figée au moment de la capture, images limitées à celles chargées pendant la capture).
- Une capture statique ne voit pas les sites construits comme une expérience de défilement (écran d'intro, contenu
  dessiné par des animations de défilement) : 11 des 20 sites primés ont dû être écartés.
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
    scripts/             snapshot.py, probe.py, originality.py, grid.py, report.py, i18n.py
    references/          method.md (+ method.fr.md), rubric.json, cliches.txt
      i18n/              fr.json, en.json (textes des rendus, un fichier par langue)
benchmarks/              corpus, scores, grilles, historique, images
```

## Licence

MIT — voir [LICENSE](LICENSE). Projet de [Kalann](https://github.com/kalann-tech).
