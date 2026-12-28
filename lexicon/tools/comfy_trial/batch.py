"""#1692 (Card Manager 12/22, owner approved): one command per batch, Claude judges instead of 35B.

    python ltx100.py batch --set <set> --paw [words]     # words default: every word in scenes<set>.json

Run it again after each Claude verdict; it continues where it stopped (state in <D>/batch_state.json):
  1. preflight (RAM >= 20 GB free, VRAM >= 1.5 GB free, GPU < 80 %; waits and logs, never forces)
  2. ONE ComfyUI session: every start still (1 per word, seed 301), then every seed-1 clip (GIF/WebP encoded on a CPU
     thread meanwhile). 4B back for the tagger right after.
  3. 3-frame image per clip (25/50/85 %) -> <D>/3f/<w>_3f.jpg, review_sheet.jpg; judge_todo.json -> exit 10.
     Claude (session sub-agents, one image per word, Q1/Q6/Q7/Q8, hamster.json hand standard) writes
     <D>/claude_judge.json {word: {ok, why, seed}}.
  4. words Claude rejected: ONE more ComfyUI session for seed 2 -> 3-frame images -> judge_todo.json -> exit 10.
  5. encode winners, write <D>/delivery/ (guid_animation.json, media/, clear.json, review_sheet.jpg, stats.json) -> exit 0.
--judge35b: the old 35B judge instead of Claude (no exit 10).
Exit codes: 0 done, 10 waiting for Claude's verdicts, 11 preflight gave up (resources stayed short for 60 min),
12 waiting for Claude's verdicts on the start stills (flow v2).

Flow v2 (owner 12/23 via Card Manager 「流程再優化」; every new batch, old batch_state.json files keep v1):
  a. ONE ComfyUI session draws only the start stills -> <D>/judge_start/judge_sheet_NN.jpg (4x3, word + storyboard)
     and judge_todo.json (_meta.stage = 'start') -> exit 12. Claude writes <D>/claude_judge_start.json
     {word: {ok, why, try}}: object drawn? human hands? right mascot?
  b. rejected stills are redrawn with the next seed (301 -> 302 -> 303, at most 2 redraws); still rejected -> no_anim.
  c. only when every still is decided: ONE ComfyUI session for the seed-1 clips of the passed stills, then video sheets
     <D>/judge_video1/judge_sheet_NN.jpg (6 words per sheet, 3 frames each) -> exit 10, claude_judge.json as before.
  d. seed 2 (same approved still) only for rejected clips, judge again, encode, delivery.
  A ComfyUI lock (out2/comfy.lock) lets the next batch draw its stills while this one waits for Claude, never both at once.
"""
import hashlib, json, shutil, sys, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageSequence

NEED_JUDGE, NO_RESOURCES, NEED_JUDGE_START, BAD_COMPOSITION = 10, 11, 12, 13
MAX_STILL_TRIES = 3  # seeds 301, 302, 303
NOTES = Path(r'C:\Users\USER\AppData\Roaming\Claude\side-session-notes\local_00e626ee-15b6-451b-8a08-619a0f5661be\paw_1679')
AIB = '<span class="aib">AI</span>'


def _rd(p, default=None):
    p = Path(p)
    return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default


def _wr(p, obj):
    Path(p).write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding='utf-8')


def _font(size):
    try:
        return ImageFont.truetype('C:/Windows/Fonts/msjh.ttc', size)
    except Exception:
        return ImageFont.load_default()


# ---------------------------------------------------------------- 1. preflight
def resources():
    import psutil, subprocess
    ram = psutil.virtual_memory().available / 2 ** 30
    try:
        o = subprocess.run(['nvidia-smi', '--query-gpu=memory.free,utilization.gpu', '--format=csv,noheader,nounits'],
                           capture_output=True, text=True, timeout=20).stdout.split(',')
        vram, gpu = float(o[0]) / 1024, float(o[1])
    except Exception:
        vram, gpu = 99.0, 0.0
    return ram, vram, gpu


