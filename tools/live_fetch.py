"""Récupère sur internet les données de marché d'une valeur (Yahoo Finance, via la bibliothèque yfinance).
Ce module ne modifie rien : il renvoie un dictionnaire prêt à être enregistré dans overrides/live/<TICKER>.json.
Les montants sont convertis en millions de la devise de la fiche ; le BPA et les cours restent par action."""
import datetime as dt, logging, math
logging.getLogger("yfinance").setLevel(logging.CRITICAL)   # Yahoo signale chaque rubrique absente (« HTTP Error 404 ») : sans gravité, on la gère nous-mêmes

ITEMS = {  # clé interne -> lignes possibles des états financiers de Yahoo (la première trouvée est retenue)
    "revenue": ["Total Revenue", "Operating Revenue"],
    "gross_profit": ["Gross Profit"],
    "operating_income": ["Operating Income", "Total Operating Income As Reported", "EBIT"],
    "net_income": ["Net Income Common Stockholders", "Net Income", "Net Income From Continuing Operation Net Minority Interest"],
    "eps": ["Diluted EPS", "Basic EPS"],
    "ebitda": ["EBITDA", "Normalized EBITDA"],
    "da": ["Reconciled Depreciation", "Depreciation And Amortization", "Depreciation Amortization Depletion"],
    "shares": ["Diluted Average Shares", "Basic Average Shares"],
    "tax_rate": ["Tax Rate For Calcs"],
    "fcf": ["Free Cash Flow"],
    "ocf": ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities"],
    "capex": ["Capital Expenditure"],
    "dividends": ["Cash Dividends Paid", "Common Stock Dividend Paid"],
    "buybacks": ["Repurchase Of Capital Stock", "Common Stock Payments"],
    "cash": ["Cash And Cash Equivalents", "Cash Cash Equivalents And Short Term Investments"],
    "cash_sti": ["Cash Cash Equivalents And Short Term Investments", "Cash And Cash Equivalents"],
    "lt_debt": ["Long Term Debt", "Long Term Debt And Capital Lease Obligation"],
    "total_debt": ["Total Debt"],
    "equity": ["Stockholders Equity", "Common Stock Equity"],
    "cur_assets": ["Current Assets"],
    "cur_liab": ["Current Liabilities"],
    "inventory": ["Inventory"],
    "invested_capital": ["Invested Capital"],
    # postes de bilan pour les scores Piotroski, Beneish et Altman
    "total_assets": ["Total Assets"],
    "total_liabilities": ["Total Liabilities Net Minority Interest", "Total Liabilities"],
    "receivables": ["Accounts Receivable", "Receivables", "Gross Accounts Receivable"],
    "retained_earnings": ["Retained Earnings"],
    "working_capital": ["Working Capital"],
    "cogs": ["Cost Of Revenue", "Reconciled Cost Of Revenue"],
    "sga": ["Selling General And Administration", "Selling General And Administrative"],
    "ppe": ["Net PPE"],
    "ebit": ["EBIT"],
    "shares_out": ["Ordinary Shares Number", "Share Issued"],
}
PER_SHARE = {"eps"}
NO_SCALE = {"tax_rate"}
ABS = {"dividends", "buybacks", "capex"}


class FetchError(Exception):
    pass


def _f(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) or math.isinf(v) else v


def _iso(x):
    if x is None: return None
    if hasattr(x, "date") and callable(x.date): x = x.date()
    if isinstance(x, (dt.date, dt.datetime)): return x.isoformat()[:10]
    s = str(x)[:10]
    return s if len(s) == 10 and s[4] == "-" else None


def _statement(df, fx, unit=1e6):
    """DataFrame Yahoo (lignes = postes, colonnes = dates de clôture) -> liste [{end, items}] du plus récent au plus ancien."""
    out = []
    if df is None or getattr(df, "empty", True): return out
    lower = {str(i).strip().lower(): i for i in df.index}
    for col in df.columns:
        end = _iso(col)
        if not end: continue
        it = {}
        for key, names in ITEMS.items():
            for n in names:
                idx = lower.get(n.lower())
                if idx is None: continue
                v = _f(df.at[idx, col])
                if v is None: continue
                if key in ABS: v = abs(v)
                if key == "tax_rate": it[key] = v
                elif key in PER_SHARE: it[key] = v * fx
                elif key in ("shares", "shares_out"): it[key] = v / 1e6
                else: it[key] = v * fx / unit
                break
        if it: out.append({"end": end, "items": it})
    out.sort(key=lambda r: r["end"], reverse=True)
    return out


