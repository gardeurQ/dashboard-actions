"""Lecture et écriture des fiches de valeurs (fiches/<CODE>.json).

Une fiche contient les données saisies à la main ou reprises d'internet pour une valeur :
  company       en-tête (nom, devise, nombre d'actions, dette nette, avis…)
  prices        cours mensuels [{date, close}]
  fundamentals  exercices et ligne « 12 mois » (colonnes F_COLS)
  quarter       dernier trimestre (Q_COLS)
  peers         comparaison avec les concurrents (P_COLS)
  dcf           trois scénarios d'actualisation (D_COLS)
  moat          avantage concurrentiel noté de 1 à 5 (M_COLS)
  analysis      textes : thèse, risques, catalyseurs… [{section, kind, title, text, status, source}]

Les lignes ne contiennent pas le code de la valeur : il est ajouté au chargement.
"""
import json
import os
from dataclasses import dataclass, field

F_COLS = ["period", "period_end", "revenue", "gross_profit", "operating_income", "net_income", "eps", "fcf", "ocf",
          "dividends_paid", "buybacks", "cash", "lt_debt", "equity", "gross_margin", "op_margin", "net_margin", "fcf_margin",
          "pe", "ps", "ev_ebitda", "fcf_yield", "div_yield", "debt_equity", "debt_ebitda", "current_ratio", "quick_ratio",
          "roe", "roic", "payout", "buyback_yield"]
Q_COLS = ["metric", "unit", "q_label", "q", "prev_label", "prev", "yoy_label", "yoy", "good_when"]
P_COLS = ["company", "is_self", "basis", "as_of", "pe", "fwd_pe", "ps", "ev_sales", "ev_ebitda", "p_fcf", "fcf_yield", "div_yield", "source"]
D_COLS = ["scenario", "label", "revenue0_m", "rev_growth", "op_margin", "tax_rate", "da_pct", "capex_pct", "nwc_pct", "other_pct",
          "wacc", "terminal_g", "rationale"]
M_COLS = ["dimension", "score", "peer1", "peer1_score", "peer2", "peer2_score", "comment"]

SECTIONS = ("prices", "fundamentals", "quarter", "peers", "dcf", "moat", "analysis")
TICKER_FILE_CHARS = set("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")


@dataclass
class Tables:
    """Toutes les lignes de toutes les valeurs, dans l'ordre de actions.txt."""
    companies: list = field(default_factory=list)
    prices: list = field(default_factory=list)
    fundamentals: list = field(default_factory=list)
    quarter: list = field(default_factory=list)
    peers: list = field(default_factory=list)
    dcf: list = field(default_factory=list)
    moat: list = field(default_factory=list)
    analysis: list = field(default_factory=list)

    def all_lists(self):
        return (self.prices, self.companies, self.fundamentals, self.quarter, self.peers, self.dcf, self.moat, self.analysis)


def fiche_path(root, ticker):
    t = ticker.upper()
    if not t or not set(t) <= TICKER_FILE_CHARS:   # le code devient un nom de fichier : pas de « .. » ni de « / »
        raise ValueError(f"Code de valeur invalide : {ticker!r}")
    return os.path.join(root, "fiches", f"{t}.json")


def read_actions(root):
    """Codes des valeurs suivies, dans l'ordre de actions.txt."""
    p = os.path.join(root, "actions.txt")
    if not os.path.exists(p):
        return []
    with open(p, encoding="utf-8") as f:
        return [l.strip().upper() for l in f if l.strip() and not l.lstrip().startswith("#")]


def write_actions(root, tickers):
    p = os.path.join(root, "actions.txt")
    header = []
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            header = [l.rstrip("\n") for l in f if l.lstrip().startswith("#")]
    with open(p, "w", encoding="utf-8") as f:
        f.write("\n".join(header + list(tickers)) + "\n")


def load_fiche(root, ticker):
    with open(fiche_path(root, ticker), encoding="utf-8") as f:
        fiche = json.load(f)
    if fiche["company"].get("ticker", "").upper() != ticker.upper():
        raise ValueError(f"fiches/{ticker}.json contient la valeur {fiche['company'].get('ticker')!r}")
    return fiche


def save_fiche(root, fiche):
    p = fiche_path(root, fiche["company"]["ticker"])
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        json.dump(fiche, f, ensure_ascii=False, indent=1)
        f.write("\n")
    return p


def new_fiche(company):
    return {"company": company, **{s: [] for s in SECTIONS}}


COLUMNS = {"prices": ["date", "close"], "fundamentals": F_COLS, "quarter": Q_COLS, "peers": P_COLS, "dcf": D_COLS, "moat": M_COLS,
           "analysis": ["section", "kind", "title", "text", "status", "source"]}
