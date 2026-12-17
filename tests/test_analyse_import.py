"""Contrôle des analyses rédigées par l'agent (tools/analyse_import.py) : garde-fou avant affichage."""
import analyse_import


def analysis(**changes):
    a = {"verdict": "Neutre", "verdict_line": "Société solide, prix correct.", "date": "2026-11-30",
         "sections": {"thesis": [{"title": "Thèse", "text": "Texte sourcé."}]},
         "moat": [{"dimension": "Marque", "score": 4, "peer1": "Concurrent A", "peer1_score": 3, "peer2": "Concurrent B",
                   "peer2_score": 2, "comment": "Marque forte."}]}
    a.update(changes)
    return a


def test_valid_analysis_passes():
    err, _ = analyse_import.validate(analysis())
    assert err == []


def test_only_allowed_verdicts_no_buy_or_sell_advice():
    err, _ = analyse_import.validate(analysis(verdict="Acheter"))
    assert any("verdict" in e for e in err)


def test_unknown_section_is_refused():
    err, _ = analyse_import.validate(analysis(sections={"opinion_perso": [{"title": "x", "text": "y"}]}))
    assert any("Rubrique inconnue" in e for e in err)


def test_template_text_left_by_the_agent_is_refused():
    a = analysis(sections={"thesis": [{"title": "La thèse en une phrase", "text": "..."}]})
    err, _ = analyse_import.validate(a)
    assert any("texte d'exemple" in e for e in err)


def test_moat_scores_must_be_between_1_and_5():
    a = analysis()
    a["moat"][0]["score"] = 7
    err, _ = analyse_import.validate(a)
    assert any("entre 1 et 5" in e for e in err)


def test_invalid_json_file_is_reported(tmp_path):
    (tmp_path / "analyses").mkdir()
    (tmp_path / "analyses" / "AAA.json").write_text("{", encoding="utf-8")
    a, problem = analyse_import.load(str(tmp_path), "AAA")
    assert a is None and "JSON invalide" in problem


def test_missing_file_is_not_an_error(tmp_path):
    assert analyse_import.load(str(tmp_path), "AAA") == (None, None)
