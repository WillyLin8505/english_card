"""#1663: add_anim keeps GUIDs and fields, appends the Animation field, adds the WebP only for passed words."""
import json, sqlite3, sys, zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools' / 'deck'))
import add_anim  # noqa: E402


def _apkg(path, words):
    col = path.parent / 'collection.anki2'
    c = sqlite3.connect(col)
    c.execute('create table col(id integer primary key, models text)')
    c.execute('create table notes(id integer primary key, guid text, mid integer, flds text, sfld text)')
    m = {'7': {'flds': [{'name': 'Word'}, {'name': 'Meaning'}],
               'tmpls': [{'afmt': '{{FrontSide}}<hr id=answer>{{Meaning}}'}], 'css': ''}}
    c.execute('insert into col values(1, ?)', (json.dumps(m),))
    for i, w in enumerate(words):
        c.execute('insert into notes values(?,?,?,?,?)', (i + 1, 'g' + w, 7, w + '\x1fm', w))
    c.commit(); c.close()
    with zipfile.ZipFile(path, 'w') as z:
        z.write(col, 'collection.anki2')
        z.writestr('media', '{}')


def test_add_anim(tmp_path, monkeypatch):
    webp = tmp_path / 'boire.webp'
    webp.write_bytes(b'RIFFxxxxWEBP')
    monkeypatch.setattr(add_anim.anim_registry, 'pick', lambda: {'boire': {'webp': str(webp), 'set': 't', 'why': '35b'}})
    src, dst = tmp_path / 'in.apkg', tmp_path / 'out.apkg'
    _apkg(src, ['boire', 'penser'])
    assert add_anim.add(src, dst) == 1
    with zipfile.ZipFile(dst) as z:
        mm = json.loads(z.read('media'))
        z.extract('collection.anki2', tmp_path / 'x')
    assert list(mm.values()) == [add_anim.media_name('boire')]
    c = sqlite3.connect(tmp_path / 'x' / 'collection.anki2')
    m = json.loads(c.execute('select models from col').fetchone()[0])['7']
    assert [f['name'] for f in m['flds']] == ['Word', 'Meaning', 'Animation']
    assert '{{#Animation}}' in m['tmpls'][0]['afmt']
    rows = dict(c.execute('select guid, flds from notes').fetchall())
    assert rows['gboire'].split('\x1f')[:2] == ['boire', 'm'] and 'frtop_anim_' in rows['gboire']
    assert rows['gpenser'].split('\x1f') == ['penser', 'm', '']
