"""Analyse de court terme à partir des cours QUOTIDIENS (overrides/daily/<T>.json, téléchargés par « Actualiser »).
Écrit data/court_terme.json, lu par l'onglet « Court terme », le Récap et le rapport. Lancé par update.py.
Tout est calculé par des règles fixes : moyennes mobiles, RSI, volatilité, dernier mouvement, retracements, supports et
résistances, PER à chaque niveau, et ce qui s'est passé ensuite dans des situations comparables sur 5 ans.
Ce sont des repères, jamais des prévisions."""
import datetime as dt
import json, os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load, num

DAILY = os.path.join(ROOT, "overrides", "daily")
FIB = (0.236, 0.382, 0.5, 0.618)


def read_daily(T):
    p = os.path.join(DAILY, f"{T}.json")
    if not os.path.exists(p): return None
    try:
        D = json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    rows = [r for r in D.get("rows") or [] if r and r[4] and r[4] > 0]
    return {"rows": rows, "fetched_at": D.get("fetched_at")} if len(rows) >= 60 else None


def sma(c, n):
    out, s = [None] * len(c), 0.0
    for i, v in enumerate(c):
        s += v
        if i >= n: s -= c[i - n]
        if i >= n - 1: out[i] = s / n
    return out


def rsi_series(c, n=14):
    out = [None] * len(c)
    if len(c) <= n: return out
    g = [max(0, c[i] - c[i - 1]) for i in range(1, len(c))]; l = [max(0, c[i - 1] - c[i]) for i in range(1, len(c))]
    ag, al = sum(g[:n]) / n, sum(l[:n]) / n
    for i in range(n, len(c)):
        if i > n:
            ag = (ag * (n - 1) + g[i - 1]) / n; al = (al * (n - 1) + l[i - 1]) / n
        out[i] = 100.0 if al == 0 else 100 - 100 / (1 + ag / al)
    return out


def pct(a, b):
    return 100 * (a / b - 1) if a and b else None


def frd(s):
    return f"{s[8:10]}/{s[5:7]}/{s[:4]}" if s and len(s) >= 10 else s


def fr(v, d=1):
    return "—" if v is None else f"{v:,.{d}f}".replace(",", " ").replace(".", ",")


def frs(v, d=1):
    return "—" if v is None else ("+" if v > 0 else "") + fr(v, d)


def money(v, sym):
    return "—" if v is None else fr(v, 0 if v >= 1000 else 2) + " " + sym


def cluster(cands, last, tol=0.015):
    """Regroupe les niveaux proches (moins de 1,5 % d'écart) : un niveau cité par plusieurs repères compte davantage."""
    cands = sorted(c for c in cands if c[0] and c[0] > 0)
    groups = []
    for p, why in cands:
        if groups and abs(p / groups[-1]["p"] - 1) <= tol:
            g = groups[-1]; g["ps"].append(p); g["why"].append(why); g["p"] = statistics.mean(g["ps"])
        else:
            groups.append({"p": p, "ps": [p], "why": [why]})
    out = []
    for g in groups:
        why = list(dict.fromkeys(g["why"]))
        txt = " + ".join(why[:2]) + (f" + {len(why) - 2} autre{'s' if len(why) > 3 else ''} repère{'s' if len(why) > 3 else ''}" if len(why) > 2 else "")
        out.append({"price": g["p"], "why": txt, "n": len(why), "dist": pct(g["p"], last)})
    return out


