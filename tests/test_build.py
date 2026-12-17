"""Construction des données (tools/build_data.py) et application des données locales (tools/overrides.py)."""
import csv
import json

import pytest

import build_data
import overrides
from conftest import TODAY, write_json


def build(project, logs=None):
    logs = logs if logs is not None else []
    tb = build_data.build(root=str(project), today=TODAY, log=lambda *a: logs.append(" ".join(map(str, a))))
    return tb, logs


def read(project, name):
    p = project / "data" / name
    if name.endswith(".csv"):
        with open(p, encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    return json.loads(p.read_text(encoding="utf-8"))


def ttm(tb, t):
    return next(r for r in tb.fundamentals if r["ticker"] == t and r["period"] == "12 mois")


def self_peer(tb, t):
    return next(r for r in tb.peers if r["ticker"] == t and r["is_self"] == 1)


# ---------------------------------------------------------------------------- sortie
def test_build_writes_every_data_file(project):
    build(project)
    for name in ("prices.csv", "companies.json", "fundamentals.csv", "quarter.json", "peers.csv", "dcf_inputs.json",
                 "moat.json", "analysis.json", "events.json", "news.json", "live_warnings.json"):
        assert (project / "data" / name).exists(), name
    assert [c["ticker"] for c in read(project, "companies.json")] == ["AAA", "BBB"]


def test_row_ids_are_unique_and_stable(project):
    build(project)
    first = [r["row_id"] for r in read(project, "analysis.json")]
    build(project)
    assert first == [r["row_id"] for r in read(project, "analysis.json")]
    assert len(set(first)) == len(first)
    assert "AAA:bull:2" in first


def test_prices_are_grouped_by_stock_then_sorted_by_date(project):
    build(project)
    rows = read(project, "prices.csv")
    assert [r["ticker"] for r in rows] == ["AAA"] * 11 + ["BBB"] * 11
    dates = [r["date"] for r in rows if r["ticker"] == "AAA"]
    assert dates == sorted(dates)


def test_build_stops_when_no_fiche_is_loaded(project):
    (project / "actions.txt").write_text("# vide\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        build(project)


def test_dated_catalyst_becomes_an_agenda_event(project):
    build(project)
    ev = [e for e in read(project, "events.json") if e["ticker"] == "AAA"]
    assert ev and ev[0]["date"] == "2027-02-12" and ev[0]["kind"] == "fiche"


def test_manual_agenda_lines_are_read(project):
    (project / "agenda" / "BBB.txt").write_text("# commentaire\n2027-05-20 | Assemblée générale | site\n2020-01-01 | passé\n",
                                                encoding="utf-8")
    build(project)
    ev = [e for e in read(project, "events.json") if e["ticker"] == "BBB" and e["kind"] == "agenda"]
    assert [(e["date"], e["event"]) for e in ev] == [("2027-05-20", "Assemblée générale")]   # la date passée est écartée


# ---------------------------------------------------------------------------- 1. exclusions
def test_excluded_stock_disappears_everywhere(project):
    (project / "overrides" / "exclus.txt").write_text("bbb\n", encoding="utf-8")
    tb, _ = build(project)
    for rows in tb.all_lists():
        assert all(r["ticker"] != "BBB" for r in rows)


# ---------------------------------------------------------------------------- 2. analyses rédigées par l'agent
def valid_analysis():
    return {"verdict": "Positif prudent", "verdict_line": "Bonne société, prix élevé.", "date": "2026-11-30",
            "sections": {"bull": [{"title": "Nouvelle force", "text": "Croissance de 8 % au T3.", "source": "Communiqué"}]}}


def test_agent_analysis_replaces_only_its_sections(project):
    write_json(str(project / "analyses" / "AAA.json"), valid_analysis())
    tb, _ = build(project)
    bull = [r for r in tb.analysis if r["ticker"] == "AAA" and r["section"] == "bull"]
    assert [r["title"] for r in bull] == ["Nouvelle force"]
    assert "rédigé par l'agent le 2026-11-30" in bull[0]["source"]
    assert any(r["section"] == "thesis" for r in tb.analysis if r["ticker"] == "AAA")   # rubrique non fournie : gardée
    assert tb.companies[0]["verdict"] == "Positif prudent"


def test_invalid_agent_analysis_is_ignored_with_a_warning(project):
    a = valid_analysis()
    a["verdict"] = "Achat fort"   # libellé interdit : pas de recommandation
    write_json(str(project / "analyses" / "AAA.json"), a)
    tb, _ = build(project)
    assert tb.companies[0]["verdict"] == "Neutre"
    assert any(w["ticker"] == "AAA" for w in read(project, "live_warnings.json"))


# ---------------------------------------------------------------------------- 4. cours saisis à la main
def test_ev_multiple_follows_the_price():
    # 10 M d'actions, dette nette 50 : VE passe de 1 050 à 1 150 pour un cours de 100 à 110
    assert overrides.ev_multiple(9.0, 100, 110, 10, 50) == pytest.approx(9.86, abs=0.01)
    assert overrides.ev_multiple("", 100, 110, 10, 50) is None
    assert overrides.ev_multiple(9.0, 100, 110, None, 50) == 9.0


def test_newer_manual_price_adds_a_month_and_rescales_multiples(project):
    write_json(str(project / "overrides" / "prices.json"), {"AAA": {"close": 110.0, "date": "2026-12-05", "source": "Boursorama"}})
    tb, _ = build(project)
    last = [r for r in tb.prices if r["ticker"] == "AAA"][-1]
    assert (last["date"], last["close"]) == ("2026-12-01", 110.0)
    row = ttm(tb, "AAA")
    assert row["pe"] == pytest.approx(13.2)          # le PER suit le cours
    assert row["fcf_yield"] == pytest.approx(4.55)   # un rendement varie à l'inverse
    assert row["ev_ebitda"] == pytest.approx(9.86, abs=0.01)
    p = self_peer(tb, "AAA")
    assert p["pe"] == pytest.approx(13.2) and p["as_of"] == "2026-12-05"
    assert "Boursorama" in tb.companies[0]["price_basis"]
    exercice = next(r for r in tb.fundamentals if r["ticker"] == "AAA" and r["period"] == "2025")
    assert exercice["pe"] == 10.0                     # les exercices passés ne bougent pas


def test_manual_price_of_the_same_month_replaces_the_last_close(project):
    write_json(str(project / "overrides" / "prices.json"), {"AAA": {"close": 105.0, "date": "2026-11-20"}})
    tb, _ = build(project)
    rows = [r for r in tb.prices if r["ticker"] == "AAA"]
    assert len(rows) == 11 and rows[-1]["close"] == 105.0


def test_older_manual_price_is_ignored(project):
    write_json(str(project / "overrides" / "prices.json"), {"AAA": {"close": 1.0, "date": "2025-01-10"}})
    tb, logs = build(project)
    assert ttm(tb, "AAA")["pe"] == 12.0
    assert any("plus ancien" in m for m in logs)


# ---------------------------------------------------------------------------- 3. données d'internet
def live_file(project, t, factor=1.0, news=None):
    monthly = [[f"2026-{m:02d}", (100.0 - (11 - m)) * factor] for m in range(1, 12)]
    write_json(str(project / "overrides" / "live" / f"{t}.json"), {
        "symbol": f"{t}.PA", "fetched_at": "2026-11-30T18:00:00", "currency": "EUR", "monthly": monthly,
        "last": {"date": "2026-11-28", "close": monthly[-1][1] + 2 * factor}, "info": {}, "news": news or []})


def test_internet_prices_on_another_scale_are_rejected(project):
    live_file(project, "AAA", factor=10)   # mauvaise place de cotation ou mauvaise devise
    tb, logs = build(project)
    assert [r["close"] for r in tb.prices if r["ticker"] == "AAA"][-1] == 100.0
    assert any("ne recoupent pas" in w["message"] for w in read(project, "live_warnings.json"))
    assert any("ATTENTION" in m for m in logs)


def test_matching_internet_prices_update_the_last_close_and_add_news(project):
    live_file(project, "AAA", news=[{"title": "Résultats du T3", "date": "2026-11-15"}])
    tb, _ = build(project)
    assert [r["close"] for r in tb.prices if r["ticker"] == "AAA"][-1] == 102.0
    assert tb.companies[0]["as_of"] == "Actualisé le 30 nov. 2026"
    assert read(project, "news.json")[0]["title"] == "Résultats du T3"


def test_unreadable_internet_file_does_not_break_the_build(project):
    (project / "overrides" / "live" / "AAA.json").write_text("{pas du json", encoding="utf-8")
    tb, logs = build(project)
    assert len(tb.companies) == 2
    assert any("illisible" in m for m in logs)
