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
for g in json.load(open(A / 'delivery' / 'guid_animation.json', encoding='utf-8')):
    w = g['lemma'].split('_')[0]
    name = g['media'].replace('_q.webp', '_q2.webp')
    shutil.copy(A / 'delivery' / 'media' / g['media'], DD / 'media' / name)
    ga.append({'guid': g['guid'], 'lemma': w, 'Animation': f'<img src="{name}"><span class="aib">AI</span>', 'media': name,
               'replaces': OLD[w], 'seed': g['seed'], 'storyboard': g['lemma'], 'set': 'redo1734', 'kind': 'animation',
               'by': 'claude judge (#1734)', 'why': WHY[w]})
    gif = Image.open(A / 'clip' / f"{g['lemma']}_{g['seed']}.gif")
    fr = []
    for i in range(6):
        gif.seek(round(i * (gif.n_frames - 1) / 5)); fr.append(gif.convert('RGB').resize((256, 192), Image.LANCZOS))
    rows.append((w, fr))
sh = Image.new('RGB', (6 * 260 + 8, 46 + len(rows) * 232), 'white')
dr = ImageDraw.Draw(sh)
dr.text((8, 6), f'重做 boire、ouvrir（#1734）  可用 {len(ga)} / 2', fill='black', font=SB._zh(24))
for r, (w, fr) in enumerate(rows):
    for i, im in enumerate(fr):
        sh.paste(im, (8 + i * 260, 46 + r * 232))
    dr.text((8, 46 + r * 232 + 194), f'{w}   可用   {WHY[w]}', fill=(0, 120, 0), font=SB._zh(20))
sh.save(DD / 'review_sheet.jpg', quality=88)
wr = lambda p, o: json.dump(o, open(DD / p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
wr('guid_animation.json', ga); wr('failed.json', {}); wr('clear.json', [])
wr('stats.json', {'card': 1734, 'set': 'redo1734', 'words': 2, 'usable': len(ga), 'storyboards_tried': {'boire': 3, 'ouvrir': 3},
                  'clips_rendered': 9})
for g in ga:
    im = Image.open(DD / 'media' / g['media'])
    print(g['lemma'], g['media'], 'replaces', g['replaces'], im.size, getattr(im, 'n_frames', 1))
