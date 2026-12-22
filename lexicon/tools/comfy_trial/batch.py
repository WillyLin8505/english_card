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
Exit codes: 0 done, 10 waiting for Claude's verdicts, 11 preflight gave up (resources stayed short for 60 min).
"""
import hashlib, json, shutil, sys, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageSequence

NEED_JUDGE, NO_RESOURCES = 10, 11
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
The clip is OK when Q1 yes, Q6 yes, Q7 yes and Q8 no. Be fair, not strict: small imperfections are fine if the meaning is clear and there are no spread human fingers.
Reply with ONLY one line of JSON: {{"q1":"yes|no","q6":"yes|no","q7":"yes|no","q8":"yes|no","ok":true|false,"why":"<= 20 Chinese characters (Traditional, Taiwan) saying what is shown or what is wrong"}}"""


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
            ga.append({'guid': guids[w], 'lemma': w, 'Animation': f'<img src="{name}">{AIB}', 'media': name,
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
    stats = {'set': L.D.name, 'words': n, 'no_anim_precheck': len(no_anim),
             'usable': len(ga), 'usable_rate': round(len(ga) / max(n, 1), 3),
             'seed1_ok': sum(1 for w in words if verdicts.get(w, {}).get('seed') == 1 and verdicts[w].get('ok')),
             'seed2_words': len(st.get('seed2', [])),
             'seed2_ok': sum(1 for w in st.get('seed2', []) if verdicts.get(w, {}).get('ok')),
             'stage_seconds': {k: round(v, 1) for k, v in T.items()},
             'stage_share': {k: round(100 * v / max(total, 1), 1) for k, v in T.items()},
             'total_minutes': round(total / 60, 2), 'seconds_per_word': round(total / max(n, 1), 1),
             'comfy_sessions': st.get('comfy_sessions', 0),
             'per_word_seconds': st.get('per_word', {}),
             'note': 'judge_* = wall time from judge_todo.json to the verdicts (Claude sub-agents); no 35B'}
    _wr(dd / 'stats.json', stats)
    L.p.n.log(f"batch delivery {L.D.name}: {len(ga)}/{n} usable, {stats['total_minutes']} min")
    return stats


# ---------------------------------------------------------------- driver
def main(L, words):
    sf = L.D / 'batch_state.json'
    L.D.mkdir(parents=True, exist_ok=True)
    st = _rd(sf, {}) or {'words': words, 'stage': 'start', 't': {}, 'per_word': {}}
    words = st['words']
    no_anim = {w: L.SCN[w]['no_anim'] for w in words if L.SCN[w].get('no_anim')}
    words = [w for w in words if w not in no_anim]
    cj = L.D / 'claude_judge.json'
    j35 = '--judge35b' in sys.argv

    def save():
        _wr(sf, st)

    def mark(k, t0):
        st['t'][k] = st['t'].get(k, 0) + time.time() - t0
        save()

    def comfy_stage(ws, seed, key):
        if not preflight(L):
            return False
        t0 = time.time()
        L.gen(ws, seed, new_still=seed > 1)  # stills + clips in ONE ComfyUI session; seed 2 draws a new still too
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
        _wr(L.D / 'judge_todo.json', judge_prompts(L, ws, seed))
        mark(f'strips{seed}', t0)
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
        if s == 'start':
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
