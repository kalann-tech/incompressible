---
name: design-originality-kolmogorov
description: "Mesure de façon reproductible l'originalité d'une page web ou d'une landing (Next.js, React, HTML…) face à un corpus de pages de référence : contrôle qualité et responsive dans Chrome, scores mathématiques (atypicité, Vendi score, compression, surprisal), grille IA fixe versionnée, historique, et rapport HTML/PDF/PNG mis en forme. À utiliser dès qu'on demande si un site « fait template », « fait IA », est générique, original, ou se démarque de shadcn / Vercel / Tailwind, ou pour comparer plusieurs sites et suivre l'évolution d'un design dans le temps. Les rapports sont rendus dans la langue de l'utilisateur (français, anglais, extensible). Also use when asked in English whether a site “looks like a template”, “looks AI-generated”, is generic or original."
---

# design-originality-kolmogorov — audit d'originalité web (maths + grille IA)

Ce skill répond à « ce site est-il original ? » avec des **chiffres reproductibles**, pas une impression.
Il combine trois mesures, affichées séparément puis combinées :

| Étape | Quoi | Nature |
|---|---|---|
| 1. Qualité | Débordements, meta viewport, erreurs JS, cibles tactiles, petits textes, contraste WCAG, sur 4 largeurs | Déterministe, **bloquante** |
| 2. Maths | Similarité par couche (structure, style, visuel, texte) avec chaque page du corpus → atypicité, plus proche voisin, Vendi score, surprisal, clichés | Déterministe, relative au corpus |
| 3. Grille IA | 19 questions oui / non / incertain, versionnées, preuve obligatoire | Jugement cadré |
| 4. Score final | O = (T + G) / 2, **seulement si l'étape 1 passe** | — |
| 5. Historique | Une ligne JSON par audit (`history.jsonl`) | — |

Pourquoi les deux : les maths sont stables mais aveugles au sens ; l'IA est plus fine mais varie d'un passage à l'autre.
Le détail des formules, vulgarisé, est dans `references/method.md` : lis-le si l'utilisateur demande « comment c'est calculé ».

## Langue des rendus

Tout ce que l'utilisateur lit (rapports HTML / PDF / PNG, questions de la grille, messages) doit être **dans sa langue**.
- Passe `--lang <code>` à `grid.py` et `report.py` avec la langue de la conversation (`fr`, `en`…). Sans `--lang`, les scripts
  prennent `ORIGINALITY_LANG`, puis la langue du système, puis l'anglais.
- Rédige les preuves de la grille (`evidence`, `distinctive`) et ton résumé final dans cette même langue.
- Langues fournies : `references/i18n/fr.json` et `en.json`. Pour une autre langue, copie `en.json` vers
  `references/i18n/<code>.json`, traduis les valeurs (pas les clés ni les `{paramètres}`), puis passe `--lang <code>`.
  Une clé non traduite retombe sur l'anglais.
- La langue ne change **aucun score** : `scores.json`, les grilles et l'historique ne contiennent que des codes neutres
  (`section:hero`, `present`…). Un même audit peut être rendu en plusieurs langues sans rien recalculer.
- À ne pas confondre avec `--locale` de `probe.py` : c'est la langue du **navigateur** pendant la mesure (celle que le site reçoit).
  Elle fait partie de la mesure : choisis celle du public du site et garde la même pour tout le corpus (défaut : `fr-FR`).

## Prérequis

