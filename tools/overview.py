"""Calcule les chiffres de l'onglet « Vue d'ensemble » pour toutes les valeurs et écrit data/overview.json.
Lancé automatiquement par update.py. Mêmes notes que le rapport (tools/report.py) : une seule source de calcul."""
import json, os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load, num
import report as R
import scores_calc

TYPES = {"banque", "fonds", "média", "media", "investisseur", "agence", "consensus", "analyste", "société", "autre"}


def read_estimations(T):
    """estimations/<T>.txt : avis publiés, une ligne « AAAA-MM-JJ | source | type | avis | objectif de cours | argument | lien »."""
    p = os.path.join(ROOT, "estimations", f"{T}.txt"); out = []
    try:
        lines = open(p, encoding="utf-8").read().splitlines()
    except OSError:
        return out
    for l in lines:
        l = l.strip()
        if not l or l.startswith("#"): continue
        x = [c.strip() for c in l.split("|")] + [""] * 7
        if len(x[0]) != 10 or x[0][4] != "-": continue
        try:
            tgt = float(x[4].replace(",", ".").replace(" ", "").replace("€", "").replace("$", "")) if x[4] else None
        except ValueError:
            tgt = None
        out.append({"date": x[0], "source": x[1], "type": x[2], "view": x[3], "target": tgt, "target_txt": x[4], "why": x[5], "url": x[6]})
    out.sort(key=lambda r: r["date"], reverse=True)
    return out


def estimates(T, ann, price, shares_m):
    lp = os.path.join(ROOT, "overrides", "live", f"{T}.json")
    L = json.load(open(lp, encoding="utf-8")) if os.path.exists(lp) else {}
    E = L.get("estimates") or {}
    years = [int(r["period"]) for r in ann if str(r["period"]).isdigit()] + [int(a["end"][:4]) for a in (L.get("annual") or [])]
    y0 = (max(years) + 1) if years else None
    fy = []
    for per, k in (("0y", 0), ("+1y", 1)):
        rv, ep = (E.get("revenue") or {}).get(per) or {}, (E.get("eps") or {}).get(per) or {}
        if not rv and not ep: continue
        ni = ep.get("avg") * shares_m if ep.get("avg") is not None and shares_m else None
        fy.append({"period": f"{y0 + k}e" if y0 else per, "revenue": rv.get("avg"), "revenue_low": rv.get("low"), "revenue_high": rv.get("high"),
                   "revenue_growth": rv.get("growth"), "eps": ep.get("avg"), "eps_low": ep.get("low"), "eps_high": ep.get("high"),
                   "eps_growth": ep.get("growth"), "n": ep.get("n") or rv.get("n"), "net_income": ni,
                   "pe": price / ep["avg"] if ep.get("avg") and ep["avg"] > 0 and price else None})
    t = E.get("targets") or {}
    return {"source": f"Yahoo Finance ({L.get('symbol')}), relevé le {L.get('fetched_at', '')[:10]}" if L else None,
            "years": fy, "targets": t,
            "upside": 100 * (t["mean"] / price - 1) if t.get("mean") and price else None,
            "reco": E.get("reco"), "reco_key": L.get("reco_key"), "n_opinions": L.get("n_opinions"),
            "changes": (E.get("changes") or [])[:8], "published": read_estimations(T)}


WHY = {}


def cagr_n(ann, key, n):
    """Croissance annuelle moyenne sur n ans (ou sur ce qui est disponible, au moins 2 ans).
    Quand elle ne se calcule pas, la raison est notée dans WHY[(clé, n)]."""
    rows = [r for r in ann if num(r.get(key)) is not None]
    if len(rows) < 3:
        WHY[(key, n)] = "pas assez d'exercices"; return None, 0
    k = min(n, len(rows) - 1)
    a, b = num(rows[-1 - k][key]), num(rows[-1][key])
    if a <= 0 or b <= 0:
        WHY[(key, n)] = ("négatif au départ (" + rows[-1 - k]["period"] + ")" if a <= 0 else "négatif à l'arrivée (" + rows[-1]["period"] + ")") + \
                        " : une croissance en % ne se calcule pas à partir d'une perte"
    return R.cagr(a, b, k), k


