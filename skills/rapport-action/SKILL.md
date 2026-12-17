---
name: rapport-action
description: Produire le rapport d'investissement d'une action du dashboard local : synthèse des chiffres, notes sur 10 par thème, note globale et fenêtre d'entrée. À utiliser quand l'utilisateur demande un rapport, une synthèse, une note ou une évaluation d'une action.
user-invocable: true
---

# Rapport d'une action

Dossier du dashboard : le dossier de travail qui contient `AGENTS.md` et `update.py`.

1. Actualise les données : `python3 tools/refresh.py TICKER` (s'il échoue, le rapport se fera avec les dernières données enregistrées : dis-le).
2. Génère le rapport : `python3 tools/report.py TICKER --html`. Il écrit `reports/RAPPORT_<TICKER>_<date>.md` (et `.html`) et affiche les notes. Il contient une synthèse (rédigée par le modèle local si Ollama répond, sinon par des règles fixes) et la liste des prochaines dates.
   **Ne recalcule pas et ne modifie pas les notes** : elles sont produites par des barèmes fixes, expliqués à la fin du rapport.
3. Lis le fichier `.md` généré, puis réponds en français :
   - la synthèse du rapport ;
   - note globale /10 et fenêtre d'entrée /10, en une phrase chacune (ce qu'elles veulent dire) ;
   - le tableau des notes par thème, tel quel ;
   - 3 points forts et 3 points faibles tirés du rapport, chiffrés ;
   - le tableau des prochaines dates ;
   - le chemin du fichier du rapport.
4. Rappelle qu'une fenêtre d'entrée élevée veut seulement dire que le cours est bas par rapport à son historique, que les notes sont des indicateurs et non un conseil, et que tu n'es pas conseiller financier.
