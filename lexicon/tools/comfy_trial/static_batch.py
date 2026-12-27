"""Static pictures for abstract words in batches (card #1717, owner 12/25: A 疊字 + B 情境圖, no contrast pictures).

Words, class and storyboard come from abstract_plan.json (abstract_plan_src.py). One SDXL still per word (same chibi
hamster and recipe as the animations made before 12/23), numbers / symbols / signs pasted with PIL, never drawn by the model.

    python static_batch.py a1 draw        # stills of the current try that are missing (one ComfyUI session, GPU paced)
    python static_batch.py a1 sheet       # judge_NN.jpg (12 finished pictures each, badge already pasted)
    python static_batch.py a1 retry       # reads <out>/retry.txt: `word` or `word | new scene`, next seed (max 2 redraws)
    python static_batch.py a1 compose     # reads <out>/verdicts.json {word: {ok, why}} -> finals, review sheet, delivery/

Sets: a1 a2 (class A by rank, two halves), b1 b2 (class B). Output: out2/static_<set>/.
"""
import json, math, sys, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
W, H = 832, 624
FINAL = (480, 360)
COMPS = [('close', 'right', 'sit'), ('close', 'left', 'sit'), ('side', 'left', 'sit'), ('side', 'right', 'sit'),
         ('three_quarter', 'right', 'sit'), ('three_quarter', 'left', 'sit')]
FONTS = 'C:/Windows/Fonts/'


def _rd(p, d):
    return json.loads(Path(p).read_text(encoding='utf-8')) if Path(p).exists() else d


def _wr(p, o):
    Path(p).write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding='utf-8')


def load(name):
    extra = HERE / f'static_rows_{name}.json'  # later small sets (n1 = ranks 2001-2007, card #1730): rows in their own file
    if extra.exists():
        return {r['word']: r for r in _rd(extra, [])}
    words = _rd(HERE / 'abstract_plan.json', {})['words']
    if name == 'x1':  # the 11 words of the #1713 trial, redrawn in the old recipe (added after a1..b2 were split)
        return {r['word']: r for r in words if r.get('extra')}
    plan = [r for r in words if r['class'] == name[0].upper() and not r.get('extra')]
    half = (len(plan) + 1) // 2
    rows = plan[:half] if name[1] == '1' else plan[half:]
    return {r['word']: r for r in rows}


class Set:
    def __init__(self, name):
        self.name, self.set = name, 'st' + name
        self.out = HERE / 'out2' / f'static_{name}'
        self.work = self.out / 'work'
        self.work.mkdir(parents=True, exist_ok=True)
        self.rows = load(name)
        self.over = _rd(self.out / 'scene_override.json', {})
        self.tries = _rd(self.out / 'tries.json', {})

    def key(self, w):
        return self.rows[w]['guid'][3:] if self.rows[w]['guid'].startswith('frt') else 'x%04d' % self.rows[w]['rank']

    def comp(self, w):
        sc = self.scene(w)
        i = list(self.rows).index(w)
        if 'seen from behind' in sc:
            return ('behind', ('left', 'right')[i % 2], 'sit')
        return COMPS[i % len(COMPS)]

    def scene(self, w):
        sc = self.over.get(w) or self.rows[w]['storyboard']
        if sc.startswith('='):  # a storyboard whose still passed judging in an animation batch (video failed)
            st, ww = sc[1:].split('/')
            return 'RAW:' + _rd(HERE / f'scenes{st}.json', {})[ww]['scene']
        return sc

    def scenes(self):
        """Owner 12/25: back to the recipe from before 12/23 (the small chibi hamster of the first 1000 words): plain
        storyboards without shot / place / pose, no --noshrink, so ltx100 draws the old full-body still."""
        out = {}
        for w in self.rows:
            sc = self.scene(w)
            if sc.startswith('RAW:'):
                st, ww = self.rows[w]['storyboard'][1:].split('/')
                sc = _rd(HERE / f'scenes{st}.json', {})[ww]['check']
            out[self.key(w)] = {'pos': 'noun', 'scene': sc, 'action': 'The hamster stays still.', 'check': sc}
        _wr(HERE / f'scenes{self.set}.json', out)
        return out

    def still(self, w, t=None):
        return self.work / f'{self.key(w)}_s{self.tries.get(w, 0) if t is None else t}.png'

    def side(self, w):
        return ('left', 'right')[list(self.rows).index(w) % 2]


