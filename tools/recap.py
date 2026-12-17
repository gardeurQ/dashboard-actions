"""Onglet « Récap » : chaque chiffre et score expliqué simplement (ce qu'il montre, le résultat, positif ou non et pourquoi),
une lecture par horizon (court, moyen, long terme), des projections de cours sur 1, 3 et 5 ans et le risque associé.
Tout est calculé par des règles fixes à partir des données du dashboard ; la conclusion rédigée par l'IA (facultative)
est lue dans recap_ai/<TICKER>.md. Écrit data/recap.json. Lancé automatiquement par update.py."""
import datetime as dt, json, math, os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load, num
import report as R

POS, NEU, NEG, UNK = "positif", "neutre", "négatif", "inconnu"


def fr(v, d=1, suf=""):
    return R.f(v, d, suf)


def clamp(x, a, b):
    return max(a, min(b, x))


def verdict(v, good, bad, higher_is_better=True):
    """Classe une valeur : au-delà de `good` = positif, en deçà de `bad` = négatif, entre les deux = neutre."""
    if v is None: return UNK
    if higher_is_better: return POS if v >= good else NEG if v <= bad else NEU
    return POS if v <= good else NEG if v >= bad else NEU


def item(name, what, value, ver, why):
    return {"name": name, "what": what, "value": value, "verdict": ver, "why": why}


def court_items(T, sym):
    """Résumé de l'onglet « Court terme » (data/court_terme.json, écrit par tools/shortterm.py)."""
    p = os.path.join(ROOT, "data", "court_terme.json")
    ct = next((x for x in (json.load(open(p, encoding="utf-8")) if os.path.exists(p) else []) if x["ticker"] == T), None)
    if not ct:
        return [item("Analyse de court terme", "Tendance et niveaux calculés sur les cours jour par jour.", "—", UNK,
                     "Cours quotidiens pas encore téléchargés : cliquez sur « Actualiser » (serveur lancé).")]
    tv = {"good": POS, "bad": NEG}.get(ct["trend_tone"], NEU if ct["trend_tone"] == "mid" else UNK)
    r, g50 = ct.get("rsi"), (ct.get("ma") or {}).get("gap50")
    sp = (ct.get("supports") or [None])[0]; rs = (ct.get("resistances") or [None])[0]
    mny = lambda v: fr(v, 0 if v and v >= 1000 else 2, " " + sym)
    out = [
        item("Tendance de court terme", "Position du cours par rapport à ses moyennes des 20, 50 et 200 dernières séances.", ct["trend"], tv, ct["trend_why"].capitalize() + "."),
        item("RSI 14 jours", "Vitesse du mouvement récent : au-dessus de 70 le titre a monté vite (surachat), sous 30 il a baissé vite (survente).", fr(r, 0),
             UNK if r is None else NEG if r >= 70 else POS if r <= 30 else NEU,
             "Cours tendu à court terme : acheter maintenant, c'est acheter après une montée rapide. La suite n'est pas écrite (pause, repli ou poursuite)." if (r or 0) >= 70 else
             "Cours détendu à court terme : il a baissé vite. La suite n'est pas écrite (rebond ou poursuite de la baisse)." if r is not None and r <= 30 else "Ni excès de hausse ni excès de baisse."),
        item("Écart à la moyenne 50 jours", "De combien le cours s'éloigne de sa moyenne des 50 dernières séances.", fr(g50, 1, " %"),
             UNK if g50 is None else NEG if g50 >= 12 else POS if g50 <= -12 else NEU,
             "Cours très au-dessus de sa moyenne : mouvement étiré." if (g50 or 0) >= 12 else "Cours très en dessous de sa moyenne : mouvement étiré à la baisse." if g50 is not None and g50 <= -12 else "Écart habituel."),
        item("Support le plus proche", "Niveau sous le cours où il a déjà rebondi (plus bas récents, moyennes mobiles).", mny(sp["price"]) if sp else "—", NEU if sp else UNK,
             (f"{fr(abs(sp['dist']), 1)} % sous le cours ({sp['why']})" + (f" ; PER de {fr(sp['pe'], 1)} à ce prix." if sp.get("pe") else ".")) if sp else "Aucun niveau récent sous le cours : il est à son plus bas d'un an."),
        item("Résistance la plus proche", "Niveau au-dessus du cours où il a déjà calé.", mny(rs["price"]) if rs else "—", NEU,
             (f"+{fr(rs['dist'], 1)} % au-dessus du cours ({rs['why']})" + (f" ; PER de {fr(rs['pe'], 1)} à ce prix." if rs.get("pe") else ".")) if rs else "Aucune résistance récente : le cours est à son plus haut d'un an."),
    ]
    b = ct.get("base")
    if b and b["zone"] != "neutre":
        out.append(item(f"Après une {b['zone']} (historique)", f"Ce qui s'est passé 20 séances après les {b['n']} entrées en {b['zone']} des {fr(b['years'], 0)} dernières années.",
                        fr(b["down"], 0, " % en baisse"), NEU, f"Variation médiane {fr(b['median'], 1, ' %')}. Peu de cas : un repère, pas une règle."))
    return out


