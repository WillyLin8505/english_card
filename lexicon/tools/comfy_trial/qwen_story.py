"""#1679 (owner 12/14 「A 倉鼠動作」): Qwen (4B on :8790) writes one storyboard per word -> scenespaw.json.

Rules from the owner (via Card Manager): actions a real hamster can do (lean down and drink, hold a small thing against
its chest, sit on, climb into, sniff, nibble, push, lie down), never a paw gripping a tool; closed round paws; real
physics; the start still already shows the action, the clip only adds a small motion; "standing with open arms /
waving" at most 1 in 10 words. Claude reads 1 in 5 of the results.

    python qwen_story.py crayon lampe prendre livre manger   # some words
    python qwen_story.py all                                  # every word that has an animation now (anim_pick.json)
"""
import json, re, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'scenespaw.json'
URL = 'http://127.0.0.1:8790/v1/chat/completions'
SETS = ['100', '200', 'fix', 'rest', 'fix2']

import mascot as ms  # #1679: animal, abilities and tone from mascots/<name>.json (--mascot)

# Card Manager 12/14, playbook 通則 2 (interaction ladder): pick the first rung that shows the word, never go below 6.
PROMPT = ('''You write one storyboard for a 3-second animated clip that teaches the French word "{w}" ({pos}: {gloss}).
The only character is one small ''' + ms.M['tone'].split(',')[0] + ' ' + ms.N + ''' (more ''' + ms.M['crowd_word'] + ''' only if the word needs people).

Choose the action from this ladder, top first; stop at the first rung that makes the meaning clear:
1. Something a real ''' + ms.N + ''' does in its own world.
2. Using its mouth: carry, bite, nibble, drink.
3. Using its whole body: sit on, lie on, climb into, push, lean against.
4. Using its own limbs only in ways it really can: ''' + '; '.join(ms.M['can_do']) + '''.
5. Looking at, sniffing or reacting to the thing (use this for at most 1 in 10 words).
6. If none works, reply {{"scene": "NONE", "action": "NONE", "check": "why"}}.

Rules:
- NEVER: ''' + '; '.join(ms.M['cannot_do']) + '''.
- The ''' + ms.M['contact_part'] + ''' are tiny and round. Never waving, never standing still with arms open.
- Real physics: every object rests on the table or ground or is held against the body; nothing floats.
- "scene" describes the FIRST frame with the action ALREADY happening and what the ''' + ms.N + ''' touches.
- "action" is ONE small motion that continues it (one sentence, under 25 words).
- "check" says in under 12 words what a viewer must see.
- The scene and action must make the meaning of "{w}" clear. Use the object or place itself, big and clearly visible.
- Keep it ''' + ms.M['tone'] + '''.

Examples (written for a hamster; use the same shape for the ''' + ms.N + '''):
{{"scene": "side view, a hamster on a kitchen table leaning down with its mouth in a small glass bowl of water", "action": "The hamster keeps drinking, its cheeks moving, the water rippling in the bowl.", "check": "a hamster drinking water from a bowl"}}
{{"scene": "a hamster lying curled up asleep in a tiny bed with a blanket over it, eyes closed", "action": "The hamster breathes slowly in its sleep, the blanket rising and falling.", "check": "a hamster sleeping in a bed"}}

Old idea for this word (may break the rules, only for the meaning): {old}

Reply in JSON only: {{"scene": "...", "action": "...", "check": "..."}}''')

BAD = re.compile(r'\b(holding a (pencil|pen|knife|fork|spoon|phone|brush|key)|grips?|gripping|waves?|waving|arms open|'
                 r'open arms|fingers?|hands?)\b', re.I)


def info():
    """word -> gloss/pos/old scene from the scene files (later sets win)."""
    d = {}
    for s in SETS:
        f = HERE / f'scenes{s}.json'
        for w, v in json.loads(f.read_text(encoding='utf-8')).items():
            old = d.get(w, {})
            d[w] = {'gloss': v.get('gloss') or old.get('gloss', ''), 'pos': v.get('pos') or old.get('pos', ''),
                    'old': (v.get('scene', '') + ' ' + v.get('action', '')).strip() or old.get('old', '')}
    return d


def ask(w, i, tries=3):
    msg = PROMPT.format(w=w, pos=i['pos'] or 'word', gloss=i['gloss'] or w, old=i['old'][:300] or '-')
    for t in range(tries):
        body = {'messages': [{'role': 'user', 'content': msg}], 'temperature': 0.2 + 0.3 * t, 'max_tokens': 300,
                'chat_template_kwargs': {'enable_thinking': False}}
        req = urllib.request.Request(URL, json.dumps(body).encode(), {'Content-Type': 'application/json'})
        t0 = time.time()
        with urllib.request.urlopen(req, timeout=300) as r:
            txt = json.load(r)['choices'][0]['message']['content']
        time.sleep((time.time() - t0) * 0.25)  # GPU ≤ 80 %
        m = re.search(r'\{.*\}', txt, re.S)
        try:
            v = json.loads(m.group(0))
        except Exception:
            continue
        if str(v.get('scene', '')).strip().upper() == 'NONE':  # ladder rung 6: no animation, keep the reason
            print(w, 'NONE:', v.get('check', ''), flush=True)
            return None
        if all(isinstance(v.get(k), str) and v[k].strip() for k in ('scene', 'action', 'check')) \
                and not BAD.search(v['scene'] + ' ' + v['action']):
            v['by'] = 'qwen 4B (AI), #1679'
            return v
    return None


def main(words):
    inf = info()
    if words == ['all']:
        words = list(json.loads((HERE / 'out2' / 'anim_pick.json').read_text(encoding='utf-8')))
    out = json.loads(OUT.read_text(encoding='utf-8')) if OUT.exists() else {}
    fail = []
    for w in words:
        v = ask(w, inf.get(w, {'gloss': '', 'pos': '', 'old': ''}))
        if v:
            out[w] = v
            OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
        else:
            fail.append(w)
        print(w, '->', (v or {}).get('scene', 'FAILED')[:110], flush=True)
    stand = [w for w in words if w in out and re.search(r'\bstand(s|ing)?\b', out[w]['scene']) and
             not re.search(r'\b(drink|sniff|nibbl|push|eat|lean|climb|peek|hug|carr)', out[w]['scene'] + out[w]['action'])]
    print(f'{len(words) - len(fail)} written, failed {fail}, just standing {len(stand)}/{len(words)} {stand}')


if __name__ == '__main__':
    main(sys.argv[1:])