- Python 3 avec `playwright`, `numpy`, `Pillow` (`pip install playwright numpy pillow`), et un Chrome/Chromium
  (`/usr/bin/google-chrome` est utilisé s'il existe ; sinon `CHROME_PATH=...` ou `python -m playwright install chromium`).
- Les pages doivent être servies en local (`npm run dev`, `npx serve dist`, `python -m http.server`…).
  Par défaut, la sonde **bloque toute requête hors localhost** pour que la mesure soit reproductible ;
  `--allow-external` lève ce blocage (à éviter pour comparer des audits entre eux).

## Déroulé

### 0. Constituer le corpus
L'originalité est **relative** : il faut la page à auditer + des pages de comparaison.
- Minimum 3 pages, **8 ou plus recommandées** (le T-score repose sur un écart-type).
- Choisis le corpus selon la question : templates du même écosystème (shadcn, Vercel, Cruip, Tailwind UI…),
  concurrents directs, ou anciennes versions du même site.
- Pour un repo : cloner, `npm install`, lancer le serveur de dev sur un port libre, sonder, arrêter.
  Les variables d'environnement manquantes peuvent être remplacées par des valeurs factices si la page publique n'en dépend pas.
- Garde le même corpus d'un audit à l'autre pour pouvoir comparer dans l'historique (l'identifiant du corpus est enregistré).
- **Sites en ligne** (concurrents, vraies landings, sites primés) : capture-les une fois en `.mhtml` avec `snapshot.py`,
  sur une machine qui a accès au web, puis sonde les fichiers hors ligne. La mesure est fidèle (vraies polices, vraies images)
  et reproductible (le fichier ne change plus). Les `.mhtml` restent privés : ne publie que `manifest.json`.
  ```bash
  python scripts/snapshot.py urls.csv --out snapshots/          # urls.csv : name,group,url
  python scripts/probe.py --manifest snapshots/manifest.json --out runs/
  ```
  Dans un `.mhtml`, les scripts de la page ne tournent pas : le contrôle qualité y est donc partiel (pas d'erreurs JS,
  mise en page figée telle qu'au moment de la capture).
- **Groupes** : donne à chaque page une étiquette `--group` (`target` pour la page auditée, `template`, `saas`, `award`…).
  Avec plusieurs groupes, le benchmark ajoute une validation par groupes connus (moyennes, AUC primés vs templates,
  corrélation de Spearman avec l'ordre attendu template < SaaS < primé).

### 1. Sonder chaque page
```bash
python scripts/probe.py http://127.0.0.1:3000/ --name ma-page --out runs/ma-page --group target [--locale en-US]
```
Produit `probe.json` (mesures qualité + empreintes) et des captures (`desktop_full.png`, `mobile_full.png`, `*_viewport.png`).
Regarde `desktop_viewport.png` pour vérifier que la page s'est bien rendue (pas d'écran d'erreur, pas de page vide).
Si la page est cassée à cause de l'environnement (variable manquante, API locale absente), corrige l'environnement plutôt que de noter le site.

### 2. Calculer les maths
```bash
python scripts/originality.py runs --out runs/scores.json
```
Affiche, pour chaque page : qualité, atypicité, T-score, plus proche voisin, séquence de sections détectée.

### 3. Remplir la grille IA (toi)
Pour chaque page à noter :
```bash
python scripts/grid.py template ma-page --lang fr > grids/ma-page.json
```
Le gabarit contient les questions et les règles dans la langue demandée. Remplis `grids/ma-page.json` en regardant `desktop_full.png` et `mobile_full.png` (Read sur les images) et, si besoin, le code.
Règles, à respecter strictement pour que la grille reste stable d'un audit à l'autre :
- **Remplis la grille avant de lire `scores.json`**, pour ne pas être influencé par les chiffres.
- Valeurs autorisées, identiques dans toutes les langues : `present`, `absent`, `uncertain`. `present` exige une preuve précise (section, texte exact, classe CSS).
- Un motif ne compte que s'il ressemble à un **réglage par défaut non choisi**. Un dégradé, une serif ou un thème sombre voulus et cohérents avec la marque = `absent`.
- Ce que tu ne vois pas = `uncertain`, jamais deviné.
- `distinctive` : 0 à 3 choix délibérés et distinctifs, avec preuve (affichés, non notés).
Vérifie : `python scripts/grid.py score grids/ma-page.json --lang fr` (code retour 1 = grille incomplète).

### 4–5. Rapports et historique
```bash
python scripts/report.py runs/scores.json --grids grids --out rapport --target ma-page --lang fr
```
- `rapport/ma-page/report.html` + `.pdf` + `.png` : rapport détaillé (captures, qualité, atypicité, couches, plus proche voisin, surprise de chaque choix, clichés, grille, formules vulgarisées, historique).
- `rapport/benchmark.html` + `.pdf` + `.png` : classement de tout le corpus, carte de similarité, diversité (Vendi).
- `rapport/history.jsonl` : une ligne par audit. Pour suivre un projet dans le temps, passe `--history chemin/du/projet/.originality/history.jsonl`.

Livre à l'utilisateur le rapport (publie le HTML comme artifact si l'outil existe, sinon envoie le PDF/PNG) et résume en 2-3 phrases, dans sa langue :
score final, ce qui rend la page générique (tokens à faible surprise + motifs présents de la grille), et l'action qui aiderait le plus.

## Lire les résultats

- **Atypicité** = 100 − similarité moyenne aux autres pages. Ce n'est pas un jugement de goût.
- **T-score maths** : 50 = moyenne du corpus, 60 = un écart-type au-dessus.
- **Plus proche voisin ≥ 70 %** : les deux pages sont très proches.
- **Surprise (bits)** : un choix partagé par presque tout le corpus vaut ~0 bit → c'est là que la page est générique.
- **Qualité < 60 ou erreur bloquante** : pas de score final. Corriger d'abord.

## Limites (à dire à l'utilisateur quand c'est pertinent)

- Le score dépend du corpus : un petit corpus donne des écarts-types fragiles.
- Sans réseau externe, la police affichée peut être celle de secours ; c'est la police déclarée qui est comparée.
- Les poids des couches ne sont pas encore validés contre un classement humain : pour le faire, faire classer 20–30 pages par des humains et calculer une corrélation de Spearman avec le score.