# ------------------------------------------------------------------ risque : volatilité et pires baisses
def risk_stats(px):
    s = sorted((r["date"], float(r["close"])) for r in px if num(r["close"]) and float(r["close"]) > 0)
    closes = [c for _, c in s]
    recent = closes[-61:]   # environ 5 ans de cours mensuels
    rets = [math.log(b / a) for a, b in zip(recent, recent[1:])]
    vol = statistics.pstdev(rets) * math.sqrt(12) * 100 if len(rets) >= 12 else None
    peak, mdd, mdd_peak, mdd_low = closes[0], 0.0, s[0][0], s[0][0]
    cur_peak_date = s[0][0]
    for (d, c) in s:
        if c > peak: peak, cur_peak_date = c, d
        dd = c / peak - 1
        if dd < mdd: mdd, mdd_peak, mdd_low = dd, cur_peak_date, d
    worst12 = min((closes[i + 12] / closes[i] - 1 for i in range(len(closes) - 12)), default=None)
    bad_year = (math.exp(-1.645 * vol / 100) - 1) * 100 if vol else None   # ordre de grandeur « 1 année sur 20 », hors tendance
    return {"vol": vol, "max_dd": mdd * 100, "dd_from": mdd_peak[:7], "dd_to": mdd_low[:7], "worst12": None if worst12 is None else worst12 * 100,
            "bad_year": bad_year, "years": round((len(s) - 1) / 12, 1)}


# ------------------------------------------------------------------ projections de cours
def projections(c, ov):
    co, ttm, P = c["co"], c["ttm"], c["P"]
    G = c["G"]
    est = ov.get("estimates") or {}
    val = ov.get("value") or {}
    dy = (G(ttm, "div_yield") or 0) / 100
    eps0 = G(ttm, "eps")
    hist_eps = [G(r, "eps") for r in c["ann"][-5:] if (G(r, "eps") or 0) > 0]
    eps_norm = statistics.median(hist_eps) if len(hist_eps) >= 3 else None
    normalized = None
    revs = [G(r, "revenue") for r in c["ann"] if G(r, "revenue")]
    losses = sum(1 for r in c["ann"][-5:] if (G(r, "net_income") or 0) < 0)
    cyclical = any(b < 0.95 * a_ for a_, b in zip(revs, revs[1:])) or losses >= 2
    has_cons = bool((est.get("years") or [{}])[0].get("eps"))
    skip_eps, why_skip = False, ""
    if eps0 and eps0 > 0 and not has_cons:
        ratio = eps0 / eps_norm if eps_norm else None
        if ratio is not None and ratio < 0.45:
            skip_eps, why_skip = True, f"bénéfice actuel anormalement bas ({fr(eps0, 2)} contre une médiane de {fr(eps_norm, 2)} sur 5 ans)"
        elif cyclical and (ratio is None or ratio > 2.2):
            skip_eps, why_skip = True, "bénéfice de haut de cycle (activité cyclique : ventes en recul certaines années ou pertes récentes)"
    if skip_eps: eps0 = None
    hist_g = [x for x in (c["eps_c"], c["rev_c"]) if x is not None]
    cons = [y.get("eps_growth") for y in est.get("years") or [] if y.get("eps_growth") is not None]
    g_parts = hist_g + cons
    g = clamp(statistics.mean(g_parts), -5, 15) if g_parts else 5.0   # au-delà de 15 % par an pendant 5 ans, rares sont les sociétés qui tiennent
    pe_med, pe_min = val.get("pe_med"), val.get("pe_min")
    out = {"method": None, "rows": [], "assumptions": [], "per_1000": {}}
    scen = {"bear": {"label": "Pessimiste"}, "base": {"label": "Central"}, "bull": {"label": "Optimiste"}}
    pe_now = val.get("pe")
    if eps0 and eps0 > 0 and pe_med:
        out["method"] = "bénéfices"
        pe_b = clamp(pe_med, 8, 35)
        if pe_now: pe_b = clamp(pe_b, pe_now * 0.7, pe_now * 1.15)   # PER : au plus +15 % ou -30 % par rapport à aujourd'hui
        scen["base"].update(g=g, pe=pe_b)
        scen["bear"].update(g=max(-10.0, g / 2 - 3), pe=clamp(min(pe_min or pe_b * 0.7, pe_b * 0.7), 6, 30))
        scen["bull"].update(g=min(25.0, g + 4), pe=clamp(pe_b * 1.15, 9, 45))
        ys = est.get("years") or []
        e1 = ys[0]["eps"] if ys and ys[0].get("eps") and ys[0]["eps"] > 0 and not normalized else None
        def yearly(gg, k):   # la croissance ralentit chaque année vers 5 % (rares sont les sociétés qui gardent leur rythme)
            return gg - (gg - 5) * (k - 1) / 8 if gg > 5 else gg
        def eps_at(t, gg):
            base = e1 if e1 else eps0 * (1 + yearly(gg, 1) / 100)
            if e1 and gg != g: base = e1 * (1 + (gg - g) / 100)   # même écart de croissance dès la première année
            for k in range(2, t + 1): base *= 1 + yearly(gg, k) / 100
            return base
        for k, sc in scen.items():
            sc["prices"] = {t: eps_at(t, sc["g"]) * sc["pe"] for t in (3, 5)}
        out["assumptions"] = ([
            f"Bénéfice actuel très éloigné de sa médiane sur 5 ans ({fr(normalized[0], 2)} contre {fr(normalized[1], 2)} {co.get('symbol', '')}) : activité cyclique ou "
            f"résultat exceptionnel. La projection part d'un bénéfice « normalisé » de {fr(eps0, 2)} {co.get('symbol', '')}, entre les deux."] if normalized else []) + [
            f"Bénéfice par action de départ : {fr(eps0, 2)} {co.get('symbol', '')}" + ("" if normalized else " sur 12 mois") + (f", {fr(e1, 2)} attendu par les analystes pour {ys[0]['period']}" if e1 else "") + ".",
            f"Croissance du bénéfice par an : {fr(scen['bear']['g'], 1)} % (pessimiste : moitié du central moins 3 points), {fr(g, 1)} % (central : moyenne de la croissance passée du BPA et du chiffre d'affaires"
            + (" et des prévisions des analystes" if cons else "") + f", plafonnée à 15 %), {fr(scen['bull']['g'], 1)} % (optimiste : central plus 4 points). Au-dessus de 5 %, la croissance ralentit un peu chaque année.",
            f"PER appliqué à l'horizon : {fr(scen['bear']['pe'], 1)} / {fr(pe_b, 1)} / {fr(scen['bull']['pe'], 1)}. Base : le PER médian de la société sur {val.get('n')} exercices ({fr(pe_med, 1)}), "
            f"ramené entre −30 % et +15 % du PER actuel ({fr(pe_now, 1)}) pour ne pas parier sur un marché plus enthousiaste qu'aujourd'hui. Pessimiste : PER réduit de 30 % ; optimiste : +15 %.",
        ]
    else:
        fv = ov.get("fair") or {}
        if not fv.get("base"):
            return out
        out["method"] = "valeur intrinsèque"
        if why_skip: out["assumptions_pre"] = [f"Le bénéfice actuel n'est pas un bon point de départ : {why_skip}. La projection s'appuie donc sur le modèle d'actualisation de la fiche."]
        tg = clamp(fv.get("terminal_g") or 2, 0, 4)
        for k in ("bear", "base", "bull"):
            v = fv.get(k) or fv["base"]
            scen[k].update(g=tg, prices={5: v * (1 + tg / 100) ** 5, 3: P + (v * (1 + tg / 100) ** 3 - P) * 0.6})
        out["assumptions"] = [
            ("Le bénéfice est négatif ou le PER historique manque : la" if not why_skip else "La") + " projection part des valeurs du modèle d'actualisation (pessimiste "
            f"{fr(fv.get('bear'), 2)}, central {fr(fv.get('base'), 2)}, optimiste {fr(fv.get('bull'), 2)} {co.get('symbol', '')}).",
            "Hypothèse : le cours rejoint la valeur du scénario en 5 ans (60 % du chemin en 3 ans) ; cette valeur progresse ensuite au rythme de la croissance de long terme de la fiche"
            f" ({fr(clamp(fv.get('terminal_g') or 2, 0, 4), 1)} % par an). C'est une hypothèse forte : un cours peut rester longtemps loin de sa valeur estimée.",
        ]
    out["assumptions"] = out.pop("assumptions_pre", []) + out["assumptions"]
    t = est.get("targets") or {}
    for k, sc in scen.items():
        p3 = sc["prices"][3]
        sc["prices"][1] = P * (p3 / P) ** (1 / 3)
    out["assumptions"].insert(0, "À 1 an : un tiers du chemin vers le cours à 3 ans (le modèle ne prévoit pas les mouvements de court terme, très aléatoires).")
    if t.get("mean"):
        up = 100 * (t["mean"] / P - 1)
        out["analysts"] = {"low": t.get("low"), "mean": t["mean"], "high": t.get("high"), "upside": round(up, 1), "source": est.get("source")}
        model1 = (scen["base"]["prices"][1] / P - 1) * 100
        if abs(up - model1) > 30:
            out["analysts"]["note"] = ("Très éloigné du modèle : les objectifs des analystes ne sont pas toujours révisés tout de suite après une forte variation du cours "
                                       "ou une nouvelle publication. À prendre avec prudence.")
    if dy: out["assumptions"].append(f"Dividende ajouté au gain : {fr(dy * 100, 1)} % par an (rendement actuel, supposé constant).")
    rows = []
    for tt in (1, 3, 5):
        row = {"horizon": tt}
        for k, sc in scen.items():
            p = sc["prices"].get(tt)
            if p is None or p <= 0:
                row[k] = None; continue
            total = (p + P * dy * tt) / P
            row[k] = {"price": round(p, 2), "total_pct": round(100 * (total - 1), 1), "annual_pct": round(100 * (total ** (1 / tt) - 1), 1)}
        rows.append(row)
    out["rows"] = rows
    five = rows[-1]
    out["per_1000"] = {k: (round(1000 * (1 + five[k]["total_pct"] / 100)) if five.get(k) else None) for k in ("bear", "base", "bull")}
    out["scenarios"] = {k: {"label": v["label"], "g": round(v.get("g", 0), 1), "pe": round(v["pe"], 1) if v.get("pe") else None} for k, v in scen.items()}
    return out


