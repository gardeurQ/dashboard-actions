"""Rapport d'investissement d'une valeur : synthèse des chiffres, notes sur 10 par thème, note globale et fenêtre d'entrée.
Les notes sont calculées par des règles fixes (expliquées dans le rapport), à partir des données du dashboard.
Usage : python3 tools/report.py TICKER [--html] [--sans-ia]
  → écrit reports/RAPPORT_<TICKER>_<date>.md (et .html avec --html) et affiche les notes.
Pour des données fraîches, lancez d'abord python3 tools/refresh.py TICKER (le bouton « Rapport à jour » fait les deux)."""
import datetime as dt, html as _html, json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load, find_company, num
import synth
from dcf import dcf

# ------------------------------------------------------------------ outils
def interp(x, pts):
    """Interpolation linéaire sur une table [(x, note)], bornée aux extrémités."""
    if x is None: return None
    pts = sorted(pts)
    if x <= pts[0][0]: return pts[0][1]
    if x >= pts[-1][0]: return pts[-1][1]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1: return y0 + (y1 - y0) * (x - x0) / (x1 - x0)

def mean(v):
    v = [x for x in v if x is not None]
    return sum(v) / len(v) if v else None

def f(v, d=1, suf=""):
    if v is None: return "—"
    s = f"{v:,.{d}f}".replace(",", " ").replace(".", ",")
    return s + suf

def cagr(a, b, years):
    if a is None or b is None or a <= 0 or b <= 0 or years <= 0: return None
    return 100 * ((b / a) ** (1 / years) - 1)

# ------------------------------------------------------------------ technique (mêmes calculs que la page)
def years_from(d0, d):
    p = lambda s: dt.date(int(s[:4]), int(s[5:7]), int(s[8:10]))
    return (p(d) - p(d0)).days / 365.25

def technique(px):
    s = sorted(((r["date"], float(r["close"])) for r in px if num(r["close"]) and float(r["close"]) > 0))
    n = len(s); c = [x[1] for x in s]
    xs = [years_from(s[0][0], d) for d, _ in s]; ys = [math.log(v) for v in c]
    sx, sy = sum(xs), sum(ys); sxx = sum(x * x for x in xs); sxy = sum(x * y for x, y in zip(xs, ys))
    b = (n * sxy - sx * sy) / (n * sxx - sx * sx); a = (sy - b * sx) / n
    sig = math.sqrt(sum((y - (a + b * x)) ** 2 for x, y in zip(xs, ys)) / max(1, n - 2))
    fit = a + b * xs[-1]; z = (ys[-1] - fit) / sig
    # RSI de Wilder sur 14 mois
    rsi = [None]; g = l = 0.0
    for i in range(1, n):
        ch = c[i] - c[i - 1]; up, dn = max(ch, 0), max(-ch, 0)
        if i <= 14:
            g += up / 14; l += dn / 14
            rsi.append(100 - 100 / (1 + (1e9 if l == 0 else g / l)) if i == 14 else None)
        else:
            g = (g * 13 + up) / 14; l = (l * 13 + dn) / 14
            rsi.append(100 - 100 / (1 + (1e9 if l == 0 else g / l)))
    ma50 = sum(c[-50:]) / 50 if n >= 50 else None
    w = s[-120:]; lo = min(w, key=lambda x: x[1]); hi = lo
    for d, v in w:
        if d >= lo[0] and v > hi[1]: hi = (d, v)
    if hi[1] - lo[1] < 0.03 * lo[1] or w.index(lo) >= len(w) - 3:
        for d, v in w:
            if d <= lo[0] and v > hi[1]: hi = (d, v)
    pos = 100 * (c[-1] - lo[1]) / (hi[1] - lo[1]) if hi[1] > lo[1] else 50
    phi = lambda zz: 0.5 * (1 + math.erf(zz / math.sqrt(2)))
    r_last = rsi[-1]
    entry = 0.5 * 100 * (1 - phi(z)) + 0.25 * (100 - (50 if r_last is None else r_last)) + 0.25 * (100 - pos)
    t12 = years_from(s[0][0], s[-1][0]) - 1
    p12 = next((v for (d, v), x in zip(s, xs) if abs(x - t12) < 20 / 365.25), None)
    if p12 is None and t12 > 0:
        before = [(x, v) for (d, v), x in zip(s, xs) if x <= t12]
        after = [(x, v) for (d, v), x in zip(s, xs) if x > t12]
        if before and after and after[0][0] - before[-1][0] <= 13 / 12:
            (x0, v0), (x1, v1) = before[-1], after[0]
            p12 = v0 + (v1 - v0) * (t12 - x0) / (x1 - x0)
    mom = 100 * (c[-1] / p12 - 1) if p12 else None
    fib = [(r, hi[1] - r / 100 * (hi[1] - lo[1])) for r in (23.6, 38.2, 50, 61.8)]
    return dict(last=c[-1], date=s[-1][0], years=int(xs[-1]), trend=100 * (math.exp(b) - 1), z=z, rsi=r_last, ma50=ma50,
                lo=lo, hi=hi, pos=pos, entry=entry, mom=mom, fit=math.exp(fit), up1=math.exp(fit + sig), dn1=math.exp(fit - sig), fib=fib)