def _merge(*stmts):
    """Fusionne compte de résultat, flux et bilan par date de clôture."""
    by = {}
    for st in stmts:
        for r in st:
            by.setdefault(r["end"], {}).update({k: v for k, v in r["items"].items() if k not in by.get(r["end"], {})})
    return [{"end": e, "items": by[e]} for e in sorted(by, reverse=True)]


def _safe(fn, default=None):
    try:
        v = fn()
        return default if v is None else v
    except Exception:
        return default


def _fx(yf, src, dst):
    if not src or not dst or src.upper() == dst.upper(): return 1.0
    for pair, inv in ((f"{src}{dst}=X", False), (f"{dst}{src}=X", True)):
        h = _safe(lambda: yf.Ticker(pair).history(period="10d", interval="1d", auto_adjust=False))
        if h is not None and not h.empty:
            v = _f(h["Close"].dropna().iloc[-1])
            if v: return 1 / v if inv else v
    raise FetchError(f"Taux de change {src}→{dst} introuvable.")


def _news(items):
    out = []
    for n in items or []:
        c = n.get("content") if isinstance(n, dict) and isinstance(n.get("content"), dict) else n
        if not isinstance(c, dict): continue
        title = c.get("title")
        if not title: continue
        url = (c.get("canonicalUrl") or {}).get("url") if isinstance(c.get("canonicalUrl"), dict) else c.get("link")
        if not url and isinstance(c.get("clickThroughUrl"), dict): url = c["clickThroughUrl"].get("url")
        pub = (c.get("provider") or {}).get("displayName") if isinstance(c.get("provider"), dict) else c.get("publisher")
        date = _iso(c.get("pubDate") or c.get("displayTime"))
        if not date and c.get("providerPublishTime"):
            date = dt.datetime.fromtimestamp(c["providerPublishTime"], dt.timezone.utc).date().isoformat()
        out.append({"date": date, "title": title.strip(), "publisher": pub or "", "url": url or ""})
    out.sort(key=lambda r: r["date"] or "", reverse=True)
    return out[:10]


def _estimates(yf, t, target, ffx, pfx):
    """Consensus des analystes relevé par Yahoo Finance : BPA et chiffre d'affaires attendus, objectifs de cours,
    répartition des recommandations et derniers changements d'avis."""
    out = {}
    def periodic(df, kind):
        rows = {}
        if df is None or getattr(df, "empty", True): return rows
        for per in ("0y", "+1y", "0q", "+1q"):
            if per not in df.index: continue
            r = df.loc[per]
            cur = str(r.get("currency") or "").upper()
            fx = ffx
            if cur and cur != target:
                try: fx = _fx(yf, cur, target)
                except FetchError: fx = None
            if fx is None: continue
            k = 1 if kind == "eps" else 1e6
            g = lambda c: (_f(r.get(c)) * fx / k) if _f(r.get(c)) is not None else None
            rows[per] = {"avg": g("avg"), "low": g("low"), "high": g("high"), "year_ago": g("yearAgoEps" if kind == "eps" else "yearAgoRevenue"),
                         "n": _f(r.get("numberOfAnalysts")), "growth": (100 * _f(r.get("growth"))) if _f(r.get("growth")) is not None else None}
        return rows
    out["eps"] = periodic(_safe(lambda: t.earnings_estimate), "eps")
    out["revenue"] = periodic(_safe(lambda: t.revenue_estimate), "revenue")
    pt = _safe(lambda: t.analyst_price_targets, {}) or {}
    out["targets"] = {k: (_f(pt.get(k)) * pfx if _f(pt.get(k)) is not None else None) for k in ("low", "mean", "median", "high")}
    rs = _safe(lambda: t.recommendations_summary)
    if rs is not None and not getattr(rs, "empty", True):
        r0 = rs.iloc[0]
        out["reco"] = {k: int(_f(r0.get(k)) or 0) for k in ("strongBuy", "buy", "hold", "sell", "strongSell")}
    ud = _safe(lambda: t.upgrades_downgrades)
    if ud is not None and not getattr(ud, "empty", True):
        hist = []
        for idx, r in ud.sort_index(ascending=False).head(12).iterrows():
            tp = _f(r.get("currentPriceTarget")); tp0 = _f(r.get("priorPriceTarget"))
            hist.append({"date": _iso(idx), "firm": str(r.get("Firm") or ""), "to": str(r.get("ToGrade") or ""), "from": str(r.get("FromGrade") or ""),
                         "action": str(r.get("Action") or ""), "target": tp * pfx if tp else None, "prior_target": tp0 * pfx if tp0 else None,
                         "target_action": str(r.get("priceTargetAction") or "")})
        out["changes"] = hist
    return out