# ------------------------------------------------------------------ fiche récap d'une valeur
def one(d, T, ov):
    c = R.compute(d, T)
    co, ttm, ann, G, P, tech = c["co"], c["ttm"], c["ann"], c["G"], c["P"], c["tech"]
    sym = co.get("symbol", "")
    g, p, dv, h, q, v, fv, sc, est = (ov.get(k) or {} for k in ("growth", "profit", "div", "health", "quality", "value", "fair", "scores", "estimates"))
    S = []  # sections

    # --- technique
    z, rsi, mom = tech["z"], tech["rsi"], tech["mom"]
    short = tech["years"] < 3   # moins de 3 ans de cours : tendance et écart à la tendance n'ont pas de sens
    SHORT = f"Historique de cours trop court ({tech['years']} an(s)) : la tendance et l'écart à la tendance ne veulent rien dire."
    filled = set(c.get("ttm_filled") or [])
    lastx = lambda k: " (dernier exercice)" if k in filled else ""
    S.append(("Le cours et sa tendance", [
        item("Tendance de long terme", f"Hausse moyenne du cours par an sur {tech['years']} ans (droite de régression).", fr(tech["trend"], 1, " %/an"),
             UNK if short else verdict(tech["trend"], 7, 0), SHORT if short else "Un titre qui monte depuis longtemps reflète en général une entreprise qui crée de la valeur." if tech["trend"] >= 7 else
             "La tendance est plate ou baissière : le marché n'a pas récompensé la société sur la durée." if tech["trend"] <= 0 else "Progression modeste sur la durée."),
        item("Écart à la tendance", "Où se situe le cours par rapport à sa tendance, en écarts-types (σ). Négatif = sous la tendance.", fr(z, 1, " σ"),
             UNK if short else verdict(z, -1, 1.5, higher_is_better=False), SHORT if short else "Cours nettement sous sa tendance : point d'entrée historiquement plus favorable, si la tendance reste valable." if z <= -1 else
             "Cours nettement au-dessus de sa tendance : il a pris de l'avance, le risque de repli est plus grand." if z >= 1.5 else "Cours proche de sa tendance."),
        item("RSI (14 mois)", "Indicateur de vitesse : au-dessus de 70 le titre a beaucoup monté, sous 30 il a beaucoup baissé.", fr(rsi, 0),
             NEU if rsi is None else (POS if rsi < 40 else NEG if rsi > 70 else NEU), "Titre survendu : beaucoup de mauvaises nouvelles sont peut-être déjà dans le cours." if rsi is not None and rsi < 40 else
             "Titre suracheté : beaucoup de bonnes nouvelles sont déjà dans le cours." if rsi is not None and rsi > 70 else "Ni suracheté ni survendu."),
        item("Momentum 12 mois", "Variation du cours sur un an.", fr(mom, 0, " %"), verdict(mom, 10, -20),
             "Le marché suit la société en ce moment." if (mom or 0) >= 10 else "Forte baisse sur un an : le marché doute ; il faut comprendre pourquoi avant d'y voir une occasion." if (mom or 0) <= -20 else "Évolution sans excès sur un an."),
        item("Fenêtre d'entrée", "Note sur 100 qui combine l'écart à la tendance, le RSI et la position dans la fourchette récente (même chiffre que la jauge en haut de la page).", fr(tech["entry"], 0, " /100"),
             UNK if short else verdict(ov.get("entry"), 6, 4), SHORT if short else "Le cours est bas par rapport à son propre historique." if (ov.get("entry") or 0) >= 6 else "Le cours est haut par rapport à son propre historique." if (ov.get("entry") or 0) <= 4 else "Moment neutre."),
    ]))
    # --- croissance
    gw = lambda x: ("Croissance exceptionnelle, difficile à prolonger longtemps." if (x or 0) >= 50 else "La société grandit vite." if (x or 0) >= 10 else
                    "Chute extrême : point de départ exceptionnel ou opération particulière (scission, cession, dépréciation) ; chiffre peu parlant seul." if (x or 0) <= -50 else
                    "La société recule." if (x or 0) < 0 else "Croissance modérée.")
    S.append(("Le cours à court terme (cours quotidiens)", court_items(T, sym)))
    S.append(("La croissance", [
        item("Chiffre d'affaires", f"Croissance moyenne des ventes par an sur {g.get('rev_long_n')} ans.", fr(g.get("rev_long"), 1, " %/an"), verdict(g.get("rev_long"), 8, 0), gw(g.get("rev_long"))),
        item("Chiffre d'affaires récent", f"Même mesure sur {g.get('rev_short_n')} ans, pour voir si ça accélère.", fr(g.get("rev_short"), 1, " %/an"), verdict(g.get("rev_short"), 8, 0),
             ("Accélération récente." if (g.get("rev_short") or 0) > (g.get("rev_long") or 0) + 2 else "Ralentissement récent." if (g.get("rev_short") or 0) < (g.get("rev_long") or 0) - 2 else "Rythme stable.") if g.get("rev_short") is not None else "Non calculable."),
        item("Bénéfice par action", f"Croissance moyenne du BPA par an sur {g.get('eps_n')} ans : c'est ce qui fait monter le cours à long terme.", fr(g.get("eps"), 1, " %/an"), NEU if (g.get("eps") or 0) <= -50 else verdict(g.get("eps"), 8, 0),
             gw(g.get("eps")) if g.get("eps") is not None else "Non calculable (bénéfice négatif sur une des années)."),
        item("Cash-flow libre", f"Croissance moyenne de l'argent réellement disponible par an sur {g.get('fcf_n')} ans.", fr(g.get("fcf"), 1, " %/an"), NEU if (g.get("fcf") or 0) <= -50 else verdict(g.get("fcf"), 8, 0),
             gw(g.get("fcf")) if g.get("fcf") is not None else "Non calculable (cash-flow négatif sur une des années)."),
    ]))
    # --- rentabilité
    spread = (p.get("roic") - p.get("wacc")) if p.get("roic") is not None and p.get("wacc") is not None else None
    spread_basis = "ROIC"
    if spread is None and p.get("roe") is not None and p.get("roe") < 100 and p.get("wacc") is not None:
        spread, spread_basis = p["roe"] - p["wacc"], "ROE"
    S.append(("La rentabilité", [
        item("Marge opérationnelle", "Part du chiffre d'affaires qui reste après les coûts d'exploitation.", fr(p.get("op_margin"), 1, " %"), verdict(p.get("op_margin"), 15, 5),
             "Marge élevée : signe de pouvoir de fixation des prix." if (p.get("op_margin") or 0) >= 15 else "Marge faible : peu de marge d'erreur si les coûts montent." if (p.get("op_margin") or 0) <= 5 else "Marge correcte."),
        item("Marge nette", "Part du chiffre d'affaires qui finit en bénéfice.", fr(p.get("net_margin"), 1, " %"), verdict(p.get("net_margin"), 10, 2),
             "La société transforme une bonne part de ses ventes en bénéfice." if (p.get("net_margin") or 0) >= 10 else "Bénéfice mince ou perte." if (p.get("net_margin") or 0) <= 2 else "Niveau moyen."),
        item("ROIC", "Rentabilité de l'argent investi dans l'activité (dettes + fonds propres).", fr(p.get("roic"), 1, " %") + lastx("roic"), verdict(p.get("roic"), 12, 6),
             "Chaque euro investi rapporte beaucoup : c'est la marque des très bonnes entreprises." if (p.get("roic") or 0) >= 12 else "Rentabilité faible du capital investi." if (p.get("roic") or 0) <= 6 else "Rentabilité correcte."),
        item("ROIC moins coût du capital" if spread_basis == "ROIC" else "ROE moins coût du capital",
             "La société crée de la valeur si sa rentabilité dépasse ce que coûte son financement." + (" Le ROIC n'existant pas pour ce type de société (banque, assureur, holding), on compare le ROE." if spread_basis == "ROE" else ""),
             fr(spread, 1, " pts"), verdict(spread, 3, 0),
             "Création de valeur nette." if (spread or 0) >= 3 else "Destruction de valeur : la société rapporte moins que ce qu'elle coûte." if spread is not None and spread <= 0 else "Création de valeur limitée." if spread is not None else "Non calculable."),
        item("ROE", "Rentabilité des fonds propres des actionnaires.", fr(p.get("roe"), 1, " %") + lastx("roe"),
             NEU if (p.get("roe") or 0) > 100 or (p.get("roe") is None and (G(ttm, "equity") or 0) < 0) else verdict(p.get("roe"), 15, 6),
             "ROE très élevé parce que les fonds propres sont très faibles (rachats d'actions massifs) : chiffre peu parlant, regardez plutôt le ROIC." if (p.get("roe") or 0) > 100 else
             "Fonds propres négatifs (la société a racheté plus d'actions que ses fonds propres) : le ROE ne se calcule pas, ce n'est pas forcément mauvais." if p.get("roe") is None and (G(ttm, "equity") or 0) < 0 else
             "Bonne rentabilité pour l'actionnaire (à relativiser si la dette est forte)." if (p.get("roe") or 0) >= 15 else "Faible." if p.get("roe") is not None and p.get("roe") <= 6 else "Correct." if p.get("roe") is not None else "Non calculable."),
    ]))
    # --- cash et solidité
    nd = h.get("net_debt")
    S.append(("L'argent et la dette", [
        item("Marge de cash-flow libre", "Part des ventes qui devient de l'argent disponible (après investissements).", fr(G(ttm, "fcf_margin"), 1, " %") + lastx("fcf_margin"), verdict(G(ttm, "fcf_margin"), 10, 2),
             "Forte génération de cash : de quoi financer dividendes, rachats ou acquisitions." if (G(ttm, "fcf_margin") or 0) >= 10 else "Peu ou pas de cash généré." if (G(ttm, "fcf_margin") or 0) <= 2 else "Génération de cash correcte."),
        item("Conversion du bénéfice en cash", "Cash-flow libre divisé par le bénéfice, cumulé sur les exercices suivis.", fr(q.get("conversion"), 0, " %"),
             (NEG if (q.get("conversion") if q.get("conversion") is not None else 1) < 0 else NEU if q.get("conversion") is not None and not q.get("conversion_meaningful") else verdict(q.get("conversion"), 80, 50)),
             "Bénéfice positif mais cash-flow libre négatif sur la période : l'argent part dans les investissements ou le besoin en fonds de roulement." if (q.get("conversion") if q.get("conversion") is not None else 1) < 0 else
             "Ratio peu significatif : le bénéfice cumulé est très faible ou exceptionnel, donc le moindre écart de cash donne un pourcentage extrême." if q.get("conversion") is not None and not q.get("conversion_meaningful") else
             "Le bénéfice comptable se retrouve bien en cash : bon signe de qualité." if (q.get("conversion") or 0) >= 80 else "Le bénéfice se transforme mal en cash : à surveiller." if q.get("conversion") is not None and q.get("conversion") <= 50 else "Conversion moyenne." if q.get("conversion") is not None else "Non calculable."),
        item("Dette nette", "Dettes financières moins trésorerie (négatif = plus de cash que de dette).", (fr(nd, 0, " M" + sym)) if nd is not None else "—",
             POS if nd is not None and nd <= 0 else UNK if nd is None else NEU, "Trésorerie nette : aucune dépendance aux banques." if nd is not None and nd <= 0 else "La société a de la dette : regardez le ratio suivant." if nd is not None else "Inconnue."),
        item("Dette / EBITDA", "Nombre d'années de résultat d'exploitation (avant amortissements) qu'il faudrait pour rembourser la dette.", fr(h.get("debt_ebitda"), 2, "x") + lastx("debt_ebitda"), verdict(h.get("debt_ebitda"), 1.5, 3.5, higher_is_better=False),
             "Endettement léger." if h.get("debt_ebitda") is not None and h.get("debt_ebitda") <= 1.5 else "Endettement lourd : sensible aux taux et aux mauvaises années." if (h.get("debt_ebitda") or 0) >= 3.5 else "Endettement raisonnable." if h.get("debt_ebitda") is not None else "Non calculable."),
        item("Liquidité générale", "Actifs à court terme divisés par les dettes à court terme.", fr(h.get("current"), 2) + lastx("current_ratio"), verdict(h.get("current"), 1.2, 0.8),
             "De quoi faire face aux échéances proches." if (h.get("current") or 0) >= 1.2 else "Couverture serrée des dettes à court terme (normal pour certains secteurs qui encaissent avant de payer)." if h.get("current") is not None and h.get("current") <= 0.8 else "Correcte." if h.get("current") is not None else "Non calculable."),
    ]))
    # --- qualité comptable
    def adj(key):
        a = sc.get(key + "_adj")
        return f" ({a[0]})" if a else ""
    qi = []
    if sc.get("status") == "ok":
        qi += [
            item("Piotroski F-Score", "9 tests vrais ou faux sur la santé financière et ses progrès en un an.", (f"{sc['piotroski']} / 9" if sc.get("piotroski") is not None else "—") + adj("piotroski"),
                 verdict(sc.get("piotroski"), 7, 3), "Plupart des signaux au vert." if (sc.get("piotroski") or 0) >= 7 else "Beaucoup de signaux au rouge." if sc.get("piotroski") is not None and sc["piotroski"] <= 3 else "Signaux partagés." if sc.get("piotroski") is not None else "Non calculable."),
            item("Beneish M-Score", "Repère les comptes « embellis ». Plus il est bas, mieux c'est.", fr(sc.get("beneish"), 2) + adj("beneish"), verdict(sc.get("beneish"), -2.22, -1.78, higher_is_better=False),
                 "Rien de suspect dans l'évolution des comptes." if sc.get("beneish") is not None and sc["beneish"] < -2.22 else "Signal d'alerte : certains postes évoluent comme dans les sociétés qui embellissent leurs comptes. Ce n'est pas une preuve." if (sc.get("beneish") or -9) >= -1.78 else "Zone d'attention." if sc.get("beneish") is not None else "Non calculable."),
            item("Altman Z-Score", "Risque de défaillance à deux ans.", fr(sc.get("altman"), 1) + adj("altman"), verdict(sc.get("altman"), 2.99, 1.81),
                 "Risque de défaillance faible." if (sc.get("altman") or 0) > 2.99 else "Zone de détresse : bilan à surveiller de près." if sc.get("altman") is not None and sc["altman"] <= 1.81 else "Zone grise." if sc.get("altman") is not None else "Non calculable."),
        ]
    else:
        qi.append(item("Piotroski, Beneish, Altman", "Scores de qualité comptable calculés sur le bilan.", "—", UNK, sc.get("why") or "Indisponibles."))
    qi += [
        item("Exercices bénéficiaires", "Nombre d'années avec un bénéfice positif.", f"{q.get('profit_years')} sur {q.get('years')}" if q.get("years") else "—",
             verdict(10 * q["profit_years"] / q["years"] if q.get("years") else None, 9.9, 6), "Bénéficiaire chaque année." if q.get("years") and q["profit_years"] == q["years"] else "Des années de perte." if q.get("years") else "Inconnu."),
        item("Stabilité de la marge", "Écart-type de la marge opérationnelle : plus il est faible, plus l'activité est prévisible.", fr(q.get("margin_sd"), 1, " pt"), verdict(q.get("margin_sd"), 3, 7, higher_is_better=False),
             "Activité régulière." if q.get("margin_sd") is not None and q["margin_sd"] <= 3 else "Marges en dents de scie : activité cyclique ou en transformation." if (q.get("margin_sd") or 0) >= 7 else "Variabilité moyenne." if q.get("margin_sd") is not None else "Inconnue."),
        item("Avantage concurrentiel", "Moyenne des notes qualitatives de la fiche (marque, coûts, brevets…), sur 5.", fr(q.get("moat"), 1, " /5"), verdict(q.get("moat"), 3.8, 2.6),
             "Position concurrentielle forte, difficile à attaquer." if (q.get("moat") or 0) >= 3.8 else "Peu de protection face aux concurrents." if q.get("moat") is not None and q["moat"] <= 2.6 else "Avantage modéré." if q.get("moat") is not None else "Non évalué."),
    ]
    S.append(("La qualité", qi))
    # --- valorisation
    pe, pem = v.get("pe"), v.get("pe_med")
    pe_gap = 100 * (pe / pem - 1) if pe and pem else None
    pf, pfm = v.get("pfcf"), v.get("pfcf_med")
    pf_gap = 100 * (pf / pfm - 1) if pf and pfm else None
    S.append(("Le prix", [
        item("PER", "Cours divisé par le bénéfice par action : combien d'années de bénéfice on paie.", fr(pe, 1, "x") + (f" (médiane {fr(pem, 1)}x)" if pem else ""), verdict(pe_gap, -15, 25, higher_is_better=False),
             "Moins cher que d'habitude." if pe_gap is not None and pe_gap <= -15 else "Plus cher que d'habitude : il faut que la croissance suive." if (pe_gap or 0) >= 25 else "Dans ses habitudes." if pe_gap is not None else "Non calculable (perte)."),
        item("Cours / cash-flow libre", "Même idée que le PER, avec l'argent réellement disponible.", fr(pf, 1, "x") + (f" (médiane {fr(pfm, 1)}x)" if pfm else ""), verdict(pf_gap, -15, 25, higher_is_better=False),
             "Moins cher que d'habitude." if pf_gap is not None and pf_gap <= -15 else "Plus cher que d'habitude." if (pf_gap or 0) >= 25 else "Dans ses habitudes." if pf_gap is not None else "Non calculable."),
        item("PEG", "PER divisé par la croissance annuelle du BPA. Autour de 1 ou moins : la croissance justifie le prix.", fr(v.get("peg"), 2), verdict(v.get("peg"), 1.2, 2.5, higher_is_better=False),
             "La croissance justifie le prix." if v.get("peg") is not None and v["peg"] <= 1.2 else "Prix élevé au regard de la croissance passée." if (v.get("peg") or 0) >= 2.5 else "Équilibre correct." if v.get("peg") is not None else "Non calculable."),
        item("Rendement du cash-flow libre", "Cash-flow libre divisé par la capitalisation : le « rendement » de l'entreprise si on l'achetait entière.", fr(G(ttm, "fcf_yield"), 1, " %"), verdict(G(ttm, "fcf_yield"), 5, 2),
             "Rendement élevé : prix modéré au regard du cash produit." if (G(ttm, "fcf_yield") or 0) >= 5 else "Rendement faible : on paie cher le cash produit." if G(ttm, "fcf_yield") is not None and G(ttm, "fcf_yield") <= 2 else "Rendement moyen." if G(ttm, "fcf_yield") is not None else "Non calculable."),
        item("Juste valeur (scénario central)", "Valeur estimée par actualisation des flux de trésorerie futurs, avec les hypothèses de la fiche.",
             (fr(fv.get("base"), 2, " " + sym) + f" (cours {fr(P, 2)})") if fv.get("base") else "—", verdict(fv.get("gap"), -15, 20, higher_is_better=False),
             ("Cours sous la juste valeur estimée." if (fv.get("gap") or 0) <= -15 else "Cours au-dessus de la juste valeur estimée." if (fv.get("gap") or 0) >= 20 else "Cours proche de la juste valeur estimée.") + " C'est une estimation, très sensible aux hypothèses." if fv.get("base") else "Pas de scénario."),
    ]))
    # --- actionnaire
    S.append(("Ce que reçoit l'actionnaire", [
        item("Rendement du dividende", "Dividende annuel divisé par le cours.", fr(dv.get("yield"), 1, " %") if dv.get("yield") else "Aucun", verdict(dv.get("yield") or 0, 2.5, 0.01),
             "Revenu régulier appréciable." if (dv.get("yield") or 0) >= 2.5 else "Pas de dividende : la société réinvestit tout (ou n'en a pas les moyens)." if not dv.get("yield") else "Dividende modeste."),
        (item("Part du bénéfice distribuée", "Dividendes divisés par le bénéfice.", "Non couvert (perte sur 12 mois)", NEG,
              "La société perd de l'argent sur 12 mois : le dividende est prélevé sur les réserves (trésorerie ou dette). Il pourrait être réduit si les pertes durent.")
         if dv.get("payout") is None and dv.get("uncovered_loss") else
         item("Part du bénéfice distribuée", "Dividendes divisés par le bénéfice.", fr(dv.get("payout"), 0, " %"), UNK if dv.get("payout") is None else (POS if dv["payout"] <= 60 else NEG if dv["payout"] >= 90 else NEU),
             "Dividende bien couvert par les bénéfices." if dv.get("payout") is not None and dv["payout"] <= 60 else "Dividende à peine couvert : risque de baisse." if (dv.get("payout") or 0) >= 90 else "Couverture correcte." if dv.get("payout") is not None else "Pas de dividende ou donnée absente.")),
        item("Dividende couvert par le cash", "Dividendes divisés par le cash-flow libre.", fr(dv.get("fcf_payout"), 0, " %") if dv.get("fcf_payout") is not None else ("Non couvert (cash-flow libre négatif)" if dv.get("uncovered_cash") else "—"),
             NEG if dv.get("uncovered_cash") else UNK if dv.get("fcf_payout") is None else (POS if dv["fcf_payout"] <= 70 else NEG if dv["fcf_payout"] >= 100 else NEU),
             "Le cash produit ne suffit pas à payer le dividende cette année." if dv.get("uncovered_cash") else "Dividende largement payé par le cash produit." if (dv.get("fcf_payout") or 999) <= 70
             else "Le dividende dépasse le cash produit." if (dv.get("fcf_payout") or 0) >= 100 else "Couverture correcte par le cash." if dv.get("fcf_payout") is not None else "Pas de dividende ou donnée absente."),
        item("Rachats d'actions", "Actions rachetées dans l'année, en % de la capitalisation : chaque action restante représente une plus grande part.", fr(dv.get("buyback_yield"), 1, " %"), verdict(dv.get("buyback_yield"), 1.5, -0.01),
             "Rachats significatifs." if (dv.get("buyback_yield") or 0) >= 1.5 else "Pas ou peu de rachats." if dv.get("buyback_yield") is not None else "Inconnu."),
    ]))
    # --- analystes
    t = est.get("targets") or {}
    rc = est.get("reco") or {}
    tot = sum(rc.values()) if rc else 0
    bull_share = 100 * (rc.get("strongBuy", 0) + rc.get("buy", 0)) / tot if tot else None
    ys = est.get("years") or []
    S.append(("Ce qu'attendent les analystes", [
        item("Objectif de cours moyen", "Moyenne des objectifs à 12 mois des analystes qui suivent la valeur.", (fr(t.get("mean"), 2, " " + sym) + f" ({fr(est.get('upside'), 0, ' %')})") if t.get("mean") else "—",
             verdict(est.get("upside"), 15, -5), "Les analystes voient du potentiel." if (est.get("upside") or 0) >= 15 else "Les analystes voient le cours trop haut." if est.get("upside") is not None and est["upside"] <= -5 else "Peu de potentiel selon les analystes." if est.get("upside") is not None else "Cliquez sur Actualiser pour relever le consensus."),
        item("Avis des analystes", "Part des analystes qui recommandent d'acheter.", fr(bull_share, 0, " %") + (f" sur {tot}" if tot else ""), verdict(bull_share, 60, 30),
             "Consensus favorable (les analystes se trompent souvent de concert)." if (bull_share or 0) >= 60 else "Consensus réservé." if bull_share is not None else "Inconnu."),
        item("Croissance attendue du BPA", "Prévision moyenne des analystes pour le prochain exercice.", fr(ys[-1].get("eps_growth"), 1, " %") if ys else "—", verdict(ys[-1].get("eps_growth") if ys else None, 8, 0),
             ("Les analystes attendent une hausse nette des bénéfices." if (ys[-1].get("eps_growth") or 0) >= 8 else "Les analystes attendent un recul des bénéfices." if (ys[-1].get("eps_growth") or 0) < 0 else "Croissance attendue modeste.") if ys else "Pas de prévision enregistrée."),
    ]))

    # ---------------------------------------------- lecture par horizon
    I = R.interp
    th = {x["name"]: x["score"] for x in ov.get("themes") or []}
    def m(xs, w=None):
        w = w or [1] * len(xs)
        pairs = [(x, wi) for x, wi in zip(xs, w) if x is not None]
        return sum(x * wi for x, wi in pairs) / sum(wi for _, wi in pairs) if pairs else None
    s_mom = I(mom, [(-40, 2), (-10, 4), (0, 5), (15, 7), (40, 9)]) if mom is not None else None
    s_up = I(est.get("upside"), [(-20, 0), (0, 4), (15, 6.5), (30, 8.5), (50, 10)]) if est.get("upside") is not None else None
    s_cons = I(ys[-1].get("eps_growth"), [(-15, 0), (0, 3), (8, 6), (15, 8), (25, 10)]) if ys and ys[-1].get("eps_growth") is not None else None
    s_pio = sc["piotroski"] / 9 * 10 if sc.get("piotroski") is not None else None
    s_alt = I(sc.get("altman"), [(1, 1), (1.81, 3), (2.99, 6.5), (5, 9), (8, 10)]) if sc.get("altman") is not None else None
    s_spread = I(spread, [(-5, 0), (0, 3), (5, 6), (15, 8.5), (30, 10)]) if spread is not None else None
    horizons = [
        ("court", "Court terme (moins d'un an)", m([None if short else ov.get("entry"), s_mom, s_up, c.get("s_dyn")], [0.4, 0.2, 0.25, 0.15]),
         "fenêtre d'entrée, momentum 12 mois, potentiel selon les analystes, dynamique du dernier trimestre"),
        ("moyen", "Moyen terme (1 à 3 ans)", m([th.get("Valorisation"), th.get("Croissance"), s_cons, s_pio]),
         "prix par rapport à l'historique et à la juste valeur, croissance, croissance attendue par les analystes, Piotroski"),
        ("long", "Long terme (5 ans et plus)", m([th.get("Avantage concurrentiel"), th.get("Rentabilité"), th.get("Solidité financière"), th.get("Génération de cash"), s_spread, s_alt, q.get("margin_stability")]),
         "avantage concurrentiel, rentabilité, création de valeur (ROIC face au coût du capital), solidité, cash, Altman, régularité des marges (pénalise les activités très cycliques)"),
    ]
    def lab(x):
        if x is None: return "Non évalué"
        return "Très favorable" if x >= 7.5 else "Favorable" if x >= 6 else "Mitigé" if x >= 4.5 else "Défavorable" if x >= 3 else "Très défavorable"
    hz = [{"key": k, "name": n, "score": None if s_ is None else round(s_, 1), "label": lab(s_), "based_on": b} for k, n, s_, b in horizons]

    allit = [it for _, its in S for it in its]
    pos = [it for it in allit if it["verdict"] == POS]
    neg = [it for it in allit if it["verdict"] == NEG]
    proj = projections(c, ov)
    rk = risk_stats([r for r in d["prices"] if r["ticker"] == T])
    lvl = 0
    if rk["vol"] is not None: lvl = 0 if rk["vol"] < 20 else 1 if rk["vol"] < 30 else 2 if rk["vol"] < 45 else 3
    flags = []
    if sc.get("altman") is not None and sc["altman"] <= 1.81: lvl += 1; flags.append("Altman en zone de détresse")
    if (h.get("debt_ebitda") or 0) >= 3.5: lvl += 1; flags.append("dette élevée")
    if (p.get("net_margin") or 0) < 0: lvl += 1; flags.append("société en perte")
    if co.get("verdict") == "Spéculatif": flags.append("dossier classé spéculatif dans la fiche")
    lvl = min(lvl, 3)
    rk["level"] = ["Faible", "Moyen", "Élevé", "Très élevé"][lvl]
    rk["flags"] = flags
    ai = None
    ap = os.path.join(ROOT, "recap_ai", f"{T}.md")
    if os.path.exists(ap):
        txt = open(ap, encoding="utf-8").read().strip()
        ai = {"text": txt, "date": dt.date.fromtimestamp(os.path.getmtime(ap)).isoformat()}
    return {"ticker": T, "row_id": T, "price": round(P, 2), "symbol": sym,
            "score10": ov.get("score"), "score20": None if ov.get("score") is None else round(ov["score"] * 2, 1),
            "sections": [{"title": t_, "items": its} for t_, its in S],
            "count": {"pos": len(pos), "neg": len(neg), "neu": len([i for i in allit if i["verdict"] == NEU]), "unk": len([i for i in allit if i["verdict"] == UNK])},
            "strengths": [i["name"] for i in pos][:6], "weaknesses": [i["name"] for i in neg][:6],
            "horizons": hz, "projection": proj, "risk": rk, "ai": ai, "verdict": co.get("verdict"), "verdict_line": co.get("verdict_line")}


def main():
    d = load()
    ovs = {o["ticker"]: o for o in json.load(open(os.path.join(ROOT, "data", "overview.json"), encoding="utf-8"))}
    res = []
    for co in d["companies"]:
        T = co["ticker"]
        if T not in ovs: continue
        try:
            res.append(one(d, T, ovs[T]))
        except Exception as e:
            print(f"ATTENTION : {T} : récap incomplet ({type(e).__name__} : {e})")
    def rnd(x):
        if isinstance(x, float): return round(x, 2)
        if isinstance(x, dict): return {k: rnd(v) for k, v in x.items()}
        if isinstance(x, list): return [rnd(v) for v in x]
        return x
    json.dump(rnd(res), open(os.path.join(ROOT, "data", "recap.json"), "w", encoding="utf-8"), ensure_ascii=False)


if __name__ == "__main__":
    main()
