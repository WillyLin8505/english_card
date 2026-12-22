"""Owner 12/7 「产生出来的图片你自己看到底正不正确」: score each still with our local Qwen3-VL (llama-server :8790)
before animating, so wrong stills are redrawn automatically. Claude spot-checks the sheets on top.

    python judge.py boire ouvrir courir      # scores out2/keys/<word>_<n>.png -> out2/keys/judge.json"""
import base64, json, os, re, sys, time, urllib.request
from pathlib import Path
import mascot  # #1679: species / limb wording from mascots/<name>.json

# Owner 12/8 「先換 35B 判斷」 (card #1652): clip/still judging uses Qwen 35B (stills test 12/7: 82.4 % right vs 4B 62.3 %).
# JUDGE_MODEL=4b switches back to the 4B tagger model (:8790, no swap needed).
MODEL = os.environ.get('JUDGE_MODEL', '35b')
URLS = {'4b': 'http://127.0.0.1:8790', '35b': 'http://127.0.0.1:8793'}


def with_judge(work, model=None):
    """Run work(url) with the judge model up. 35B: same swap as night_ety35.py (bots paused, guard off, 4B stopped,
    35B vision on :8793, then 4B back via start_llm.py) - never two big models at once."""
    model = model or MODEL
    if model == '4b':
        return work(URLS['4b'])
    import pipeline as p
    n, srv = p.n, None
    was_4b, was_paused = n.healthy(8790), p.paused_agents()  # #1692: restore only what was there before
    try:
        n.api('POST', '/api/agents/Grokbot/pause', {'by': 'judge35'})
        n.api('POST', '/api/agents/Qwen/pause', {'by': 'judge35'})
        n.guard(True)
        n.stop_4b()
        time.sleep(5)
        cuda = n.LIB / 'cuda_v12'
        env = dict(os.environ, PATH=f'{cuda};{n.LIB};' + os.environ['PATH'], GGML_BACKEND_PATH=str(cuda / 'ggml-cuda.dll'))
        srv = n.serve(env, vision=True)
        if not n.wait(n.PORT, 600):
            raise RuntimeError('35B did not start')
        n.log('judge35 ready', n.ps('nvidia-smi --query-gpu=memory.used --format=csv,noheader'))
        return work(URLS['35b'])
    finally:
        if srv:
            srv.kill()
            srv.wait()
        time.sleep(3)
        if was_4b and not n.healthy(8790):
            n.start_4b()
        ok = n.wait(8790, 600) if was_4b else True
        n.guard(False)
        for a in ('Qwen', 'Grokbot'):
            if a not in was_paused:
                n.api('POST', f'/api/agents/{a}/resume', {'by': 'judge35'})
        n.log('judge35 restored: 4B healthy' if ok else 'judge35 restored, BUT 4B NOT HEALTHY')

KEYS = Path(__file__).resolve().parent / 'out2' / 'keys'
CHECK = {  # what must be visible, in plain words (the action, then the place)
    'boire': 'an animal drinking: it holds a cup or glass up to its mouth (NOT sitting inside a glass or bowl)',
    'ouvrir': 'an animal holding an open umbrella, or pushing a window open: the umbrella or window is clearly open',
    'courir': 'an animal running: legs in a running stride, body leaning forward',
    'marcher': 'an animal walking calmly, one foot in front of the other, outdoors',
    'jouer': 'an animal playing with a ball, touching or kicking it',
    'femme': 'a female animal character (a lady) in a dress',
    'fils': 'a big parent animal with a small child animal together',
    'heure': 'an animal next to a clock, pointing at it or looking at it',
    'huit': 'an animal with a group of apples on a table',
    'sept': 'several animals standing in a row',  # (q3 is skipped in spirit for sept: many hamsters)
}
# Owner 12/7 「先做100個」: the other words' checks come from scenes100.json (Claude-reviewed).
for _f in ('scenes100.json', 'scenes200.json'):  # 12/8 #1653: second 100 words
    _p = Path(__file__).resolve().parent / _f
    for _w, _v in (json.loads(_p.read_text(encoding='utf-8')).items() if _p.exists() else ()):
        CHECK.setdefault(_w, _v['check'])
# 12/7: 0-10 scores were inconsistent (said "drinking" but scored 1); a plain yes/no per question matches Claude's checks.
Q = ('First describe the picture in 5-10 words. Then answer three questions with yes or no.\n'
     'Q1: Does it clearly show {c}? Be strict: if unsure, answer no.\n'
     'Q2: Is the background simple and calm, a real place, no abstract swirls or flying objects?\n'
     + mascot.Q3 +
     'Reply in JSON only: {{"what_it_shows": "...", "q1": "yes|no", "q2": "yes|no", "q3": "yes|no"}}')


