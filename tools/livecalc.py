"""Calculs à partir des données téléchargées (overrides/live/<T>.json) : lignes de fondamentaux, trimestre,
multiples, agenda. Aucun accès réseau ici : utilisé par tools/overrides.py pendant la reconstruction."""
import datetime as dt

MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def d(s):
    return dt.date(int(s[:4]), int(s[5:7]), int(s[8:10]))


def fr_date(s):
    x = d(s); return f"{x.day} {MOIS[x.month - 1]} {x.year}"


def mo(s):
    x = d(s); return f"{MOIS[x.month - 1]} {x.year}"


def r2(v, n=2):
    return "" if v is None else round(v, n)


def div(a, b, k=1.0):
    return None if a is None or b in (None, 0) else k * a / b


def fund_row(period, end, it, price, shares_m):
    """Ligne au format F_COLS du dashboard. it = postes en millions ; price = cours retenu ; shares_m = millions d'actions."""
    g = it.get
    rev, oi, ni, fcf = g("revenue"), g("operating_income"), g("net_income"), g("fcf")
    sh = shares_m or g("shares")
    mc = price * sh if price and sh else None
    cash = g("cash_sti") if g("cash_sti") is not None else g("cash")
    debt = g("total_debt")
    nd = (debt or 0) - (cash or 0) if debt is not None or cash is not None else None
    ebitda = g("ebitda")
    if ebitda is None and oi is not None and g("da") is not None: ebitda = oi + g("da")
    ev = mc + nd if mc is not None and nd is not None else None
    eps = g("eps")
    tax = g("tax_rate")
    tax = 0.25 if tax is None or not (0 <= tax <= 0.6) else tax
    ic = g("invested_capital")
    if ic is None and g("equity") is not None: ic = g("equity") + (debt or 0) - (cash or 0)
    quick = div((g("cur_assets") or 0) - (g("inventory") or 0), g("cur_liab")) if g("cur_assets") is not None else None
    return {
        "period": period, "period_end": end,
        "revenue": r2(rev, 0), "gross_profit": r2(g("gross_profit"), 0), "operating_income": r2(oi, 0), "net_income": r2(ni, 0),
        "eps": r2(eps), "fcf": r2(fcf, 0), "ocf": r2(g("ocf"), 0), "dividends_paid": r2(g("dividends"), 0), "buybacks": r2(g("buybacks"), 0),
        "cash": r2(cash, 0), "lt_debt": r2(g("lt_debt"), 0), "equity": r2(g("equity"), 0),
        "gross_margin": r2(div(g("gross_profit"), rev, 100)), "op_margin": r2(div(oi, rev, 100)),
        "net_margin": r2(div(ni, rev, 100)), "fcf_margin": r2(div(fcf, rev, 100)),
        "pe": r2(price / eps) if price and eps and eps > 0 else "",
        "ps": r2(div(mc, rev)), "ev_ebitda": r2(div(ev, ebitda)) if ebitda and ebitda > 0 else "",
        "fcf_yield": r2(div(fcf, mc, 100)), "div_yield": r2(div(g("dividends"), mc, 100)) if g("dividends") else "",
        "debt_equity": r2(div(debt, g("equity"))) if g("equity") and g("equity") > 0 else "",
        "debt_ebitda": r2(div(debt, ebitda)) if ebitda and ebitda > 0 and debt is not None else "",
        "current_ratio": r2(div(g("cur_assets"), g("cur_liab"))), "quick_ratio": r2(quick),
        "roe": r2(div(ni, g("equity"), 100)) if g("equity") and g("equity") > 0 else "",
        "roic": r2(div(oi * (1 - tax), ic, 100)) if oi is not None and ic and ic > 0 else "",
        "payout": r2(div(g("dividends"), ni, 100)) if ni and ni > 0 and g("dividends") else "",
        "buyback_yield": r2(div(g("buybacks"), mc, 100)) if g("buybacks") else "",
    }


