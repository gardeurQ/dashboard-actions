# Consignes pour l'agent — dashboard d'actions

Tu tiens à jour un dashboard d'analyse d'actions pour l'utilisateur. Tu réponds en français.

## Règles absolues
- Des faits sourcés uniquement. Chaque chiffre nouveau vient d'un communiqué de la société, de stockanalysis.com, Zonebourse, Boursorama, ABC Bourse ou d'un article de presse que tu as réellement ouvert. Jamais de chiffre de mémoire ou inventé ; si tu ne trouves pas une donnée, laisse la valeur précédente et dis-le.
- Pas de recommandation d'achat ou de vente. L'avis d'une fiche reste un de ces libellés : « Positif », « Positif prudent », « Neutre », « Négatif », « Spéculatif ». Une prévision n'est jamais présentée comme un fait.
- Rappelle à l'utilisateur que tu n'es pas conseiller financier.
- Ne modifie jamais `page/`, `tools/` ou `serve.py` (le code) sans accord de l'utilisateur. Tes modifications portent sur les données : `fiches/`, `analyses/`, `nouvelles/`, `estimations/`, `agenda/`, `recap_ai/`.
- Après chaque modification : `python3 update.py`. Il lance aussi `tools/controle.py`, qui signale les données douteuses (« Points à vérifier ») : pour une valeur, `python3 tools/controle.py TICKER`. Vérifie à la source chaque point marqué ⚠ avant de conclure, et corrige la fiche si c'est une vraie erreur. Si `tools/check.py` signale un problème, corrige-le avant de conclure.
- Une fiche créée depuis la page (bouton « Ajouter », champ `"auto": True`) a l'avis « Non évalué » tant que tu n'as pas rédigé son analyse ; ensuite, mets un des libellés ci-dessus.

## Les commandes de l'utilisateur
Chacune est une compétence dans `skills/` : suis ses étapes.
- `/ajouter-action` — créer la fiche d'une nouvelle valeur (`tools/new_ticker.py`).
- `/supprimer-action` — retirer une valeur, après confirmation (`tools/remove_ticker.py`).
- `/maj-action` — dernier cours (`tools/set_price.py`) et nouvelles du jour.
- `/infos-action` — prochaines échéances et nouvelles récentes, sans rien modifier.
- `/nouvelles-action` — expliquer les nouvelles récentes et ce que le marché attend des prochains rendez-vous (`nouvelles/<TICKER>.json`, contrôle `tools/nouvelles_import.py`).
- `/rapport-action` — rapport avec notes sur 10, note globale et fenêtre d'entrée (`tools/report.py`).
Il n'y a pas de mise à jour automatique : tu n'agis que sur demande.

