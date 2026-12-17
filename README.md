# Dashboard d'analyse d'actions, piloté par un agent IA local

Projet personnel. Un tableau de bord qui suit 35 actions (Europe et États-Unis) et tourne entièrement sur mon ordinateur :

- une **page web** (8 onglets : vue d'ensemble, fondamentaux, valorisation, court terme, agenda et nouvelles, récap…) ;
- un **serveur Python local** qui fait marcher les boutons (actualiser, ajouter, supprimer, rapport) ;
- un **agent IA** (OpenClaw) avec ses consignes et 9 compétences, qui rédige les analyses à partir de sources publiques ;
- un **modèle de langage local** (Ollama, `gpt-oss:20b`) qui rédige la synthèse des rapports à partir des seuls chiffres du dashboard.

Rien n'est un conseil d'investissement : les avis sont limités à des libellés neutres (« Positif », « Neutre »…) et les scénarios de valorisation sont des hypothèses.

## Comment ce projet a été fait

Le code a été écrit par Claude (Anthropic), à partir de mes besoins et de mes spécifications. Mon travail :

- **le besoin et les spécifications** : quels onglets, quels indicateurs, quelles règles pour l'agent (faits sourcés uniquement, pas de recommandation d'achat ou de vente, contrôle des données douteuses) ;
- **l'installation et la configuration** d'OpenClaw et d'Ollama, et le branchement de l'agent sur le dashboard ;
- **les tests** à l'usage et **les corrections** demandées jusqu'à un résultat fiable ;
- **la relecture** du code produit, pour pouvoir expliquer et défendre chaque partie.

## Architecture

```
                ┌──────────────── navigateur (http://localhost:8765) ────────────────┐
                │  dashboard.html + page/*.js (D3)        boutons → POST /api/...   │
                └──────────────────────────────┬─────────────────────────────────────┘
                                               │  127.0.0.1 uniquement, origine vérifiée
                                    ┌──────────▼──────────┐
                                    │      serve.py       │  un seul traitement à la fois (verrou)
                                    └──┬────────┬──────┬──┘
              tools/refresh.py ────────┘        │      └──────── openclaw agent --message "…"
              (Yahoo Finance)                   │                (compétences skills/*, AGENTS.md)
                     │                          │                          │
                     ▼                          ▼                          ▼
           overrides/live/<T>.json      tools/report.py ── Ollama    analyses/<T>.json
                     │                  (synthèse locale)            nouvelles/<T>.json
                     │                                               (contrôlés avant usage)
                     ▼                                                     │
  fiches/<T>.json ──► tools/build_data.py ──► data/*.json, *.csv ──► calculs (recap, overview,
  (données sourcées)   + tools/overrides.py                           court terme, contrôle)
                                                                            │
                                                                            ▼
                                                              tools/build_page.py → dashboard.html
```

`python3 update.py` enchaîne toute la chaîne : construction des données, calculs, contrôle, génération de la page.

### Les fiches

Chaque valeur a sa fiche, `fiches/<CODE>.json` : en-tête de la société, cours mensuels, exercices et ligne « 12 mois », dernier trimestre, comparaison avec les concurrents, trois scénarios d'actualisation, avantage concurrentiel noté et textes d'analyse sourcés. Le format est décrit dans `tools/fiches.py` et contrôlé à chaque construction (colonne inconnue, scénario manquant, date invalide…).

### Les données locales, appliquées dans l'ordre (`tools/overrides.py`)

1. `overrides/exclus.txt` : valeurs masquées ;
2. `analyses/<CODE>.json` : analyses rédigées par l'agent, validées par `tools/analyse_import.py` (libellés d'avis autorisés, rubriques connues, pas de texte d'exemple laissé, notes de 1 à 5). Une analyse invalide est ignorée et signalée ;
3. `overrides/live/<CODE>.json` : données téléchargées sur Yahoo Finance. Elles ne sont prises que si leurs cours recoupent ceux de la fiche (même place de cotation, même devise) ;
4. `overrides/prices.json` : dernier cours saisi à la main ; les multiples liés au cours (PER, rendements, VE/EBITDA) sont recalculés ;
5. `agenda/<CODE>.txt` : dates ajoutées à la main.

### Garde-fous sur l'IA