def preflight(L, max_wait_min=60):
    t0 = time.time()
    while True:
        ram, vram, gpu = resources()
        if ram >= 20 and vram >= 1.5 and gpu < 80:
            L.p.n.log(f'batch preflight ok: RAM {ram:.1f} GB free, VRAM {vram:.1f} GB free, GPU {gpu:.0f} %')
            return True
        if time.time() - t0 > max_wait_min * 60:
            L.p.n.log(f'batch preflight GAVE UP after {max_wait_min} min: RAM {ram:.1f} GB, VRAM {vram:.1f} GB, GPU {gpu:.0f} %')
            return False
        L.p.n.log(f'batch preflight waiting: RAM {ram:.1f} GB free (need 20), VRAM {vram:.1f} GB (1.5), GPU {gpu:.0f} % (<80)')
        time.sleep(60)


# ---------------------------------------------------------------- ComfyUI lock (two batches, one GPU)
def comfy_lock(L):
    import os, psutil
    lf = L.p.OUT / 'comfy.lock'
    while True:
        try:
            fd = os.open(lf, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return lf
        except FileExistsError:
            try:
                pid = int(lf.read_text() or 0)
            except Exception:
                pid = 0
            if not pid or not psutil.pid_exists(pid):
                lf.unlink(missing_ok=True)
                continue
            L.p.n.log(f'batch {L.D.name}: ComfyUI busy (pid {pid}), waiting')
            time.sleep(30)


# ---------------------------------------------------------------- composition check (owner 12/23 「略顯呆板」)
def composition_check(L, words):
    """Every storyboard has shot/place/pose (hamster.json composition); one combination <= 20 % of the batch,
    front view + centre + standing <= 10 %. Returns a list of problems (empty = ok)."""
    from collections import Counter
    C = L.ms.M['composition']
    bad, combos = [], Counter()
    for w in words:
        v = L.SCN[w]
        miss = [k for k in ('shot', 'place', 'pose') if v.get(k) not in C[k]]
        if miss:
            bad.append(f'{w}: missing/unknown {",".join(miss)}')
            continue
        combos[(v['shot'], v['place'], v['pose'])] += 1
    n = max(len(words), 1)
    for c, k in combos.items():
        if k / n > C['max_combo_share'] and k > 1:
            bad.append(f'combination {"+".join(c)} used {k}/{n} (> {C["max_combo_share"]:.0%})')
    fcs = sum(k for c, k in combos.items() if c == ('front', 'center', 'stand'))
    if fcs / n > C['max_front_center_stand']:
        bad.append(f'front+center+stand {fcs}/{n} (> {C["max_front_center_stand"]:.0%})')
    return bad


# ---------------------------------------------------------------- v2 start stills
def draw_stills(L, todo):
    """todo = [(word, try)]: still seed 301+try -> START/<w>_s<try>.png, all in ONE ComfyUI session."""
    L.START.mkdir(parents=True, exist_ok=True)
    need = [(w, t) for w, t in todo if not (L.START / f'{w}_s{t}.png').exists()]

    def work():
        for w, t in need:
            src, sec = L.run(L.still_for(w, 301 + t), 'images')
            L.save_still(w, src, L.START / f'{w}_s{t}.png')
            L.p.n.log('batch still', w, t, sec, 's')
    if need:
        L.p.with_comfy(work)


def _wrap(text, n):
    out, line = [], ''
    for word in text.split():
        if len(line) + len(word) + 1 > n:
            out.append(line)
            line = word
        else:
            line = (line + ' ' + word).strip()
    return out + [line]


def start_sheets(L, todo):
    """4 x 3 grid per sheet, each cell: still + word (try) + the storyboard sentence."""
    # one folder per round (1201: round 1 sheets were overwritten by rounds 2-3, so the Manager could not spot-check them)
    d = L.D / 'judge_start' / f'try{1 + max((t for _, t in todo), default=0)}'
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    W, H, T = 384, 288, 78
    out = []
    for k in range(0, len(todo), 12):
        part = todo[k:k + 12]
        im = Image.new('RGB', (4 * W + 5 * 8, 3 * (H + T) + 4 * 8), 'white')
        dr = ImageDraw.Draw(im)
        for i, (w, t) in enumerate(part):
            x, y = 8 + (i % 4) * (W + 8), 8 + (i // 4) * (H + T + 8)
            im.paste(Image.open(L.START / f'{w}_s{t}.png').convert('RGB').resize((W, H)), (x, y))
            dr.text((x, y + H + 2), f'{w}  ({L.judge.POS.get(w, "?")}, try {t + 1})', fill='black', font=_font(20))
            for j, ln in enumerate(_wrap(L.judge.CHECK.get(w, ''), 52)[:2]):
                dr.text((x, y + H + 28 + j * 22), ln, fill=(90, 90, 90), font=_font(16))
        p = d / f'judge_sheet_{k // 12 + 1:02d}.jpg'
        im.save(p, quality=85)
        out.append(str(p))
    return out


START_Q = ('For each cell (one French word, its start still and the storyboard sentence under it) answer: '
           'A object: is the thing the storyboard needs drawn big and clear? B hands: any paw spread open like a human '
           'hand (long separate fingers, thumb, open palm)? holding or hugging is fine. C mascot: exactly the cute chibi '
           'hamster (one hamster unless the storyboard names another animal), not a different animal or a human? '
           'D stiff: is it again the hamster standing upright facing the camera in the middle of the frame (stiff mascot pose)? '
           'E same mascot: same golden fur with white belly, very big round head, big glossy black eyes, small closed mouth '
           '(no yellow spots or odd patterns, no huge open mouth, not a realistic hamster)? '  # 12/23 r3 chaud
           'ok = A yes, B no, C yes, D no, E yes. Write claude_judge_start.json {word: {"ok": true|false, "why": "<= 20 字", "try": <try-1>}}. '
           'If a word shows two stills (try 1 and try 2), pick the better one and write its try-1; ok=false only if both fail.')


# ---------------------------------------------------------------- 3. 3-frame images and the review sheet
def frames3(gif):
    fr = [x.convert('RGB') for x in ImageSequence.Iterator(Image.open(gif))]
    return [fr[int(c * (len(fr) - 1))] for c in (0.25, 0.5, 0.85)]


def strip(L, w, seed):
    d = L.D / '3f'
    d.mkdir(exist_ok=True)
    out = d / f'{w}_3f.jpg'
    if seed == 2 and out.exists() and not (d / f'{w}_s1_3f.jpg').exists():
        shutil.copy(out, d / f'{w}_s1_3f.jpg')
    fs = [f.resize((384, 288)) for f in frames3(L.CLIP / f'{w}_{seed}.gif')]
    im = Image.new('RGB', (3 * 384 + 16, 288), 'white')
    for i, f in enumerate(fs):
        im.paste(f, (i * 392, 0))
    im.save(out, quality=88)
    return out


def sheet(L, words, verdicts, out):
    W, H, lab = 240, 180, 190
    im = Image.new('RGB', (lab + 3 * W + 12, 30 + len(words) * (H + 6)), 'white')
    dr = ImageDraw.Draw(im)
    dr.text((6, 4), f'{L.D.name}  25 / 50 / 85 %', fill='black', font=_font(18))
    for r, w in enumerate(words):
        y = 30 + r * (H + 6)
        v = verdicts.get(w, {})
        seed = v.get('seed') or (2 if (L.CLIP / f'{w}_2.gif').exists() else 1)
        g = L.CLIP / f'{w}_{seed}.gif'
        dr.text((6, y + 6), w, fill='black', font=_font(22))
        dr.text((6, y + 36), L.judge.POS.get(w, '?'), fill='gray', font=_font(16))
        if 'ok' not in v:
            for j, ln in enumerate(_wrap(L.judge.CHECK.get(w, ''), 22)[:4]):
                dr.text((6, y + 62 + j * 18), ln, fill=(90, 90, 90), font=_font(14))
        if 'ok' in v:
            dr.text((6, y + 60), ('OK' if v['ok'] else 'NG') + f'  seed {seed}', fill=(0, 140, 0) if v['ok'] else (200, 0, 0),
                    font=_font(20))
            dr.text((6, y + 88), (v.get('why') or '')[:28], fill='gray', font=_font(13))
        if g.exists():
            for i, f in enumerate(frames3(g)):
                im.paste(f.resize((W, H)), (lab + i * (W + 6), y))
    im.save(out, quality=82)
    return out


QUESTION = """You are the quality judge for a short animation of a cute chibi cartoon hamster that illustrates the French word "{w}" ({pos}). Read the image file {img} : it shows three frames of one clip side by side (early, middle, late).
The storyboard wanted: {check}.
Answer these four questions about the whole clip:
Q1 meaning: would a learner see "{check}" (the meaning of {w}) from these frames?
Q6 {q6}
Q7 cute: does the hamster look cute and friendly, not scary or creepy?
Q8 human hands: {hands} Answer yes only if the fingers are clearly spread open like a human hand in ANY frame; a paw holding or hugging something is fine; if unsure answer no.
Q9 stiff: Is the hamster again standing upright facing the camera in the middle of the frame and only moving a little (mouth or one paw), with no big whole-body movement?
Q10 in frame: Is the whole hamster inside the frame and clearly visible in all three frames (not walking out, not hidden, not too tiny to see)?
The clip is OK when Q1 yes, Q6 yes, Q7 yes, Q8 no, Q9 no and Q10 yes. Be fair, not strict: small imperfections are fine if the meaning is clear and there are no spread human fingers.
Reply with ONLY one line of JSON: {{"q1":"yes|no","q6":"yes|no","q7":"yes|no","q8":"yes|no","q9":"yes|no","ok":true|false,"why":"<= 20 Chinese characters (Traditional, Taiwan) saying what is shown or what is wrong"}}"""


def judge_prompts(L, words, seed):
    """The exact prompt Claude's sub-agent gets per word (so the session only has to fan them out)."""
    out = {}
    for w in words:
        verb = L.judge.POS.get(w, 'verb') == 'verb'
        q6 = (L.ms.M['judge_action_verb'] if verb else L.ms.M['judge_action_other'].format(c=L.judge.CHECK[w]))
        out[w] = {'seed': seed, 'img': str(L.D / '3f' / f'{w}_3f.jpg'),
                  'prompt': QUESTION.format(w=w, pos=L.judge.POS.get(w, '?'), img=L.D / '3f' / f'{w}_3f.jpg',
                                            check=L.judge.CHECK[w], q6=q6, hands=L.ms.M['judge_human_hands'])}
    return out


# ---------------------------------------------------------------- 5. delivery
def _guids(L, words):
    """guid per lemma: the word list (scenes<set>.json 'guid'), then earlier deliveries, else frt + sha1(lemma)[:12]
    (the deck's rule for every note; 12/22 bench: a bare lemma as guid made import_delivery skip boire/prendre/courir)."""
    g = {w: v['guid'] for w, v in L.SCN.items() if v.get('guid')}
    prev = {}
    for f in sorted(NOTES.glob('delivery*/guid_animation.json')):
        for x in _rd(f, []):
            if str(x['guid']).startswith('frt'):
                prev[x['lemma']] = (x['guid'], x.get('media'))
    def sha(w):
        return 'frt' + hashlib.sha1(w.encode('utf-8')).hexdigest()[:12]
    return ({w: g.get(w) or (prev.get(w) or (sha(w), None))[0] for w in words},
            {w: (prev.get(w) or (None, None))[1] for w in words})


def media_name(guid, lemma):
    key = guid[3:] if guid.startswith('frt') and guid != lemma else hashlib.sha1(lemma.encode('utf-8')).hexdigest()[:12]
    return f'frtop_anim_{key}_q.webp'


def delivery(L, words, verdicts, st, no_anim):
    dd = L.D / 'delivery'
    (dd / 'media').mkdir(parents=True, exist_ok=True)
    guids, old = _guids(L, words + list(no_anim))
    ga, clear = [], []
    for w in words:
        v = verdicts.get(w, {})
        if v.get('ok'):
            name = media_name(guids[w], w)
            shutil.copy(L.FINAL / f'{w}.webp', dd / 'media' / name)
            lb = _rd(L.D / 'labels.json', {}).get(w)
            assert lb == L.lemma(w), f'{w}: label burned into the clip is {lb!r}, lemma is {L.lemma(w)!r} - encode again'
            ga.append({'guid': guids[w], 'lemma': L.lemma(w), 'label': lb, 'Animation': f'<img src="{name}">{AIB}', 'media': name,
                       'replaces': old[w] if old[w] != name else None, 'seed': v['seed'], 'set': L.D.name,
                       'by': 'claude judge (#1692)'})
        else:
            # 12/22 bench pitfall: a failed redo must not wipe an animation the card already has; import_delivery keeps a
            # non-empty Animation unless the entry says force. failed.json keeps the reason for anim_fail_reasons.
            clear.append({'guid': guids[w], 'lemma': w, 'Animation': '', 'keep_existing': True,
                          'why': '兩支都沒過 Claude 判定：' + (v.get('why') or '')})
    for w, why in no_anim.items():
        clear.append({'guid': guids[w], 'lemma': w, 'Animation': '', 'keep_existing': True, 'why': '不做動畫（畫之前預檢）：' + why})
    _wr(dd / 'failed.json', {w: (verdicts.get(w, {}).get('why') or '') for w in words if not verdicts.get(w, {}).get('ok')})
    _wr(dd / 'guid_animation.json', ga)
    _wr(dd / 'clear.json', clear)
    sheet(L, words, verdicts, dd / 'review_sheet.jpg')
    # stats
    T = st['t']
    total = sum(T.values())
    n = len(words)
    still_words = list(st.get('still_try', {}))
    sfp = [w for w in still_words if st.get('still_first', {}).get(w)]
    v1w = [w for w in words if verdicts.get(w)]
    stats = {'set': L.D.name, 'flow': st.get('flow', 'v1'), 'words': n, 'no_anim_precheck': len(no_anim),
             'still_words': len(still_words), 'still_first_pass': len(sfp),
             'still_first_pass_rate': round(len(sfp) / max(len(still_words), 1), 3),
             'still_redraws': sum(st.get('still_try', {}).values()), 'still_dropped': len(st.get('still_drop', {})),
             'video_words': len(v1w),
             'video_first_pass_rate': round(sum(1 for w in v1w if verdicts[w].get('seed') == 1 and verdicts[w].get('ok'))
                                            / max(len(v1w), 1), 3),
             'usable': len(ga), 'usable_rate': round(len(ga) / max(n, 1), 3),
             'seed1_ok': sum(1 for w in words if verdicts.get(w, {}).get('seed') == 1 and verdicts[w].get('ok')),
             'seed2_words': len(st.get('seed2', [])),
             'seed2_ok': sum(1 for w in st.get('seed2', []) if verdicts.get(w, {}).get('ok')),
             'stage_seconds': {k: round(v, 1) for k, v in T.items()},
             'stage_share': {k: round(100 * v / max(total, 1), 1) for k, v in T.items()},
             'total_minutes': round(total / 60, 2), 'seconds_per_word': round(total / max(n, 1), 1),
             'comfy_sessions': st.get('comfy_sessions', 0),
             'per_word_seconds': st.get('per_word', {}),
             'judge_sheets': {'start': st.get('sheets_start', 0), 'video': st.get('sheets_video', 0)},
             # owner 12/23: plan usage before/after each batch (5-hour / weekly %), written by the session into
             # <D>/usage.json; account-wide numbers, so the split per step is marked 估 (estimate)
             'usage': _rd(L.D / 'usage.json', {}),
             'note': 'judge_* = wall time from judge_todo.json to the verdicts (Claude sub-agents); no 35B'}
    _wr(dd / 'stats.json', stats)
    L.p.n.log(f"batch delivery {L.D.name}: {len(ga)}/{n} usable, {stats['total_minutes']} min")
    return stats


# ---------------------------------------------------------------- driver
def main(L, words):
    sf = L.D / 'batch_state.json'
    L.D.mkdir(parents=True, exist_ok=True)
    v1 = '--v1' in sys.argv
    st = _rd(sf, {}) or {'words': words, 'stage': 'start' if v1 else 'stills', 't': {}, 'per_word': {},
                         'flow': 'v1' if v1 else 'v2', 'still_try': {}, 'still_ok': {}, 'still_first': {}, 'still_drop': {},
                         'two_stills': '--one-still' not in sys.argv}  # 12/23 1201b: two stills per round passed 80 % vs 41 % -> default
    v2 = st.get('flow') == 'v2'
    words = st['words']
    no_anim = {w: L.SCN[w]['no_anim'] for w in words if L.SCN[w].get('no_anim')}
    words = [w for w in words if w not in no_anim]
    if v2:  # stills Claude rejected 3 times: no animation, reason kept for anim_fail_reasons
        no_anim.update({w: '起始圖 3 次都沒過：' + why for w, why in st['still_drop'].items()})
        still_words = [w for w in words if w not in st['still_drop']]
        if st['stage'] not in ('stills', 'wait_stills'):
            words = [w for w in words if w in st['still_ok']]
    cjs = L.D / 'claude_judge_start.json'
    cj = L.D / 'claude_judge.json'
    j35 = '--judge35b' in sys.argv

    def save():
        _wr(sf, st)

    def mark(k, t0):
        st['t'][k] = st['t'].get(k, 0) + time.time() - t0
        save()

    def comfy_stage(ws, seed, key, fn=None):
        if not preflight(L):
            return False
        lock = comfy_lock(L)
        t0 = time.time()
        try:
            if fn:
                fn()
            else:  # v1: seed 2 draws a new still too; v2: the still is already approved
                L.gen(ws, seed, new_still=seed > 1 and not v2)
        finally:
            lock.unlink(missing_ok=True)
        st['comfy_sessions'] = st.get('comfy_sessions', 0) + 1
        mark(key, t0)
        for w in ws:
            st['per_word'][w] = round(st['per_word'].get(w, 0) + (time.time() - t0) / len(ws), 1)
        return True

    def ask(ws, seed):
        t0 = time.time()
        for w in ws:
            strip(L, w, seed)
        sheet(L, words, _rd(cj, {}), L.D / 'review_sheet.jpg')
        todo = judge_prompts(L, ws, seed)
        if v2:  # 6 words per sheet, Claude reads a few sheets instead of one image per word
            d = L.D / f'judge_video{seed}'
            shutil.rmtree(d, ignore_errors=True)
            d.mkdir()
            sheets = [str(sheet(L, ws[k:k + 6], {}, d / f'judge_sheet_{k // 6 + 1:02d}.jpg')) for k in range(0, len(ws), 6)]
            st['sheets_video'] = st.get('sheets_video', 0) + len(sheets)
            todo['_meta'] = {'stage': f'video{seed}', 'sheets': sheets, 'verdicts': str(cj),
                             'note': 'one row per word: early / middle / late frame; questions as in each word prompt'}
        _wr(L.D / 'judge_todo.json', todo)
        mark(f'strips{seed}', t0)
        st['asked_at'] = time.time()
        save()

    def tries(w):  # --two-stills (Card Manager 12/23 test a): two stills per word at once, Claude picks one
        t = st['still_try'].setdefault(w, 0)
        return [t, t + 1] if st.get('two_stills') and t + 1 < MAX_STILL_TRIES else [t]

    def still_todo():
        return [(w, t) for w in still_words if w not in st['still_ok'] for t in tries(w)]

    def ask_stills():
        todo = still_todo()
        t0 = time.time()
        sheets = start_sheets(L, todo)
        _wr(L.D / 'judge_todo.json', {'_meta': {'stage': 'start', 'sheets': sheets, 'verdicts': str(cjs), 'question': START_Q},
                                     **{w: {'try': tries(w), 'img': [str(L.START / f'{w}_s{t}.png') for t in tries(w)],
                                            'storyboard': L.judge.CHECK.get(w), 'scene': L.pair(w)[0]}
                                        for w in dict.fromkeys(w for w, _ in todo)}})
        st['sheets_start'] = st.get('sheets_start', 0) + len(sheets)
        mark('still_sheets', t0)
        st['asked_at'] = time.time()
        save()

    def judged(ws, seed):
        v = _rd(cj, {})
        return all(v.get(w, {}).get('seed') == seed and 'ok' in v[w] for w in ws)

    def j35_verdicts(ws, seed):
        t0 = time.time()
        res = L.judge_clips('35b')
        v = _rd(cj, {})
        for w in ws:
            v[w] = {'ok': bool(res.get(f'{w}_{seed}')), 'why': '35B', 'seed': seed}
        _wr(cj, v)
        mark(f'judge{seed}', t0)

    while True:
        s = st['stage']
        if s == 'stills':
            if not st.get('composition_ok') and not L.NOSHRINK:
                st['composition_ok'] = True  # owner 12/25: back to the recipe from before 12/23 (plain storyboards, no shot/place/pose)
            if not st.get('composition_ok'):
                bad = composition_check(L, still_words)
                if bad:
                    print('BAD_COMPOSITION\n' + '\n'.join(bad))
                    L.p.n.log(f'batch {L.D.name}: storyboards rejected by composition_check: {len(bad)} problems')
                    return BAD_COMPOSITION
                st['composition_ok'] = True
            todo = still_todo()
            if not comfy_stage([w for w, _ in todo], 0, 'comfy_stills', fn=lambda: draw_stills(L, todo)):
                return NO_RESOURCES
            ask_stills()
            st['stage'] = 'wait_stills'
        elif s == 'wait_stills':
            v = _rd(cjs, {})
            pend = [w for w in still_words if w not in st['still_ok']]
            if not all(v.get(w, {}).get('try') in tries(w) and 'ok' in v[w] for w in pend):
                print(f'NEED_JUDGE_START {L.D / "judge_todo.json"}')
                return NEED_JUDGE_START
            if 'asked_at' in st:
                st['t']['judge_stills'] = st['t'].get('judge_stills', 0) + time.time() - st.pop('asked_at')
            again = False
            for w in pend:
                t, last = st['still_try'][w], tries(w)[-1]
                if v[w]['ok']:
                    st['still_ok'][w] = v[w]['try']
                    st['still_first'][w] = t == 0
                elif last + 1 < MAX_STILL_TRIES:
                    st['still_try'][w] = last + 1
                    again = True
                else:
                    st['still_drop'][w] = v[w].get('why') or ''
            save()
            if again:
                st['stage'] = 'stills'
            else:
                for w, t in st['still_ok'].items():
                    shutil.copy(L.START / f'{w}_s{t}.png', L.START / f'{w}_0.png')
                st['stage'] = 'start'
                save()
                return main(L, st['words'])  # re-read the word lists (approved stills only)
        elif s == 'start':
            if not comfy_stage(words, 1, 'comfy1'):
                return NO_RESOURCES
            st['stage'] = 'ask1'
        elif s == 'ask1':
            ask(words, 1)
            if j35:
                j35_verdicts(words, 1)
            st['stage'] = 'wait1'
        elif s == 'wait1':
            if not judged(words, 1):
                print(f'NEED_JUDGE {L.D / "judge_todo.json"}')
                return NEED_JUDGE
            if 'asked_at' in st and not j35:
                st['t']['judge1'] = st['t'].get('judge1', 0) + time.time() - st.pop('asked_at')
            st['seed2'] = [w for w in words if not _rd(cj)[w]['ok']]
            st['stage'] = 'seed2' if st['seed2'] else 'final'
        elif s == 'seed2':
            if not comfy_stage(st['seed2'], 2, 'comfy2'):
                return NO_RESOURCES
            st['stage'] = 'ask2'
        elif s == 'ask2':
            ask(st['seed2'], 2)
            if j35:
                j35_verdicts(st['seed2'], 2)
            st['stage'] = 'wait2'
        elif s == 'wait2':
            if not judged(st['seed2'], 2):
                print(f'NEED_JUDGE {L.D / "judge_todo.json"}')
                return NEED_JUDGE
            if 'asked_at' in st and not j35:
                st['t']['judge2'] = st['t'].get('judge2', 0) + time.time() - st.pop('asked_at')
            st['stage'] = 'final'
        elif s == 'final':
            t0 = time.time()
            v, enc = _rd(cj, {}), _rd(L.ENC, {})
            for w in words:  # seed-1 clips were encoded during ComfyUI; seed-2 winners are encoded here
                if v.get(w, {}).get('ok') and (enc.get(w) != v[w]['seed'] or not (L.FINAL / f'{w}.webp').exists()):
                    L._encode(w, v[w]['seed'])
            mark('encode', t0)
            t0 = time.time()
            stats = delivery(L, words, v, st, no_anim)
            st['stage'] = 'done'
            save()
            print(json.dumps({k: stats[k] for k in ('words', 'usable', 'total_minutes', 'seconds_per_word')}))
            return 0
        elif s == 'done':
            print('batch already done:', L.D / 'delivery')
            return 0
        save()
