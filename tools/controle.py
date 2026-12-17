"""Contrôle de vraisemblance des chiffres de chaque valeur, après chaque reconstruction (lancé par update.py).
Il signale ce qui ressemble à une erreur de donnée (unité, devise, champ manquant, valeur extrême, cours ancien…),
pas les mauvaises nouvelles : un Altman bas ou une perte sont des faits, déjà affichés ailleurs.
Écrit data/alerts.json ; la page l'affiche (« points à vérifier ») et le rapport le reprend.
Usage seul : python3 tools/controle.py [TICKER]   → affiche les points à vérifier."""
import datetime as dt, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, load, num
import report as R

def M(v): return f"{v:,.0f}".replace(",", " ")

NOMS = {"dividends_paid": "dividendes versés", "buybacks": "rachats", "roic": "ROIC", "roe": "ROE", "debt_ebitda": "dette / EBITDA",
        "debt_equity": "dette / fonds propres", "current_ratio": "liquidité", "quick_ratio": "liquidité immédiate", "gross_margin": "marge brute",
        "op_margin": "marge opérationnelle", "net_margin": "marge nette", "fcf_margin": "marge de cash-flow libre", "eps": "BPA", "fcf": "cash-flow libre",
        "ocf": "cash-flow d'exploitation", "cash": "trésorerie", "equity": "fonds propres", "lt_debt": "dette à long terme", "gross_profit": "marge brute",
        "pe": "PER", "div_yield": "rendement", "fcf_yield": "rendement du cash-flow libre", "buyback_yield": "rachats", "payout": "part distribuée", "ps": "cours / ventes"}


def check(d, T, ov, rc, warns):
    A = []
    def add(level, what, msg): A.append({"level": level, "what": what, "message": msg})
    c = R.compute(d, T)
    co, ttm, ann, G, P, tech = c["co"], c["ttm"], c["ann"], c["G"], c["P"], c["tech"]
    today = dt.date.today()
    # --- cours
    last = dt.date.fromisoformat(tech["date"][:10]) if len(tech["date"]) >= 10 else dt.date.fromisoformat(tech["date"][:7] + "-01")
    age = (today - last).days
    if age > 45: add("attention", "Cours", f"Le dernier cours date de {age} jours ({tech['date'][:10]}). Cliquez sur « Actualiser » : notes et projections dépendent du cours.")
    if tech["years"] < 3:
        add("info", "Historique de cours", f"Seulement {tech['years']} an(s) de cours (introduction en Bourse ou scission récente) : tendance, écart à la tendance et fenêtre d'entrée sont peu fiables.")
    # --- champs essentiels
    if not co.get("shares_m"): add("attention", "Nombre d'actions", "Nombre d'actions inconnu : capitalisation, valeur par action et projections faussées.")
    if co.get("net_debt_m") in (None, ""): add("info", "Dette nette", "Dette nette inconnue : la valeur par action du modèle la compte pour zéro.")
    if ttm is None or G(ttm, "revenue") is None: add("attention", "Chiffre d'affaires", "Chiffre d'affaires des 12 derniers mois manquant.")
    if len(ann) < 3: add("info", "Historique", f"Seulement {len(ann)} exercice(s) annuel(s) : croissances et médianes peu fiables.")
    if c.get("ttm_filled"):
        noms = sorted({NOMS.get(k, k) for k in c["ttm_filled"]})
        add("info", "12 derniers mois", "Ligne « 12 mois » incomplète : " + ", ".join(noms) + " repris du dernier exercice ou recalculés avec le cours.")
    # --- cohérence d'échelle (erreur d'unité ou de devise)
    sh = num(co.get("shares_m"))
    if sh and G(ttm, "revenue"):
        ps = P * sh / G(ttm, "revenue")
        if ps > 60 or ps < 0.03:
            add("attention", "Unités", f"Capitalisation / chiffre d'affaires = {ps:.2f} : valeur inhabituelle, possible erreur d'unité (millions, milliers) ou de devise.")
    revs = [(r["period"], G(r, "revenue")) for r in ann if G(r, "revenue")]
    for (p0, a), (p1, b) in zip(revs, revs[1:]):
        if a > 0 and (b / a > 2.5 or b / a < 0.35):
            add("attention", "Chiffre d'affaires", f"Saut de {p0} à {p1} ({M(a)} → {M(b)} M) : acquisition, scission ou retournement de cycle, sinon erreur d'unité. À vérifier.")
    if revs and G(ttm, "revenue") and str(ttm.get("period", "")).isdigit() is False:
        a = revs[-1][1]; b = G(ttm, "revenue")
        if a and (b / a > 1.8 or b / a < 0.5):
            add("attention", "12 derniers mois", f"Chiffre d'affaires 12 mois ({M(b)} M) très différent du dernier exercice ({M(a)} M).")
    # --- valeurs extrêmes
    for k, lim, txt in (("pe", 150, "PER"), ("payout", 150, "Part du bénéfice distribuée"), ("debt_ebitda", 10, "Dette / EBITDA"),
                        ("roic", 120, "ROIC"), ("ev_ebitda", 100, "Valeur d'entreprise / EBITDA")):
        v = G(ttm, k)
        if v is not None and abs(v) > lim:
            add("info", txt, f"{txt} de {M(v)}{' %' if k in ('payout', 'roic') else ''} : valeur extrême, souvent due à un bénéfice, un EBITDA ou des capitaux presque nuls. Chiffre peu parlant.")
    g = ov.get("growth") or {}
    for k, txt in (("rev_long", "chiffre d'affaires"), ("eps", "BPA"), ("fcf", "cash-flow libre")):
        v = g.get(k)
        if v is not None and abs(v) > 80:
            add("info", "Croissance", f"Croissance du {txt} de {v:+.0f} %/an : base de départ très faible ou opération exceptionnelle.")
    fv = ov.get("fair") or {}
    if fv.get("gap") is not None and abs(fv["gap"]) > 150:
        add("attention", "Juste valeur", f"Cours à {fv['gap']:+.0f} % de la valeur du scénario central : hypothèses de la fiche probablement à revoir.")
    rows = (rc.get("projection") or {}).get("rows") or []
    for rw in rows:
        b = rw.get("base")
        if b and abs(b["annual_pct"]) > 30:
            add("attention", "Projection", f"Scénario central à {b['annual_pct']:+.0f} %/an sur {rw['horizon']} an(s) : vérifiez les hypothèses (bénéfice de départ, PER).")
            break
    if not rows: add("info", "Projection", "Projection impossible (ni bénéfice positif, ni scénario de valorisation).")
    # --- données d'internet
    lp = os.path.join(ROOT, "overrides", "live", f"{T}.json")
    if os.path.exists(lp):
        L = json.load(open(lp, encoding="utf-8"))
        f = L.get("fetched_at", "")[:10]
        if f and (today - dt.date.fromisoformat(f)).days > 30:
            add("info", "Données d'internet", f"Dernière actualisation le {f} : cliquez sur « Actualiser » pour des chiffres récents.")
        if L.get("fin_currency") and L.get("currency") and L["fin_currency"] != L["currency"]:
            add("info", "Devise", f"Comptes publiés en {L['fin_currency']}, convertis en {L['currency']} au taux du jour ({L.get('fx_fin', 0):.4f}).")
    for w in warns:
        add("attention", "Analyse rédigée" if w["message"].startswith("Analyse") else "Données d'internet", w["message"])
    if co.get("auto"):
        add("info", "Fiche automatique", "Fiche créée depuis la page : pas de thèse, de risques ni d'avantage concurrentiel, scénarios génériques. Demandez /maj-action à l'agent.")
    return A