def spacing_months(qs):
    if len(qs) < 2: return 3
    a, b = d(qs[0]["end"]), d(qs[1]["end"])
    m = round(((a - b).days) / 30.4)
    return 6 if m >= 5 else 3


def quarter_rows(qs, sym):
    """Indicateurs standard du dernier trimestre (ou semestre) publié, face au précédent et à un an avant."""
    if not qs: return []
    step = spacing_months(qs)
    word = "Sem." if step == 6 else "Trim."
    cur = qs[0]
    prev = qs[1] if len(qs) > 1 else None
    target = d(cur["end"]) - dt.timedelta(days=365)
    yoy = next((q for q in qs[1:] if abs((d(q["end"]) - target).days) <= 45), None)
    lab = lambda q: f"{word} {mo(q['end'])}" if q else ""

    def val(q, k):
        if not q: return None
        it = q["items"]
        if k == "op_margin":
            return div(it.get("operating_income"), it.get("revenue"), 100)
        if k == "net_debt":
            if it.get("total_debt") is None and it.get("cash") is None: return None
            return (it.get("total_debt") or 0) - (it.get("cash_sti") if it.get("cash_sti") is not None else (it.get("cash") or 0))
        return it.get(k)

    spec = [("Chiffre d'affaires", "M" + sym, "revenue", 0, "up"), ("Résultat d'exploitation", "M" + sym, "operating_income", 0, "up"),
            ("Marge opérationnelle", "%", "op_margin", 1, "up"), ("Résultat net", "M" + sym, "net_income", 0, "up"),
            ("BPA dilué", sym, "eps", 2, "up"), ("Cash-flow d'exploitation", "M" + sym, "ocf", 0, "up"),
            ("Cash-flow libre", "M" + sym, "fcf", 0, "up"), ("Dette nette", "M" + sym, "net_debt", 0, "down")]
    rows = []
    for name, unit, k, n, good in spec:
        v = val(cur, k)
        if v is None: continue
        pv, yv = val(prev, k), val(yoy, k)
        rows.append([name, unit, lab(cur), round(v, n), lab(prev) if pv is not None else "", "" if pv is None else round(pv, n),
                     lab(yoy) if yv is not None else "", "" if yv is None else round(yv, n), good])
    return rows