def compute(T, D, eps=None, pe_med=None, next_date=None, sym="€", pe_n=0):
    rows = D["rows"]
    dates = [r[0] for r in rows]; c = [float(r[4]) for r in rows]
    vol = [r[5] for r in rows]
    n = len(c); last = c[-1]; ld = dates[-1]
    m20, m50, m200 = sma(c, 20), sma(c, 50), sma(c, 200)
    rs = rsi_series(c)
    per = lambda p: (p / eps) if eps and eps > 0 and p else None

    perf = {k: (pct(last, c[-1 - k]) if n > k else None) for k in (5, 21, 63, 252)}
    y0 = [i for i, d_ in enumerate(dates) if d_[:4] == ld[:4]]
    perf["ytd"] = pct(last, c[y0[0] - 1]) if y0 and y0[0] > 0 else None

    rets = [c[i] / c[i - 1] - 1 for i in range(max(1, n - 63), n)]
    daily_move = 100 * statistics.median(abs(x) for x in rets) if rets else None
    vol_ann = 100 * statistics.pstdev(rets) * (252 ** 0.5) if len(rets) > 10 else None
    v20 = [v for v in vol[-20:] if v]; v63 = [v for v in vol[-63:] if v]
    vol_ratio = (statistics.mean(v20) / statistics.mean(v63)) if len(v20) >= 10 and len(v63) >= 40 and statistics.mean(v63) > 0 else None
    w = c[-252:]; hi52, lo52 = max(w), min(w)

    # croisement des moyennes 50 et 200 jours
    cross = None
    for i in range(n - 1, 200, -1):
        if m50[i] and m200[i] and m50[i - 1] and m200[i - 1] and (m50[i] > m200[i]) != (m50[i - 1] > m200[i - 1]):
            cross = {"date": dates[i], "kind": "haussier" if m50[i] > m200[i] else "baissier", "sessions": n - 1 - i}; break

    # dernier mouvement marqué (hausse ou baisse) et retracements de Fibonacci
    k0 = max(0, n - 126)
    iH = max(range(k0, n), key=lambda i: c[i]); iL = min(range(k0, n), key=lambda i: c[i])
    move = None
    if iH > iL:   # hausse terminée (ou en cours) au plus haut récent
        s = min(range(max(0, iH - 252), iH + 1), key=lambda i: c[i]); lo, hi = c[s], c[iH]
        amp = pct(hi, lo)
        if amp and amp >= 10:
            move = {"kind": "hausse", "from_date": dates[s], "from": lo, "to_date": dates[iH], "to": hi, "amp": amp, "sessions": iH - s,
                    "retraced": 100 * (hi - last) / (hi - lo),
                    "levels": [{"r": 100 * r, "price": hi - r * (hi - lo), "dist": pct(hi - r * (hi - lo), last), "pe": per(hi - r * (hi - lo))} for r in FIB]}
    else:         # baisse terminée (ou en cours) au plus bas récent
        s = max(range(max(0, iL - 252), iL + 1), key=lambda i: c[i]); hi, lo = c[s], c[iL]
        amp = pct(lo, hi)
        if amp and amp <= -10:
            move = {"kind": "baisse", "from_date": dates[s], "from": hi, "to_date": dates[iL], "to": lo, "amp": amp, "sessions": iL - s,
                    "retraced": 100 * (last - lo) / (hi - lo),
                    "levels": [{"r": 100 * r, "price": lo + r * (hi - lo), "dist": pct(lo + r * (hi - lo), last), "pe": per(lo + r * (hi - lo))} for r in FIB]}

    # supports et résistances : plus bas / plus hauts locaux de l'année, moyennes 50 et 200 jours, extrêmes d'un an
    cands = []
    a = max(10, n - 252)
    for i in range(a, n - 5):
        win = c[i - 10:i + 11]
        if c[i] == min(win): cands.append((c[i], f"plus bas du {frd(dates[i])}"))
        if c[i] == max(win): cands.append((c[i], f"plus haut du {frd(dates[i])}"))
    if m50[-1]: cands.append((m50[-1], "moyenne 50 jours"))
    if m200[-1]: cands.append((m200[-1], "moyenne 200 jours"))
    cands += [(hi52, "plus haut d'un an"), (lo52, "plus bas d'un an")]
    lv = cluster(cands, last)
    sup = sorted([x for x in lv if x["price"] < last * 0.995], key=lambda x: -x["price"])[:3]
    res = sorted([x for x in lv if x["price"] > last * 1.005], key=lambda x: x["price"])[:3]
    for x in sup + res: x["pe"] = per(x["price"])

    # ce qui s'est passé ensuite dans des situations comparables (5 ans de cours quotidiens)
    r_now = rs[-1]
    zone = "surachat" if r_now is not None and r_now >= 70 else "survente" if r_now is not None and r_now <= 30 else "neutre"
    fw = 20; outs = []
    if zone == "neutre":
        outs = [pct(c[i + fw], c[i]) for i in range(0, n - fw, fw)]
    else:
        inz = (lambda v: v is not None and v >= 70) if zone == "surachat" else (lambda v: v is not None and v <= 30)
        i = 15
        while i < n - fw:
            if inz(rs[i]) and not inz(rs[i - 1]):
                outs.append(pct(c[i + fw], c[i])); i += fw
            else:
                i += 1
    base = None
    if len(outs) >= 5:
        base = {"zone": zone, "n": len(outs), "fw": fw, "down": 100 * sum(1 for x in outs if x < 0) / len(outs),
                "median": statistics.median(outs), "years": round((dt.date.fromisoformat(ld) - dt.date.fromisoformat(dates[0])).days / 365.25, 1)}

    days_to = None
    if next_date:
        try:
            days_to = (dt.date.fromisoformat(next_date["date"]) - dt.date.fromisoformat(ld)).days
        except (ValueError, KeyError, TypeError):
            days_to = None

    pe_now = per(last)
    price_pe_med = pe_med * eps if pe_med and eps and eps > 0 and (pe_n or 0) >= 3 else None
    st = {"m20": m20[-1], "m50": m50[-1], "m200": m200[-1],
          "gap20": pct(last, m20[-1]), "gap50": pct(last, m50[-1]), "gap200": pct(last, m200[-1])}
    above = [k for k in ("m20", "m50", "m200") if st[k] and last > st[k]]
    if len(above) == 3: trend = ("Haussière", "good", "le cours est au-dessus de ses moyennes 20, 50 et 200 jours")
    elif not above and st["m200"]: trend = ("Baissière", "bad", "le cours est sous ses moyennes 20, 50 et 200 jours")
    elif st["m200"] and last > st["m200"]: trend = ("Haussière, en pause", "mid", "au-dessus de la moyenne 200 jours mais sous " + ("la moyenne 20 jours" if "m20" not in above else "la moyenne 50 jours"))
    elif st["m200"]: trend = ("Baissière, en rebond", "mid", "sous la moyenne 200 jours mais au-dessus de " + ("la moyenne 20 jours" if "m20" in above else "la moyenne 50 jours"))
    else: trend = ("Indéterminée", "unk", "moins de 200 séances de cours")
    tension = ("Surachat", "bad") if zone == "surachat" else ("Survente", "good") if zone == "survente" else ("Neutre", "mid")

    # lecture en phrases (faits uniquement)
    L = [f"Dernier cours {money(last, sym)} le {frd(ld)} : {frs(perf[5], 1)} % sur une semaine, {frs(perf[21], 1)} % sur un mois, {frs(perf[63], 1)} % sur trois mois."]
    L.append(f"Tendance de court terme {trend[0].lower()} : {trend[2]}." + (f" Dernier croisement des moyennes 50 et 200 jours : {cross['kind']}, le {frd(cross['date'])}." if cross else ""))
    if r_now is not None:
        L.append(f"RSI 14 jours : {fr(r_now, 0)} — " + ("au-dessus de 70, le titre a monté vite (zone dite de « surachat ») ; cela peut précéder une pause ou un repli, mais une hausse forte peut aussi rester en surachat longtemps."
                 if zone == "surachat" else "sous 30, le titre a baissé vite (zone dite de « survente ») ; cela peut précéder un rebond, mais une baisse forte peut aussi rester en survente longtemps."
                 if zone == "survente" else "entre 30 et 70, ni excès de hausse ni excès de baisse."))
    if move:
        L.append(f"Dernier mouvement marqué : {move['kind']} de {fr(abs(move['amp']), 1)} % en {move['sessions']} séances, de {money(move['from'], sym)} ({frd(move['from_date'])}) à {money(move['to'], sym)} ({frd(move['to_date'])}). "
                 f"Le cours a déjà effacé {fr(max(0, move['retraced']), 0)} % de cette {move['kind']}.")
        lv_ = [x for x in move["levels"] if x["r"] > 30]
        L.append(("Repères de repli classiques (retracements de Fibonacci) de cette hausse : " if move["kind"] == "hausse" else "Repères de rebond classiques (retracements de Fibonacci) de cette baisse : ")
                 + " ; ".join(f"{fr(x['r'], 1)} % → {money(x['price'], sym)} ({frs(x['dist'], 1)} %" + (f", PER {fr(x['pe'], 1)})" if x["pe"] else ")") for x in lv_)
                 + ". Beaucoup d'intervenants surveillent ces niveaux ; rien n'oblige le cours à les atteindre.")
    if pe_now:
        s_ = f"PER actuel : {fr(pe_now, 1)} (sur le bénéfice des 12 derniers mois)."
        if price_pe_med and abs(pct(price_pe_med, last)) <= 40:
            s_ += f" Le cours qui correspondrait à son PER médian des {pe_n} derniers exercices ({fr(pe_med, 1)}) : {money(price_pe_med, sym)} ({frs(pct(price_pe_med, last), 1)} %)."
        elif price_pe_med:
            s_ += f" Son PER médian des {pe_n} derniers exercices ({fr(pe_med, 1)}) est très éloigné du PER actuel : ce n'est pas un repère de court terme."
        L.append(s_)
    elif eps is not None and eps <= 0:
        L.append("PER non calculable : la société perd de l'argent sur 12 mois.")
    if sup: L.append(f"Support le plus proche : {money(sup[0]['price'], sym)} ({frs(sup[0]['dist'], 1)} %, {sup[0]['why']})" + (f", soit un PER de {fr(sup[0]['pe'], 1)} à ce prix." if sup[0]["pe"] else "."))
    if res: L.append(f"Résistance la plus proche : {money(res[0]['price'], sym)} (+{fr(res[0]['dist'], 1)} %, {res[0]['why']})" + (f", soit un PER de {fr(res[0]['pe'], 1)}." if res[0]["pe"] else "."))
    elif not res: L.append("Aucune résistance récente au-dessus : le cours est à son plus haut d'un an.")
    if base:
        L.append((f"Sur {fr(base['years'], 0)} ans, le titre est entré {base['n']} fois en {base['zone']} ; 20 séances plus tard, il était plus bas dans {fr(base['down'], 0)} % des cas (variation médiane {frs(base['median'], 1)} %)."
                  if base["zone"] != "neutre" else
                  f"Sur {fr(base['years'], 0)} ans, sur des périodes de 20 séances, le titre a baissé {fr(base['down'], 0)} % du temps (variation médiane {frs(base['median'], 1)} %).")
                 + " Le passé ne se répète pas forcément.")
    if days_to is not None and 0 <= days_to <= 30:
        L.append(f"Prochain rendez-vous dans {days_to} jours ({frd(next_date['date'])} : {next_date.get('event') or 'date de la société'})"
                 + (" : le cours bouge souvent plus fort autour d'une publication." if any(w in (next_date.get('event') or '').lower() for w in ("résultat", "chiffre d'affaires", "trimestre", "semestr", "annuel")) else "."))

    k = 252
    chart = [{"date": dates[i], "close": c[i], "m20": m20[i], "m50": m50[i], "m200": m200[i], "rsi": rs[i]} for i in range(max(0, n - k), n)]
    return {"ticker": T, "date": ld, "fetched_at": D.get("fetched_at"), "last": last, "sessions": n,
            "perf": perf, "ma": st, "rsi": r_now, "zone": zone, "trend": trend[0], "trend_tone": trend[1], "trend_why": trend[2],
            "tension": tension[0], "tension_tone": tension[1], "cross": cross,
            "daily_move": daily_move, "vol_ann": vol_ann, "vol_ratio": vol_ratio, "hi52": hi52, "lo52": lo52,
            "dist_hi52": pct(last, hi52), "dist_lo52": pct(last, lo52),
            "move": move, "supports": sup, "resistances": res, "pe_now": pe_now, "pe_med": pe_med, "price_pe_med": price_pe_med, "eps": eps,
            "base": base, "next": next_date, "days_to": days_to, "lines": L, "chart": chart}


