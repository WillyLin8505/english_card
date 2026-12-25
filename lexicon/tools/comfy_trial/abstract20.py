"""Card #1713 (Manager 12/25, owner asked how abstract words could be shown): 20 abstract words as STILL pictures, three ways.
  A overlay  - SDXL draws only the hamster and the scene, numbers / symbols are pasted on with PIL (never drawn by the model)
  B scene    - one scene that says the word (two characters allowed, no action needed)
  C contrast - two panels side by side, one is / one is not, the right one highlighted
Trial only, nothing goes to Anki.

    python abstract20.py draw       # every panel whose current try has no still yet (ONE ComfyUI session, GPU paced by pipeline.run)
    python abstract20.py sheet      # raw_sheet_NN.jpg of the current tries, for judging
    python abstract20.py retry k1 k2  # next seed for these panels (max 2 redraws)
    python abstract20.py compose    # finished pictures + review_sheet.jpg + stats.json from verdicts.json
Output: out2/abstract20/ (work/ = raw stills).
"""
import json, sys, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out2' / 'abstract20'
WORK = OUT / 'work'
SET = 'abs20'
W, H = 832, 624
FINAL = (480, 360)  # animations are 240x180 (4:3); numbers need the double size to stay readable

# panel key -> (shot, place, pose, scene)
P = {
    'vingt': ('close', 'right', 'sit', 'a hamster sitting next to (a big heap of many hazelnuts:1.3) on a wooden table'),
    'cent': ('side', 'right', 'sit', 'a hamster next to (a big glass jar full of gold coins:1.4) on a table'),
    'mille': ('behind', 'low_left', 'sit', 'a hamster looking at (a huge field of countless sunflowers stretching to the horizon:1.3)'),
    'quatre': ('close', 'right', 'sit', 'one hamster next to (four red apples in a neat row, 4 apples:1.4) on an empty table, plain background, solo'),
    'dix': ('close', 'left', 'sit', 'a hamster next to (an open egg carton with ten white eggs:1.4) on a table'),
    'kilometre': ('behind', 'low_left', 'sit', 'a hamster sitting at the side of (a long straight country road stretching far to the horizon:1.4)'),
    'pourquoi': ('close', 'right', 'sit', 'a puzzled hamster (tilting its head, one eyebrow raised, confused look:1.3) looking at (a strange closed wooden box:1.2)'),
    'confiance': ('close', 'center', 'sit', '(a human hand holding a small hamster, the hamster sits on the open palm of the hand:1.5), plain background'),
    'danger': ('behind', 'low_left', 'stand', 'a hamster stopping at the edge of (a broken wooden bridge over a deep canyon:1.4), (yellow and black warning tape across the path:1.3)'),
    'honte': ('close', 'right', 'sit', 'an embarrassed hamster (looking down at the floor, bright red blushing cheeks, drooping ears:1.4) next to (a spilled glass of milk:1.3)'),
    'gratuit': ('side', 'right', 'sit', 'a hamster next to (a market stall basket full of red apples:1.3)'),
    'aider': ('side', 'center', 'stand', '(two hamsters lifting one big wooden crate together, one hamster on each side of the crate:1.4)'),
    'paix': ('side', 'center', 'sit', '(a golden hamster and a tiny grey kitten of the same size sitting side by side, touching:1.4), in a sunny meadow, both fully visible'),
    'probleme': ('side', 'right', 'sit', 'a sad worried hamster looking down at (an overturned glass with a big puddle of spilled milk on the floor:1.4)'),
    'solution': ('close', 'left', 'sit', 'a happy hamster with (a glowing yellow light bulb above its head:1.4), (a finished jigsaw puzzle:1.2) in front of it'),
    'chance': ('close', 'right', 'sit', 'a happy hamster holding (a big green four-leaf clover:1.4) in its small rounded paws, a golden horseshoe beside it'),
    'c_true': ('close', 'center', 'sit', 'a happy smiling hamster, (a big empty green chalkboard behind it:1.2)'),
    'c_false': ('close', 'center', 'sit', 'a frowning hamster with a doubtful unhappy look, (a big empty green chalkboard behind it:1.2)'),
    'c_early': ('close', 'center', 'sit', 'a sleepy hamster next to (a big red alarm clock:1.3), (sunrise at dawn through the window, orange morning sky:1.3)'),
    'c_late': ('close', 'center', 'sit', 'a hamster next to a desk lamp at night, (dark night sky with a moon and stars through the window:1.4)'),
    'c_need': ('close', 'center', 'sit', 'a hamster sitting on a plain wooden table next to (a slice of bread and a glass of water:1.4)'),
    'c_extra': ('close', 'center', 'sit', 'a hamster next to (a golden crown and a pile of shiny jewels:1.4)'),
}
# word -> how it is put together
WORDS = {
    'vingt': dict(way='A', panel='vingt', badge='20'), 'cent': dict(way='A', panel='cent', badge='100'),
    'mille': dict(way='A', panel='mille', badge='1000'), 'quatre': dict(way='A', panel='quatre', badge='4'),
    'dix': dict(way='A', panel='dix', badge='10'), 'kilomètre': dict(way='A', panel='kilometre', badge='1 km', sign=True),
    'pourquoi': dict(way='A', panel='pourquoi', badge='?'),
    'confiance': dict(way='B', panel='confiance'), 'danger': dict(way='B', panel='danger'), 'honte': dict(way='B', panel='honte'),
    'gratuit': dict(way='B', panel='gratuit', badge='0 €'), 'aider': dict(way='B', panel='aider'), 'paix': dict(way='B', panel='paix'),
    'problème': dict(way='B', panel='probleme'), 'solution': dict(way='B', panel='solution'), 'chance': dict(way='B', panel='chance'),
    'vrai': dict(way='C', pair=('c_true', 'c_false'), caps=('2 + 2 = 4', '2 + 2 = 5'), hi=0),
    'faux': dict(way='C', pair=('c_true', 'c_false'), caps=('2 + 2 = 4', '2 + 2 = 5'), hi=1),
    'tôt': dict(way='C', pair=('c_early', 'c_late'), caps=('6:00', '23:00'), hi=0, marks=False),
    'essentiel': dict(way='C', pair=('c_need', 'c_extra'), caps=('', ''), hi=0),
}