- Le serveur n'envoie à l'agent qu'un message fixe, avec le code de la valeur (validé) et son nom lu dans les données. Aucun texte venant de la page n'entre dans ce message.
- Les consignes (`AGENTS.md`) limitent l'agent aux fichiers de données, lui interdisent les chiffres sans source et les recommandations, et lui imposent de relancer les contrôles.
- Ce que l'agent écrit passe par un validateur avant d'apparaître dans la page.
- `tools/controle.py` signale les chiffres douteux (erreur d'unité ou de devise, valeur extrême, cours ancien) dans un bouton « Points à vérifier ».
- Si Ollama ne répond pas, la synthèse est assemblée par des règles fixes.

## Sécurité du serveur local

- Écoute sur `127.0.0.1` uniquement.
- Les requêtes POST venant d'une autre origine sont refusées (protection contre un site qui tenterait d'appeler le serveur depuis le navigateur).
- Codes de valeur et symboles Yahoo validés par expressions régulières avant tout usage.
- Seuls `dashboard.html`, `data.js`, `page/` et `reports/` sont servis : pas de fichier de configuration ni de remontée de dossier (`..`).
- Les scripts sont lancés sans shell (liste d'arguments) et avec un délai maximum.
- Un verrou empêche deux opérations d'écrire en même temps ; une seule tâche d'agent à la fois.
- Aucun secret dans le dépôt : Yahoo Finance et Ollama ne demandent pas de clé.

Ces points sont couverts par `tests/test_serve.py`.

## Installer et lancer

Python 3.10 ou plus.

```
./install.sh        # Windows : install.bat — crée .venv et installe requirements.txt (yfinance)
./start.sh          # Windows : start.bat  — reconstruit les données et ouvre http://localhost:8765
```

Au premier lancement, `actions.txt`, `symbols.json` et `config.json` sont créés à partir de `defaults/` (ce sont des réglages propres à chaque installation, non versionnés).

Avec l'agent : copier le dossier dans le workspace OpenClaw (par exemple `~/.openclaw/workspace-dashboard/`) ; `AGENTS.md` et `skills/` y sont lus automatiquement. Le modèle Ollama se règle dans `config.json` (`ollama_model`).

## Tests

```
pip install -r requirements-dev.txt
python3 -m pytest
```

| Fichier | Ce qui est testé |
|---|---|
| `tests/test_serve.py` | Fichiers servis, refus des autres origines, validation des codes et symboles, message envoyé à l'agent, une tâche à la fois |
| `tests/test_build.py` | Construction des données : ordre, identifiants stables, exclusions, analyses de l'agent, cours saisis et recalcul des multiples, données d'internet rejetées ou acceptées, fichier illisible |
| `tests/test_calculs.py` | Actualisation des flux (cas vérifiables à la main), ratios calculés depuis les comptes, score de Piotroski |
| `tests/test_analyse_import.py` | Validation de ce que rédige l'agent |
| `tests/test_fiches.py` | Format des fiches, chemins sûrs, ajout et retrait d'une valeur |
| `tests/test_real_fiches.py` | Les 35 fiches du dépôt sont valides et la construction complète passe |

Les tests n'utilisent ni internet, ni Ollama, ni l'agent : ils tournent sur un petit projet temporaire.

## Commandes utiles

```
python3 update.py                         reconstruire et contrôler
python3 tools/refresh.py ALO              actualiser une valeur depuis Yahoo Finance (--toutes : toutes)
python3 tools/add_live.py HO.PA           ajouter une valeur (symbole Yahoo)
python3 tools/remove_ticker.py HO         retirer une valeur (fiche archivée dans archive/)
python3 tools/show.py ALO                 état d'une fiche
python3 tools/dcf.py ALO                  valeur par action des trois scénarios
python3 tools/report.py ALO --html        rapport dans reports/
```

Commandes de l'agent : `/ajouter-action`, `/supprimer-action`, `/maj-action`, `/infos-action`, `/analyse-action`, `/nouvelles-action`, `/estimations-action`, `/conclusion-action`, `/rapport-action` (voir `skills/`).

## Contenu du dépôt

| Élément | Rôle |
|---|---|
| `serve.py` | Serveur local (page + boutons + lancement de l'agent) |
| `update.py` | Reconstruit tout et contrôle |
| `fiches/` | Une fiche JSON par valeur |
| `tools/` | Construction des données, calculs, téléchargement Yahoo, contrôles, rapport |
| `page/` | Code de la page (JavaScript, D3) |
| `AGENTS.md`, `skills/` | Consignes et compétences de l'agent OpenClaw |
| `analyses/`, `nouvelles/`, `estimations/` | Modèles des fichiers que rédige l'agent |
| `defaults/` | Réglages par défaut d'une nouvelle installation |
| `tests/` | Tests automatiques (pytest) |

Non versionnés : `.venv/`, les fichiers générés (`data/`, `data.js`, `dashboard.html`, `reports/`), les données téléchargées (`overrides/`) et ce que l'agent produit en local.

## Limites connues

- Yahoo Finance n'est pas une source officielle : ses définitions peuvent différer de celles des sociétés, et il bloque parfois les requêtes trop nombreuses.
- Les fiches d'origine datent de mi-novembre 2026 ; seuls les cours et les chiffres publiés après sont repris automatiquement, les textes ne sont jamais réécrits sans l'agent.
- Les outils de `tools/` sont des scripts en ligne de commande qui s'appellent entre eux, pas encore un paquet Python.
- La page n'a pas de tests automatiques.
