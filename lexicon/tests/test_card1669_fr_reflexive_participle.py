"""問題回報 #1972: reflexive passé composé (s'est écarté) is the verb, not the adjective entry."""
import pytest
from app.adapters import local


@pytest.fixture(autouse=True)
def participles(monkeypatch):
    monkeypatch.setattr(local, "_fr_past_participle", lambda w: w in {"écarté", "levé"})


@pytest.mark.parametrize("text", [
    "Il s'est écarté pour laisser passer un camion.",
    "Nous nous sommes écarté du sujet.",
    "Je me suis levé tôt.",
])
def test_reflexive_participle_is_verb(text):
    w = "levé" if "levé" in text else "écarté"
    assert local.fr_participle_use(text, {w}, {"adj", "noun"})


def test_passive_or_adjective_stays():
    assert not local.fr_participle_use("Il est écarté de la liste.", {"écarté"}, {"adj"})
    assert not local.fr_participle_use("Le chemin est écarté.", {"écarté"}, {"adj"})
