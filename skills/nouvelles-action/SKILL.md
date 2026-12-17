---
name: nouvelles-action
description: Expliquer les nouvelles récentes d'une action et ce que le marché attend de ses prochains rendez-vous (onglet « Agenda et nouvelles ») : pour chaque nouvelle, ce qui s'est passé, pourquoi ça compte, sens et impact ; pour chaque rendez-vous, le consensus, ce qui serait bien ou mal accueilli. À utiliser avant une publication ou quand le cours bouge fort.
user-invocable: true
---

# Nouvelles expliquées et attentes du marché

Dossier du dashboard : le dossier de travail qui contient `AGENTS.md` et `update.py`. Lis `AGENTS.md` (pas de recommandation d'achat ou de vente, faits datés et sourcés, jamais de prévision présentée comme un fait).

1. **Point de départ** : `python3 tools/show.py TICKER` (cours, prochaines dates, consensus). Lis aussi la valeur TICKER dans `data/nouvelles.json` : rendez-vous à venir, consensus de Yahoo Finance, titres de presse déjà relevés, avis d'analystes récents.
2. **Cherche sur internet les 30 derniers jours** (ouvre les articles, ne te fie jamais aux extraits de recherche) :
   - communiqués de la société (résultats, objectifs, acquisitions, nominations) ;
   - presse financière française et anglaise (Les Echos, Zonebourse, BFM Bourse, Boursorama, Reuters, Bloomberg, Financial Times…) ;
   - changements d'avis et d'objectifs de cours des banques ;
   - pour chaque prochain rendez-vous : les articles « ce qu'attendent les analystes » / « preview », le consensus.
3. **Écris** `nouvelles/<TICKER>.json` en suivant exactement `nouvelles/MODELE.json` (copie-le puis remplace tout le texte d'exemple) :
   - `resume` : 2 ou 3 phrases, ce qui fait bouger le titre en ce moment ;
   - `nouvelles` : 4 à 8 nouvelles importantes, de la plus récente à la plus ancienne. `titre` en français. `explication` : les faits chiffrés en mots simples. `pourquoi` : en quoi cela touche les bénéfices, la thèse ou les risques. `sens` : positif, négatif, neutre ou incertain (pour l'action, d'après la réaction du marché et des analystes, pas ton opinion). `impact` : fort (a fait bouger le cours de plus de 3 % ou change les bénéfices attendus), moyen, faible. `horizon` : court terme, moyen terme ou les deux. `source` et `url` réels ;
   - `attendus` : chaque rendez-vous des 3 prochains mois (résultats, chiffre d'affaires, journée investisseurs, décision réglementaire, vote d'une loi…). `attendu` : le consensus chiffré et les 2 ou 3 points que les analystes regarderont. `positif_si` / `negatif_si` : concrets, chiffrés si possible. `importance` : forte, moyenne, faible ;
   - `moteurs_hausse` et `risques_baisse` : 2 à 4 chacun, des faits ou événements datés, pas des souhaits.
   - N'invente rien : si tu ne trouves pas le consensus d'un rendez-vous, écris-le dans `attendu`.
4. **Vérifie** : `python3 tools/nouvelles_import.py TICKER`. Corrige toutes les ERREURS et relance jusqu'à « est valide ».
5. `python3 update.py` : l'onglet « Agenda et nouvelles » affiche ton explication en premier.
6. **Réponds** en français : le résumé, les 3 nouvelles les plus importantes avec leur sens, le prochain rendez-vous et ce qui serait bien ou mal accueilli. Rappelle que tu n'es pas conseiller financier.
