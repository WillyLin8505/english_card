"""Card #1734 (owner 12/28): delivery for the redone boire / ouvrir animations -> out2/redo1734/delivery/
Media get the suffix _q2.webp so phones reload them; `replaces` is the file the deck uses now."""
import json, shutil
from pathlib import Path
from PIL import Image, ImageDraw
import static_batch as SB
HERE = Path(__file__).resolve().parent
A = HERE / 'out2' / 'ltx1734_paw_chibi'
DD = HERE / 'out2' / 'redo1734' / 'delivery'
OLD = {'boire': 'frtop_anim_6a3aec982109_q.webp', 'ouvrir': 'frtop_anim_a52ede37569b_paw.webp'}
WHY = {'boire': '雙手捧杯舉到嘴邊喝，全程沒有水在空中，杯子顏色不變', 'ouvrir': '禮物盒從關著到掀開盒蓋並保持開著；掀開後蓋上的蝴蝶結不見'}
if DD.exists():
    shutil.rmtree(DD)
(DD / 'media').mkdir(parents=True)
ga, rows = [], []
LAB = json.load(open(A / 'labels.json', encoding='utf-8')) if (A / 'labels.json').exists() else {}
FIN = {'boire': 'boire_b', 'ouvrir': 'ouvrir_a', 'boire_b': 'boire_b', 'ouvrir_a': 'ouvrir_a'}  # lemma or storyboard key -> key
for g in json.load(open(A / 'delivery' / 'guid_animation.json', encoding='utf-8')):
    key = FIN[g['lemma']]
    w = key.split('_')[0]
    lb = LAB.get(key)
    assert lb == w, f'{key}: label burned into the clip is {lb!r}, lemma is {w!r} - encode again (ltx100._encode)'
    name = g['media'].replace('_q.webp', '_q2.webp')
    shutil.copy(A / 'final' / f'{key}.webp', DD / 'media' / name)
    ga.append({'guid': g['guid'], 'lemma': w, 'Animation': f'<img src="{name}"><span class="aib">AI</span>', 'media': name,
               'replaces': OLD[w], 'seed': g['seed'], 'label': lb, 'storyboard': key, 'set': 'redo1734', 'kind': 'animation',
               'by': 'claude judge (#1734)', 'why': WHY[w]})
    gif = Image.open(DD / 'media' / name)  # the delivered file itself, so the sheet shows the burned-in label
    fr = []
    for i in range(6):
        gif.seek(round(i * (gif.n_frames - 1) / 5)); fr.append(gif.convert('RGB').resize((320, 240), Image.LANCZOS))
    rows.append((w, fr))
sh = Image.new('RGB', (6 * 324 + 8, 46 + len(rows) * 280), 'white')
dr = ImageDraw.Draw(sh)
dr.text((8, 6), f'重做 boire、ouvrir（#1734）  可用 {len(ga)} / 2', fill='black', font=SB._zh(24))
for r, (w, fr) in enumerate(rows):
    for i, im in enumerate(fr):
        sh.paste(im, (8 + i * 324, 46 + r * 280))
    dr.text((8, 46 + r * 280 + 242), f'{w}   可用   {WHY[w]}', fill=(0, 120, 0), font=SB._zh(20))
sh.save(DD / 'review_sheet.jpg', quality=88)
wr = lambda p, o: json.dump(o, open(DD / p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
wr('guid_animation.json', ga); wr('failed.json', {}); wr('clear.json', [])
wr('stats.json', {'card': 1734, 'set': 'redo1734', 'words': 2, 'usable': len(ga), 'storyboards_tried': {'boire': 3, 'ouvrir': 3},
                  'clips_rendered': 9, 'labels': {g['lemma']: g['label'] for g in ga},
                  'reencoded': '12/28: label was the storyboard key (boire_b / ouvrir_a), encoded again from the same clips'})
for g in ga:
    im = Image.open(DD / 'media' / g['media'])
    print(g['lemma'], g['media'], 'replaces', g['replaces'], im.size, getattr(im, 'n_frames', 1))
