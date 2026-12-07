"""Owner 12/7 「产生出来的图片你自己看到底正不正确」: score each still with our local Qwen3-VL (llama-server :8790)
before animating, so wrong stills are redrawn automatically. Claude spot-checks the sheets on top.

    python judge.py boire ouvrir courir      # scores out2/keys/<word>_<n>.png -> out2/keys/judge.json"""
import base64, json, re, sys, urllib.request
from pathlib import Path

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
# 12/7: 0-10 scores were inconsistent (said "drinking" but scored 1); a plain yes/no per question matches Claude's checks.
Q = ('First describe the picture in 5-10 words. Then answer three questions with yes or no.\n'
     'Q1: Does it clearly show {c}? Be strict: if unsure, answer no.\n'
     'Q2: Is the background simple and calm, a real place, no abstract swirls or flying objects?\n'
     'Q3: Is the main character a cartoon hamster (long arms or legs or a big head are fine), not a cat, dog, rat or mouse?\n'
     'Reply in JSON only: {{"what_it_shows": "...", "q1": "yes|no", "q2": "yes|no", "q3": "yes|no"}}')


def score(path, word):
    img = base64.b64encode(path.read_bytes()).decode()
    body = {'messages': [{'role': 'user', 'content': [
        {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + img}},
        {'type': 'text', 'text': Q.format(c=CHECK[word.split('~')[0]])}]}],
        'temperature': 0, 'max_tokens': 120, 'chat_template_kwargs': {'enable_thinking': False}}
    req = urllib.request.Request('http://127.0.0.1:8790/v1/chat/completions', json.dumps(body).encode(),
                                 {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=120) as r:
        txt = json.load(r)['choices'][0]['message']['content']
    m = re.search(r'\{.*\}', txt, re.S)
    v = json.loads(m.group(0)) if m else {'what_it_shows': txt[:60]}
    v['action'] = 10 if str(v.get('q1', '')).lower().startswith('y') else 0
    v['background'] = 10 if str(v.get('q2', '')).lower().startswith('y') else 0
    if not str(v.get('q3', '')).lower().startswith('y'):  # wrong character -> fail too (consistency)
        v['action'] = 0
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
         and 'hamster' in v.get('what_it_shows', '').lower()]  # 12/7: q3 said yes to "a cartoon cat"; trust the description
    return max(c)[1] if c else None


if __name__ == '__main__':
    judge(sys.argv[1:])
