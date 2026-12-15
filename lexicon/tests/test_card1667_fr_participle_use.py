"""問題回報 #1970: a past participle after avoir is the verb, never the adjective or noun entry."""
import pytest
from app.adapters import local


@pytest.fixture(autouse=True)
def participles(monkeypatch):
    monkeypatch.setattr(local, "_fr_past_participle",
                        lambda w: w in {"décliné", "déduit", "été", "fermé", "envoyé"})


@pytest.mark.parametrize("word,text", [
    ("décliné", "Il a poliment décliné l’offre d’emploi."),
    ("déduit", "J’ai déduit de cette lettre qu’il était en colère."),
    ("déduit", "Je ne l’ai pas déduit."),
    ("fermé", "Tu as fermé la porte de ta chambre à coucher ?"),
    ("été", "J'ai été malade toute la semaine."),
])
def test_participle_after_avoir_is_verb(word, text):
    assert local.fr_participle_use(text, {word}, {"adj"} if word != "été" else {"noun"})


@pytest.mark.parametrize("word,text,own_pos", [
    # the verb entry itself, or no avoir before the form
    ("décliné", "Il a poliment décliné l’offre.", {"verb", "adj"}),
    ("décliné", "Une offre décliné par tous.", {"adj"}),
    ("décliné", "La carte est déclinée.", {"adj"}),
    # the headword is an adjective also used before avoir
    ("décliné", "Il a décliné l’offre. La réponse est décliné.", {"adj"}),
    # a noun after avoir is not a participle (avoir envie, avoir faim)
    ("envie", "J'ai envie de partir.", {"noun"}),
])
def test_other_uses_stay(word, text, own_pos):
    assert not local.fr_participle_use(text, {word}, own_pos)