PAW = False  # #1679: ltx100 --paw adds a fourth question, human-like hands = fail
Q_PAW = Q.replace('Reply in JSON only: {{"what_it_shows": "...", "q1": "yes|no", "q2": "yes|no", "q3": "yes|no"}}',
                  mascot.Q4 + mascot.Q5 + mascot.Q6 + mascot.Q7 + mascot.Q8 +
                  'Reply in JSON only: {{"what_it_shows": "...", "q1": "yes|no", "q2": "yes|no", "q3": "yes|no", "q4": "yes|no", "q5": "yes|no", "q6": "yes|no", "q7": "yes|no", "q8": "yes|no"}}')
assert Q_PAW != Q
Q_PAW_OTHER = Q_PAW.replace(mascot.Q6, mascot.Q6_OTHER)  # nouns / adjectives / places (Card Manager 12/15)
assert Q_PAW_OTHER != Q_PAW
# part of speech per word, from the scene files that carry it (later files win); unknown -> verb question (strict)
POS = {}
for _f in ('scenes100.json', 'scenes200.json', 'scenesfix.json', 'scenesrest.json'):
    _p = Path(__file__).resolve().parent / _f
    for _w, _v in (json.loads(_p.read_text(encoding='utf-8')).items() if _p.exists() else ()):
        if _v.get('pos'):
            POS[_w] = _v['pos']


def question(word):
    if not PAW:
        return Q
    return Q_PAW if POS.get(word.split('~')[0], 'verb') == 'verb' else Q_PAW_OTHER


def score(path, word, url='http://127.0.0.1:8790'):
    img = base64.b64encode(path.read_bytes()).decode()
    body = {'messages': [{'role': 'user', 'content': [
        {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + img}},
        {'type': 'text', 'text': question(word).format(c=CHECK[word.split('~')[0]])}]}],
        'temperature': 0, 'max_tokens': 200, 'chat_template_kwargs': {'enable_thinking': False}}
    req = urllib.request.Request(url + '/v1/chat/completions', json.dumps(body).encode(),
                                 {'Content-Type': 'application/json'})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=600) as r:
        txt = json.load(r)['choices'][0]['message']['content']
    time.sleep((time.time() - t0) * 0.25)  # owner 12/7: GPU averages ≤ 80 % (rest T*(1-0.8)/0.8)
    m = re.search(r'\{.*\}', txt, re.S)
    v = json.loads(m.group(0)) if m else {'what_it_shows': txt[:60]}
    v['action'] = 10 if str(v.get('q1', '')).lower().startswith('y') else 0
    v['background'] = 10 if str(v.get('q2', '')).lower().startswith('y') else 0
    if not str(v.get('q3', '')).lower().startswith('y'):  # wrong character -> fail too (consistency)
        v['action'] = 0
    if PAW and not all(str(v.get(q, '')).lower().startswith('y') for q in ('q4', 'q5', 'q6', 'q7')):  # human hands / physics / just standing / not cute (12/15) -> fail
        v['action'] = 0
    if PAW and not str(v.get('q8', 'yes')).lower().startswith('n'):  # Q8 human-like hands: yes (or missing) -> fail
        v['action'] = 0
    return v


STRIP_NOTE = ('This picture is three frames of one short animation placed side by side, left to right: early, middle, '
              'late. Answer about the whole animation. For Q8 answer yes if the front paws are spread open like human '
              'hands in ANY of the three frames.\n')


def strip_image(frames, out):
    """#1688: the 25/50/85 % frames side by side in one picture (one 35B call instead of up to three)."""
    from PIL import Image
    w, h = frames[0].size
    im = Image.new('RGB', (w * len(frames) + 8 * (len(frames) - 1), h), 'white')
    for i, f in enumerate(frames):
        im.paste(f.convert('RGB').resize((w, h)), (i * (w + 8), 0))
    im.save(out)
    return out


def score_strip(path, word, url, check=None):
    """#1688 (Card Manager 12/16): Q1-Q8 once on a 3-frame strip (strip_image) instead of Q1-Q8 on 85 % + Q8 on 25/50 %."""
    img = base64.b64encode(path.read_bytes()).decode()
    body = {'messages': [{'role': 'user', 'content': [
        {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + img}},
        {'type': 'text', 'text': STRIP_NOTE + question(word).format(c=check or CHECK[word.split('~')[0]])}]}],
        'temperature': 0, 'max_tokens': 200, 'chat_template_kwargs': {'enable_thinking': False}}
    req = urllib.request.Request(url + '/v1/chat/completions', json.dumps(body).encode(),
                                 {'Content-Type': 'application/json'})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=600) as r:
        txt = json.load(r)['choices'][0]['message']['content']
    time.sleep((time.time() - t0) * 0.25)  # GPU <= 80 %
    m = re.search(r'\{.*\}', txt, re.S)
    v = json.loads(m.group(0)) if m else {'what_it_shows': txt[:60]}
    y = lambda k: str(v.get(k, '')).lower().startswith('y')
    v['pass'] = (y('q1') and y('q3') and (not PAW or (all(y(q) for q in ('q4', 'q5', 'q6', 'q7'))
                                                      and str(v.get('q8', 'yes')).lower().startswith('n'))))
    v['action'] = 10 if v['pass'] else 0
    return v


