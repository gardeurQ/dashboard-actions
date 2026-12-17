"""Lecture, validation et écriture des fiches (tools/fiches.py)."""
import json

import pytest

import fiches
from conftest import make_fiche


def test_save_then_load_gives_the_same_fiche(tmp_path):
    f = make_fiche("AAA", "Alpha SA")
    fiches.save_fiche(str(tmp_path), f)
    assert fiches.load_fiche(str(tmp_path), "aaa") == f


@pytest.mark.parametrize("bad", ["../config", "A/B", "", "AA.json", "a b"])
def test_ticker_cannot_escape_the_fiches_folder(tmp_path, bad):
    with pytest.raises(ValueError):
        fiches.fiche_path(str(tmp_path), bad)


def test_fiche_must_contain_its_own_ticker(tmp_path):
    f = make_fiche("AAA", "Alpha SA")
    fiches.save_fiche(str(tmp_path), f)
    (tmp_path / "fiches" / "AAA.json").rename(tmp_path / "fiches" / "ZZZ.json")
    with pytest.raises(ValueError):
        fiches.load_fiche(str(tmp_path), "ZZZ")


def test_valid_fiche_has_no_problem():
    assert fiches.problems(make_fiche("AAA", "Alpha SA")) == []


def test_unknown_column_is_reported():
    f = make_fiche("AAA", "Alpha SA")
    f["fundamentals"][0]["revenu"] = 1   # faute de frappe
    assert any("revenu" in p for p in fiches.problems(f))


def test_missing_scenario_is_reported():
    f = make_fiche("AAA", "Alpha SA")
    f["dcf"] = f["dcf"][:2]
    assert any("bear, base et bull" in p for p in fiches.problems(f))


def test_invalid_price_date_is_reported():
    f = make_fiche("AAA", "Alpha SA")
    f["prices"].append({"date": "novembre", "close": 1})
    assert any("date invalide" in p for p in fiches.problems(f))


def test_add_to_tables_refuses_an_invalid_fiche():
    f = make_fiche("AAA", "Alpha SA")
    f["moat"][0]["note"] = 3
    with pytest.raises(ValueError, match="AAA"):
        fiches.add_to_tables(fiches.Tables(), f)


def test_rows_get_the_ticker_first_and_columns_in_order():
    tb = fiches.Tables()
    fiches.add_to_tables(tb, make_fiche("AAA", "Alpha SA"))
    assert list(tb.fundamentals[0]) == ["ticker"] + fiches.F_COLS
    assert all(r["ticker"] == "AAA" for r in tb.prices)


def test_missing_margins_are_computed():
    tb = fiches.Tables()
    f = make_fiche("AAA", "Alpha SA")
    row = f["fundamentals"][0]
    for m in fiches.MARGINS:
        del row[m]
    fiches.add_to_tables(tb, f)
    out = tb.fundamentals[0]
    assert out["gross_margin"] == 40.0
    assert out["op_margin"] == 15.0
    assert out["net_margin"] == 10.0


def test_analysis_rank_is_the_position_within_its_section():
    tb = fiches.Tables()
    fiches.add_to_tables(tb, make_fiche("AAA", "Alpha SA"))
    ranks = [(r["section"], r["rank"]) for r in tb.analysis]
    assert ranks == [("thesis", 1), ("bull", 1), ("bull", 2), ("catalysts", 1)]


def test_load_all_follows_actions_order_and_skips_missing_fiches(project):
    (project / "actions.txt").write_text("BBB\nABSENT\nAAA\n", encoding="utf-8")
    messages = []
    tb = fiches.load_all(str(project), warn=messages.append)
    assert [c["ticker"] for c in tb.companies] == ["BBB", "AAA"]
    assert any("ABSENT" in m for m in messages)


def test_follow_adds_once_and_clears_the_exclusion(project):
    (project / "overrides" / "exclus.txt").write_text("CCC\nBBB\n", encoding="utf-8")
    fiches.follow(str(project), "ccc")
    fiches.follow(str(project), "CCC")
    assert fiches.read_actions(str(project)) == ["AAA", "BBB", "CCC"]
    assert (project / "overrides" / "exclus.txt").read_text(encoding="utf-8") == "BBB\n"
    assert (project / "actions.txt").read_text(encoding="utf-8").startswith("# test\n")


def test_unfollow_archives_the_fiche(project):
    assert fiches.unfollow(str(project), "AAA") is True
    assert fiches.read_actions(str(project)) == ["BBB"]
    assert not (project / "fiches" / "AAA.json").exists()
    assert json.loads((project / "archive" / "AAA.json").read_text(encoding="utf-8"))["company"]["ticker"] == "AAA"
    assert fiches.unfollow(str(project), "AAA") is False


def test_incomplete_fields_counts_placeholders():
    f = make_fiche("AAA", "Alpha SA")
    f["company"]["sector"] = "À COMPLÉTER : activité"
    f["analysis"][0]["text"] = "À COMPLÉTER"
    assert fiches.incomplete_fields(f) == 2


def test_new_ticker_template_is_valid_and_flagged_as_incomplete():
    import new_ticker
    f = new_ticker.template("OR", "L'Oréal", "EUR")
    assert fiches.problems(f) == []
    assert f["company"]["symbol"] == "€" and f["company"]["initials"] == "LO"
    assert fiches.incomplete_fields(f) > 10