def median(v):
    v = [x for x in v if x is not None]
    return statistics.median(v) if v else None


def one(d, T):
    WHY.clear()
    c = R.compute(d, T)
    co, ann, ttm, G, P = c["co"], c["ann"], c["ttm"], c["G"], c["P"]
    out = {"ticker": T, "price": round(P, 2), "price_date": c["tech"]["date"][:7], "symbol": co.get("symbol", "")}
    # notes (identiques au rapport)
    out["score"] = None if c["glob"] is None else round(c["glob"], 1)
    out["entry"] = round(c["s_entry"], 1)          # sur 10 (calculs internes)
    out["entry100"] = round(c["tech"]["entry"])    # sur 100 (affichage, comme la jauge de l'en-tête)
    out["history_years"] = c["tech"]["years"]
    out["themes"] = [{"name": n, "score": None if s is None else round(s, 1), "weight": w} for n, s, w, _ in c["themes"]]
    th = {t["name"]: t["score"] for t in out["themes"]}
    # croissance
    g5, k5 = cagr_n(ann, "revenue", 5); g3, k3 = cagr_n(ann, "revenue", 3)
    e5, ke = cagr_n(ann, "eps", 5); f5, kf = cagr_n(ann, "fcf", 5); dv5, kd = cagr_n(ann, "dividends_paid", 5)
    out["growth_why"] = {"rev_long": WHY.get(("revenue", 5)), "rev_short": WHY.get(("revenue", 3)), "eps": WHY.get(("eps", 5)), "fcf": WHY.get(("fcf", 5))}
    out["filled"] = c.get("ttm_filled") or []
    out["growth"] = {"rev_long": g5, "rev_long_n": k5, "rev_short": g3, "rev_short_n": k3, "eps": e5, "eps_n": ke, "fcf": f5, "fcf_n": kf,
                     "score": th.get("Croissance")}
    # rentabilité
    base = next((r for r in d["dcf_inputs"] if r["ticker"] == T and r["scenario"] == "base"), None)
    wacc = num(base["wacc"]) if base else None
    out["profit"] = {"net_margin": G(ttm, "net_margin"), "op_margin": G(ttm, "op_margin"), "roic": G(ttm, "roic"), "wacc": wacc,
                     "roe": G(ttm, "roe"), "score": th.get("Rentabilité")}
    # dividende et retour à l'actionnaire
    fcf_t, div_t, ni_t = G(ttm, "fcf"), G(ttm, "dividends_paid"), G(ttm, "net_income")
    mcap = P * num(co.get("shares_m")) if num(co.get("shares_m")) else None
    payout = G(ttm, "payout")
    if payout is None and div_t and ni_t and ni_t > 0: payout = 100 * div_t / ni_t
    if payout is None and G(ttm, "div_yield") and (G(ttm, "pe") or 0) > 0: payout = G(ttm, "div_yield") * G(ttm, "pe")   # rendement × PER = part distribuée
    bby = G(ttm, "buyback_yield")
    if bby is None and G(ttm, "buybacks") is not None and mcap: bby = 100 * G(ttm, "buybacks") / mcap
    dy_t = G(ttm, "div_yield")
    # pas de rendement déduit des « dividendes versés » : ce montant peut inclure des coupons d'obligations hybrides ou des minoritaires
    pays = bool(dy_t)
    out["div"] = {"yield": dy_t, "growth": dv5, "growth_n": kd, "payout": payout,
                  "fcf_payout": (100 * div_t / fcf_t if div_t and fcf_t and fcf_t > 0 else
                                 100 * dy_t / G(ttm, "fcf_yield") if dy_t and (G(ttm, "fcf_yield") or 0) > 0 else None),
                  "uncovered_loss": bool(pays and ni_t is not None and ni_t <= 0),
                  "uncovered_cash": bool(pays and fcf_t is not None and fcf_t <= 0),
                  "buyback_yield": bby, "score": th.get("Rendement pour l'actionnaire")}
    # santé financière
    nd = num(co.get("net_debt_m"))
    out["health"] = {"debt_ebitda": G(ttm, "debt_ebitda"), "debt_equity": G(ttm, "debt_equity"), "current": G(ttm, "current_ratio"),
                     "net_debt": nd, "score": th.get("Solidité financière")}
    # résultats annuels (+ 12 mois)
    rows = ann + ([ttm] if ttm is not None and not str(ttm["period"]).isdigit() else [])
    out["results"] = [{"period": r["period"], "revenue": G(r, "revenue"), "net_income": G(r, "net_income"), "net_margin": G(r, "net_margin")} for r in rows]
    # qualité
    nis = [G(r, "net_income") for r in ann if G(r, "net_income") is not None]
    fcfs = [G(r, "fcf") for r in ann if G(r, "fcf") is not None]
    pairs = [(G(r, "fcf"), G(r, "net_income")) for r in ann if G(r, "fcf") is not None and G(r, "net_income") is not None]
    sni = sum(n for _, n in pairs)
    conv = 100 * sum(f for f, _ in pairs) / sni if pairs and sni > 0 else None
    oms = [G(r, "op_margin") for r in ann if G(r, "op_margin") is not None]
    sd = statistics.pstdev(oms) if len(oms) >= 3 else None
    moat = [num(m["score"]) for m in d["moat"] if m["ticker"] == T and num(m["score"]) is not None]
    out["quality_why"] = {"conversion": None if conv is not None else ("bénéfice cumulé négatif sur la période : le ratio n'a pas de sens" if pairs and sni <= 0 else "données absentes")}
    out["quality"] = {"conversion": conv, "conversion_n": len(pairs), "conversion_meaningful": bool(conv is not None and 0 <= conv <= 250 and sni > 0 and
                                                                                                  sni >= 0.02 * sum(G(r, "revenue") or 0 for r in ann)),
                      "profit_years": sum(1 for x in nis if x > 0), "years": len(nis),
                      "fcf_years": sum(1 for x in fcfs if x > 0), "fcf_n": len(fcfs),
                      "margin_sd": sd, "margin_stability": None if sd is None else round(R.interp(sd, [(1, 10), (2, 8.5), (4, 6.5), (7, 4), (12, 1.5), (20, 0)]), 1),
                      "moat": round(sum(moat) / len(moat), 1) if moat else None}
    # juste valeur (scénario central de la fiche)
    dc = c["dcfs"]
    fv = {k: round(v[1], 2) for k, v in dc.items()}
    out["fair"] = {"base": fv.get("base"), "bear": fv.get("bear"), "bull": fv.get("bull"),
                   "gap": None if not fv.get("base") else round(100 * (P / fv["base"] - 1), 1),
                   "rev_growth": num(base["rev_growth"]) if base else None, "op_margin": num(base["op_margin"]) if base else None,
                   "wacc": wacc, "terminal_g": num(base["terminal_g"]) if base else None}
    # valorisation : PER et P/FCF face à leur médiane historique
    pe_now = G(ttm, "pe"); pes = [G(r, "pe") for r in ann if (G(r, "pe") or 0) > 0]
    pf = lambda r: 100 / G(r, "fcf_yield") if (G(r, "fcf_yield") or 0) > 0 else None
    pfs = [pf(r) for r in ann if pf(r)]
    selfp = next((p for p in d["peers"] if p["ticker"] == T and str(p.get("is_self")) in ("1", "True", "1.0") and num(p.get("fwd_pe"))), None)
    fwd = num(selfp["fwd_pe"]) if selfp else None
    eg = c["eps_c"]
    out["value"] = {"pe": pe_now if pe_now and pe_now > 0 else None, "pe_med": median(pes), "pe_min": min(pes) if pes else None, "pe_max": max(pes) if pes else None,
                    "pfcf": pf(ttm) if ttm else None, "pfcf_med": median(pfs), "pfcf_min": min(pfs) if pfs else None, "pfcf_max": max(pfs) if pfs else None,
                    "n": len(ann), "fwd_pe": fwd, "peg": round(pe_now / eg, 2) if pe_now and pe_now > 0 and eg and eg > 0 else None,
                    "score": th.get("Valorisation")}
    # pastilles de l'en-tête
    m = out["quality"]["moat"]
    out["badges"] = {
        "moat": None if m is None else ("Large" if m >= 4 else "Étroit" if m >= 3 else "Faible"), "moat_n": None if m is None else (3 if m >= 4 else 2 if m >= 3 else 1),
        "alloc": None, "alloc_n": 0, "div": None, "div_n": 0}
    roic = out["profit"]["roic"]
    if roic is None and out["profit"]["roe"] is not None and out["profit"]["roe"] < 100:
        roic = out["profit"]["roe"]; out["badges"]["alloc_basis"] = "ROE"   # banques, assureurs : pas de ROIC, on compare le ROE
    if roic is not None and wacc is not None:
        sp = roic - wacc
        out["badges"]["alloc"], out["badges"]["alloc_n"] = ("Exemplaire", 3) if sp >= 10 else ("Bonne", 2) if sp >= 3 else ("Moyenne", 1) if sp >= 0 else ("Faible", 0)
    dy, po, fp = out["div"]["yield"], out["div"]["payout"], out["div"]["fcf_payout"]
    if not dy:
        out["badges"]["div"] = "Pas de dividende"
    elif out["div"]["uncovered_loss"] or out["div"]["uncovered_cash"]:
        # dividende versé alors que la société perd de l'argent ou brûle du cash : payé sur les réserves
        out["badges"]["div"], out["badges"]["div_n"] = "Fragile (non couvert)", 1
    else:
        # étiquette d'après la part du bénéfice distribuée ; un cran de moins si le dividende dépasse le cash-flow libre
        steps = [("Très sûr", 5), ("Sûr", 4), ("Correct", 3), ("Fragile", 1)]
        if po is None and fp is None:
            out["badges"]["div"], out["badges"]["div_n"] = "Inconnu", 0
        else:
            ref = po if po is not None else fp
            k = 0 if ref <= 50 else 1 if ref <= 70 else 2 if ref <= 90 else 3
            if fp is not None and fp > 100 and k < 3: k += 1
            out["badges"]["div"], out["badges"]["div_n"] = steps[k]
    out["scores"] = scores_calc.from_live(ROOT, T, co.get("sector", ""), P, num(co.get("shares_m")))
    out["estimates"] = estimates(T, ann, P, num(co.get("shares_m")))
    th0 = next((a for a in sorted(d["analysis"], key=lambda a: float(a["rank"])) if a["ticker"] == T and a["section"] == "thesis"), None)
    out["thesis_title"] = th0["title"] if th0 else ""
    out["thesis_text"] = th0["text"] if th0 else ""
    # arrondis pour un fichier léger
    def rnd(x):
        if isinstance(x, float): return round(x, 2)
        if isinstance(x, dict): return {k: rnd(v) for k, v in x.items()}
        if isinstance(x, list): return [rnd(v) for v in x]
        return x
    return rnd(out)


def main():
    d = load(); res = []
    for co in d["companies"]:
        try:
            r = one(d, co["ticker"]); r["row_id"] = co["ticker"]; res.append(r)
        except Exception as e:  # une fiche incomplète ne doit pas bloquer la page
            print(f"ATTENTION : {co['ticker']} : vue d'ensemble incomplète ({type(e).__name__} : {e})")
    json.dump(res, open(os.path.join(ROOT, "data", "overview.json"), "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    main()
