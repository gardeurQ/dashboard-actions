---
name: analyse-action
description: Rédiger ou mettre à jour l'analyse écrite d'une action (onglets Qualitatif et Thèse) : thèse, arguments haussiers et baissiers, risques, catalyseurs datés, scénarios, indicateurs à suivre, conférence de résultats, actionnariat, avantage concurrentiel noté face à deux concurrents, et avis. À utiliser pour une fiche créée depuis la page, ou après une publication.
user-invocable: true
---

# Analyse écrite d'une action

Dossier du dashboard : le dossier de travail qui contient `AGENTS.md` et `update.py`. Lis `AGENTS.md` (règles : pas de recommandation, avis parmi les libellés permis, faits datés et sourcés).

1. **Chiffres** : `python3 tools/show.py TICKER` (cours, exercices, 12 mois, trimestre, scénarios, prochaines dates). Si les données d'internet ont plus d'une semaine : `python3 tools/refresh.py TICKER` d'abord.
2. **Sources** (ouvre les pages, ne te fie jamais aux extraits de recherche) :
   - dernier communiqué de résultats et présentation, site investisseurs (agenda financier, document d'enregistrement universel ou rapport annuel) ;
   - compte rendu de la dernière conférence de résultats (ce que la direction a mis en avant, prévisions, inquiétudes) ;
   - deux concurrents directs (taille, marges) pour noter l'avantage concurrentiel ;
   - presse financière récente (3 derniers mois) ;
   - actionnariat et opérations des dirigeants si disponibles (AMF, SEC, rapport annuel).
3. **Écris** `analyses/<TICKER>.json` en suivant exactement `analyses/MODELE.json` (copie-le puis remplace tout le texte d'exemple) :
   - `verdict` : Positif, Positif prudent, Neutre, Négatif ou Spéculatif ; `verdict_line` : une phrase ;
   - `thesis` : 1 bloc ; `bull` et `bear` : 3 à 5 chacun, chiffrés et datés ; `risks` : 3 à 5 avec leur gravité ; `catalysts` : 3 à 5, **date écrite en toutes lettres dans le titre** (« Résultats annuels, le 26 février 2027 ») pour qu'elle apparaisse dans l'agenda ; `scenarios` : bull, base, bear ; `monitor` : 3 à 5 ; `invalidation` : up et down ; `call` : 5 blocs ; `insiders`, `redflags`, `investigate`, `valuation`, `moat_verdict` : 1 à 3 chacun ;
   - `moat` : les 7 dimensions du modèle, notes de 1 à 5 pour la société et deux concurrents nommés, avec la raison.
   - Chaque bloc factuel a un `source` précis (document et date). N'invente rien : si tu ne trouves pas une information, écris-le dans le texte.
4. **Vérifie** : `python3 tools/analyse_import.py TICKER`. Corrige toutes les ERREURS, puis relance jusqu'à « est valide ».
5. `python3 update.py` : les onglets Qualitatif et Thèse se remplissent, l'avis change dans l'en-tête, les catalyseurs datés vont dans l'agenda.
6. **Réponds** en français : l'avis et sa phrase, la thèse en 3 lignes, les 3 principaux risques, l'avantage concurrentiel (large, étroit ou faible), les prochaines dates, les sources. Rappelle que tu n'es pas conseiller financier.
