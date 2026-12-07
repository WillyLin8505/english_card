import pytest
from app.adapters import fr_example_match as guard, local
from app.adapters.base import Context
from app.adapters.tatoeba import Tatoeba

@pytest.fixture(autouse=True)
def dictionary(monkeypatch):
    monkeypatch.setattr(guard, '_name', lambda w: w == 'Rose')
    monkeypatch.setattr(local, '_fr_form_verbs', lambda w: (('vouloir', True),) if w in {'veut', 'plus', 'donne'} else ())

@pytest.mark.parametrize('word,pos,sentence,reason', [
    ('cire','noun','Tom est un cire-pompes.','compound'),
    ('pompes','noun','Tom est un cire-pompes.','compound'),
    ('cire','noun','Tom est un cire\u2011pompes.','compound'),
    ('cire-pompes','noun','Tom est un cire-pompes.',None),
    ('cire','noun','La cire est chaude.',None),
    ('cire','noun','Un cire-pompes ach\u00e8te de la cire.',None),
    ('clive','verb','Clive veut \u00eatre ing\u00e9nieur.','proper_or_uncertain'),
    ('clive','verb','Je clive ce cristal.',None),
    ('clive','verb','Clive ce cristal !',None),
    ('rose','noun','Rose est ici.','proper_or_uncertain'),
    ('rose','noun','Voici Rose.','proper_or_uncertain'),
    ('rose','noun','Rose porte une rose.',None),
    ('rose','name','Rose est ici.',None),
    ('\u00e9cole','noun',"Voici l\u2019\u00e9cole.",None),
    ('mange','verb','Mange-t-il ici ?',None),
    ('donne','verb','Donne-le-moi !',None),
    ('porte','noun','Porte ouverte.',None),
    ('porte','noun','Cette porte-l\u00e0 est ouverte.',None),
    ('est','verb','Est-ce vrai ?',None),
    ('ressens','verb','Ressens-tu plus souvent cette envie ?',None),
    ('moi','pron','Donne-le-moi !',None),
])
def test_occurrences(word,pos,sentence,reason):
    assert guard.exclusion(sentence,{word},{pos}) == reason

@pytest.mark.parametrize('word,pos,sentence', [
    ('cire','noun','Tom est un cire-pompes.'),
    ('clive','verb','Clive veut \u00eatre ing\u00e9nieur.'),
])
def test_adapters_hold_even_explicit_sense(word,pos,sentence):
    ctx = Context('fr','en',word,resolved={
        'pos':[{'pos':pos}], 'definition':[{'pos':pos,'sense_key':'sense'}],
        'example_sentences':[{'text':sentence,'sense_key':'sense'}]})
    assert not Tatoeba().normalize('example_sentences',{'sentences':[
        {'id':1,'text':sentence,'translations':[]}]},ctx)
    assert not local.LocalCalc().normalize('example_sense',None,ctx)


def test_name_spelling_keeps_acronyms_separate(monkeypatch):
    monkeypatch.undo()
    monkeypatch.setattr(guard.kaikki_index, 'lookup', lambda *args: [
        {'word': 'CE', 'pos': 'name'}, {'word': 'Rose', 'pos': 'name'}])
    guard._name.cache_clear()
    try:
        assert not guard._name('Ce')
        assert guard._name('CE')
        assert guard._name('Rose')
        assert guard.exclusion('Ce livre.', {'ce'}, {'noun', 'det'}) is None
        assert guard.exclusion('CE existe.', {'ce'}, {'det'}) == 'proper_or_uncertain'
    finally:
        guard._name.cache_clear()
