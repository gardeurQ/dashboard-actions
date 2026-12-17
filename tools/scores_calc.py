"""Scores de qualité comptable calculés sur les deux derniers exercices annuels téléchargés (Yahoo Finance) :
- Piotroski F-Score (0 à 9) : santé financière et amélioration d'une année sur l'autre ;
- Beneish M-Score : probabilité que les comptes soient « embellis » ;
- Altman Z-Score : risque de défaillance à deux ans.
Ces formules ont été conçues pour des entreprises industrielles et commerciales ; elles sont peu pertinentes
pour les banques et les assureurs (le script le signale)."""
import json, os

FIN_WORDS = ("banque", "bank", "assur", "insurance", "réassur")


def _g(it, k):
    v = it.get(k)
    return None if v is None else float(v)


def _div(a, b):
    return None if a is None or b in (None, 0) else a / b


def piotroski(cur, prev):
    """9 critères vrais/faux. Renvoie (score, détail, nombre de critères calculables)."""
    c, p = cur["items"], prev["items"]
    ta, ta0 = _g(c, "total_assets"), _g(p, "total_assets")
    roa, roa0 = _div(_g(c, "net_income"), ta), _div(_g(p, "net_income"), ta0)
    cfo = _g(c, "ocf")
    lev, lev0 = _div(_g(c, "lt_debt") or 0.0, ta) if ta else None, _div(_g(p, "lt_debt") or 0.0, ta0) if ta0 else None
    cr, cr0 = _div(_g(c, "cur_assets"), _g(c, "cur_liab")), _div(_g(p, "cur_assets"), _g(p, "cur_liab"))
    sh, sh0 = _g(c, "shares_out") or _g(c, "shares"), _g(p, "shares_out") or _g(p, "shares")
    gm = _div((_g(c, "gross_profit") if _g(c, "gross_profit") is not None else None), _g(c, "revenue"))
    gm0 = _div((_g(p, "gross_profit") if _g(p, "gross_profit") is not None else None), _g(p, "revenue"))
    at, at0 = _div(_g(c, "revenue"), ta), _div(_g(p, "revenue"), ta0)
    tests = [
        ("Bénéfice positif (rentabilité des actifs > 0)", None if roa is None else roa > 0),
        ("Cash-flow d'exploitation positif", None if cfo is None else cfo > 0),
        ("Rentabilité des actifs en hausse sur un an", None if roa is None or roa0 is None else roa > roa0),
        ("Cash-flow d'exploitation supérieur au bénéfice (bénéfice de qualité)", None if cfo is None or _g(c, "net_income") is None else cfo > _g(c, "net_income")),
        ("Endettement à long terme en baisse (rapporté aux actifs)", None if lev is None or lev0 is None else lev <= lev0),
        ("Liquidité générale en hausse", None if cr is None or cr0 is None else cr > cr0),
        ("Pas de création d'actions nouvelles (pas de dilution)", None if sh is None or sh0 is None else sh <= sh0 * 1.005),
        ("Marge brute en hausse", None if gm is None or gm0 is None else gm > gm0),
        ("Rotation des actifs en hausse (ventes / actifs)", None if at is None or at0 is None else at > at0),
    ]
    known = [t for t in tests if t[1] is not None]
    return sum(1 for t in known if t[1]), [{"test": n, "ok": v} for n, v in tests], len(known)


def beneish(cur, prev):
    """M-Score à 8 variables. Une variable impossible à calculer vaut 1 (neutre) ; au-delà de 3 manquantes, pas de score."""
    c, p = cur["items"], prev["items"]
    S, S0 = _g(c, "revenue"), _g(p, "revenue")
    if not S or not S0: return None, [], 8
    def gm(it):
        if _g(it, "gross_profit") is not None: return _div(_g(it, "gross_profit"), _g(it, "revenue"))
        if _g(it, "cogs") is not None: return _div(_g(it, "revenue") - _g(it, "cogs"), _g(it, "revenue"))
        return None
    def aq(it):
        ta = _g(it, "total_assets")
        if not ta or _g(it, "cur_assets") is None or _g(it, "ppe") is None: return None
        return 1 - (_g(it, "cur_assets") + _g(it, "ppe")) / ta
    def dep(it):
        d, ppe = _g(it, "da"), _g(it, "ppe")
        return _div(d, (d or 0) + ppe) if d is not None and ppe is not None else None
    def lv(it):
        ta = _g(it, "total_assets")
        return _div((_g(it, "cur_liab") or 0) + (_g(it, "lt_debt") or 0), ta) if ta and _g(it, "cur_liab") is not None else None
    ratio = lambda a, b: _div(a, b) if a is not None and b is not None and b != 0 else None
    v = {
        "DSRI": ratio(_div(_g(c, "receivables"), S), _div(_g(p, "receivables"), S0)),
        "GMI": ratio(gm(p), gm(c)),
        "AQI": ratio(aq(c), aq(p)),
        "SGI": S / S0,
        "DEPI": ratio(dep(p), dep(c)),
        "SGAI": ratio(_div(_g(c, "sga"), S), _div(_g(p, "sga"), S0)),
        "LVGI": ratio(lv(c), lv(p)),
        "TATA": _div((_g(c, "net_income") - _g(c, "ocf")) if _g(c, "net_income") is not None and _g(c, "ocf") is not None else None, _g(c, "total_assets")),
    }
    missing = [k for k, x in v.items() if x is None]
    if len(missing) > 3: return None, missing, len(missing)
    for k in missing: v[k] = 0.0 if k == "TATA" else 1.0
    m = (-4.84 + 0.920 * v["DSRI"] + 0.528 * v["GMI"] + 0.404 * v["AQI"] + 0.892 * v["SGI"] + 0.115 * v["DEPI"]
         - 0.172 * v["SGAI"] + 4.679 * v["TATA"] - 0.327 * v["LVGI"])
    return m, missing, len(missing)


