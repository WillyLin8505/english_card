"""Owner 12/9 #1663 「重劃並且併入到流程」: the deck step that puts the passed word animations on the cards.

    python lexicon/tools/deck/add_anim.py IN.apkg OUT.apkg [--field Animation]

Runs on any built .apkg (legacy schema 11, as build_v7.py / build_deck.py write): for every note whose sort field (the lemma)
has an animation in comfy_trial/anim_registry.py (35B passed or Claude passed, not abstract), it puts
<img src="frtop_anim_<hash>.webp"> + an AI badge in the animation field and adds the WebP to the media.
- Note GUIDs, ids and every other field stay as they were, so the owner's import by GUID updates notes in place.
- If the note type has no animation field it is appended at the END (existing field order kept) and the back template
  shows it right under the answer line: {{#Animation}}<div class="anim">{{Animation}}</div>{{/Animation}}.
  That changes the note type's fields once: Anki asks to update the note type on the first import.
- Words without a passed animation get an empty field, which the template hides.
"""
import hashlib, json, os, shutil, sqlite3, sys, tempfile, zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'comfy_trial'))
import anim_registry  # noqa: E402

BLOCK = '{{#%s}}<div class="anim">{{%s}}</div>{{/%s}}'
CSS = ('\n.anim{text-align:center;margin:8px 0}.anim img{width:240px;max-width:100%;border-radius:10px}'
       '.anim .aib{vertical-align:top}')
AIB = '<span class="aib">AI</span>'


def media_name(lemma):
    return 'frtop_anim_%s.webp' % hashlib.sha1(lemma.encode('utf-8')).hexdigest()[:12]


def add(src, dst, field='Animation'):
    pick = anim_registry.pick()
    tmp = Path(tempfile.mkdtemp(prefix='add_anim_'))
    try:
        with zipfile.ZipFile(src) as z:
            z.extractall(tmp)
        mm = json.loads((tmp / 'media').read_text(encoding='utf-8'))
        con = sqlite3.connect(tmp / 'collection.anki2')
        models = json.loads(con.execute('select models from col').fetchone()[0])
        idx = {}
        for mid, m in models.items():
            names = [f['name'] for f in m['flds']]
            if field not in names:
                m['flds'].append({'name': field, 'ord': len(names), 'sticky': False, 'rtl': False, 'font': 'Arial',
                                  'size': 20, 'media': []})
                for t in m['tmpls']:
                    a = t['afmt']
                    blk = BLOCK % (field, field, field)
                    t['afmt'] = a.replace('<hr id=answer>', '<hr id=answer>' + blk, 1) if '<hr id=answer>' in a else blk + a
                m['css'] += CSS
                names.append(field)
            idx[int(mid)] = names.index(field), len(names)
        con.execute('update col set models=?', (json.dumps(models),))
        used, n_with = set(), 0
        for nid, mid, flds, sfld in con.execute('select id, mid, flds, sfld from notes').fetchall():
            if mid not in idx:
                continue
            i, n = idx[mid]
            f = flds.split('\x1f')
            f += [''] * (n - len(f))
            lemma = str(sfld).strip()
            p = pick.get(lemma)
            if p:
                name = media_name(lemma)
                f[i] = '<img src="%s">%s' % (name, AIB)
                used.add((name, p['webp']))
                n_with += 1
            else:
                f[i] = ''
            con.execute('update notes set flds=? where id=?', ('\x1f'.join(f), nid))
        con.commit(); con.close()
        have = set(mm.values())
        k = max([int(x) for x in mm] + [-1]) + 1
        for name, path in sorted(used):
            if name in have:
                continue
            shutil.copy(path, tmp / str(k))
            mm[str(k)] = name
            k += 1
        (tmp / 'media').write_text(json.dumps(mm), encoding='utf-8')
        out = Path(dst)
        part = out.with_suffix('.part')
        with zipfile.ZipFile(part, 'w', zipfile.ZIP_DEFLATED) as z:
            z.write(tmp / 'collection.anki2', 'collection.anki2')
            for key in mm:
                z.write(tmp / key, key, compress_type=zipfile.ZIP_STORED)
            z.writestr('media', json.dumps(mm))
        os.replace(part, out)
        print('add_anim:', n_with, 'notes with an animation,', len(used), 'webp files,',
              round(out.stat().st_size / 1e6, 1), 'MB ->', out)
        return n_with
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    fld = a[a.index('--field') + 1] if '--field' in a else 'Animation'
    add(a[0], a[1], fld)
