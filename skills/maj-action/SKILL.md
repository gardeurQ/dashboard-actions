---
name: maj-action
description: Mettre à jour une action du dashboard local avec les informations du jour (dernier cours, nouvelle publication, actualités). À utiliser quand l'utilisateur dit « update cette action », « mets à jour <société> ».
user-invocable: true
---

# Mettre à jour une action avec les informations du jour

Dossier du dashboard : le dossier de travail qui contient `AGENTS.md` et `update.py`. Lis `AGENTS.md` (règles et format des fiches).

1. **Lire l'état actuel** : `python3 tools/show.py TICKER`. Note la date du dernier cours, le dernier trimestre intégré et les prochaines dates prévues.
2. **Actualiser les chiffres depuis internet** : `python3 tools/refresh.py TICKER`. Le script récupère le dernier cours, l'historique, les multiples, une publication plus récente que la fiche s'il y en a une, les prochaines dates et les nouvelles, puis reconstruit le dashboard.
   - S'il affiche « ERREUR » (pas d'internet, Yahoo refuse) : trouve la dernière clôture toi-même (Boursorama, ABC Bourse, stockanalysis.com) et enregistre-la avec `python3 tools/set_price.py TICKER COURS AAAA-MM-JJ "source"`.
   - S'il affiche « ATTENTION … ne recoupent pas » : le symbole de `symbols.json` est faux ; corrige-le et relance.
3. **Nouvelles depuis la dernière mise à jour** : lis `data/news.json` (lignes de la valeur), puis cherche et **ouvre** les communiqués et articles : résultats, avertissements, objectifs, dividendes, rachats, acquisitions, changements de dirigeant, prochaines dates.
4. **S'il y a une nouvelle publication** (le dashboard affiche alors « Nouveaux chiffres repris d'internet » dans l'onglet Fondamentaux) : réécris les textes devenus faux avec la compétence `analyse-action` : fichier `analyses/<TICKER>.json` (il remplace les rubriques qu'il contient ; thèse, points forts et faibles, risques, catalyseurs datés, avis si les faits le justifient), puis mets `fiche_q_end` de `symbols.json` à la date de clôture du trimestre intégré.
   Ajoute les dates confirmées (assemblée, journée investisseurs) dans `agenda/<TICKER>.txt`.
5. `python3 update.py` jusqu'à « Tout est en ordre ».
6. **Réponse courte** : nouveau cours et variation depuis la fiche précédente, ce qui a changé (ou « rien de nouveau »), prochaines dates, sources avec liens. Rappelle que tu n'es pas conseiller financier.
