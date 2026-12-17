---
name: ajouter-action
description: Ajouter une nouvelle action au dashboard local d'actions (créer sa fiche complète à partir de sources publiques). À utiliser quand l'utilisateur dit « ajoute cette action », « ajoute <société> au dashboard ».
user-invocable: true
---

# Ajouter une action au dashboard

Dossier du dashboard : le dossier de travail qui contient `AGENTS.md` et `update.py`. Lis `AGENTS.md` avant de commencer : il décrit le format d'une fiche et les règles.

1. **Identifier la valeur et son symbole Yahoo Finance** (fr.finance.yahoo.com) : place principale et devise de cotation. Suffixes : .PA Paris, .AS Amsterdam, .BR Bruxelles, .DE Francfort, .MI Milan, .MC Madrid, .L Londres, .SW Zurich, .WA Varsovie ; rien pour les États-Unis. En cas de doute (plusieurs cotations, homonymes), demande à l'utilisateur.
2. **Créer la fiche avec les chiffres** : `python3 tools/add_live.py SYMBOLE [CODE]` (ex. `python3 tools/add_live.py OR.PA OR`). Cela crée `fiches/<CODE>.json`, télécharge cours, exercices, douze mois, trimestre, multiples, dates et nouvelles, et ajoute des scénarios automatiques.
   Si le script échoue (Yahoo injoignable ou valeur absente), utilise l'ancienne méthode : `python3 tools/new_ticker.py TICKER "Nom" DEVISE` et remplis chaque « À COMPLÉTER » avec des données sourcées (stockanalysis.com, communiqués).
3. **Rédiger l'analyse** : applique la compétence `analyse-action` (fichier `analyses/<CODE>.json` à partir de `analyses/MODELE.json`, vérifié par `python3 tools/analyse_import.py CODE`). Les chiffres restent ceux de Yahoo : ne les recopie pas.
4. **Contrôler** : `python3 update.py`. Recommence jusqu'à « Tout est en ordre ».
5. **Répondre à l'utilisateur** en français : la valeur ajoutée, l'avis, le cours, le PER, les trois scénarios (en précisant que ce sont des hypothèses automatiques si tu ne les as pas revues), les prochaines dates, les sources utilisées et ce que tu n'as pas trouvé. Propose `/rapport-action`. Rappelle que tu n'es pas conseiller financier.
