"""Standard delivery folder for static pictures of abstract words (cards #1713 / #1717), same layout as the animation
batches so import_batch.py takes it: media/, guid_animation.json, failed.json, clear.json, stats.json.

Media names end in _s.webp (static) so they never collide with frtop_anim_*_q.webp. The img carries width="240" so a
480x360 still shows as wide as a 240x180 animation whatever the card CSS says (width:240px or max-width:260px).
"""
import hashlib, json, shutil
from pathlib import Path
HERE = Path(__file__).resolve().parent
AIB = '<span class="aib">AI</span>'
DUMP = HERE / 'out2' / 'abstract_plan' / 'notes_dump.json'


def notes():
    return {n['word']: n for n in json.load(open(DUMP, encoding='utf-8'))['notes']}


def media_name(guid, lemma):
    key = guid[3:] if guid.startswith('frt') else hashlib.sha1(lemma.encode('utf-8')).hexdigest()[:12]
    return f'frtop_anim_{key}_s.webp'


def deliver(dd, items, dropped, set_name, stats, card=1717):
    """items: [{word, src (Path), way}] usable pictures; dropped: {word: why}."""
    dd = Path(dd)
    (dd / 'media').mkdir(parents=True, exist_ok=True)
    N, ga, clear = notes(), [], []
    for it in items:
        n = N[it['word']]
        name = media_name(n['guid'], it['word'])
        shutil.copy(it['src'], dd / 'media' / name)
        ga.append({'guid': n['guid'], 'lemma': it['word'], 'Animation': f'<img src="{name}" width="240">{AIB}',
                   'media': name, 'replaces': n['media'] if n['media'] and n['media'] != name else None,
                   'kind': 'static', 'way': it['way'], 'set': set_name, 'by': f'claude judge (#{card})'})
    for w, why in dropped.items():
        clear.append({'guid': N[w]['guid'], 'lemma': w, 'Animation': '', 'keep_existing': True, 'why': '靜態圖沒過：' + why})
    wr = lambda p, o: json.dump(o, open(dd / p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    wr('guid_animation.json', ga); wr('failed.json', dropped); wr('clear.json', clear)
    stats = dict(stats, set=set_name, kind='static', usable=len(ga), dropped=len(dropped),
                 usable_rate=round(len(ga) / max(len(ga) + len(dropped), 1), 3))
    wr('stats.json', stats)
    return ga


if __name__ == '__main__':  # the 13 pictures of the #1713 trial (A 6 + B 7; C not delivered, owner 12/25)
    import abstract20 as A
    O = HERE / 'out2' / 'abstract20'
    V = json.load(open(O / 'verdicts.json', encoding='utf-8'))
    items = [{'word': w, 'src': O / f"abs_{d['panel']}_a.webp", 'way': d['way']}
             for w, d in A.WORDS.items() if d['way'] in 'AB' and V[w]['ok']]
    dropped = {w: V[w]['why'] for w, d in A.WORDS.items() if d['way'] in 'AB' and not V[w]['ok']}
    st = json.load(open(O / 'stats.json', encoding='utf-8'))
    ga = deliver(O / 'delivery', items, dropped, 'abstract20', {'card': 1713, 'trial_stats': st}, card=1713)
    shutil.copy(O / 'review_sheet.jpg', O / 'delivery' / 'review_sheet.jpg')
    print(len(ga), [(g['lemma'], g['replaces']) for g in ga if g['replaces']])