def _rd(p, d):
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else d


def _wr(p, o):
    p.write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding='utf-8')


def scenes():
    C = json.loads((HERE / 'mascots' / 'hamster.json').read_text(encoding='utf-8'))['composition']
    out = {k: {'pos': 'noun', 'scene': f"{C['shot'][s]}, {C['place'][pl]}, {sc}", 'action': 'The hamster stays still.',
               'check': sc, 'shot': s, 'place': pl, 'pose': po} for k, (s, pl, po, sc) in P.items()}
    _wr(HERE / f'scenes{SET}.json', out)


def tries():
    return _rd(OUT / 'tries.json', {k: 0 for k in P})


def still(k, t=None):
    return WORK / f'{k}_s{tries().get(k, 0) if t is None else t}.png'


def draw():
    scenes()
    sys.argv = [sys.argv[0], 'x', '--set', SET, '--paw', '--style', 'chibi', '--noshrink']
    import ltx100 as L
    T, times = tries(), _rd(OUT / 'times.json', {})
    need = [k for k in P if not still(k, T.get(k, 0)).exists()]

    def work():
        for k in need:
            t = T.get(k, 0)
            src, sec = L.run(L.still_for(k, 301 + t), 'images')
            L.save_still(k, src, still(k, t))
            times[f'{k}_s{t}'] = sec
            _wr(OUT / 'times.json', times)
            L.p.n.log('abstract20 still', k, t, sec, 's')
    if need:
        L.p.with_comfy(work)
    print('drawn', len(need))


def _font(size, bold=True):
    for f in (('arialbd.ttf' if bold else 'arial.ttf'), 'segoeui.ttf'):
        try:
            return ImageFont.truetype('C:/Windows/Fonts/' + f, size)
        except Exception:
            pass
    return ImageFont.load_default()


def _zh(size):
    try:
        return ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', size)
    except Exception:
        return ImageFont.load_default()