MARGINS = {"gross_margin": "gross_profit", "op_margin": "operating_income", "net_margin": "net_income", "fcf_margin": "fcf"}


def pct(part, whole):
    return "" if part in ("", None) or not whole else round(100 * part / whole, 2)


def problems(fiche):
    """Erreurs de structure d'une fiche (colonne inconnue, rubrique manquante…). Liste vide si tout va bien."""
    out = []
    co = fiche.get("company")
    if not isinstance(co, dict) or not co.get("ticker"):
        return ["« company.ticker » manquant"]
    for s, cols in COLUMNS.items():
        rows = fiche.get(s, [])
        if not isinstance(rows, list):
            out.append(f"« {s} » doit être une liste")
            continue
        for i, r in enumerate(rows, 1):
            unknown = [k for k in r if k not in cols]
            if unknown:
                out.append(f"{s}, ligne {i} : colonne(s) inconnue(s) {', '.join(unknown)}")
    for i, r in enumerate(fiche.get("prices", []), 1):
        if not str(r.get("date", ""))[:7].replace("-", "").isdigit():
            out.append(f"prices, ligne {i} : date invalide {r.get('date')!r}")
    scenarios = {r.get("scenario") for r in fiche.get("dcf", [])}
    if fiche.get("dcf") and scenarios != {"bear", "base", "bull"}:
        out.append(f"dcf : il faut les trois scénarios bear, base et bull (trouvés : {sorted(map(str, scenarios))})")
    return out


def normalize(section, row):
    """Remet les colonnes dans l'ordre attendu ; une colonne absente vaut "" (les marges absentes sont calculées)."""
    cols = COLUMNS[section]
    out = {c: row.get(c, "") for c in cols}
    if section == "fundamentals":
        for margin, part in MARGINS.items():
            if margin not in row:
                out[margin] = pct(num_or_blank(row.get(part)), num_or_blank(row.get("revenue")))
    return out


def num_or_blank(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else ""


def add_to_tables(tb, fiche):
    """Ajoute les lignes d'une fiche aux tables, en remettant le code de la valeur en première colonne."""
    errors = problems(fiche)
    if errors:
        raise ValueError(f"fiches/{fiche.get('company', {}).get('ticker', '?')}.json : " + " ; ".join(errors))
    co = fiche["company"]
    t = co["ticker"]
    tb.companies.append(co)
    for s in ("prices", "fundamentals", "quarter", "peers", "dcf", "moat"):
        getattr(tb, s).extend({"ticker": t, **normalize(s, r)} for r in fiche.get(s, []))
    rank = {}
    for r in fiche.get("analysis", []):
        rank[r["section"]] = rank.get(r["section"], 0) + 1   # rang = position dans la rubrique
        row = {"ticker": t, "section": r["section"], "rank": rank[r["section"]]}
        row.update((k, v) for k, v in r.items() if k != "section")
        tb.analysis.append(row)


def load_all(root, warn=print):
    """Charge les fiches listées dans actions.txt. Une fiche absente est signalée, pas bloquante."""
    tb = Tables()
    for t in read_actions(root):
        try:
            fiche = load_fiche(root, t)
        except FileNotFoundError:
            warn(f"ATTENTION : fiche absente : fiches/{t}.json")
            continue
        add_to_tables(tb, fiche)
    return tb


def incomplete_fields(fiche):
    """Nombre de champs « À COMPLÉTER » restant dans une fiche créée par tools/new_ticker.py."""
    return json.dumps(fiche, ensure_ascii=False).count("À COMPLÉTER")


def follow(root, ticker):
    """Ajoute la valeur à actions.txt et la retire de overrides/exclus.txt."""
    t = ticker.upper()
    acts = read_actions(root)
    if t not in acts:
        write_actions(root, acts + [t])
    ex = os.path.join(root, "overrides", "exclus.txt")
    if os.path.exists(ex):
        with open(ex, encoding="utf-8") as f:
            lines = [l for l in f.read().splitlines() if l.strip().upper() != t]
        with open(ex, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + ("\n" if lines else ""))


def unfollow(root, ticker):
    """Retire la valeur de actions.txt et range sa fiche dans archive/. Retourne False si elle n'était pas suivie."""
    t = ticker.upper()
    acts = read_actions(root)
    if t not in acts:
        return False
    write_actions(root, [a for a in acts if a != t])
    src = fiche_path(root, t)
    if os.path.exists(src):
        os.makedirs(os.path.join(root, "archive"), exist_ok=True)
        os.replace(src, os.path.join(root, "archive", f"{t}.json"))
    return True
