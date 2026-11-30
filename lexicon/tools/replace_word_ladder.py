"""Replace the admin ladder of a batch of words with a V10 file (card #1555).

  python lexicon/tools/replace_word_ladder.py NEW --old OLD [--others FILE ...] [--dry-run]
  python lexicon/tools/replace_word_ladder.py --restore lexicon/logs/agents/card1555_backup_<time>.json

import_word_ladder.py only adds and updates, so old words would stay. Here, in one transaction, after a backup of both
tables:
- the groups of OLD (by pos + sense key) are deleted, but only while their members are exactly what OLD put there;
- every sense of NEW becomes its own group (key v10-<word>-<pos>-<n>), so the page shows what the owner reviewed:
  senses are not merged by synset (two senses of "people" share one). Members are synonyms, `related` words are rel=related;
- OTHERS are the checked files of other words. Where one of their senses only points at an OLD group and NEW does not list
  that word as a synonym anywhere in the same head word's senses, the old group is kept for that word without its old
  head word. Inflected forms (saw -> see) are not kept.
"""
import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_word_ladder as iw  # noqa: E402
import word_ladder as wl  # noqa: E402
from sqlalchemy import delete, func, select, text  # noqa: E402

db, m = iw.db, iw.m
LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]


def load(f):
    d = json.loads(Path(f).read_text(encoding="utf-8"))
    return d if isinstance(d, list) else d["words"]


def old_groups(words):
    """{(pos, key): {(word, pos)}} exactly as import_word_ladder.py stores these entries."""
    out = defaultdict(set)
    for e in words:
        pos = iw.norm_pos(e["pos"])
        for (_, _, ws), sn in zip(iw.senses_of(e), e["senses"]):
            if ws:
                have = {(x["w"].strip().lower(), iw.norm_pos(x.get("pos"))) for x in ws}
                if e["word"] not in {w for w, _ in have}:
                    have.add((e["word"], pos))
                out[(pos, iw.sense_key(sn))] |= have
    return out


def keepers(new, old, others):
    """{(pos, key): {words of other files}} for old groups that those words still need, and what is not kept."""
    by_name = {sn.get("group"): (e["word"], iw.norm_pos(e["pos"]), iw.sense_key(sn))
               for e in old for sn in e["senses"] if sn.get("members")}
    lists = defaultdict(set)
    for e in new:
        for sn in e["senses"]:
            lists[(e["word"], iw.norm_pos(e["pos"]))] |= {x["w"] for x in sn["members"]}
    keep, forms = defaultdict(set), []
    for e in others:
        for sn in e["senses"]:
            if sn.get("members") or sn.get("group") not in by_name:
                continue
            head, pos, key = by_name[sn["group"]]
            if e["word"] in lists.get((head, pos), ()):
                continue
            base = wl.inflection_of(e["word"], e["pos"], [head])
            if base == head:
                forms.append(f"{e['word']} -> {head}")
            else:
                keep[(pos, key)].add(e["word"])
    return keep, forms


def backup(s):
    data = {}
    for name, cls in (("groups", m.LadderGroup), ("members", m.LadderMember)):
        data[name] = [{c.name: (v.isoformat() if isinstance(v := getattr(x, c.name), datetime) else v)
                       for c in cls.__table__.columns} for x in s.execute(select(cls)).scalars()]
    p = iw.ROOT / "lexicon" / "logs" / "agents" / f"card1555_backup_{datetime.now():%Y%m%d_%H%M%S}.json"
    p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    back = json.loads(p.read_text(encoding="utf-8"))
    assert [len(back[k]) for k in ("groups", "members")] == [
        s.scalar(select(func.count()).select_from(c)) for c in (m.LadderGroup, m.LadderMember)]
    print(f"backup {p}: {len(data['groups'])} groups, {len(data['members'])} members")


