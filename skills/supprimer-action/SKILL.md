---
name: supprimer-action
description: Retirer une action du dashboard local d'actions. À utiliser quand l'utilisateur dit « supprime cette action », « retire <société> du dashboard ».
user-invocable: true
---

# Supprimer une action du dashboard

Dossier du dashboard : celui qui contient `AGENTS.md` et `update.py`.

1. Identifie la valeur (code ou nom). Si plusieurs valeurs correspondent, demande laquelle.
2. Confirme avec l'utilisateur : « Je retire <Nom> (<code>) du dashboard ; sa fiche est archivée dans archive/ et peut être restaurée. On y va ? »
3. Après accord : `python3 tools/remove_ticker.py TICKER`, puis `python3 update.py`.
4. Réponds en une ou deux phrases : la valeur retirée, le nombre de valeurs restantes, et comment la restaurer (remettre `archive/<CODE>.json` dans `fiches/`, rajouter le code dans `actions.txt`, relancer `python3 update.py`).
