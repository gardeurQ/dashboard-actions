"""Applique aux fiches les données locales, dans l'ordre :

1. overrides/exclus.txt      valeurs retirées du dashboard ;
2. analyses/<T>.json         analyses rédigées par l'agent (remplacent les rubriques qu'elles contiennent) ;
3. overrides/live/<T>.json   données téléchargées par tools/refresh.py (bouton « Actualiser ») ;
4. overrides/prices.json     derniers cours saisis avec tools/set_price.py, avec recalcul des multiples liés au cours ;
5. agenda/<T>.txt            dates saisies à la main.

Toutes les modifications se font sur place dans les listes de `Tables`.
"""
import datetime as dt
import json
import os

import analyse_import
import livecalc as lc
from fiches import Q_COLS

NO_DATE = "1900-01-01"


class Context:
    """Ce qui est partagé entre les étapes : la racine du projet, les tables et les avertissements."""

    def __init__(self, root, tables, today=None, log=print):
        self.root = root
        self.tb = tables
        self.today = today or dt.date.today().isoformat()
        self.log = log
        self.warnings = []      # repris par tools/controle.py (« Points à vérifier »)
        self.events = []
        self.news = []

    def path(self, *parts):
        return os.path.join(self.root, *parts)

    def warn(self, ticker, message):
        self.warnings.append({"ticker": ticker, "message": message})

    def company(self, ticker):
        return next((c for c in self.tb.companies if c["ticker"] == ticker), None)


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def is_ttm(row):
    """Ligne « 12 mois » (et pas un exercice comme « 2025 »)."""
    return not str(row["period"]).isdigit()


def is_self_peer(row):
    return str(row.get("is_self")) in ("1", "True", "1.0")


def read_json(path, default):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------- 1. valeurs retirées
def apply_exclusions(ctx):
    p = ctx.path("overrides", "exclus.txt")
    if not os.path.exists(p):
        return
    with open(p, encoding="utf-8") as f:
        excl = {l.strip().upper() for l in f if l.strip() and not l.startswith("#")}
    if excl:
        for rows in ctx.tb.all_lists():
            rows[:] = [r for r in rows if str(r.get("ticker", "")).upper() not in excl]


# ---------------------------------------------------------------------------- 2. analyses rédigées
def apply_analyses(ctx):
    tb = ctx.tb
    for co in tb.companies:
        t = co["ticker"]
        a, problem = analyse_import.load(ctx.root, t)
        if problem:
            ctx.log("ATTENTION :", t, ":", problem)
            ctx.warn(t, "Analyse rédigée non prise en compte : " + problem +
                     " Relancez « Mettre à jour l'analyse » ou corrigez le fichier.")
        if not a:
            continue
        sections, rows, moat = analyse_import.rows_for(t, a)
        tb.analysis[:] = [r for r in tb.analysis if not (r["ticker"] == t and r["section"] in sections)] + rows
        if moat:
            tb.moat[:] = [m for m in tb.moat if m["ticker"] != t] + moat
        co["verdict"], co["verdict_line"] = a["verdict"], a["verdict_line"]
        co["analysis_date"] = a.get("date", "")