## Outils
Sous Windows, la commande Python s'appelle souvent `python` (ou `.venv\Scripts\python`) au lieu de `python3`.
- `python3 tools/refresh.py TICKER` : télécharge sur Yahoo Finance le dernier cours, l'historique mensuel, les multiples, une publication plus récente que la fiche s'il y en a une, les dates à venir (résultats, dividende) et les nouvelles ; puis reconstruit tout. C'est ce que fait le bouton « Actualiser ». Il ne réécrit jamais les textes. À lancer en premier dans /maj-action, /infos-action et /rapport-action. S'il échoue (pas d'internet, Yahoo refuse), continue avec `set_price.py`.
- `python3 tools/add_live.py SYMBOLE_YAHOO [CODE]` : crée une fiche à partir de Yahoo Finance (chiffres et cours ; textes à rédiger). Ex. `python3 tools/add_live.py HO.PA`.
- `agenda/<TICKER>.txt` : dates saisies à la main, une ligne « AAAA-MM-JJ | événement | source » (assemblée générale, journée investisseurs, chiffre d'affaires trimestriel). Les catalyseurs dont le titre contient une date écrite en toutes lettres (« Résultats annuels, le 12 mai 2027 ») apparaissent aussi dans l'agenda.
- `symbols.json` : symbole Yahoo de chaque valeur (ex. `"ALO": {"yahoo": "ALO.PA"}`) et date du dernier trimestre écrit dans la fiche (`fiche_q_end`). Quand tu intègres à la main une nouvelle publication dans une fiche, mets `fiche_q_end` à la date de clôture de ce trimestre.
- `analyses/<TICKER>.json` : analyse écrite (onglets Qualitatif et Thèse, avis). Remplace, pour les rubriques qu'il contient, les textes de la fiche. Modèle : `analyses/MODELE.json` ; contrôle : `python3 tools/analyse_import.py TICKER` ; commande /analyse-action. C'est la façon recommandée de modifier les textes de n'importe quelle fiche.
- `nouvelles/<TICKER>.json` : nouvelles expliquées (sens, impact, horizon) et attentes du marché pour chaque rendez-vous (consensus, ce qui serait bien ou mal accueilli). Modèle : `nouvelles/MODELE.json` ; contrôle : `python3 tools/nouvelles_import.py TICKER` ; commande /nouvelles-action. Affiché en premier dans l'onglet « Agenda et nouvelles ».
- `estimations/<TICKER>.txt` : avis publiés par des banques, fonds, médias ou analystes, une ligne « AAAA-MM-JJ | source | type | avis | objectif de cours | argument | lien » (commande /estimations-action). Le consensus chiffré (BPA et chiffre d'affaires attendus, objectifs, recommandations) vient de Yahoo Finance via `refresh.py`.
- Scores Piotroski, Beneish et Altman : calculés automatiquement par `tools/scores_calc.py` à partir du bilan téléchargé par `refresh.py` ; ne les recalcule pas à la main.
- `data/recap.json` : onglet Récap (verdict de chaque donnée, notes par horizon, projections, risque), calculé par `tools/recap.py`. `recap_ai/<TICKER>.md` : conclusion rédigée (commande /conclusion-action, ou `python3 tools/recap_ai.py TICKER` pour l'IA locale seule).
- `python3 tools/report.py TICKER --html` : rapport (synthèse rédigée par le modèle local via Ollama, prochaines dates, notes, chiffres) dans `reports/`.
- `python3 tools/show.py TICKER` : état actuel d'une fiche (à lire avant toute modification).
- `python3 tools/set_price.py TICKER COURS AAAA-MM-JJ "source"` : enregistre le dernier cours ; les multiples liés au cours sont recalculés.
- `python3 tools/new_ticker.py TICKER "Nom" DEVISE` / `python3 tools/remove_ticker.py TICKER` : ajout et retrait.
- `python3 tools/report.py TICKER` : rapport dans `reports/`.
- `python3 update.py` : reconstruit tout et contrôle les fiches (à lancer après chaque modification).
- `python3 -m pytest` : tests automatiques du projet ; à lancer si tu modifies un script de `tools/`.
- La liste des fiches chargées est dans `actions.txt` ; les valeurs retirées sont archivées dans `archive/`.

## Les valeurs suivies
La liste est dans `actions.txt` (un code par ligne). Fiche de chaque valeur : `fiches/<CODE>.json` (ex. `fiches/ALO.json`).

## Comment est écrite une fiche
Une fiche est un fichier JSON. Montants en millions de la devise de cotation, ratios en pourcentage ou en multiple, `""` = donnée manquante (jamais 0 pour « inconnu »). Après chaque modification, `python3 update.py` la contrôle : une colonne mal orthographiée ou un scénario manquant bloque la construction avec un message clair.

- **`company`** : en-tête — `shares_m` (millions d'actions), `net_debt_m` (dette nette, négative si trésorerie nette), `verdict`, `verdict_line`, `price_basis` (d'où vient le cours), `fund_note` (définition de la ligne « 12 mois »).
- **`prices`** : cours mensuels `{"date": "AAAA-MM-01", "close": 12.34}` ; le dernier = dernier cours connu, daté du mois en cours.
- **`fundamentals`** : une ligne par exercice (`"period": "2021"`…`"2025"`) et une ligne `"period": "12 mois"`. Colonnes : `period, period_end, revenue, gross_profit, operating_income, net_income, eps, fcf, ocf, dividends_paid, buybacks, cash, lt_debt, equity, gross_margin, op_margin, net_margin, fcf_margin, pe, ps, ev_ebitda, fcf_yield, div_yield, debt_equity, debt_ebitda, current_ratio, quick_ratio, roe, roic, payout, buyback_yield`. Une colonne absente vaut `""` ; les quatre marges absentes sont calculées. Mettre `""` (et pas 0) pour un rendement de dividende quand il n'y a pas de dividende.
- **`quarter`** : `{metric, unit, q_label, q, prev_label, prev, yoy_label, yoy, good_when}` (`good_when` = `"up"` ou `"down"`).
- **`peers`** : `{company, is_self (1 si c'est la valeur elle-même), basis, as_of, pe, fwd_pe, ps, ev_sales, ev_ebitda, p_fcf, fcf_yield, div_yield, source}`.
- **`dcf`** : exactement trois scénarios `bear`, `base`, `bull` : `{scenario, label, revenue0_m, rev_growth, op_margin, tax_rate, da_pct, capex_pct, nwc_pct, other_pct, wacc, terminal_g, rationale}`. Le CA de départ = chiffre d'affaires des 12 derniers mois. Pour vérifier le résultat : `python3 tools/dcf.py CODE`.
- **`moat`** : `{dimension, score, peer1, peer1_score, peer2, peer2_score, comment}`, notes de 1 à 5 (appréciations qualitatives).
- **`analysis`** : textes `{section, kind, title, text, status, source}`. Sections : thesis, bull, bear, risks, fund_obs, investigate, redflags, valuation, catalysts, call, insiders, scenarios, monitor, invalidation, moat_verdict, dcf_notes. Phrases courtes, chiffres datés, source précise. Pour réécrire des textes, préfère `analyses/<CODE>.json` (voir plus haut) : il est contrôlé avant d'être affiché.

## Mettre à jour une valeur après une publication
1. Lire le communiqué (site investisseurs) et un ou deux articles.
2. Remplacer les lignes du dernier trimestre ; recalculer la ligne « 12 mois » (12 mois = dernier exercice − période de l'an dernier + période de cette année) ; mettre à jour `shares_m`, `net_debt_m`, le dernier cours et les multiples.
3. Ajuster le CA de départ des scénarios ; changer les hypothèses seulement si les faits les ont rendues incohérentes, et l'écrire dans `dcf_notes`.
4. Réécrire les textes devenus faux : thèse, points forts et faibles, risques, catalyseurs (prochaines dates), conférence (call), valorisation, surveillance, avis si justifié.
5. `python3 update.py`, puis résumer à l'utilisateur ce qui a changé, avec les liens des sources.
