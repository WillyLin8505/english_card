"""#1679 (owner 12/14 「2 只做像人手的」): 35B looks at every animation in the deck now and scores how human-like the
hamster's paws look. Three frames (25 %, 50 %, 85 % of the clip) go side by side in one picture, one 35B call per word.

    python hands_scan.py          # -> humanhands.json {word: {score 0-10, human: bool, reason, set}}
Score >= 6 (or human = yes) puts the word on the redo list (humanhands_list.json).
"""
import base64, io, json, re, sys, time, urllib.request
from pathlib import Path
from PIL import Image, ImageSequence
import judge

HERE = Path(__file__).resolve().parent
PICK = HERE / 'out2' / 'anim_pick.json'
OUT = HERE / 'humanhands.json'
LIST = HERE / 'humanhands_list.json'
THRESHOLD = 6

Q = ('These are three frames from one short clip of a cartoon hamster. Look only at the hamster\'s front paws.\n'
     'A real hamster has tiny round pink paws. A bad picture shows human-like hands: long separate fingers, knuckles, '
     'a thumb, or fingers wrapped around an object like a person.\n'
     'Give "score" from 0 (tiny round hamster paws, or paws not visible) to 10 (clearly human hands with long fingers).\n'
     'Reply in JSON only: {"human": "yes|no", "score": 0, "reason": "under 15 words"}')


def strip(gif):
    fr = [f.convert('RGB') for f in ImageSequence.Iterator(Image.open(gif))]
    parts = [fr[int(x * (len(fr) - 1))] for x in (0.25, 0.5, 0.85)]
    w, h = parts[0].size
    im = Image.new('RGB', (w * 3, h))
    for i, f in enumerate(parts):
        im.paste(f, (i * w, 0))
    b = io.BytesIO()
    im.save(b, 'PNG')
    return base64.b64encode(b.getvalue()).decode()


def ask(url, img):
    body = {'messages': [{'role': 'user', 'content': [
        {'type': 'image_url', 'image_url': {'url': 'data:image/png;base64,' + img}},
        {'type': 'text', 'text': Q}]}],
        'temperature': 0, 'max_tokens': 120, 'chat_template_kwargs': {'enable_thinking': False}}
    req = urllib.request.Request(url + '/v1/chat/completions', json.dumps(body).encode(), {'Content-Type': 'application/json'})
    t0 = time.time()
    with urllib.request.urlopen(req, timeout=600) as r:
        txt = json.load(r)['choices'][0]['message']['content']
    time.sleep((time.time() - t0) * 0.25)  # GPU ≤ 80 %
    m = re.search(r'\{.*\}', txt, re.S)
    try:
        v = json.loads(m.group(0))
    except Exception:
        v = {'reason': txt[:80]}
    try:
        v['score'] = int(float(v.get('score', -1)))
    except (TypeError, ValueError):
        v['score'] = -1
    v['human'] = str(v.get('human', '')).lower().startswith('y')
    return v


def main():
    pick = json.loads(PICK.read_text(encoding='utf-8'))
    out = json.loads(OUT.read_text(encoding='utf-8')) if OUT.exists() else {}
    todo = [w for w in pick if w not in out]

    def work(url):
        for w in todo:
            gif = Path(pick[w]['webp']).with_suffix('.gif')
            v = ask(url, strip(gif))
            v['set'] = pick[w]['set']
            out[w] = v
            OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
            print(w, v['score'], v['human'], v.get('reason', ''), flush=True)
    if todo:
        judge.with_judge(work)
    lst = sorted((w for w, v in out.items() if v['human'] or v['score'] >= THRESHOLD), key=lambda w: -out[w]['score'])
    LIST.write_text(json.dumps({'note': '#1679 owner 「2 只做像人手的」: 35B human-like paws, score >= 6 or human=yes',
                                'words': lst}, ensure_ascii=False, indent=1), encoding='utf-8')
    print(len(out), 'scanned,', len(lst), 'human-like:', lst)


if __name__ == '__main__':
    main()