# ------------------------------------------------------------------ version HTML du rapport (pour la page)
def _inline(t):
    t = _html.escape(t, quote=False)
    t = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", lambda m: f'<a href="{m.group(2)}" target="_blank" rel="noopener noreferrer">{m.group(1)}</a>', t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?!\w)", r"<i>\1</i>", t)
    return t


def to_html(md, title):
    out, lines, i = [], md.split("\n"), 0
    while i < len(lines):
        l = lines[i]
        if l.startswith("# "): out.append(f"<h1>{_inline(l[2:])}</h1>")
        elif l.startswith("## "): out.append(f"<h2>{_inline(l[3:])}</h2>")
        elif l.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(set(c) <= set("-: ") for c in cells): rows.append(cells)
                i += 1
            out.append("<table><thead><tr>" + "".join(f"<th>{_inline(c)}</th>" for c in rows[0]) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:]) + "</tbody></table>")
            continue
        elif l.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(f"<li>{_inline(lines[i][2:])}</li>"); i += 1
            out.append("<ul>" + "".join(items) + "</ul>"); continue
        elif l.strip(): out.append(f"<p>{_inline(l)}</p>")
        i += 1
    css = ("body{font:15px/1.55 system-ui,-apple-system,Segoe UI,sans-serif;color:#1a1610;max-width:880px;margin:0 auto;padding:24px 20px 40px;background:#fff}"
           "h1{font-size:26px;margin:0 0 6px}h2{font-size:18px;margin:26px 0 8px;border-bottom:2px solid #e8b04a;padding-bottom:4px}"
           "table{border-collapse:collapse;width:100%;font-size:13.5px;margin:6px 0 10px}th,td{border-bottom:1px solid #e6e0d4;padding:6px 8px;text-align:left;vertical-align:top}"
           "th{background:#f6f2ea}p i{color:#6b6153}a{color:#9a5b00}ul{padding-left:20px}li{margin:4px 0}")
    return f"<!DOCTYPE html><html lang=\"fr\"><head><meta charset=\"utf-8\"><title>{_html.escape(title)}</title><style>{css}</style></head><body>" + "\n".join(out) + "</body></html>"