def altman(cur, mcap):
    """Z-Score d'origine (1968) : 1,2·FR/A + 1,4·RN/A + 3,3·EBIT/A + 0,6·Capi/Dettes + 1,0·CA/A."""
    c = cur["items"]
    ta, tl = _g(c, "total_assets"), _g(c, "total_liabilities")
    wc = _g(c, "working_capital")
    if wc is None and _g(c, "cur_assets") is not None and _g(c, "cur_liab") is not None: wc = _g(c, "cur_assets") - _g(c, "cur_liab")
    ebit = _g(c, "ebit") if _g(c, "ebit") is not None else _g(c, "operating_income")
    parts = [wc, _g(c, "retained_earnings"), ebit, mcap, tl, _g(c, "revenue")]
    if not ta or any(x is None for x in parts) or not tl: return None
    return 1.2 * wc / ta + 1.4 * _g(c, "retained_earnings") / ta + 3.3 * ebit / ta + 0.6 * mcap / tl + 1.0 * _g(c, "revenue") / ta


def from_live(root, T, sector="", price=None, shares_m=None):
    """Lit overrides/live/<T>.json et renvoie les trois scores (ou la raison de leur absence)."""
    p = os.path.join(root, "overrides", "live", f"{T}.json")
    if not os.path.exists(p):
        return {"status": "absent", "why": "Cliquez sur « Actualiser » : les scores ont besoin du bilan détaillé, téléchargé depuis Yahoo Finance."}
    L = json.load(open(p, encoding="utf-8"))
    ann = sorted(L.get("annual") or [], key=lambda a: a["end"], reverse=True)
    ann = [a for a in ann if a["items"].get("revenue") and a["items"].get("total_assets")]
    if len(ann) < 2:
        return {"status": "absent", "why": "Yahoo Finance ne fournit pas deux bilans annuels complets pour cette valeur."}
    cur, prev = ann[0], ann[1]
    fin = any(w in (sector or "").lower() for w in FIN_WORDS)
    px = price or (L.get("last") or {}).get("close")
    sh = shares_m or (L.get("info") or {}).get("shares_m") or cur["items"].get("shares_out")
    f, detail, nf = piotroski(cur, prev)
    m, missing, nm = beneish(cur, prev)
    z = altman(cur, px * sh if px and sh else None)
    lab_f = None if nf < 6 else ("solide" if f >= 7 else "moyen" if f >= 4 else "fragile")
    lab_m = None if m is None else ("risque faible de comptes embellis" if m < -2.22 else "zone d'attention" if m < -1.78 else "signal d'alerte : à creuser")
    lab_z = None if z is None else ("zone sûre" if z > 2.99 else "zone grise" if z > 1.81 else "zone de détresse")
    # adjectif court + tonalité (bon / moyen / mauvais) pour l'affichage
    adj_f = None if nf < 6 else ("Excellent", "good") if f >= 8 else ("Bon", "good") if f >= 6 else ("Moyen", "mid") if f >= 4 else ("Faible", "bad") if f >= 2 else ("Mauvais", "bad")
    adj_m = None if m is None else ("Très rassurant", "good") if m < -2.5 else ("Rassurant", "good") if m < -2.22 else ("À surveiller", "mid") if m < -1.78 else ("Inquiétant", "bad")
    adj_z = None if z is None else ("Très solide", "good") if z > 4 else ("Solide", "good") if z > 2.99 else ("Moyen", "mid") if z > 1.81 else ("Faible", "bad") if z > 1.1 else ("Très faible", "bad")
    return {"status": "ok", "year": cur["end"][:4], "prev_year": prev["end"][:4], "source": f"Yahoo Finance ({L.get('symbol')}), relevé le {L.get('fetched_at', '')[:10]}",
            "financial": fin,
            "piotroski": f if nf >= 6 else None, "piotroski_known": nf, "piotroski_detail": detail, "piotroski_label": lab_f, "piotroski_adj": adj_f,
            "beneish": None if m is None else round(m, 2), "beneish_missing": missing, "beneish_label": lab_m, "beneish_adj": adj_m,
            "altman": None if z is None else round(z, 2), "altman_label": lab_z, "altman_adj": adj_z}