# ---------------------------------------------------------------- drawing

def draw(S):
    S.scenes()
    sys.argv = [sys.argv[0], 'x', '--set', S.set, '--paw', '--style', 'chibi']
    import ltx100 as L
    times = _rd(S.out / 'times.json', {})
    need = [w for w in S.rows if not S.still(w).exists()]

    def work():
        for w in need:
            t, k = S.tries.get(w, 0), S.key(w)
            src, sec = L.run(L.still_for(k, 301 + t), 'images')
            L.save_still(k, src, S.still(w, t))
            times[f'{k}_s{t}'] = sec
            _wr(S.out / 'times.json', times)
            L.p.n.log('static', S.name, k, t, sec, 's')
    if need:
        L.p.with_comfy(work)
    print('drawn', len(need))


# ---------------------------------------------------------------- badges

SYM = set('♪⚡☠☢✓✗↻⇄↩↗↘↕↑↓←→↔')  # only in Segoe UI Symbol (regular weight: drawn with a stroke to look bold)


def _font(size, text=''):
    if SYM & set(text):
        names = ('seguisym.ttf',)
    elif any(ord(c) > 0x2000 for c in text):
        names = ('segoeuib.ttf',)  # arrows, fractions, ≈ ≠ € − –
    else:
        names = ('arialbd.ttf', 'segoeuib.ttf')
    for f in names:
        try:
            return ImageFont.truetype(FONTS + f, size)
        except Exception:
            pass
    return ImageFont.load_default()


def _zh(size):
    try:
        return ImageFont.truetype(FONTS + 'msjh.ttc', size)
    except Exception:
        return ImageFont.load_default()


INK, RED, GREEN, BLUE = (20, 20, 20), (215, 40, 40), (30, 160, 60), (0, 85, 164)


def _plate(im, bw, bh, side, fill='white', outline=INK, r=26):
    dr = ImageDraw.Draw(im)
    bx = 28 if side == 'left' else im.width - bw - 28
    dr.rounded_rectangle((bx, 28, bx + bw, 28 + bh), r, fill=fill, outline=outline, width=7)
    return dr, bx, 28


def text_badge(im, text, side, fill='white', ink=INK, outline=INK):
    n = len(text)
    size = 150 if n <= 2 else 120 if n <= 4 else 100 if n <= 7 else 76 if n <= 10 else 54
    f = _font(size, text)
    sw = 3 if SYM & set(text) else 2 if any(ord(c) > 0x2000 for c in text) else 0
    d0 = ImageDraw.Draw(im)
    x0, y0, x1, y1 = d0.textbbox((0, 0), text, font=f, stroke_width=sw)
    pad = 26
    dr, bx, by = _plate(im, x1 - x0 + 2 * pad, y1 - y0 + 2 * pad, side, fill, outline)
    dr.text((bx + pad - x0, by + pad - y0), text, font=f, fill=ink, stroke_width=sw, stroke_fill=ink)