# ---------------------------------------------------------------------------- 3a. données d'internet : contrôle d'échelle
def load_live(ctx, manual_prices):
    """Lit overrides/live/<T>.json. Retourne {T: (données, fiche_automatique, dernier_mois_de_la_fiche)}.

    Pour une fiche écrite à la main, la série de Yahoo doit recouper les cours de la fiche (même place de cotation,
    même devise) ; sinon elle est ignorée. Le dernier cours de Yahoo passe dans `manual_prices` s'il est plus récent."""
    live = {}
    for co in ctx.tb.companies:
        t = co["ticker"]
        p = ctx.path("overrides", "live", f"{t}.json")
        if not os.path.exists(p):
            continue
        try:
            L = read_json(p, None)
        except ValueError:
            ctx.log("ATTENTION : fichier illisible, ignoré :", p)
            continue
        mine = {r["date"][:7]: float(r["close"]) for r in ctx.tb.prices if r["ticker"] == t and num(r["close"])}
        auto = bool(co.get("auto")) or not mine
        if not auto:
            yahoo = dict(L["monthly"])
            common = sorted(set(mine) & set(yahoo))[:-2]
            ratios = sorted(yahoo[m] / mine[m] for m in common if mine[m])
            med = ratios[len(ratios) // 2] if ratios else 1.0
            if not 0.85 <= med <= 1.15:
                ctx.log(f"ATTENTION : {t} : les cours de Yahoo ({L.get('symbol')}) ne recoupent pas ceux de la fiche "
                        f"(rapport médian {med:.2f}) : données d'internet ignorées. Vérifiez le symbole dans symbols.json.")
                ctx.warn(t, f"Les cours de Yahoo Finance ({L.get('symbol')}) ne recoupent pas ceux de la fiche (rapport {med:.2f}) : "
                            "données d'internet ignorées. Symbole faux dans symbols.json ?")
                continue
            o = manual_prices.get(t)
            if not o or o.get("date", "") < L["last"]["date"]:
                manual_prices[t] = {"close": L["last"]["close"], "date": L["last"]["date"],
                                    "source": f"Yahoo Finance ({L.get('symbol')}), relevé le {L['fetched_at'][:10]}"}
        live[t] = (L, auto, max(mine) if mine else None)
    return live


# ---------------------------------------------------------------------------- 4. derniers cours et multiples liés au cours
def ev_multiple(m, old, new, shares, net_debt):
    """Multiple de valeur d'entreprise (EV/EBITDA, EV/CA) recalculé quand le cours passe de `old` à `new`."""
    m = num(m)
    if m in (None, 0) or not shares:
        return m
    base = (old * shares + net_debt) / m   # EBITDA ou CA implicite
    return round((new * shares + net_debt) / base, 2) if base else m


def apply_price(ctx, t, o, has_live):
    tb = ctx.tb
    co = ctx.company(t)
    pr = sorted((r for r in tb.prices if r["ticker"] == t), key=lambda r: r["date"])
    old, new, d = float(pr[-1]["close"]), float(o["close"]), o["date"]
    if pr[-1]["date"][:7] == d[:7]:
        pr[-1]["close"] = new
    elif d[:7] > pr[-1]["date"][:7]:
        tb.prices.append({"ticker": t, "date": d[:7] + "-01", "close": new})
    else:
        ctx.log("ATTENTION : cours saisi plus ancien que le dernier cours de la fiche :", t)
        return
    r = new / old if old else 1.0
    shares, net_debt = num(co.get("shares_m")), num(co.get("net_debt_m")) or 0.0
    for f in tb.fundamentals:
        if f["ticker"] == t and is_ttm(f):
            for k in ("pe", "ps"):
                if num(f.get(k)) is not None:
                    f[k] = round(num(f[k]) * r, 2)
            for k in ("fcf_yield", "div_yield"):
                if num(f.get(k)) is not None:
                    f[k] = round(num(f[k]) / r, 2)
            f["ev_ebitda"] = ev_multiple(f.get("ev_ebitda"), old, new, shares, net_debt)
    for p in tb.peers:
        if p["ticker"] == t and is_self_peer(p):
            for k in ("pe", "fwd_pe", "ps", "p_fcf"):
                if num(p.get(k)) is not None:
                    p[k] = round(num(p[k]) * r, 2)
            for k in ("fcf_yield", "div_yield"):
                if num(p.get(k)) is not None:
                    p[k] = round(num(p[k]) / r, 2)
            for k in ("ev_sales", "ev_ebitda"):
                p[k] = ev_multiple(p.get(k), old, new, shares, net_debt)
            p["as_of"] = d
            p["source"] = (p.get("source") or "") + f" ; multiples ramenés au cours du {d} ({new})"
    if not has_live:
        co["price_basis"] = (co.get("price_basis") or "") + \
            f" Dernier cours mis à jour localement : {new} le {d} ({o.get('source', 'source non précisée')})."


def apply_prices(ctx, manual_prices, live):
    for t, o in manual_prices.items():
        if not ctx.company(t) or not any(r["ticker"] == t for r in ctx.tb.prices):
            if not (t in live and live[t][1]):
                ctx.log("ATTENTION : cours saisi pour une valeur inconnue :", t)
            continue
        apply_price(ctx, t, o, t in live)


# ---------------------------------------------------------------------------- 3b. données d'internet : après les cours
def days_between(a, b):
    return (lc.d(a) - lc.d(b)).days


def merge_monthly(tb, t, L, last_ym):
    """Complète les mois absents de la fiche et remplace les mois postérieurs à la fiche. Retourne {AAAA-MM: ligne}."""
    have = {r["date"][:7]: r for r in tb.prices if r["ticker"] == t}
    for ym, v in L["monthly"]:
        if ym in have:
            if last_ym is None or ym > last_ym:
                have[ym]["close"] = v
        else:
            row = {"ticker": t, "date": ym + "-01", "close": v}
            tb.prices.append(row)
            have[ym] = row
    if L["last"]["date"][:7] in have:
        have[L["last"]["date"][:7]]["close"] = L["last"]["close"]
    return have


def merge_publications(ctx, t, co, L, auto, price, shares, have):
    """Nouvelle publication : ligne « 12 mois », exercices récents, trimestre. Retourne la liste de ce qui a été repris."""
    tb = ctx.tb
    syms = read_json(ctx.path("symbols.json"), {})
    mine = [r for r in tb.fundamentals if r["ticker"] == t]
    ttm_old = next((r for r in mine if is_ttm(r)), None)
    last_annual_end = max((r["period_end"] for r in mine if not is_ttm(r)), default=NO_DATE)
    I = L.get("info") or {}
    ttm = L.get("ttm")
    taken = []

    if ttm and ttm["items"].get("revenue") and (ttm_old is None or days_between(ttm["end"], ttm_old["period_end"]) > 20):
        row = dict(ticker=t, **lc.fund_row("12 mois", ttm["end"], ttm["items"], price, shares))
        tb.fundamentals[:] = [r for r in tb.fundamentals if not (r["ticker"] == t and is_ttm(r))]
        tb.fundamentals.append(row)
        taken.append(f"douze mois clos le {lc.fr_date(ttm['end'])}")
        for d in tb.dcf:
            if d["ticker"] == t:
                d["revenue0_m"] = row["revenue"]
        it = L["quarterly"][0]["items"] if L.get("quarterly") else {}
        if it.get("total_debt") is not None or it.get("cash") is not None:
            cash = it.get("cash_sti") if it.get("cash_sti") is not None else (it.get("cash") or 0)
            co["net_debt_m"] = round((it.get("total_debt") or 0) - cash, 0)
        if I.get("shares_m"):
            co["shares_m"] = round(I["shares_m"], 1)

    def px_at(end):
        return float(have[end[:7]]["close"]) if end[:7] in have else None

    for a in sorted(L.get("annual") or [], key=lambda a: a["end"]):
        if a["items"].get("revenue") and (auto or days_between(a["end"], last_annual_end) > 20):
            per = a["end"][:4]
            if any(r["ticker"] == t and r["period"] == per for r in tb.fundamentals):
                continue
            tb.fundamentals.append(dict(ticker=t, **lc.fund_row(per, a["end"], a["items"], px_at(a["end"]), a["items"].get("shares"))))
            taken.append(f"exercice {per}")

    q_end = (syms.get(t) or {}).get("fiche_q_end") or NO_DATE
    if L.get("quarterly") and (auto or days_between(L["quarterly"][0]["end"], q_end) > 20):
        qr = lc.quarter_rows(L["quarterly"], co.get("symbol", ""))
        if qr:
            tb.quarter[:] = [r for r in tb.quarter if r["ticker"] != t]
            tb.quarter.extend(dict(ticker=t, **dict(zip(Q_COLS, r))) for r in qr)
            taken.append(f"dernier trimestre ou semestre clos le {lc.fr_date(L['quarterly'][0]['end'])}")

    # fondamentaux de la valeur dans l'ordre : exercices puis « 12 mois »
    ordered = sorted((r for r in tb.fundamentals if r["ticker"] == t), key=lambda r: (is_ttm(r), str(r["period"])))
    tb.fundamentals[:] = [r for r in tb.fundamentals if r["ticker"] != t] + ordered
    return taken


def update_self_peer(tb, t, co, L, price, shares, src):
    """Multiples de la valeur dans le tableau des pairs (ligne « 12 derniers mois »)."""
    I = L.get("info") or {}
    me = next((p for p in tb.peers if p["ticker"] == t and is_self_peer(p) and str(p.get("basis", "")).startswith("12")), None)
    if me is None:
        me = {"ticker": t, "company": co["name"], "is_self": 1, "basis": "12 derniers mois",
              "pe": "", "fwd_pe": "", "ps": "", "ev_sales": "", "ev_ebitda": "", "p_fcf": "", "fcf_yield": "", "div_yield": ""}
        tb.peers.append(me)
    mc = price * shares if shares else I.get("market_cap_m")
    fcf = I.get("fcf_m")
    values = {"pe": I.get("pe"), "fwd_pe": I.get("fwd_pe"), "ps": I.get("ps"), "ev_sales": I.get("ev_sales"),
              "ev_ebitda": I.get("ev_ebitda"),
              "p_fcf": (mc / fcf) if mc and fcf and fcf > 0 else None,
              "fcf_yield": (100 * fcf / mc) if mc and fcf is not None else None,
              "div_yield": I.get("div_yield")}
    for k, v in values.items():
        if v is not None:
            me[k] = round(v, 2)
    me["as_of"] = L["last"]["date"]
    me["source"] = src


AUTO_TEXTS = (
    ("thesis", 1, "Fiche créée automatiquement",
     "Chiffres et cours repris de Yahoo Finance. La thèse, les risques et les catalyseurs restent à rédiger : "
     "demandez /maj-action à l'agent pour compléter la fiche."),
    ("thesis", 2, "Activité (description Yahoo Finance, en anglais)", None),   # texte : résumé de Yahoo
    ("valuation", 1, "Valorisation",
     "Multiples calculés sur les chiffres de Yahoo Finance ; les scénarios d'actualisation sont des hypothèses automatiques à revoir."),
    ("dcf_notes", 1, "Hypothèses automatiques",
     "Croissance et marge prolongées à partir des derniers exercices ; ce ne sont pas des prévisions."),
)


def complete_auto_fiche(tb, t, co, L, price, shares, src):
    """Fiche créée depuis la page : tout vient d'internet."""
    I = L.get("info") or {}
    ttm = L.get("ttm")
    if not any(r["ticker"] == t for r in tb.dcf):
        tb.dcf.extend(lc.auto_dcf(t, ttm, L.get("annual") or []))
    if not any(r["ticker"] == t and is_ttm(r) for r in tb.fundamentals) and L.get("annual"):
        a = max(L["annual"], key=lambda a: a["end"])
        tb.fundamentals.append(dict(ticker=t, **lc.fund_row("12 mois", a["end"], a["items"], price, shares)))
    if I.get("total_debt_m") is not None or I.get("total_cash_m") is not None:
        co["net_debt_m"] = round((I.get("total_debt_m") or 0) - (I.get("total_cash_m") or 0), 0)
    if shares:
        co["shares_m"] = round(shares, 1)
    if not co.get("sector"):
        co["sector"] = " · ".join(x for x in (I.get("sector"), I.get("industry")) if x)
    co["fund_note"] = "Exercices et douze mois : Yahoo Finance (montants en millions de " + co.get("currency", "") + ")."
    if not any(a["ticker"] == t for a in tb.analysis):
        for section, rank, title, text in AUTO_TEXTS:
            text = text if text is not None else (I.get("summary") or "")
            if text:
                tb.analysis.append({"ticker": t, "section": section, "rank": rank, "kind": "note", "title": title,
                                    "text": text, "status": "Automatique", "source": src})


def apply_live_one(ctx, t, L, auto, last_ym):
    tb = ctx.tb
    co = ctx.company(t)
    src = f"Yahoo Finance ({L.get('symbol')}), relevé le {lc.fr_date(L['fetched_at'][:10])}"
    have = merge_monthly(tb, t, L, last_ym)
    price = float(L["last"]["close"])
    I = L.get("info") or {}
    shares = I.get("shares_m") or num(co.get("shares_m"))

    taken = merge_publications(ctx, t, co, L, auto, price, shares, have)
    if taken and not auto:
        tb.analysis.append({"ticker": t, "section": "fund_obs", "rank": 0, "kind": "obs", "title": "Nouveaux chiffres repris d'internet",
                            "text": "Publication plus récente que la fiche : " + ", ".join(taken) + ". Les chiffres viennent de Yahoo Finance et peuvent "
                                    "différer des définitions de la société ; les textes d'analyse datent d'avant cette publication (demandez /maj-action à l'agent pour les réécrire).",
                            "status": "À vérifier", "source": src})
        co["fund_note"] = (co.get("fund_note") or "") + " Chiffres récents : " + src + "."
    update_self_peer(tb, t, co, L, price, shares, src)
    if auto:
        complete_auto_fiche(tb, t, co, L, price, shares, src)

    co["as_of"] = "Actualisé le " + lc.fr_date(L["fetched_at"][:10])
    co["price_basis"] = (co.get("price_basis") or "").split(" Actualisation :")[0] + \
        f" Actualisation : cours mensuels et dernier cours ({L['last']['close']} le {lc.fr_date(L['last']['date'])}) : {src}."
    ctx.news.extend({"ticker": t, **n} for n in L.get("news") or [])


def apply_live(ctx, live):
    for t, (L, auto, last_ym) in live.items():
        try:
            apply_live_one(ctx, t, L, auto, last_ym)
        except Exception as e:  # une donnée inattendue ne doit pas casser tout le dashboard
            ctx.log(f"ATTENTION : {t} : données d'internet inutilisables ({type(e).__name__} : {e}) ; la fiche est gardée telle quelle.")
            ctx.warn(t, f"Données d'internet inutilisables ({type(e).__name__}) : la fiche est gardée telle quelle.")


# ---------------------------------------------------------------------------- 5. agenda
def build_events(ctx, live):
    for co in ctx.tb.companies:
        t = co["ticker"]
        ctx.events.extend(lc.events(
            t, live[t][0] if t in live else None, ctx.today,
            lc.read_agenda(ctx.path("agenda", f"{t}.txt")),
            lc.fiche_dates([a for a in ctx.tb.analysis if a["ticker"] == t and a["section"] == "catalysts"])))


def apply(root, tables, today=None, log=print):
    """Applique toutes les données locales. Retourne (événements, nouvelles, avertissements)."""
    ctx = Context(root, tables, today, log)
    apply_exclusions(ctx)
    apply_analyses(ctx)
    manual_prices = read_json(ctx.path("overrides", "prices.json"), {})
    live = load_live(ctx, manual_prices)
    apply_prices(ctx, manual_prices, live)
    apply_live(ctx, live)
    build_events(ctx, live)
    return ctx.events, ctx.news, ctx.warnings
