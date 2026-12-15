from app.quality import apply_pack, example_is_vulgar


def test_words_and_names():
    assert example_is_vulgar("That is a load of crap.")
    assert example_is_vulgar("Don't be such a retard.")
    assert example_is_vulgar("He is retarded.")
    assert not example_is_vulgar("Dick went home.")
    assert not example_is_vulgar("Drugs retard the growth of cells.")
    assert not example_is_vulgar("The engine was delayed.")


def test_sense_label_flags_example():
    assert example_is_vulgar("Plain sentence.", ["offensive"])
    assert not example_is_vulgar("Plain sentence.", ["slang"])


def test_apply_pack_adds_flag_without_override():
    pack = {"lexemes": [{
        "normalized": "crap", "pos": "noun", "lemma": "crap", "status": "full",
        "senses": [{"id": 1, "labels": [], "priority": "main"}],
        "examples": [{"id": 9001, "sense_id": 1, "text": "What crap."}],
    }]}
    apply_pack(pack, entry_flags={}, overrides={})
    assert "vulgar" in pack["lexemes"][0]["examples"][0]["quality_flags"]