def restore(s, path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    backup(s)
    s.execute(delete(m.LadderMember))
    s.execute(delete(m.LadderGroup))
    for g in data["groups"]:
        g["created_at"] = datetime.fromisoformat(g["created_at"])
    s.execute(m.LadderGroup.__table__.insert(), data["groups"])
    s.execute(m.LadderMember.__table__.insert(), data["members"])
    for t in ("ladder_groups", "ladder_members"):
        s.execute(text(f"select setval(pg_get_serial_sequence('{t}','id'), (select max(id) from {t}))"))
    print("restored", len(data["groups"]), "groups", len(data["members"]), "members")


def replace(s, new, old, others, batch):
    expected, (keep, forms) = old_groups(old), keepers(new, old, others)
    rows = {(g.pos, g.ssid): g for g in s.execute(select(m.LadderGroup).where(m.LadderGroup.language == "en")).scalars() if g.ssid}
    heads = {e["word"] for e in old}
    st = Counter()
    for k, want in expected.items():
        g = rows.get(k)
        if g is None:
            sys.exit(f"old group {k} is not in the database: nothing changed")
        mem = s.execute(select(m.LadderMember).where(m.LadderMember.group_id == g.id)).scalars().all()
        if {(x.word, x.pos) for x in mem} != want:
            sys.exit(f"old group {k} ({g.head_word}) has other members than the old file: nothing changed")
        words = keep.get(k, set()) & {x.word for x in mem}
        rest = [x for x in mem if x.word not in heads]
        if words and len(rest) > 1:
            for x in mem:
                if x.word in heads:
                    s.delete(x)
            g.head_word = sorted(words)[0]
            st["old groups kept for other words"] += 1
            print(f"  kept {g.zh} for {sorted(words)}: {[x.word for x in rest]}")
        else:
            if words:
                print(f"  not kept (no other word left) {g.zh}: {sorted(words)}")
            s.execute(delete(m.LadderMember).where(m.LadderMember.group_id == g.id))
            s.delete(g)
            st["old groups deleted"] += 1
    s.flush()
    print("  inflected forms not kept:", forms)
    for e in new:
        word, pos = e["word"], iw.norm_pos(e["pos"])
        for n, sn in enumerate(e["senses"], 1):
            g = m.LadderGroup(language="en", pos=pos, zh=sn["zh"], gloss_en="", head_word=word, batch=batch,
                              ssid=f"v10-{word}-{pos}-{n}")
            s.add(g)
            s.flush()
            st["groups added"] += 1
            ws = [{"w": word, "pos": pos, "level": e["level"], "zh": ""}] + sn["members"]
            for rel, part in (("synonym", ws), ("related", sn["related"])):
                for i, x in enumerate(sorted(part, key=lambda x: LEVELS.index(x["level"]))):
                    s.add(m.LadderMember(group_id=g.id, word=x["w"], pos=iw.norm_pos(x["pos"]), cefr=x["level"], zh=x["zh"],
                                         zh_ai=True, added_by="opus", ordinal=i, rel=rel))
                    st["head words" if x["w"] == word and not x["zh"] else rel] += 1
    s.flush()
    return st


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("new", nargs="?")
    ap.add_argument("--old")
    ap.add_argument("--others", nargs="*", default=[])
    ap.add_argument("--batch", default="owner 12/01 第1-100字 V10")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--restore")
    a = ap.parse_args()
    wl.ts()
    with db.SessionLocal() as s:
        if a.restore:
            restore(s, a.restore)
            s.commit()
            return
        new, old, others = load(a.new), load(a.old), [e for f in a.others for e in load(f)]
        if {e["word"] for e in new} != {e["word"] for e in old}:
            sys.exit("NEW and OLD do not cover the same words")
        names = {e["word"] for e in old}
        outside = select(m.LadderGroup.id, m.LadderMember.word, m.LadderMember.pos, m.LadderMember.zh, m.LadderMember.cefr).join(
            m.LadderMember, m.LadderMember.group_id == m.LadderGroup.id).where(m.LadderGroup.head_word.in_(
                {e["word"] for e in others} - names)).order_by(m.LadderGroup.id, m.LadderMember.id)
        before = s.execute(outside).all()
        if not a.dry_run:
            backup(s)
        st = replace(s, new, old, others, a.batch)
        after = s.execute(outside).all()
        if [x for x in after if x[0] in {b[0] for b in before}] != before:
            s.rollback()
            sys.exit("groups of the other words changed: rolled back")
        print("groups of the other words unchanged:", len({x[0] for x in before}))
        print("total now", s.scalar(select(func.count()).select_from(m.LadderGroup)), "groups",
              s.scalar(select(func.count()).select_from(m.LadderMember)), "members")
        s.rollback() if a.dry_run else s.commit()
    print(("dry-run " if a.dry_run else "committed ") + json.dumps(st))


if __name__ == "__main__":
    main()
