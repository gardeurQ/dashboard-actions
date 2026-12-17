---
name: conclusion-action
description: Rédiger la conclusion de l'onglet Récap d'une action (lecture court, moyen et long terme, ce qu'on peut espérer et le risque), en s'appuyant sur les chiffres du dashboard et sur les dernières nouvelles trouvées sur internet. À utiliser quand l'utilisateur demande « la conclusion », « est-ce un bon investissement », « combien je peux espérer » pour une société.
user-invocable: true
---

# Conclusion d'une action (onglet Récap)

Dossier du dashboard : le dossier de travail qui contient `AGENTS.md` et `update.py`.

1. **Données à jour** : `python3 tools/refresh.py TICKER` (s'il échoue, continue avec les données enregistrées et dis-le).
2. **Lis la valeur** dans `data/recap.json` : chaque donnée avec son verdict, les notes par horizon (`horizons`), les projections (`projection` : hypothèses, tableau à 1, 3 et 5 ans, « 1 000 € dans 5 ans »), le risque (`risk`). Lis aussi les estimations des analystes dans `data/overview.json` (`estimates`). **Ne recalcule pas ces chiffres** : ils viennent de barèmes fixes.
3. **Vérifie le contexte sur internet** (ouvre les pages) : nouvelles des 3 derniers mois, résultats récents, avertissements, changements de dirigeants, procès, régulation, et ce que disent les analystes (si `estimations/<TICKER>.txt` est vide ou ancien, applique d'abord /estimations-action).
4. **Écris** `recap_ai/<TICKER>.md` (remplace l'ancien), en français simple, 300 à 450 mots :
   - première ligne en italique : `*Rédigé par l'agent le AAAA-MM-JJ, à partir des chiffres du dashboard et de recherches sur internet.*`
   - `### En bref` : 2 ou 3 phrases ;
   - `### Court, moyen et long terme` : une phrase par horizon, avec sa note /10 et la raison ; ajoute ce que les nouvelles changent, s'il y a lieu ;
   - `### Ce qu'on peut espérer, et le risque` : scénario central à 5 ans, fourchette pessimiste–optimiste (pour 1 000 €), ce qui ferait basculer vers l'un ou l'autre, niveau de risque, volatilité, pire baisse passée ;
   - `### Ce qu'il faut surveiller` : 3 à 5 points datés si possible (prochaines publications, catalyseurs) ;
   - `### Sources` : liens des pages utilisées.
   Pas de « achetez » ni « vendez » ; les projections sont des scénarios ; termine par une phrase disant que ce n'est pas un conseil.
5. `python3 update.py` : la conclusion apparaît dans l'onglet Récap.
6. **Réponds** avec un résumé de la conclusion en 5 lignes et rappelle que tu n'es pas conseiller financier.
