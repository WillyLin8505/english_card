"""Noun/conjugation homographs must not acquire an unrelated noun sense."""
import pytest
from app.adapters import local, kaikki
from app.adapters.base import Context
from app.adapters.tatoeba import Tatoeba


@pytest.fixture(autouse=True)
def dictionary(monkeypatch):
    monkeypatch.setattr(local, "_fr_form_verbs", lambda w: ((w + "r", True),)
                        if w in {"cire", "clique", "porte", "marche", "portes"} else ())
    monkeypatch.setattr(kaikki, "fr_agreement_form_pos", lambda w: frozenset())


@pytest.mark.parametrize("word,text,expected", [
    ("cire", "Cire tes chaussures avant de sortir.", "verb"),
    ("clique", "Clique ici pour créer un compte.", "verb"),
    ("porte", "Je la porte tous les jours.", "verb"),
    ("marche", "Elle marche chaque matin.", "verb"),
    ("clique", "Clique rapidement !", "uncertain"),
    ("cire", "La cire est chaude.", None),
    ("porte", "Une grande porte est ouverte.", None),
    ("marche", "La marche est bonne pour la santé.", None),
    ("porte", "Il porte une porte.", None),
    ("cire", "Cire, la matière utilisée ici, fond.", "uncertain"),
])
def test_guard(word, text, expected):
    assert local.fr_noun_verb_use(text, {word}, {"noun"}) == expected


@pytest.mark.parametrize("word,text", [
    ("cire", "Cire tes chaussures avant de sortir."),
    ("clique", "Clique ici pour créer un compte."),
    ("porte", "Je la porte tous les jours."),
    ("marche", "Elle marche chaque matin."),
    ("clique", "Clique rapidement !"),
])
def test_both_adapters_hold_foreign_or_uncertain(word, text):
    ctx = Context("fr", "en", word, resolved={
        "pos": [{"pos": "noun"}],
        "definition": [{"pos": "noun", "sense_key": "noun"}],
        "example_sentences": [{"text": text, "sense_key": "noun"}],
    })
    assert not local.LocalCalc().normalize("example_sense", None, ctx)
    raw = {"sentences": [{"id": 1, "text": text, "translations": []}]}
    assert not Tatoeba().normalize("example_sentences", raw, ctx)


def test_legitimate_noun_and_own_verb_survive():
    assert local.fr_noun_verb_use("Je marche ici.", {"marche"}, {"noun", "verb"}) is None
    ctx = Context("fr", "en", "cire", resolved={
        "pos": [{"pos": "noun"}], "definition": [{"pos": "noun", "sense_key": "wax"}],
        "example_sentences": [{"text": "La cire est chaude."}],
    })
    assert local.LocalCalc().normalize("example_sense", None, ctx)[0].value["sense_key"] == "wax"
    assert Tatoeba().normalize("example_sentences", {"sentences": [
        {"id": 1, "text": "La cire est chaude.", "translations": []}]}, ctx)


def test_reverse_verb_to_noun_guard(monkeypatch):
    monkeypatch.setattr(local, "_fr_other_lemma", lambda w: True)
    assert local._usage_pos_fr("La place est libre.", {"placer", "place"}, {"place"}) == "other"
    assert local._usage_pos_fr("Il la place ici.", {"placer", "place"}, {"place"}) == "verb"
