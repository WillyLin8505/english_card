"""Card #1451: the importer shares a meaning group between its member words and is rerunnable."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import import_word_ladder as iw


def test_senses_of_converts_prototype_candidates():
    e = {"word": "idea", "pos": "noun", "senses": [{"gloss": "g", "candidates": [{"w": "plan", "level": "A1"}]}]}
    (gloss, zh, ws), = list(iw.senses_of(e))
    assert gloss == "g" and ws[0]["cefr"] == "A1" and ws[0]["pos"] == "noun"


def test_norm_pos():
    assert iw.norm_pos("adj.") == "adj" and iw.norm_pos("Verb") == "verb"


# --- card #1468: checked_batch format (senses[].members + ssid), validation, no overlap merging ---
def _e(word, ssid, members, sid=1):
    return {"word": word, "pos": "verb", "senses": [{"ssid": ssid, "senseId": sid, "zh": "z", "members": [{"w": m, "pos": "verb", "zh": "x"} for m in members]}]}


def test_senses_of_reads_members():
    (gloss, zh, ws), = list(iw.senses_of(_e("like", "oewn-1-v", ["want", "wish"])))
    assert [x["w"] for x in ws] == ["want", "wish"] and zh == "z"


def test_validate_rejects_bad_files():
    assert iw.validate_entries([_e("like", "oewn-1-v", ["want"])]) == []
    assert iw.validate_entries([{"word": "x", "pos": "verb", "senses": [{"zh": "z", "members": [{"w": "a"}]}]}])  # no key
    assert iw.validate_entries([{"word": "x", "pos": "verb", "senses": [{"zh": "z"}]}])  # nothing
    assert iw.validate_entries([{"word": "x", "pos": "verb", "senses": [{"ssid": "s", "zh": "z", "members": [{"pos": "n"}]}]}])
    # hand-made sense (group / senseId only) and reference-only sense are fine
    assert iw.validate_entries([{"word": "x", "pos": "noun", "senses": [{"group": "g_new_x_1", "members": [{"w": "a"}]},
                                                                         {"senseId": 5, "members": [{"w": "b"}]}, {"ssid": "s"}]}]) == []
    assert iw.validate_entries([{"word": "", "senses": []}])
    assert iw.validate_entries([_e("a", "s", ["b"], 1), _e("c", "s", ["d"], 2)]) == []  # senseId is per source word


def test_same_members_different_ssid_stay_apart_and_rerun_is_idempotent():
    from app import db, models as m
    from sqlalchemy import select, func
    s = db.SessionLocal()
    try:
        st = {"groups": 0, "merged": 0, "members_new": 0, "members_upd": 0}
        a = _e("zzcard1468a", "zz-card1468-1", ["zzm1", "zzm2"], 9001)
        b = _e("zzcard1468a", "zz-card1468-2", ["zzm1", "zzm2"], 9002)  # identical members, other meaning
        for e in (a, b, a):
            iw.import_entry(s, e, "t", st)
        n = s.scalar(select(func.count()).select_from(m.LadderGroup).where(m.LadderGroup.ssid.like("zz-card1468-%")))
        assert n == 2 and st["groups"] == 2 and st["merged"] == 1
    finally:
        s.rollback()
        s.close()


# --- card #1555: replacing a batch removes its old words, keeps other words' groups and stores related words apart ---
def _v10(word, senses):
    return [{"word": word, "pos": "verb", "level": "A1", "senses": [
        {"ssid": ssid, "group": "g", "zh": zh, "members": [{"w": x, "pos": "verb", "zh": "x", "level": "B1"} for x in syn],
         "related": [{"w": x, "pos": "verb", "zh": "x", "level": "B2"} for x in rel]} for ssid, zh, syn, rel in senses]}]


def test_sequences_only_move_forward():
    """12/01: setval survives a rollback, so it must never go below the highest id or the current value."""
    import replace_word_ladder as rw
    from app import db
    from sqlalchemy import text
    s = db.SessionLocal()
    try:
        seq = s.scalar(text("select pg_get_serial_sequence('ladder_members','id')"))
        value = lambda: s.scalar(text(f"select last_value from {seq}"))
        s.scalar(text(f"select nextval('{seq}')"))
        before = value()
        rw.fix_sequences(s)
        assert value() >= before and value() >= s.scalar(text("select coalesce(max(id), 1) from ladder_members"))
    finally:
        s.rollback()
        s.close()


def test_replace_swaps_old_groups_and_keeps_other_words():
    import replace_word_ladder as rw
    from app import db, models as m
    from app.main import word_ladder
    from sqlalchemy import select
    old = [_e("zzhead1555", "zz-1555-1", ["zzold1"])] + [_e("zzhead1555", "zz-1555-2", ["zzother1555", "zzold2"])]
    old[0]["senses"][0]["group"], old[1]["senses"][0]["group"] = "g_zz1", "g_zz2"
    others = [{"word": "zzother1555", "pos": "verb", "senses": [{"ssid": None, "group": "g_zz2", "shared": True}]}]
    new = _v10("zzhead1555", [("same", "a", ["zzsyn"], ["zzrel"]), ("same", "b", [], []),])
    s = db.SessionLocal()
    try:
        st = {"groups": 0, "merged": 0, "members_new": 0, "members_upd": 0}
        for e in old:
            iw.import_entry(s, e, "t", st)
        got = rw.replace(s, new, old, others, "t2")
        assert got["old groups deleted"] == 1 and got["old groups kept for other words"] == 1 and got["groups added"] == 2
        own = word_ladder("en", "zh-TW", "zzhead1555", s)["groups"]
        assert [g["zh"] for g in own] == ["a", "b"]  # two senses with one synset stay apart, also without any word
        assert {(x["w"], x["rel"]) for x in own[0]["words"]} == {("zzhead1555", "synonym"), ("zzsyn", "synonym"), ("zzrel", "related")}
        assert word_ladder("en", "zh-TW", "zzrel", s)["groups"] == []  # a related word's page does not show the group
        kept = word_ladder("en", "zh-TW", "zzother1555", s)["groups"]
        assert [x["w"] for x in kept[0]["words"]] == ["zzother1555", "zzold2"] and kept[0]["head_word"] == "zzother1555"
        # card #1557: sync only writes differences (here zzsyn2 comes in, zzrel goes) and never touches other groups
        new[0]["senses"][0]["members"].append({"w": "zzsyn2", "pos": "verb", "zh": "x", "level": "C1"})
        new[0]["senses"][0]["related"] = []
        assert (lambda c: (c["added"], c["removed"], c["changed"]))(rw.sync(s, new)) == (1, 1, 0)
        assert (lambda c: (c["added"], c["removed"], c["changed"]))(rw.sync(s, new)) == (0, 0, 0)
        # when that other word is replaced too, the group kept for it goes as well
        own_old = [_e("zzother1555", "zz-1555-3", ["zzq"])]
        for e in own_old:
            iw.import_entry(s, e, "t", st)
        got = rw.replace(s, _v10("zzother1555", [("x", "c", ["zzr"], [])]), own_old, [], "t3")
        assert got["groups kept earlier, now deleted"] == 1
        assert [g["zh"] for g in word_ladder("en", "zh-TW", "zzother1555", s)["groups"]] == ["c"]
    finally:
        s.rollback()
        s.close()