def main():
    import report as R
    d = load()
    ovs = {}
    p = os.path.join(ROOT, "data", "overview.json")
    if os.path.exists(p): ovs = {o["ticker"]: o for o in json.load(open(p, encoding="utf-8"))}
    out = []
    for co in d["companies"]:
        T = co["ticker"]; D = read_daily(T)
        if not D: continue
        try:
            cc = R.compute(d, T)
            eps = num((cc.get("ttm") or {}).get("eps"))
            ov = ovs.get(T) or {}
            ev = sorted((e for e in d.get("events") or [] if e.get("ticker") == T and str(e.get("date") or "") >= D["rows"][-1][0]), key=lambda e: e["date"])
            nxt = {"date": ev[0]["date"], "event": str(ev[0].get("event") or "").split(",")[0]} if ev else None
            val = ov.get("value") or {}
            out.append(compute(T, D, eps, val.get("pe_med"), nxt, co.get("symbol") or "€", val.get("n") or 0))
        except Exception as e:
            print(f"ATTENTION : {T} : analyse court terme impossible ({type(e).__name__} : {e})")

    def rnd(x):
        if isinstance(x, float): return round(x, 3)
        if isinstance(x, dict): return {k: rnd(v) for k, v in x.items()}
        if isinstance(x, list): return [rnd(v) for v in x]
        return x
    json.dump(rnd(out), open(os.path.join(ROOT, "data", "court_terme.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))


if __name__ == "__main__":
    main()