def badge(im, text, side, sign=False):
    """White rounded plate with the number / symbol, in the top corner away from the hamster."""
    dr = ImageDraw.Draw(im)
    f = _font(150 if len(text) <= 2 else 120 if len(text) <= 4 else 100)
    x0, y0, x1, y1 = dr.textbbox((0, 0), text, font=f)
    tw, th, pad = x1 - x0, y1 - y0, 26
    bw, bh = tw + 2 * pad, th + 2 * pad
    bx = 28 if side == 'left' else im.width - bw - 28
    by = 28
    if sign:  # road sign: post under the plate
        dr.rectangle((bx + bw // 2 - 8, by + bh, bx + bw // 2 + 8, by + bh + 190), fill=(120, 120, 120))
    dr.rounded_rectangle((bx, by, bx + bw, by + bh), 26, fill='white', outline=(30, 30, 30), width=7)
    dr.text((bx + pad - x0, by + pad - y0), text, font=f, fill=(20, 20, 20))
    return im


def mark(dr, cx, cy, r, ok):
    """Tick or cross drawn with lines (fonts on this PC miss the glyphs)."""
    col = (30, 160, 60) if ok else (215, 40, 40)
    dr.ellipse((cx - r, cy - r, cx + r, cy + r), fill='white', outline=col, width=6)
    s = r * 0.5
    if ok:
        dr.line([(cx - s, cy), (cx - s * 0.25, cy + s * 0.7), (cx + s, cy - s * 0.7)], fill=col, width=12, joint='curve')
    else:
        dr.line([(cx - s, cy - s), (cx + s, cy + s)], fill=col, width=12)
        dr.line([(cx - s, cy + s), (cx + s, cy - s)], fill=col, width=12)


def contrast(v):
    """Two half panels; the panel that IS the word keeps its colours and gets a thick border, the other is faded."""
    im = Image.new('RGB', (W, H), 'white')
    dr = ImageDraw.Draw(im)
    for i, k in enumerate(v['pair']):
        pn = Image.open(still(k)).convert('RGB').crop((208, 0, 624, H))
        if i != v['hi']:
            pn = ImageEnhance.Color(pn).enhance(0.25)
            pn = Image.blend(pn, Image.new('RGB', pn.size, 'white'), 0.35)
        im.paste(pn, (i * 416, 0))
        cap = v['caps'][i]
        if cap:
            f = _font(64)
            x0, y0, x1, y1 = dr.textbbox((0, 0), cap, font=f)
            bw = x1 - x0 + 36
            bx = i * 416 + (416 - bw) // 2
            dr.rounded_rectangle((bx, 16, bx + bw, 16 + y1 - y0 + 34), 16, fill='white', outline=(30, 30, 30), width=5)
            dr.text((bx + 18 - x0, 33 - y0), cap, font=f, fill=(20, 20, 20))
        if v.get('marks', True):
            mark(dr, i * 416 + 416 - 70, H - 70, 50, i == 0)
    dr.line([(416, 0), (416, H)], fill='white', width=10)
    x = v['hi'] * 416
    dr.rectangle((x + 4, 4, x + 412, H - 5), outline=(30, 160, 60) if v['hi'] == 0 else (215, 40, 40), width=10)
    return im


def build(word):
    v = WORDS[word]
    if v['way'] == 'C':
        return contrast(v)
    im = Image.open(still(v['panel'])).convert('RGB')
    if v.get('badge'):
        side = 'left' if P[v['panel']][1] in ('right', 'far_right') else 'right'
        im = badge(im, v['badge'], side, v.get('sign', False))
    return im


def sheet():
    ks, T = list(P), tries()
    for n in range(0, len(ks), 12):
        im = Image.new('RGB', (4 * 392, 3 * 330), 'white')
        dr = ImageDraw.Draw(im)
        for i, k in enumerate(ks[n:n + 12]):
            x, y = 4 + (i % 4) * 392, 4 + (i // 4) * 330
            if still(k).exists():
                im.paste(Image.open(still(k)).convert('RGB').resize((384, 288)), (x, y))
            dr.text((x, y + 290), f'{k}  (try {T.get(k, 0) + 1})', fill='black', font=_font(22, False))
        im.save(OUT / f'raw_sheet_{n // 12 + 1:02d}.jpg', quality=85)
    print('sheets written')


def compose():
    V = _rd(OUT / 'verdicts.json', {})  # word -> {ok, why, dropped?}
    T, times = tries(), _rd(OUT / 'times.json', {})
    cells = []
    for word, v in WORDS.items():
        ver = V.get(word, {})
        name = None
        im = build(word)
        if ver.get('ok'):
            name = f"abs_{v.get('panel') or '_'.join(v['pair'])}_{'hi%d' % v['hi'] if v['way'] == 'C' else 'a'}.webp"
            im.resize(FINAL, Image.LANCZOS).save(OUT / name, quality=88)
        cells.append((word, v, ver, im, name))
    cw, ch, tx = 400, 300, 96
    cols = 4
    rows = (len(cells) + cols - 1) // cols
    sh = Image.new('RGB', (cols * (cw + 10) + 10, rows * (ch + tx + 10) + 50), 'white')
    dr = ImageDraw.Draw(sh)
    dr.text((10, 8), '抽象字 20 個靜態圖試作（#1713）  A 疊字／符號 · B 情境圖 · C 對比圖', fill='black', font=_zh(24))
    WAY = {'A': 'A 疊字', 'B': 'B 情境', 'C': 'C 對比'}
    for i, (word, v, ver, im, name) in enumerate(cells):
        x, y = 10 + (i % cols) * (cw + 10), 50 + (i // cols) * (ch + tx + 10)
        sh.paste(im.resize((cw, ch), Image.LANCZOS), (x, y))
        ok = ver.get('ok')
        dr.text((x, y + ch + 2), f'{word}   {WAY[v["way"]]}', fill='black', font=_zh(24))
        dr.text((x + cw - 78, y + ch + 2), '可用' if ok else '不行', fill=(0, 140, 0) if ok else (200, 0, 0), font=_zh(24))
        why = ver.get('why', '')
        for j in range(0, min(len(why), 54), 18):
            dr.text((x, y + ch + 36 + (j // 18) * 20), why[j:j + 18], fill=(70, 70, 70), font=_zh(16))
    sh.save(OUT / 'review_sheet.jpg', quality=88)
    by = {}
    for word, v, ver, im, name in cells:
        b = by.setdefault(v['way'], {'words': 0, 'usable': 0, 'usable_words': [], 'dropped': {}})
        b['words'] += 1
        if ver.get('ok'):
            b['usable'] += 1
            b['usable_words'].append(word)
        else:
            b['dropped'][word] = ver.get('why', '')
    secs = list(times.values())
    stats = {'card': 1713, 'words': len(WORDS), 'usable': sum(b['usable'] for b in by.values()), 'by_way': by,
             'stills_drawn': len(secs), 'panels': len(P), 'redraws': sum(T.values()),
             'seconds_per_still': round(sum(secs) / max(len(secs), 1), 1),
             'seconds_per_finished_picture': round(sum(secs) / max(len(WORDS), 1), 1),
             'final_size': list(FINAL), 'files': {w: n for w, _, _, _, n in cells if n},
             'note': 'SDXL stills only (no LTX); numbers / symbols / ticks pasted with PIL; vrai and faux share two panels'}
    _wr(OUT / 'stats.json', stats)
    print(json.dumps({k: (b['usable'], b['words']) for k, b in by.items()}), stats['seconds_per_still'])


if __name__ == '__main__':
    WORK.mkdir(parents=True, exist_ok=True)
    cmd = sys.argv[1]
    if cmd == 'retry':
        T = tries()
        for k in sys.argv[2:]:
            T[k] = T.get(k, 0) + 1
            assert T[k] <= 2, f'{k}: already redrawn twice'
        _wr(OUT / 'tries.json', T)
    elif cmd == 'draw':
        draw()
    elif cmd == 'sheet':
        sheet()
    elif cmd == 'compose':
        compose()
