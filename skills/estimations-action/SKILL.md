---
name: estimations-action
description: Rassembler les estimations et avis publiés sur une action (banques, fonds, presse financière, analystes indépendants, consensus) avec leurs arguments, et les ajouter au dashboard. À utiliser quand l'utilisateur demande « les estimations », « les objectifs de cours », « ce que pensent les analystes » d'une société.
user-invocable: true
---

# Estimations et avis publiés sur une action

Dossier du dashboard : le dossier de travail qui contient `AGENTS.md` et `update.py`.

1. **Consensus chiffré** : `python3 tools/refresh.py TICKER`. Il relève sur Yahoo Finance le chiffre d'affaires et le BPA attendus pour les deux prochains exercices, les objectifs de cours (bas, moyen, haut), la répartition des recommandations et les derniers changements d'avis. Lis la valeur dans `data/overview.json` (clé `estimates`).
2. **Avis publiés, avec leurs arguments** : cherche et **ouvre** les pages (ne te fie jamais à un extrait de recherche). Vise 4 à 8 avis récents (moins de 6 mois), de sources variées et adaptées au pays de la société :
   - consensus et objectifs : Zonebourse / MarketScreener (France, Europe), Boursorama, TipRanks, MarketBeat, Nasdaq.com (États-Unis), stockanalysis.com ;
   - changements d'avis de banques rapportés par la presse : Reuters, Les Echos, Investir, Boursier.com, Bloomberg, Barron's, Handelsblatt, Parkiet / Rzeczpospolita (Pologne) ;
   - analystes et investisseurs indépendants : Morningstar (juste valeur et avantage concurrentiel), Seeking Alpha (articles signés), lettres de fonds connus, documents d'Alphavalue, AlphaValue, Kepler Cheuvreux, Oddo BHF quand ils sont cités publiquement ;
   - pour chaque avis, note : date, source (banque, fonds, média ou personne), type, avis (Achat, Neutre, Vente…), objectif de cours si donné, **l'argument principal en une phrase** (pourquoi), et le lien.
   N'invente aucun avis ni aucun chiffre. Si une page est payante, ne retiens que ce qui est visible et dis-le.
3. **Enregistrer** dans `estimations/<TICKER>.txt` (crée le fichier s'il n'existe pas), une ligne par avis :
   `AAAA-MM-JJ | source | type | avis | objectif de cours | argument | lien`
   type = banque, fonds, média, investisseur, agence, consensus, analyste ou autre. Laisse l'objectif vide s'il n'y en a pas. Garde les anciennes lignes ; supprime seulement les doublons.
4. `python3 update.py` : les avis apparaissent dans la carte « Estimations des analystes » de l'onglet Vue d'ensemble.
5. **Réponse** en français :
   - le consensus (objectif moyen et écart avec le cours, nombre d'analystes, répartition des avis, BPA et chiffre d'affaires attendus) ;
   - un tableau des avis publiés : date · source · avis · objectif · argument ;
   - les arguments des optimistes et ceux des pessimistes, en deux courtes listes ;
   - les liens des sources.
   Rappelle que ce sont des prévisions de tiers, souvent fausses à un ou deux ans, et que tu n'es pas conseiller financier.
