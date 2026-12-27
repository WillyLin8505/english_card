"""Card #1730: one delivery folder for the 7 new words (ranks 2001-2007): 2 animations from out2/ltx2001_paw_chibi/delivery
plus static pictures (static_batch set n1, and the start still of an animation that failed twice).
    python new2001_deliver.py   ->  out2/new2001/delivery/
"""
import json, shutil, sys
from pathlib import Path
from PIL import Image, ImageDraw
HERE = Path(__file__).resolve().parent
sys.argv = [sys.argv[0], 'n1']
import static_batch as SB
import abstract_deliver as AD
A = HERE / 'out2' / 'ltx2001_paw_chibi'
DD = HERE / 'out2' / 'new2001' / 'delivery'
rd = lambda p: json.load(open(p, encoding='utf-8'))
NOTES = {n['lemma']: n for n in rd(HERE.parent.parent / 'exports/new_words_2001/work/web_deliv/notes_2001_2007.json')}
V = {'arrondissement': (True, '地圖＋城市街道＋「1er」牌'), 'artistique': (True, '貝雷帽、畫架、顏料'),
     'bio': (True, '一籃新鮮蔬菜'),
     'apparition': (False, '畫三次都看不出字義：倉鼠變幽靈／披床單／只戴禮帽')}
if DD.exists():
    shutil.rmtree(DD)
(DD / 'media').mkdir(parents=True)
ga = rd(A / 'delivery' / 'guid_animation.json')
for g in ga:
    shutil.copy(A / 'delivery' / 'media' / g['media'], DD / 'media' / g['media'])
    g.update(kind='animation', by='claude judge (#1730)')
S = SB.Set('n1')
cells, failed, clear = [], {}, []
def add_static(w, im, way, why):
    name = AD.media_name(NOTES[w]['guid'], w)
    im.resize(SB.FINAL, Image.LANCZOS).save(DD / 'media' / name, quality=88)
    ga.append({'guid': NOTES[w]['guid'], 'lemma': w, 'Animation': f'<img src="{name}" width="240">{AD.AIB}', 'media': name,
               'replaces': None, 'kind': 'static', 'way': way, 'set': 'new2001', 'by': 'claude judge (#1730)', 'why': why})
for w, (ok, why) in V.items():
    im = SB.build(S, w)
    cells.append((w, [im], ok, why))
    if ok:
        add_static(w, im, S.rows[w]['class'], why)
    else:
        failed[w] = why
        clear.append({'guid': NOTES[w]['guid'], 'lemma': w, 'Animation': '', 'keep_existing': True, 'why': '靜態圖沒過：' + why})
# brancher: both clips failed (the plug vanished / broke apart), its start still shows the meaning -> static picture
im = Image.open(A / 'start' / 'brancher_s1.png').convert('RGB')
add_static('brancher', im, 'B', '動畫兩支都沒過（插頭消失／碎掉），改用起始圖：拿著插頭站在插座旁')
cells.append(('brancher', [im], True, '動畫兩支沒過，改靜態（起始圖）'))
def frames(w, seed):
    g = Image.open(A / 'clip' / f'{w}_{seed}.gif')
    out = []
    for i in range(6):
        g.seek(round(i * (g.n_frames - 1) / 5)); out.append(g.convert('RGB'))
    return out
for g in ga:
    if g['kind'] == 'animation':
        cells.insert(0, (g['lemma'], frames(g['lemma'], g['seed']), True, '動畫（6 格）'))
cw, ch = 256, 192
sh = Image.new('RGB', (6 * (cw + 4) + 8, 46 + len(cells) * (ch + 40)), 'white')
dr = ImageDraw.Draw(sh)
dr.text((8, 6), f'新字 2001–2007（#1730）  可用 {len(ga)} / 7（動畫 2、靜態 {len(ga) - 2}）', fill='black', font=SB._zh(24))
for r, (w, ims, ok, why) in enumerate(cells):
    y = 46 + r * (ch + 40)
    for i, im in enumerate(ims):
        sh.paste(im.resize((cw, ch), Image.LANCZOS), (8 + i * (cw + 4), y))
    dr.text((8, y + ch + 2), f'{w}   {"可用" if ok else "不行"}   {why}', fill=(0, 120, 0) if ok else (200, 0, 0), font=SB._zh(20))
sh.save(DD / 'review_sheet.jpg', quality=88)
wr = lambda p, o: json.dump(o, open(DD / p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
ga.sort(key=lambda g: int(NOTES[g['lemma']]['fields']['Rank']))
wr('guid_animation.json', ga); wr('failed.json', failed); wr('clear.json', clear)
wr('stats.json', {'card': 1730, 'set': 'new2001', 'words': 7, 'usable': len(ga), 'animations': 2, 'static': len(ga) - 2,
                  'dropped': len(failed), 'anim_failed_to_static': ['brancher'], 'final_size_static': list(SB.FINAL)})
print(len(ga), list(failed), sorted(p.name for p in (DD / 'media').iterdir()))
