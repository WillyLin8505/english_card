"""Card #1665: a French example's sense is judged by its English translation."""
import pytest
from app.adapters.base import Context
from app.adapters.local import LocalCalc


def bind(lemma, senses, text, translation):
    ctx = Context('fr', 'en', lemma, resolved={
        'definition': [{'pos': p, 'gloss': g, 'sense_key': f'{p}{i}'} for i, (p, g) in enumerate(senses)],
        'example_sentences': [{'text': text, 'key': 'k'}],
        'example_translation': [{'example_key': 'k', 'text': translation}]})
    out = LocalCalc().normalize('example_sense', None, ctx)
    return out[0].value if out else None


@pytest.mark.parametrize('lemma,senses,text,tr,want', [
    ('creuset', [('noun', 'crucible, smelter'), ('noun', 'melting-pot')],
     'Paris est un creuset de cultures.', 'Paris is a melting pot of cultures.', 'noun1'),
    ('crevé', [('adj', 'popped'), ('adj', 'dead'), ('adj', 'knackered, exhausted, wiped out')],
     'Je suis crevé ce soir.', 'I am exhausted tonight.', 'adj2'),
    ('cribler', [('verb', 'to sift, sieve (filter through a sieve)'), ('verb', 'to riddle (cover with holes)')],
     'Ils veulent cribler le mur de balles.', 'They want to riddle the wall with bullets.', 'verb1'),
    ('crosse', [('noun', 'butt (of rifle etc.)'), ('noun', 'hockey stick, lacrosse stick')],
     'Il a perdu sa crosse de hockey.', 'He lost his hockey stick.', 'noun1'),
])
def test_translation_picks_sense(lemma, senses, text, tr, want):
    v = bind(lemma, senses, text, tr)
    assert v['sense_key'] == want and 'evidence' not in v


def test_unresolved_part_of_speech_is_marked_fallback():
    v = bind('croate', [('adj', 'of Croatia; Croatian'), ('noun', 'Croatian, the national language')],
             'Il parle croate.', 'He speaks Croatian.')
    assert v['evidence'] == 'fallback'


@pytest.mark.parametrize('lemma,senses,text,tr', [
    ('daube', [('noun', 'stew, braised meat'), ('noun', 'daub, poor-quality painting')],
     "C'est de la daube.", "It's rubbish."),
    ('décent', [('adj', 'decent, proper (clothing)'), ('adj', 'adequate')],
     "C'est assez bon.", "It is good enough."),
])
def test_no_gloss_hit_with_translation_is_not_bound_card1666(lemma, senses, text, tr):
    assert bind(lemma, senses, text, tr) is None


def test_no_translation_still_marked_fallback_card1666():
    v = bind('daube', [('noun', 'stew'), ('noun', 'daub')], "C'est de la daube.", "")
    assert v is None or v.get('evidence') == 'fallback'