MOIS_LONG = {"janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4, "mai": 5, "juin": 6, "juillet": 7, "août": 8, "aout": 8,
             "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12, "decembre": 12}
DATE_RE = __import__("re").compile(r"\b(\d{1,2})(?:er)? (janvier|février|fevrier|mars|avril|mai|juin|juillet|août|aout|septembre|octobre|novembre|décembre|decembre) (20\d\d)\b", 2)


def fiche_dates(rows):
    """Dates écrites dans les catalyseurs de la fiche (« Résultats annuels, le 12 mai 2027 ») → événements."""
    out = []
    for a in rows:
        m = DATE_RE.search(a.get("title") or "")
        if not m: continue
        try:
            x = dt.date(int(m.group(3)), MOIS_LONG[m.group(2).lower()], int(m.group(1)))
        except ValueError:
            continue
        out.append({"date": x.isoformat(), "event": a["title"].strip(), "source": "Fiche, catalyseurs" + (f" ({a['source']})" if a.get("source") else "")})
    return out


def events(T, live, today, manual, fiche=()):
    """Prochaines dates : fichier agenda/<T>.txt, dates des catalyseurs de la fiche, Yahoo (résultats, dividende)."""
    out, seen = [], set()

    def add(date, label, kind, src, est=False):
        if not date or date < today or (date, kind) in seen: return
        seen.add((date, kind))
        out.append({"ticker": T, "date": date, "event": label, "kind": kind, "estimated": 1 if est else 0, "source": src})

    for m in manual:
        add(m["date"], m["event"], "agenda", m.get("source") or "agenda/" + T + ".txt (saisi à la main)")
    for m in fiche:
        add(m["date"], m["event"], "fiche", m["source"])
    near = lambda x: any(e["kind"] in ("agenda", "fiche") and "sultat" in e["event"].lower() and abs((d(e["date"]) - d(x)).days) <= 10 for e in out)
    if live:
        src = f"Yahoo Finance ({live.get('symbol', '')}), relevé le {fr_date(live['fetched_at'][:10]) if live.get('fetched_at') else '?'}"
        cal = live.get("calendar") or {}
        ear = sorted(x for x in cal.get("earnings") or [] if x)
        ear = [x for x in ear if not near(x)]
        if len(ear) >= 2 and ear[0] != ear[-1]:
            add(ear[0], f"Publication des résultats, attendue entre le {fr_date(ear[0])} et le {fr_date(ear[-1])}", "resultats", src, True)
        elif ear:
            add(ear[0], "Publication des résultats", "resultats", src)
        for x in live.get("earnings_dates") or []:
            if x and x >= today and not near(x) and not any(e["kind"] == "resultats" and abs((d(e["date"]) - d(x)).days) <= 10 for e in out):
                add(x, "Publication des résultats", "resultats", src)
        add(cal.get("ex_div"), "Détachement du dividende (date ex-dividende)", "dividende", src)
        add(cal.get("div"), "Paiement du dividende", "paiement", src)
    out.sort(key=lambda e: e["date"])
    return out


def read_agenda(path):
    """agenda/<T>.txt : une ligne « AAAA-MM-JJ | événement | source » (la source est facultative)."""
    rows = []
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except OSError:
        return rows
    for l in lines:
        l = l.strip()
        if not l or l.startswith("#"): continue
        p = [x.strip() for x in l.split("|")]
        if len(p) >= 2 and len(p[0]) == 10 and p[0][4] == "-":
            rows.append({"date": p[0], "event": p[1], "source": p[2] if len(p) > 2 else ""})
    return rows


def auto_dcf(T, ttm, ann):
    """Hypothèses automatiques pour une fiche créée depuis la page (à revoir) : prolongent les tendances récentes."""
    it = ttm["items"] if ttm else (ann[0]["items"] if ann else {})
    rev = it.get("revenue")
    revs = [a["items"].get("revenue") for a in sorted(ann, key=lambda a: a["end"]) if a["items"].get("revenue")]
    g = 100 * ((revs[-1] / revs[0]) ** (1 / (len(revs) - 1)) - 1) if len(revs) >= 2 and revs[0] > 0 else 5.0
    g = max(-5.0, min(g, 20.0))
    m = div(it.get("operating_income"), rev, 100) or 10.0
    m = max(2.0, min(m, 45.0))
    da = div(it.get("da"), rev, 100) or 4.0
    cx = div(it.get("capex"), rev, 100) or 4.0
    tax = it.get("tax_rate"); tax = 25.0 if tax is None or not (0 <= tax <= 0.6) else 100 * tax
    base = dict(revenue0_m=round(rev or 0, 0), tax_rate=round(tax, 1), da_pct=round(da, 1), capex_pct=round(cx, 1), nwc_pct=10.0, other_pct=0.0)
    why = "Hypothèse automatique (fiche créée depuis la page) : "
    return [
        dict(ticker=T, scenario="bear", label="Pessimiste", rev_growth=round(g / 2 - 2, 1), op_margin=round(m * 0.8, 1), wacc=10.0, terminal_g=1.5,
             rationale=why + "croissance divisée par deux moins 2 points, marge réduite d'un cinquième.", **base),
        dict(ticker=T, scenario="base", label="Central", rev_growth=round(g, 1), op_margin=round(m, 1), wacc=9.0, terminal_g=2.0,
             rationale=why + f"croissance du chiffre d'affaires des derniers exercices ({round(g, 1)} %/an) et marge actuelle prolongées.", **base),
        dict(ticker=T, scenario="bull", label="Optimiste", rev_growth=round(g * 1.3 + 1, 1), op_margin=round(m * 1.1, 1), wacc=8.5, terminal_g=2.5,
             rationale=why + "croissance supérieure de 30 % plus 1 point, marge en hausse d'un dixième.", **base),
    ]