def strip_badge(im, labels, hi, side, cell=62):
    """Row of cells (week days / months); the highlighted ones are red."""
    n = len(labels)
    cols = n if n <= 7 else 6
    rows = math.ceil(n / cols)
    dr, bx, by = _plate(im, cols * cell + 24, rows * cell + 24, side)
    f = _font(34)
    for i, lab in enumerate(labels):
        x, y = bx + 12 + (i % cols) * cell, by + 12 + (i // cols) * cell
        on = hi == 'all' or i == hi
        dr.rounded_rectangle((x + 3, y + 3, x + cell - 3, y + cell - 3), 10, fill=RED if on else (235, 235, 235))
        tw = dr.textlength(lab, font=f)
        dr.text((x + (cell - tw) / 2, y + 12), lab, font=f, fill='white' if on else (90, 90, 90))


def cal_badge(im, side, day=None):
    """Calendar leaf with a day number, or a month grid when day is None."""
    bw, bh = 210, 230
    dr, bx, by = _plate(im, bw, bh, side)
    dr.rounded_rectangle((bx + 4, by + 4, bx + bw - 4, by + 60), 22, fill=RED)
    dr.rectangle((bx + 4, by + 40, bx + bw - 4, by + 60), fill=RED)
    for x in (bx + 55, bx + bw - 55):
        dr.ellipse((x - 9, by + 14, x + 9, by + 32), fill='white')
    if day:
        f = _font(130)
        tw = dr.textlength(day, font=f)
        dr.text((bx + (bw - tw) / 2, by + 72), day, font=f, fill=INK)
    else:
        for i in range(30):
            x, y = bx + 16 + (i % 7) * 26, by + 74 + (i // 7) * 30
            dr.rectangle((x, y, x + 20, y + 22), fill=(200, 200, 200))


def _star(dr, cx, cy, r, fill):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.4
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    dr.polygon(pts, fill=fill)


def flag_badge(im, code, side):
    fw, fh = 270, 180
    dr, bx, by = _plate(im, fw + 20, fh + 20, side, r=14)
    x, y = bx + 10, by + 10
    V = {'it': [(0, 146, 70), (255, 255, 255), (206, 43, 55)], 'be': [(0, 0, 0), (253, 218, 36), (239, 51, 64)]}
    Hs = {'de': [(0, 0, 0), (221, 0, 0), (255, 206, 0)], 'ru': [(255, 255, 255), (0, 57, 166), (213, 43, 30)],
          'rainbow': [(228, 3, 3), (255, 140, 0), (255, 237, 0), (0, 128, 38), (0, 77, 255), (117, 7, 135)]}
    if code in V:
        for i, c in enumerate(V[code]):
            dr.rectangle((x + i * fw // 3, y, x + (i + 1) * fw // 3, y + fh), fill=c)
    elif code in Hs:
        n = len(Hs[code])
        for i, c in enumerate(Hs[code]):
            dr.rectangle((x, y + i * fh // n, x + fw, y + (i + 1) * fh // n), fill=c)
    elif code == 'jp':
        dr.rectangle((x, y, x + fw, y + fh), fill='white')
        dr.ellipse((x + fw // 2 - 54, y + fh // 2 - 54, x + fw // 2 + 54, y + fh // 2 + 54), fill=(188, 0, 45))
    elif code == 'ch':
        dr.rectangle((x, y, x + fw, y + fh), fill=(218, 41, 28))
        cx, cy = x + fw // 2, y + fh // 2
        dr.rectangle((cx - 18, cy - 58, cx + 18, cy + 58), fill='white')
        dr.rectangle((cx - 58, cy - 18, cx + 58, cy + 18), fill='white')
    elif code == 'en':
        dr.rectangle((x, y, x + fw, y + fh), fill='white')
        cx, cy = x + fw // 2, y + fh // 2
        dr.rectangle((cx - 18, y, cx + 18, y + fh), fill=(206, 17, 36))
        dr.rectangle((x, cy - 18, x + fw, cy + 18), fill=(206, 17, 36))
    elif code == 'eu':
        dr.rectangle((x, y, x + fw, y + fh), fill=(0, 51, 153))
        for i in range(12):
            a = i * math.pi / 6
            _star(dr, x + fw / 2 + 60 * math.sin(a), y + fh / 2 - 60 * math.cos(a), 11, (255, 204, 0))
    dr.rectangle((x, y, x + fw, y + fh), outline=(60, 60, 60), width=2)


def shape_badge(im, kind, side, arg=None):
    s = 200
    if kind in ('stop', 'ban', 'limit', 'warn', 'park', 'hosp', 'info', 'pin', 'play', 'tick', 'cross', 'heart'):
        dr = ImageDraw.Draw(im)  # a sign on its own, no plate
        bx = 36 if side == 'left' else im.width - s - 36
        by = 30
        cx, cy, r = bx + s / 2, by + s / 2, s / 2
        if kind == 'stop':
            pts = [(cx + r * math.cos(math.pi / 8 + i * math.pi / 4), cy + r * math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(8)]
            dr.polygon(pts, fill=(200, 30, 30), outline='white')
            dr.line(pts + pts[:1], fill='white', width=8)
            f = _font(62)
            dr.text((cx - dr.textlength('STOP', font=f) / 2, cy - 36), 'STOP', font=f, fill='white')
        elif kind in ('ban', 'limit'):
            dr.ellipse((bx, by, bx + s, by + s), fill='white', outline=RED, width=24)
            if kind == 'ban':
                d = (r - 12) * math.cos(math.pi / 4)
                dr.line([(cx - d, cy - d), (cx + d, cy + d)], fill=RED, width=24)
            else:
                f = _font(96)
                dr.text((cx - dr.textlength(arg, font=f) / 2, cy - 56), arg, font=f, fill=INK)
        elif kind == 'warn':
            pts = [(cx, by + 6), (bx + s - 2, by + s - 14), (bx + 2, by + s - 14)]
            dr.polygon(pts, fill=(255, 205, 0))
            dr.line(pts + pts[:1], fill=INK, width=12, joint='curve')
            f = _font(120)
            dr.text((cx - dr.textlength('!', font=f) / 2, cy - 44), '!', font=f, fill=INK)
        elif kind in ('park', 'hosp'):
            dr.rounded_rectangle((bx, by, bx + s, by + s), 22, fill=BLUE, outline='white', width=8)
            f = _font(150)
            ch = 'P' if kind == 'park' else 'H'
            dr.text((cx - dr.textlength(ch, font=f) / 2, cy - 86), ch, font=f, fill='white')
        elif kind == 'info':
            dr.ellipse((bx, by, bx + s, by + s), fill=BLUE, outline='white', width=8)
            f = ImageFont.truetype(FONTS + 'timesbd.ttf', 150)
            dr.text((cx - dr.textlength('i', font=f) / 2, cy - 92), 'i', font=f, fill='white')
        elif kind == 'pin':
            dr.polygon([(cx - 56, cy - 20), (cx + 56, cy - 20), (cx, by + s)], fill=RED)
            dr.ellipse((cx - 68, by, cx + 68, by + 136), fill=RED)
            dr.ellipse((cx - 26, by + 42, cx + 26, by + 94), fill='white')
        elif kind == 'play':
            dr.ellipse((bx, by, bx + s, by + s), fill=(215, 40, 40), outline='white', width=8)
            dr.polygon([(cx - 34, cy - 54), (cx - 34, cy + 54), (cx + 60, cy)], fill='white')
        elif kind in ('tick', 'cross'):
            col = GREEN if kind == 'tick' else RED
            dr.ellipse((bx, by, bx + s, by + s), fill='white', outline=col, width=14)
            q = r * 0.5
            if kind == 'tick':
                dr.line([(cx - q, cy), (cx - q * 0.25, cy + q * 0.7), (cx + q, cy - q * 0.7)], fill=col, width=26, joint='curve')
            else:
                dr.line([(cx - q, cy - q), (cx + q, cy + q)], fill=col, width=26)
                dr.line([(cx - q, cy + q), (cx + q, cy - q)], fill=col, width=26)
        elif kind == 'heart':
            hr = s * 0.27
            dr.ellipse((cx - 2 * hr, by + 10, cx, by + 10 + 2 * hr), fill=RED)
            dr.ellipse((cx, by + 10, cx + 2 * hr, by + 10 + 2 * hr), fill=RED)
            dr.polygon([(cx - 2 * hr + 4, by + 10 + hr * 1.35), (cx + 2 * hr - 4, by + 10 + hr * 1.35), (cx, by + s - 14)], fill=RED)
        return
    bw, bh = (330, 110) if kind == 'stars' else (300, 120) if kind == 'exit' else (230, 200)
    fill = (0, 150, 70) if kind == 'exit' else 'white'
    dr, bx, by = _plate(im, bw, bh, side, fill=fill, outline='white' if kind == 'exit' else INK)
    if kind == 'stars':
        for i in range(5):
            _star(dr, bx + 45 + i * 60, by + 55, 30, (245, 180, 0))
    elif kind == 'exit':
        f = _font(64)
        dr.text((bx + (bw - dr.textlength('SORTIE', font=f)) / 2, by + 24), 'SORTIE', font=f, fill='white')
    elif kind == 'bars':
        for i, h in enumerate((60, 110, 85, 150)):
            dr.rectangle((bx + 28 + i * 46, by + 180 - h, bx + 62 + i * 46, by + 180), fill=[BLUE, RED, GREEN, (245, 180, 0)][i])
        dr.line([(bx + 20, by + 180), (bx + 212, by + 180)], fill=INK, width=5)
    elif kind == 'pie':
        box = (bx + 25, by + 10, bx + 205, by + 190)
        for a0, a1, c in ((-90, 60, BLUE), (60, 190, RED), (190, 270, (245, 180, 0))):
            dr.pieslice(box, a0, a1, fill=c, outline='white', width=4)
    elif kind == 'shapes':
        dr.ellipse((bx + 18, by + 22, bx + 98, by + 102), fill=RED)
        dr.rectangle((bx + 128, by + 22, bx + 208, by + 102), fill=BLUE)
        dr.polygon([(bx + 115, by + 112), (bx + 165, by + 186), (bx + 65, by + 186)], fill=(245, 180, 0))
    elif kind == 'angle':
        dr.line([(bx + 40, by + 30), (bx + 40, by + 168), (bx + 200, by + 168)], fill=INK, width=10, joint='curve')
        dr.rectangle((bx + 40, by + 132, bx + 76, by + 168), outline=RED, width=6)
        f = _font(54)
        dr.text((bx + 96, by + 70), '90°', font=f, fill=RED)
    elif kind == 'line':
        dr.line([(bx + 24, by + 100), (bx + 206, by + 100)], fill=INK, width=14)
    elif kind == 'dot':
        dr.ellipse((bx + 85, by + 70, bx + 145, by + 130), fill=INK)


REFS = ['avocat', 'sac', 'tableau', 'prince']  # start stills from before 12/23 (batch 1001): the style to match
WEEK = ['L', 'M', 'M', 'J', 'V', 'S', 'D']
MONTHS = ['J', 'F', 'M', 'A', 'M', 'J', 'J', 'A', 'S', 'O', 'N', 'D']


def badge(im, spec, side):
    if not spec:
        return im
    if not spec.startswith('@') or spec == '@':
        text_badge(im, spec, side)
        return im
    kind, _, arg = spec[1:].partition(':')
    if kind == 'week':
        strip_badge(im, WEEK, arg if arg == 'all' else int(arg), side)
    elif kind == 'months':
        strip_badge(im, MONTHS, int(arg), side)
    elif kind == 'grid':
        cal_badge(im, side)
    elif kind == 'cal':
        cal_badge(im, side, arg)
    elif kind == 'flag':
        flag_badge(im, arg, side)
    elif kind == 'hearts':
        shape_badge(im, 'heart', side)
    else:
        shape_badge(im, kind, side, arg)
    return im


def build(S, w):
    im = Image.open(S.still(w)).convert('RGB')
    return badge(im, S.rows[w]['overlay'], S.side(w))


# ---------------------------------------------------------------- sheets, retry, compose

def sheet(S, words=None):
    for old in S.out.glob('judge_*.jpg'):
        old.unlink()
    ws = [w for w in (words or S.rows) if S.still(w).exists()]
    for n in range(0, len(ws), 12):
        im = Image.new('RGB', (4 * 392, 3 * 330), 'white')
        dr = ImageDraw.Draw(im)
        for i, w in enumerate(ws[n:n + 12]):
            x, y = 4 + (i % 4) * 392, 4 + (i // 4) * 330
            im.paste(build(S, w).resize((384, 288), Image.LANCZOS), (x, y))
            dr.text((x, y + 290), f'{w}  (try {S.tries.get(w, 0) + 1})', fill='black', font=_font(22))
        im.save(S.out / f'judge_{n // 12 + 1:02d}.jpg', quality=85)
    print('sheets', math.ceil(len(ws) / 12), 'words', len(ws))


def retry(S):
    done = []
    for ln in (S.out / 'retry.txt').read_text(encoding='utf-8').splitlines():
        if not ln.strip():
            continue
        w, _, sc = [x.strip() for x in ln.partition(' | ')]
        assert w in S.rows, w
        S.tries[w] = S.tries.get(w, 0) + 1
        assert S.tries[w] <= 2, f'{w}: already redrawn twice'
        if sc:
            S.over[w] = sc
        done.append(w)
    _wr(S.out / 'tries.json', S.tries)
    _wr(S.out / 'scene_override.json', S.over)
    _wr(S.out / 'last_retry.json', done)
    (S.out / 'retry.txt').rename(S.out / f'retry_done_{int(time.time())}.txt')
    print('retry', len(done))


def compose(S):
    import abstract_deliver as AD
    V = _rd(S.out / 'verdicts.json', {})
    missing = [w for w in S.rows if w not in V]
    assert not missing, f'no verdict: {missing}'
    fin = S.out / 'finals'
    fin.mkdir(exist_ok=True)
    cells, items, dropped = [], [], {}
    for w, r in S.rows.items():
        im = build(S, w)
        if V[w]['ok']:
            p = fin / f'{S.key(w)}.webp'
            im.resize(FINAL, Image.LANCZOS).save(p, quality=88)
            items.append({'word': w, 'src': p, 'way': r['class']})
        else:
            dropped[w] = V[w].get('why', '')
        cells.append((w, im))
    times = _rd(S.out / 'times.json', {})
    secs = list(times.values())
    stats = {'card': 1717, 'class': 'A+B' if S.name == 'x1' else S.name[0].upper(), 'words': len(S.rows), 'stills_drawn': len(secs),
             'redraws': sum(S.tries.values()), 'first_try_ok': sum(1 for w in S.rows if V[w]['ok'] and not S.tries.get(w)),
             'seconds_per_still': round(sum(secs) / max(len(secs), 1), 1),
             'seconds_per_word': round(sum(secs) / max(len(S.rows), 1), 1), 'final_size': list(FINAL)}
    dd = S.out / 'delivery'
    ga = AD.deliver(dd, items, dropped, f'static_{S.name}', stats)
    cols, cw, ch, tx = 6, 320, 240, 74
    rows = math.ceil(len(cells) / cols)
    refs = [HERE / 'out2' / 'ltx1001_paw_chibi' / 'start' / f'{w}_0.png' for w in REFS]
    refs = [p for p in refs if p.exists()]
    top = 46 + (ch + 40 if refs else 0)  # owner 12/25: first row = start stills of animations already in the deck
    sh = Image.new('RGB', (cols * (cw + 8) + 8, rows * (ch + tx + 8) + top), 'white')
    dr = ImageDraw.Draw(sh)
    dr.text((8, 6), f'抽象字靜態圖 {S.name}（#1717）  {"A 疊字／符號" if S.name[0] == "a" else "B 情境圖"}   可用 {len(ga)} / {len(cells)}',
            fill='black', font=_zh(24))
    for i, p in enumerate(refs):
        sh.paste(Image.open(p).convert('RGB').resize((cw, ch), Image.LANCZOS), (8 + i * (cw + 8), 46))
    if refs:
        dr.text((8 + len(refs) * (cw + 8), 60), '← 對照：牌組裡現有動畫的起始圖', fill=(0, 90, 170), font=_zh(22))
        dr.text((8 + len(refs) * (cw + 8), 92), '（同一個模型、同一組倉鼠提示詞）', fill=(90, 90, 90), font=_zh(18))
    for i, (w, im) in enumerate(cells):
        x, y = 8 + (i % cols) * (cw + 8), top + (i // cols) * (ch + tx + 8)
        sh.paste(im.resize((cw, ch), Image.LANCZOS), (x, y))
        ok = V[w]['ok']
        dr.text((x, y + ch + 1), w, fill='black', font=_zh(22))
        dr.text((x + cw - 50, y + ch + 1), '可用' if ok else '不行', fill=(0, 140, 0) if ok else (200, 0, 0), font=_zh(22))
        why = V[w].get('why', '')
        for j in range(0, min(len(why), 42), 21):
            dr.text((x, y + ch + 30 + (j // 21) * 19), why[j:j + 21], fill=(70, 70, 70), font=_zh(15))
    sh.save(dd / 'review_sheet.jpg', quality=86)
    print(json.dumps({'set': S.name, 'usable': len(ga), 'words': len(cells), 'rate': round(len(ga) / len(cells), 3),
                      'dropped': list(dropped)}, ensure_ascii=False))


if __name__ == '__main__':
    S = Set(sys.argv[1])
    S.scenes_cache = S.scenes()
    cmd = sys.argv[2]
    if cmd == 'draw':
        draw(S)
    elif cmd == 'sheet':
        sheet(S, _rd(S.out / 'last_retry.json', None) if len(sys.argv) > 3 and sys.argv[3] == 'retried' else None)
    elif cmd == 'retry':
        retry(S)
    elif cmd == 'compose':
        compose(S)
    elif cmd == 'badges':  # offline check of every badge on a grey canvas
        ws = [w for w in S.rows if S.rows[w]['overlay']]
        im = Image.new('RGB', (6 * 280, math.ceil(len(ws) / 6) * 215), 'white')
        for i, w in enumerate(ws):
            c = Image.new('RGB', (W, H), (150, 170, 150))
            badge(c, S.rows[w]['overlay'], S.side(w))
            ImageDraw.Draw(c).text((20, H - 70), w, font=_font(56), fill='white')
            im.paste(c.resize((272, 204)), (4 + (i % 6) * 280, 4 + (i // 6) * 215))
        im.save(S.out / 'badges.jpg', quality=85)
        print('badges', len(ws))
