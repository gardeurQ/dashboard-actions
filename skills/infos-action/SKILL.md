---
name: infos-action
description: Chercher les dernières nouvelles et les prochaines échéances d'une action (résultats, dividendes, assemblée, annonces, consensus), sans modifier le dashboard. À utiliser quand l'utilisateur demande les news, les infos, les prochains résultats ou le calendrier d'une action.
user-invocable: true
---

# Prochaines échéances et dernières nouvelles d'une action

Dossier du dashboard : le dossier de travail qui contient `AGENTS.md`. Cette commande ne réécrit pas la fiche.

1. Si la valeur est suivie : `python3 tools/refresh.py TICKER` (relève les dates de résultats et de dividende, et les titres récents, sur Yahoo Finance), puis lis les lignes de la valeur dans `data/events.json` et `data/news.json`. Si le script échoue, continue sans.
2. Cherche et **ouvre** les sources :
   - **prochaines dates** : agenda financier du site investisseurs de la société (source à privilégier), sinon Zonebourse / MarketScreener (rubrique agenda) : résultats, chiffre d'affaires, assemblée générale, détachement du dividende, journée investisseurs ;
   - **nouvelles des 30 derniers jours** : communiqués de la société, presse financière (Les Echos, Zonebourse, Boursorama, Reuters) ;
   - **consensus** : évolution récente des objectifs de cours et des recommandations d'analystes, en précisant la source et la date.
3. Ajoute dans `agenda/<TICKER>.txt` chaque date confirmée par la société qui n'y est pas encore (une ligne « AAAA-MM-JJ | événement | source »), puis `python3 update.py` : elles apparaissent dans l'onglet « Agenda et nouvelles ».
4. Réponds en français, en trois parties courtes :
   - **Prochaines échéances** : tableau date · événement · source (indique « date estimée » si elle n'est pas officielle) ;
   - **Dernières nouvelles** : 3 à 6 points datés, avec leur effet possible sur la fiche ;
   - **Ce qui change pour la fiche** : rien, ou ce qu'il faudrait mettre à jour. Propose `/maj-action` si une mise à jour s'impose.
5. Liens des sources à la fin. Pas de recommandation d'achat ou de vente ; rappelle que tu n'es pas conseiller financier.