def fetch(symbol, currency=None, yf=None):
    """Télécharge tout ce qu'il faut pour une valeur. `currency` = devise de la fiche (None : celle de la cotation)."""
    if yf is None:
        try:
            import yfinance as yf
        except ImportError:
            raise FetchError("La bibliothèque yfinance n'est pas installée : lancez install.sh (ou « pip install yfinance »).")
    logging.getLogger("yfinance").setLevel(logging.CRITICAL)
    t = yf.Ticker(symbol)
    info = _safe(lambda: t.info, {}) or {}
    try:
        hist = t.history(period="max", interval="1mo", auto_adjust=False, actions=False)
    except Exception as e:
        raise FetchError(f"Impossible de joindre Yahoo Finance pour {symbol} : pas de connexion internet, ou Yahoo refuse temporairement les requêtes. Réessayez dans quelques minutes. (Détail technique : {e})")
    if hist is None or hist.empty:
        raise FetchError(f"Aucun cours trouvé sur Yahoo Finance pour le symbole {symbol} (symbole faux, ou Yahoo injoignable).")
    daily = _safe(lambda: t.history(period="10d", interval="1d", auto_adjust=False, actions=False))
    dh = _safe(lambda: t.history(period="5y", interval="1d", auto_adjust=False, actions=False))   # onglet « Court terme »

    pcur = info.get("currency") or currency or ""
    pscale = 1.0
    if pcur in ("GBp", "GBX"): pcur, pscale = "GBP", 0.01
    if pcur == "ZAc": pcur, pscale = "ZAR", 0.01
    target = (currency or pcur).upper()
    pfx = _fx(yf, pcur.upper(), target) * pscale if pcur else pscale
    fcur = (info.get("financialCurrency") or pcur or target).upper()
    ffx = _fx(yf, fcur, target)

    monthly = []
    for idx, row in hist.iterrows():
        v = _f(row.get("Close"))
        if v and v > 0: monthly.append([_iso(idx)[:7], round(v * pfx, 4)])
    seen = {}
    for ym, v in monthly: seen[ym] = v
    monthly = sorted(seen.items())
    last = {"close": monthly[-1][1], "date": monthly[-1][0] + "-01"}
    if daily is not None and not daily.empty:
        d = daily["Close"].dropna()
        if len(d): last = {"close": round(_f(d.iloc[-1]) * pfx, 4), "date": _iso(d.index[-1])}

    days = []
    if dh is not None and not getattr(dh, "empty", True):
        for idx, row in dh.iterrows():
            cl = _f(row.get("Close"))
            if not cl or cl <= 0: continue
            o, h, l, v = _f(row.get("Open")), _f(row.get("High")), _f(row.get("Low")), _f(row.get("Volume"))
            days.append([_iso(idx), round(o * pfx, 4) if o else None, round(h * pfx, 4) if h else None, round(l * pfx, 4) if l else None,
                         round(cl * pfx, 4), int(v) if v else None])

    annual = _merge(_statement(_safe(lambda: t.income_stmt), ffx), _statement(_safe(lambda: t.cashflow), ffx), _statement(_safe(lambda: t.balance_sheet), ffx))
    quarterly = _merge(_statement(_safe(lambda: t.quarterly_income_stmt), ffx), _statement(_safe(lambda: t.quarterly_cashflow), ffx),
                       _statement(_safe(lambda: t.quarterly_balance_sheet), ffx))
    ttm_flows = _merge(_statement(_safe(lambda: t.ttm_income_stmt), ffx), _statement(_safe(lambda: t.ttm_cashflow), ffx))
    ttm = None
    if ttm_flows and quarterly:
        q0 = quarterly[0]
        it = dict(ttm_flows[0]["items"])
        for k in ("cash", "cash_sti", "lt_debt", "total_debt", "equity", "cur_assets", "cur_liab", "inventory", "invested_capital"):
            if k in q0["items"]: it[k] = q0["items"][k]
        ttm = {"end": q0["end"], "items": it}

    cal = _safe(lambda: t.calendar, {}) or {}
    ed = _safe(lambda: t.get_earnings_dates(limit=12))
    edates, ehist = [], []
    if ed is not None and not getattr(ed, "empty", True):
        edates = sorted({_iso(i) for i in ed.index if _iso(i)})
        for i, r in ed.iterrows():   # publications passées : BPA attendu / publié (surprise)
            est, rep = _f(r.get("EPS Estimate")), _f(r.get("Reported EPS"))
            if _iso(i) and est is not None and rep is not None:
                ehist.append({"date": _iso(i), "est": est * ffx, "rep": rep * ffx, "surprise": _f(r.get("Surprise(%)"))})
        ehist.sort(key=lambda x: x["date"], reverse=True)
    news = _news(_safe(lambda: t.get_news(count=10), []))

    num = lambda k: _f(info.get(k))
    mc = num("marketCap")
    div_rate = num("dividendRate") or num("trailingAnnualDividendRate")
    px_now = last["close"]
    return {
        "symbol": symbol,
        "fetched_at": dt.datetime.now().isoformat(timespec="minutes"),
        "currency": target, "price_currency": pcur, "fin_currency": fcur, "fx_fin": ffx, "fx_price": pfx,
        "info": {
            "name": info.get("longName") or info.get("shortName") or symbol,
            "sector": info.get("sector") or "", "industry": info.get("industry") or "", "country": info.get("country") or "",
            "exchange": info.get("fullExchangeName") or info.get("exchange") or "",
            "shares_m": (num("sharesOutstanding") or 0) / 1e6 or None,
            "total_debt_m": (num("totalDebt") * ffx / 1e6) if num("totalDebt") is not None else None,
            "total_cash_m": (num("totalCash") * ffx / 1e6) if num("totalCash") is not None else None,
            "market_cap_m": mc * pfx / 1e6 if mc else None,
            "pe": num("trailingPE"), "fwd_pe": num("forwardPE"), "ps": num("priceToSalesTrailing12Months"),
            "ev_sales": num("enterpriseToRevenue"), "ev_ebitda": num("enterpriseToEbitda"),
            "fcf_m": (num("freeCashflow") * ffx / 1e6) if num("freeCashflow") is not None else None,
            "div_yield": round(100 * div_rate * pfx / px_now, 2) if div_rate and px_now else None,
            "summary": (info.get("longBusinessSummary") or "")[:600],
        },
        "monthly": monthly, "last": last, "daily": days,
        "annual": annual, "quarterly": quarterly, "ttm": ttm,
        "calendar": {"earnings": [_iso(x) for x in (cal.get("Earnings Date") or []) if _iso(x)],
                     "ex_div": _iso(cal.get("Ex-Dividend Date")), "div": _iso(cal.get("Dividend Date"))},
        "earnings_dates": edates, "earnings_hist": ehist[:8],
        "news": news,
        "estimates": _safe(lambda: _estimates(yf, t, target, ffx, pfx), {}),
        "reco_key": info.get("recommendationKey") or "", "n_opinions": _f(info.get("numberOfAnalystOpinions")),
    }


def search(q, yf=None, n=8):
    """Recherche d'un symbole Yahoo à partir d'un nom de société ou d'un code."""
    if yf is None:
        try:
            import yfinance as yf
        except ImportError:
            raise FetchError("La bibliothèque yfinance n'est pas installée : lancez install.sh.")
    if not hasattr(yf, "Search"):
        raise FetchError("Votre version de yfinance ne sait pas chercher : tapez directement le symbole Yahoo (ex. HO.PA).")
    try:
        quotes = yf.Search(q, max_results=n, news_count=0).quotes
    except Exception as e:
        raise FetchError(f"Recherche impossible (Yahoo injoignable ?) : {e}")
    out = []
    for x in quotes or []:
        if x.get("quoteType") not in ("EQUITY", None): continue
        out.append({"symbol": x.get("symbol"), "name": x.get("longname") or x.get("shortname") or x.get("symbol"),
                    "exchange": x.get("exchDisp") or x.get("exchange") or ""})
    return out