def hands(path, url):
    """Q8 alone on one frame (rejudge_q6.py asks it on 3 frames): True = human-like hands (fail)."""
    img = base64.b64encode(path.read_bytes()).decode()
    body = {'messages': [{'role': 'user', 'content': [
        {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + img}},
        {'type': 'text', 'text': mascot.Q8_ONLY}]}],
        'temperature': 0, 'max_tokens': 30, 'chat_template_kwargs': {'enable_thinking': False}}
    req = urllib.request.Request(url + '/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=600) as r:
        txt = json.load(r)['choices'][0]['message']['content']
    time.sleep((time.time() - t0) * 0.25)  # GPU <= 80 %
    # 12/15: 35B often answers a bare 'no' instead of the JSON; the first run read every bare answer as 'hands' (all
    # 280 mid-clip checks failed). Read the q8 value if there is one, else the first word; anything else = hands (strict).
    m = re.search(r'"q8"\s*:\s*"(yes|no)', txt, re.I) or re.match(r'\W*(yes|no)\b', txt.strip(), re.I)
    return not (m and m.group(1).lower() == 'no')


# #1679 (Card Manager 12/14, owner's three points): the start still must already show the action - checked before any video.
QS = ('First describe the picture in 5-10 words. Then answer with yes or no.\n'
      'S1: Does it show {c}, with the action already happening?\n'
      + mascot.S2 +
      'S3: Is that object fully visible and clearly recognisable?\n'
      + mascot.S4 + mascot.S5 +
      'S6: Is anything floating in the air or passing through the body or the table?\n'
      'Be strict. Reply in JSON only: {{"what_it_shows": "...", "s1": "yes|no", "s2": "yes|no", "s3": "yes|no", '
      '"s4": "yes|no", "s5": "yes|no", "s6": "yes|no"}}')


def score_still(path, word, url):
    """Start-still check for --paw: s1-s3 must be yes, s4-s6 no. Returns the answers plus ok and points (0-6)."""
    img = base64.b64encode(path.read_bytes()).decode()
    body = {'messages': [{'role': 'user', 'content': [
        {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + img}},
        {'type': 'text', 'text': QS.format(c=CHECK[word.split('~')[0]])}]}],
        'temperature': 0, 'max_tokens': 200, 'chat_template_kwargs': {'enable_thinking': False}}
    req = urllib.request.Request(url + '/v1/chat/completions', json.dumps(body).encode(),
                                 {'Content-Type': 'application/json'})
    if url == URLS['4b']:  # #1679: the 4B ranks start stills through model_gate (one call at a time, TAGGER_GPU_DUTY)
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        import model_gate
        with model_gate.urlopen(req, timeout=600, source='card1679_stillrank') as r:
            txt = json.load(r)['choices'][0]['message']['content']
    else:
        t0 = time.time()
        with urllib.request.urlopen(req, timeout=600) as r:
            txt = json.load(r)['choices'][0]['message']['content']
        time.sleep((time.time() - t0) * 0.25)  # GPU ≤ 80 %
    m = re.search(r'\{.*\}', txt, re.S)
    v = json.loads(m.group(0)) if m else {'what_it_shows': txt[:60]}
    y = lambda k: str(v.get(k, '')).lower().startswith('y')
    v['points'] = sum(y(k) for k in ('s1', 's2', 's3')) + sum(not y(k) for k in ('s4', 's5', 's6'))
    v['ok'] = v['points'] == 6
    return v


def judge(words):
    out = {}
    for w in words:
        for p in sorted(KEYS.glob(f'{w}_*.png')):
            out[p.stem] = score(p, w)
            print(p.stem, out[p.stem], flush=True)
    f = KEYS / 'judge.json'
    old = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    old.update(out)
    f.write_text(json.dumps(old, ensure_ascii=False, indent=1), encoding='utf-8')
    return out


def best(word, judged, need=7):
    """Highest action score for the word, or None if nothing reaches `need` (-> redraw with new seeds)."""
    c = [(v['action'] + 0.3 * v['background'], k) for k, v in judged.items() if k.startswith(word + '_') and v['action'] >= need
         and mascot.N in v.get('what_it_shows', '').lower()]  # 12/7: q3 said yes to "a cartoon cat"; trust the description
    return max(c)[1] if c else None



def judge_all(url, out_name, stop=lambda: False):
    """Owner 12/7: every still in out2/keys judged by another model (the 35B at night) -> out2/keys/<out_name>."""
    f, out = KEYS / out_name, {}
    for p in sorted(KEYS.glob('*_*.png')):
        w = p.stem.rsplit('_', 1)[0]
        if w.split('~')[0] not in CHECK or stop():
            continue
        try:
            out[p.stem] = score(p, w, url)
        except Exception as e:
            out[p.stem] = {'error': str(e)[:100]}
        f.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    return out


if __name__ == '__main__':
    judge(sys.argv[1:])