def main():
    d = load()
    ovs = {o["ticker"]: o for o in json.load(open(os.path.join(ROOT, "data", "overview.json"), encoding="utf-8"))}
    rcs = {o["ticker"]: o for o in json.load(open(os.path.join(ROOT, "data", "recap.json"), encoding="utf-8"))}
    wp = os.path.join(ROOT, "data", "live_warnings.json")
    warns = json.load(open(wp, encoding="utf-8")) if os.path.exists(wp) else []
    only = sys.argv[1].upper() if len(sys.argv) > 1 else None
    out = []
    for co in d["companies"]:
        T = co["ticker"]
        if only and T != only: continue
        try:
            al = check(d, T, ovs.get(T, {}), rcs.get(T, {}), [w for w in warns if w["ticker"] == T])
        except Exception as e:
            al = [{"level": "attention", "what": "Contrôle", "message": f"Contrôle impossible ({type(e).__name__} : {e})."}]
        for i, a in enumerate(al): out.append({"ticker": T, "row_id": f"{T}:{i}", **a})
    if only:
        for a in out: print(f"[{a['level']}] {a['what']} : {a['message']}")
        return
    json.dump(out, open(os.path.join(ROOT, "data", "alerts.json"), "w", encoding="utf-8"), ensure_ascii=False)
    att = [a for a in out if a["level"] == "attention"]
    if att:
        print(f"Points à vérifier : {len(att)} (détail dans la page, bouton « ⚠ »)")
        for a in att[:12]: print(f"  ⚠ {a['ticker']} · {a['what']} : {a['message']}")


if __name__ == "__main__":
    main()