# ------------------------------------------------------------------ rapport
def compute(d, ticker):
    """Toutes les mesures et notes d'une valeur (utilisé par le rapport et par l'onglet Vue d'ensemble)."""
    co = find_company(d, ticker); T = co["ticker"]; sym = co.get("symbol", "")
    fund = [r for r in d["fundamentals"] if r["ticker"] == T]
    ann = sorted([r for r in fund if str(r["period"]).isdigit()], key=lambda r: r["period"])
    ttm = next((r for r in fund if not str(r["period"]).isdigit()), ann[-1] if ann else None)
    tech = technique([r for r in d["prices"] if r["ticker"] == T])
    sh, nd = num(co["shares_m"]), num(co["net_debt_m"]) or 0
    P = tech["last"]; G = lambda r, k: num(r.get(k)) if r else None
    ttm_filled = []
    if ttm is not None and ann and not str(ttm["period"]).isdigit():
        ttm = dict(ttm); last = ann[-1]
        for k in ("buybacks", "roic", "roe", "debt_ebitda", "debt_equity", "current_ratio", "quick_ratio", "gross_margin",
                  "op_margin", "net_margin", "fcf_margin", "eps", "fcf", "ocf", "cash", "equity", "lt_debt", "gross_profit"):
            if num(ttm.get(k)) is None and num(last.get(k)) is not None:
                ttm[k] = last[k]; ttm_filled.append(k)
        mc = P * sh if sh else None
        eps_, ni_, div_, fcf_, bb_, rev_ = (num(ttm.get(k)) for k in ("eps", "net_income", "dividends_paid", "fcf", "buybacks", "revenue"))
        if num(ttm.get("div_yield")) is None and num(last.get("div_yield")) is not None:
            ttm["div_yield"] = last["div_yield"]; ttm_filled.append("div_yield")   # rendement du dernier exercice (dividende ordinaire)
        calc = {"pe": P / eps_ if eps_ and eps_ > 0 else None,
                "fcf_yield": 100 * fcf_ / mc if fcf_ is not None and mc else None, "buyback_yield": 100 * bb_ / mc if bb_ is not None and mc else None,
                "payout": 100 * div_ / ni_ if div_ and ni_ and ni_ > 0 else None, "ps": mc / rev_ if mc and rev_ else None}
        for k, v in calc.items():
            if num(ttm.get(k)) is None and v is not None:
                ttm[k] = round(v, 2); ttm_filled.append(k)

    # --- croissance
    rev_c = cagr(G(ann[0], "revenue"), G(ann[-1], "revenue"), len(ann) - 1) if len(ann) > 1 else None
    eps_c = cagr(G(ann[0], "eps"), G(ann[-1], "eps"), len(ann) - 1) if len(ann) > 1 else None
    ttm_g = 100 * (G(ttm, "revenue") / G(ann[-1], "revenue") - 1) if ann and G(ttm, "revenue") and G(ann[-1], "revenue") and ttm is not ann[-1] else None
    tab_g = [(-10, 0), (0, 3), (5, 5), (10, 7), (20, 9), (30, 10)]
    s_growth = mean([interp(rev_c, tab_g), interp(eps_c, tab_g) if eps_c is not None else (0.0 if G(ann[-1], "eps") is not None and G(ann[-1], "eps") <= 0 else None)])
    # --- rentabilité
    s_profit = mean([interp(G(ttm, "op_margin"), [(-5, 0), (0, 1), (5, 3), (10, 5), (20, 7), (30, 8.5), (40, 10)]),
                     interp(G(ttm, "roic"), [(0, 1), (5, 3), (10, 5), (15, 7), (25, 9), (40, 10)])])
    # --- solidité
    de = G(ttm, "debt_ebitda"); cur = G(ttm, "current_ratio")
    s_solid = mean([interp(de, [(0.5, 10), (1, 9), (2, 7), (3, 5), (4, 3), (6, 1)]) if de is not None else None,
                    interp(cur, [(0.6, 3), (0.9, 5), (1.2, 7), (1.6, 8.5), (2.5, 10)]) if cur is not None else None])
    # --- cash
    fcf_years = [G(r, "fcf") for r in ann if G(r, "fcf") is not None]
    s_cash = mean([interp(G(ttm, "fcf_margin"), [(-10, 0), (0, 2), (5, 5), (10, 6.5), (20, 8.5), (30, 10)]),
                   10 * sum(1 for x in fcf_years if x > 0) / len(fcf_years) if fcf_years else None])
    # --- valorisation
    hist_pe = mean([G(r, "pe") for r in ann if (G(r, "pe") or 0) > 0]); pe = G(ttm, "pe")
    pe_gap = 100 * (pe / hist_pe - 1) if pe and pe > 0 and hist_pe else None
    dcfs = {}
    for r in d["dcf_inputs"]:
        if r["ticker"] == T:
            try:
                p = {k: float(r[k]) for k in ("revenue0_m", "rev_growth", "op_margin", "tax_rate", "da_pct", "capex_pct", "nwc_pct", "other_pct", "wacc", "terminal_g")}
                dcfs[r["scenario"]] = (r["label"], dcf(p, sh, nd))
            except (TypeError, ValueError, ZeroDivisionError):
                pass
    up = 100 * (dcfs["base"][1] / P - 1) if "base" in dcfs and P else None
    s_value = mean([interp(pe_gap, [(-40, 10), (-30, 9), (0, 6), (30, 4), (60, 2), (100, 0)]),
                    interp(G(ttm, "fcf_yield"), [(-2, 0), (0, 1), (2, 3), (4, 5), (6, 7), (8, 8.5), (10, 10)]),
                    interp(up, [(-60, 0), (-40, 2), (-20, 4), (0, 6), (20, 8), (50, 10)])])
    # --- rendement pour l'actionnaire
    dy, by, po = G(ttm, "div_yield") or 0, G(ttm, "buyback_yield") or 0, G(ttm, "payout")
    s_div = interp(dy + max(by, 0), [(0, 2), (1, 4), (2, 5.5), (3, 7), (4, 8), (5, 9), (7, 10)])
    if po and po > 90: s_div = max(0, s_div - 2)
    # --- avantage concurrentiel
    moat = [num(m["score"]) for m in d["moat"] if m["ticker"] == T]
    s_moat = 2 * mean(moat) if mean(moat) is not None else None
    # --- dynamique du dernier trimestre (informatif)
    dyn = []
    for q in d["quarter"]:
        if q["ticker"] == T and num(q["q"]) is not None and num(q["yoy"]) is not None:
            better = num(q["q"]) > num(q["yoy"]) if q["good_when"] == "up" else num(q["q"]) < num(q["yoy"])
            dyn.append(1 if better else 0)
    s_dyn = 10 * sum(dyn) / len(dyn) if dyn else None
    s_entry = tech["entry"] / 10

    themes = [("Croissance", s_growth, 0.20, f"CA {f(rev_c, 1, ' %')}/an et BPA {f(eps_c, 1, ' %')}/an sur {len(ann) - 1} ans"),
              ("Rentabilité", s_profit, 0.20, f"marge opérationnelle {f(G(ttm, 'op_margin'), 1, ' %')}, ROIC {f(G(ttm, 'roic'), 1, ' %')} sur 12 mois"),
              ("Solidité financière", s_solid, 0.15, f"dette/EBITDA {f(de, 2)}, liquidité générale {f(cur, 2)}"),
              ("Génération de cash", s_cash, 0.10, f"marge de cash-flow libre {f(G(ttm, 'fcf_margin'), 1, ' %')} ; {sum(1 for x in fcf_years if x > 0)}/{len(fcf_years)} exercices positifs"),
              ("Valorisation", s_value, 0.20, f"PER {f(pe, 1)} contre {f(hist_pe, 1)} en moyenne ; rendement FCF {f(G(ttm, 'fcf_yield'), 1, ' %')} ; écart au scénario central {f(up, 0, ' %')}"),
              ("Avantage concurrentiel", s_moat, 0.10, f"moyenne des notes qualitatives : {f(mean(moat), 1)}/5"),
              ("Rendement pour l'actionnaire", s_div, 0.05, f"dividende {f(dy, 1, ' %')} + rachats {f(by, 1, ' %')} ; distribution {f(po, 0, ' %')} du bénéfice")]
    w = sum(wt for _, s, wt, _ in themes if s is not None)
    glob = sum(s * wt for _, s, wt, _ in themes if s is not None) / w if w else None

    return dict(locals())


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    d = load()
    globals().update(compute(d, sys.argv[1]))
    today = dt.date.today().isoformat()
    L = []; A = lambda *x: L.extend(x)
    A(f"# Rapport : {co['name']} ({T})", "",
      f"*{co['listing']} · {co['sector']} · {co.get('tag', '')} · données : {co.get('as_of', '')} · dernier cours ({tech['date'][:7]}) : {f(P, 2)} {sym}. Rapport généré le {today}.*", "",
      f"**Note globale : {f(glob, 1)}/10** · **Fenêtre d'entrée : {f(tech['entry'], 0)}/100** · Avis de la fiche : **{co['verdict']}** ({co['verdict_line']})", "",
      "## Notes par thème", "", "| Thème | Note /10 | Sur quoi elle repose |", "|---|---|---|")
    for n_, s, wt, why in themes:
        A(f"| {n_} (poids {int(wt * 100)} %) | {f(s, 1)} | {why} |")
    A(f"| Dynamique du dernier trimestre (hors note globale) | {f(s_dyn, 1)} | part des indicateurs du trimestre en progression sur un an |",
      f"| **Fenêtre d'entrée** (hors note globale, sur 100) | **{f(tech['entry'], 0)}** | position du cours face à sa tendance, RSI et retracement (détail plus bas) |", "",
      "Une note élevée en fenêtre d'entrée signifie seulement que le cours est bas par rapport à son propre historique, pas que la baisse est terminée.", "")
    # --- synthèse, prochaines dates, nouvelles
    ev = sorted([e for e in d.get("events", []) if e["ticker"] == T], key=lambda e: e["date"])
    news = [x for x in d.get("news", []) if x["ticker"] == T]
    an_t = [a for a in d["analysis"] if a["ticker"] == T]
    first = lambda sec: next((a["title"] + " : " + a["text"] for a in sorted(an_t, key=lambda a: float(a["rank"])) if a["section"] == sec), "")
    facts = {"nom": co["name"], "secteur": co.get("sector", ""), "devise": co["currency"], "donnees": co.get("as_of", ""),
             "cours": f(P, 2), "date_du_cours": tech["date"][:7], "note_globale": f(glob, 1), "fenetre_entree_sur_100": f(tech["entry"], 0),
             "notes": {n_: f(sc, 1) for n_, sc, _, _ in themes},
             "croissance_ca_pct_an": f(rev_c, 1), "croissance_bpa_pct_an": f(eps_c, 1),
             "chiffre_affaires_12_mois_m": f(G(ttm, "revenue"), 0), "marge_operationnelle_pct": f(G(ttm, "op_margin"), 1), "roic_pct": f(G(ttm, "roic"), 1),
             "dette_sur_ebitda": f(de, 2), "per": f(pe, 1), "per_moyen": f(hist_pe, 1), "rendement_fcf_pct": f(G(ttm, "fcf_yield"), 1),
             "valeur_scenario_central_vs_cours_pct": f(up, 0), "tendance_long_terme_pct_an": f(tech["trend"], 1), "ecart_tendance_sigma": f(tech["z"], 1),
             "dernier_trimestre": [{"indicateur": q_["metric"], "periode": q_["q_label"], "valeur": q_["q"], "un_an_avant": q_["yoy"]} for q_ in d["quarter"] if q_["ticker"] == T][:8],
             "prochaines_dates": [{"date": e["date"], "evenement": e["event"]} for e in ev[:5]],
             "titres_recents": [x["title"] for x in news[:6]],
             "objectif_moyen_analystes": (__import__("overview").estimates(T, ann, P, sh).get("targets") or {}).get("mean"), "these": first("thesis")[:500], "risque_principal": first("risks")[:300], "avis_fiche": co.get("verdict", "")}
    syn, how = (synth.by_rules(facts), "assemblée par des règles fixes") if "--sans-ia" in sys.argv else synth.synthesis(facts)
    A("## Synthèse", "", syn, "", f"*Synthèse {how}. Elle peut contenir des erreurs : vérifiez les chiffres dans les tableaux ci-dessous.*", "")
    A("## Prochaines dates importantes", "")
    if ev:
        A("| Date | Dans | Événement | Source |", "|---|---|---|---|")
        for e in ev:
            n_days = (dt.date.fromisoformat(e["date"]) - dt.date.today()).days
            A(f"| {e['date']} | {n_days} j | {e['event']}{' (estimation)' if str(e.get('estimated')) == '1' else ''} | {e['source']} |")
    else:
        A("Aucune date connue : cliquez sur « Actualiser » (résultats, dividende) ou ajoutez les assemblées et journées investisseurs dans agenda/" + T + ".txt.")
    A("", "Les assemblées générales, journées investisseurs et chiffres d'affaires trimestriels ne sont pas toujours fournis par Yahoo Finance : "
          "consultez l'agenda financier sur le site investisseurs de la société, ou demandez /infos-action à l'agent.", "")
    A("## Chiffres clés", "", f"Montants en millions de {co['currency']} (BPA en {sym}).", "",
      "| Période | Chiffre d'affaires | Marge opé. | Résultat net | BPA | Cash-flow libre | ROIC | Dette/EBITDA | PER |", "|---|---|---|---|---|---|---|---|---|")
    for r in ann + ([ttm] if ttm is not None and ttm not in ann else []):
        A(f"| {r['period']} | {f(G(r, 'revenue'), 0)} | {f(G(r, 'op_margin'), 1, ' %')} | {f(G(r, 'net_income'), 0)} | {f(G(r, 'eps'), 2)} | {f(G(r, 'fcf'), 0)} | {f(G(r, 'roic'), 1, ' %')} | {f(G(r, 'debt_ebitda'), 2)} | {f(G(r, 'pe'), 1)} |")
    A("", f"Actions : {f(sh, 1)} M · dette nette retenue : {f(nd, 0)} M · capitalisation : {f(P * sh if sh else None, 0)} M.", "")
    q = [x for x in d["quarter"] if x["ticker"] == T]
    if q:
        A("## Dernière publication", "", "| Indicateur | Période | Valeur | Précédent | Un an avant |", "|---|---|---|---|---|")
        for x in q:
            S = lambda v: "" if v in (None, "") else str(v)
            A(f"| {x['metric']} ({x['unit']}) | {S(x['q_label'])} | {S(x['q']) or '—'} | {(S(x['prev_label']) + ' ' + S(x['prev'])).strip() or '—'} | {(S(x['yoy_label']) + ' ' + S(x['yoy'])).strip() or '—'} |")
        A("")
    A("## Valorisation", "", "| Multiple | 12 mois | Moyenne des exercices | Écart |", "|---|---|---|---|")
    for k, lab in (("pe", "PER"), ("ps", "Cours / CA"), ("ev_ebitda", "EV / EBITDA"), ("fcf_yield", "Rendement FCF (%)"), ("div_yield", "Rendement dividende (%)")):
        cur_v, avg = G(ttm, k), mean([G(r, k) for r in ann])
        A(f"| {lab} | {f(cur_v, 2)} | {f(avg, 2)} | {f(100 * (cur_v / avg - 1) if cur_v is not None and avg else None, 0, ' %')} |")
    peers = [p for p in d["peers"] if p["ticker"] == T and p["basis"].startswith("12")]
    if peers:
        A("", "| Société | PER | PER prévisionnel | EV/EBITDA | Rendement FCF | Dividende |", "|---|---|---|---|---|---|")
        for p in peers:
            A(f"| {p['company']} | {p['pe'] or '—'} | {p['fwd_pe'] or '—'} | {p['ev_ebitda'] or '—'} | {p['fcf_yield'] or '—'} | {p['div_yield'] or '—'} |")
    if dcfs:
        A("", "Modèle d'actualisation des flux sur 5 ans (hypothèses de la fiche, pas des prévisions) :", "")
        for k in ("bear", "base", "bull"):
            if k in dcfs: A(f"- {dcfs[k][0]} : {f(dcfs[k][1], 0)} {sym} par action ({f(100 * (dcfs[k][1] / P - 1), 0, ' %')} par rapport au cours)")
    A("", "## Technique et fenêtre d'entrée", "",
      f"- Tendance de long terme : {f(tech['trend'], 1, ' %')} par an sur {tech['years']} ans ; valeur de tendance actuelle {f(tech['fit'], 2)} {sym} (bande à ±1 écart-type : {f(tech['dn1'], 2)} à {f(tech['up1'], 2)}).",
      f"- Écart à la tendance : {f(tech['z'], 1)} écart-type ; RSI 14 mois : {f(tech['rsi'], 0)} ; moyenne mobile 50 mois : {f(tech['ma50'], 2)} {sym} ; momentum 12 mois : {f(tech['mom'], 0, ' %')}.",
      f"- Retracement : plus bas {f(tech['lo'][1], 2)} ({tech['lo'][0][:7]}), plus haut {f(tech['hi'][1], 2)} ({tech['hi'][0][:7]}) ; le cours est à {f(tech['pos'], 0, ' %')} de l'amplitude. Niveaux : " + ", ".join(f"{r} % → {f(v, 2)}" for r, v in tech["fib"]) + ".",
      f"- Fenêtre d'entrée : {f(tech['entry'], 0)}/100 = 50 % écart à la tendance + 25 % RSI + 25 % position dans le retracement.", "")
    ct = next((x for x in d.get("court_terme") or [] if x.get("ticker") == T), None)
    A("## Court terme (cours quotidiens)", "")
    if ct:
        for l in ct.get("lines") or []: A(f"- {l}")
        if ct.get("supports") or ct.get("resistances"):
            A("", "| Niveau | Prix | Écart | PER à ce prix | Pourquoi |", "|---|---|---|---|---|")
            for i, x in reversed(list(enumerate(ct.get("resistances") or []))): A(f"| R{i + 1} | {f(x['price'], 2)} {sym} | {f(x['dist'], 1, ' %')} | {f(x.get('pe'), 1)} | {x['why']} |")
            A(f"| Cours | {f(ct['last'], 2)} {sym} | — | {f(ct.get('pe_now'), 1)} | dernier cours |")
            for i, x in enumerate(ct.get("supports") or []): A(f"| S{i + 1} | {f(x['price'], 2)} {sym} | {f(x['dist'], 1, ' %')} | {f(x.get('pe'), 1)} | {x['why']} |")
        A("", "*Repères calculés par des règles fixes sur les cours quotidiens : ils décrivent le passé récent, ils ne prédisent rien.*", "")
    else:
        A("Cours quotidiens pas encore téléchargés : cliquez sur « Actualiser » dans le dashboard.", "")
    secs = [("thesis", "Thèse"), ("bull", "Points forts"), ("bear", "Points faibles"), ("risks", "Risques"), ("redflags", "Signaux d'alerte"),
            ("catalysts", "Catalyseurs et prochaines dates"), ("monitor", "À surveiller"), ("invalidation", "Ce qui changerait l'analyse")]
    an = [a for a in d["analysis"] if a["ticker"] == T]
    for s, title in secs:
        items = [a for a in an if a["section"] == s]
        if not items: continue
        A(f"## {title}", "")
        for a in items:
            src = f" *(Source : {a['source']})*" if a.get("source") else ""
            A(f"- **{a['title']}** — {a['text']}{src}")
        A("")
    if news:
        A("## Dernières nouvelles", "", "Titres relevés sur Yahoo Finance (souvent en anglais) ; un titre n'est pas un fait vérifié.", "")
        for x in news:
            A(f"- {x.get('date') or ''} · [{x['title']}]({x['url']}) — {x.get('publisher') or ''}" if x.get("url") else f"- {x.get('date') or ''} · {x['title']} — {x.get('publisher') or ''}")
        A("")
    # --- scores de qualité comptable et estimations des analystes (données téléchargées par refresh.py)
    import overview as _ov, scores_calc as _sc
    scq = _sc.from_live(ROOT, T, co.get("sector", ""), P, sh)
    A("## Scores de qualité comptable", "")
    if scq["status"] == "ok":
        A(f"Exercices {scq['prev_year']} et {scq['year']} ({scq['source']}).", "",
          "| Score | Valeur | Lecture |", "|---|---|---|",
          f"| Piotroski F-Score (0 à 9) | {scq['piotroski'] if scq['piotroski'] is not None else '—'} | {scq['piotroski_label'] or 'non calculable'} |",
          f"| Beneish M-Score | {f(scq['beneish'], 2)} | {scq['beneish_label'] or 'non calculable'} (seuils : −2,22 et −1,78) |",
          f"| Altman Z-Score | {f(scq['altman'], 2)} | {scq['altman_label'] or 'non calculable'} (seuils : 1,81 et 2,99) |", "")
        for t_ in scq["piotroski_detail"]:
            A(f"- {'✓' if t_['ok'] else '✗' if t_['ok'] is False else '·'} {t_['test']}")
        if scq["financial"]: A("", "Ces scores sont peu pertinents pour une banque ou un assureur.")
        A("")
    else:
        A(scq["why"], "")
    est = _ov.estimates(T, ann, P, sh)
    A("## Estimations des analystes", "")
    tg = est["targets"] or {}
    if tg.get("mean"):
        A(f"Objectif de cours moyen : **{f(tg['mean'], 2)} {sym}** ({f(est['upside'], 0, ' %')} par rapport au cours), fourchette {f(tg.get('low'), 2)} – {f(tg.get('high'), 2)} {sym}. Source : {est['source']}.", "")
    if est["reco"]:
        r_ = est["reco"]; A(f"Recommandations : achat fort {r_.get('strongBuy', 0)}, achat {r_.get('buy', 0)}, conserver {r_.get('hold', 0)}, vente {r_.get('sell', 0)}, vente forte {r_.get('strongSell', 0)}.", "")
    if est["years"]:
        A("| Exercice | CA attendu | Croissance | BPA attendu | Croissance | PER attendu | Analystes |", "|---|---|---|---|---|---|---|")
        for y_ in est["years"]:
            A(f"| {y_['period']} | {f(y_['revenue'], 0)} M{sym} | {f(y_['revenue_growth'], 1, ' %')} | {f(y_['eps'], 2)} {sym} | {f(y_['eps_growth'], 1, ' %')} | {f(y_['pe'], 1)} | {f(y_['n'], 0)} |")
        A("")
    if est["published"]:
        A("Avis publiés :", "", "| Date | Source | Avis | Objectif | Argument |", "|---|---|---|---|---|")
        for a_ in est["published"]:
            src_ = f"[{a_['source']}]({a_['url']})" if a_["url"] else a_["source"]
            A(f"| {a_['date']} | {src_} | {a_['view']} | {a_['target_txt'] or '—'} | {a_['why']} |")
        A("")
    if not tg.get("mean") and not est["years"] and not est["published"]:
        A("Aucune estimation enregistrée : lancez l'actualisation, ou demandez /estimations-action à l'agent.", "")
    A("Ce sont des prévisions de tiers, souvent fausses à un ou deux ans.", "")
    try:
        _al = [x for x in json.load(open(os.path.join(ROOT, "data", "alerts.json"), encoding="utf-8")) if x["ticker"] == T]
    except (OSError, ValueError):
        _al = []
    if _al:
        A("## Points à vérifier dans les données", "", "Contrôle automatique : données douteuses ou incomplètes (pas les mauvaises nouvelles).", "")
        for x in _al: A(f"- {'⚠ ' if x['level'] == 'attention' else ''}**{x['what']}** : {x['message']}")
        A("")
    A("## Méthode des notes", "",
      "Chaque note sur 10 est calculée par interpolation sur des barèmes fixes : croissance (taux annuel moyen du CA et du BPA ; 0 % → 3, 10 % → 7, 20 % → 9), "
      "rentabilité (marge opérationnelle et ROIC), solidité (dette/EBITDA et liquidité générale), cash (marge de cash-flow libre et régularité), "
      "valorisation (PER face à sa moyenne, rendement du cash-flow libre, écart au scénario central), avantage concurrentiel (notes qualitatives de la fiche × 2), "
      "rendement (dividende + rachats, pénalité si plus de 90 % du bénéfice est distribué). La note globale est la moyenne pondérée des thèmes disponibles. "
      "Ces barèmes conviennent mal aux banques et assureurs, et ne remplacent pas la lecture de la fiche.", "",
      "*Document d'information généré à partir des données du dashboard : ce n'est pas un conseil en investissement.*")
    # la synthèse et les prochaines dates passent en tête, juste sous les notes globales
    i0, i1 = L.index("## Synthèse"), L.index("## Chiffres clés")
    block = L[i0:i1]; del L[i0:i1]
    k = next(i for i, x in enumerate(L) if x.startswith("**Note globale")) + 2
    L[k:k] = block
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    out = os.path.join(ROOT, "reports", f"RAPPORT_{T}_{today}.md")
    open(out, "w", encoding="utf-8").write("\n".join(L) + "\n")
    if "--html" in sys.argv:
        hp = out[:-3] + ".html"
        open(hp, "w", encoding="utf-8").write(to_html("\n".join(L), f"Rapport {co['name']}"))
        print(f"Rapport HTML : {hp}")
    print(f"{co['name']} ({T}) — note globale {f(glob, 1)}/10 — fenêtre d'entrée {f(tech['entry'], 0)}/100")
    for n_, s, _, why in themes: print(f"  {n_} : {f(s, 1)}/10 ({why})")
    print(f"Rapport : {out}")

if __name__ == "__main__":
    main()
