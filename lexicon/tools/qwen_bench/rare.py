"""4B vs 35B on the hard part of the French deck (owner 12/6: 「重新验证 35B 有没有比较好」).

The deck build (v5) sent the dictionary's leftovers to Qwen 4B: rare single words and etymologies.
Its spot-check samples (126 words, 50 etymologies) are re-asked here with the very same prompts.

    python rare.py run q35b http://127.0.0.1:8791     # answers -> out/rare_q35b.json
    python rare.py pairs                              # blind pairs for judging (4B answers from v5)"""
import json, sys, time, urllib.request
from pathlib import Path

V5 = Path(r'C:\Users\USER\AppData\Local\Temp\claude\66e7c373b0193096\cb2a14ff-70e2-45e3-b249-7e64970e88db\scratchpad\deck\v5')
OUT = Path(__file__).resolve().parent / 'out'
SG = ("You are a French-English dictionary. Give the short English meaning (2-8 words) of the French word. "
      "If it is a proper name, an abbreviation, or you are not sure of its meaning, reply exactly UNKNOWN. Reply with the meaning only.")
SE = "Translate the French dictionary etymology into English. Faithfully, nothing added, nothing dropped. Reply with the translation only."
KIND = {'syn': 'a synonym', 'ant': 'an antonym', 'der': 'a related/derived term'}


def load():
    P = json.load(open(V5.parent / 'prep.json', encoding='utf-8'))
    ctx = {}
    for r in P['rel']:
        ctx.setdefault(r['w'], r)
    words = json.load(open(V5 / 'sample_gloss.json', encoding='utf-8'))
    etys = json.load(open(V5 / 'sample_ety.json', encoding='utf-8'))
    items = []
    for w in words:
        r = ctx[w]
        items.append({'id': 'W:' + w, 'system': SG, 'mt': 100, 'kind': 'word',
                      'user': 'French word: %s\n(It appears as %s of "%s".)' % (w, KIND[r['kind']], r['src'])})
    for l in etys:
        items.append({'id': 'E:' + l, 'system': SE, 'mt': 300, 'kind': 'ety', 'user': P['ety'][l]})
    return items


def run(name, url):
    out = OUT / f'rare_{name}.json'
    done = json.loads(out.read_text(encoding='utf-8')) if out.exists() else {}
    for it in load():
        if it['id'] in done:
            continue
        b = {'messages': [{'role': 'system', 'content': it['system']}, {'role': 'user', 'content': it['user']}],
             'temperature': 0, 'max_tokens': it['mt'], 'chat_template_kwargs': {'enable_thinking': False}}
        t = time.time()
        with urllib.request.urlopen(urllib.request.Request(url + '/v1/chat/completions', json.dumps(b).encode(),
                                                           {'Content-Type': 'application/json'}), timeout=600) as r:
            a = json.load(r)['choices'][0]['message']['content'].strip()
        done[it['id']] = {'answer': a, 'sec': round(time.time() - t, 2)}
        out.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding='utf-8')
    secs = [v['sec'] for v in done.values()]
    print(name, len(done), 'items', round(sum(secs) / len(secs), 2), 's/item')


def pairs():
    g4 = json.load(open(V5 / 'gloss_ai.json', encoding='utf-8'))
    e4 = json.load(open(V5 / 'ety_ai.json', encoding='utf-8'))
    q35 = json.loads((OUT / 'rare_q35b.json').read_text(encoding='utf-8'))
    pairs, key = [], {}
    for i, it in enumerate(load()):
        if it['id'] not in q35:  # run stopped early (owner 12/6: PC too slow)
            continue
        kind, k = it['id'].split(':', 1)
        four = (g4.get(k) or ['UNKNOWN'])[0] if kind == 'W' else e4.get(k, '')
        a, b = (four, q35[it['id']]['answer']), ('q4b', 'q35b')
        if i % 2:
            a, b = a[::-1], b[::-1]
        pairs.append({'id': it['id'], 'kind': it['kind'], 'task': it['system'] + '\n\n' + it['user'], 'X': a[0], 'Y': a[1]})
        key[it['id']] = {'X': b[0], 'Y': b[1]}
    (OUT / 'rare_pairs.json').write_text(json.dumps(pairs, ensure_ascii=False, indent=1), encoding='utf-8')
    (OUT / 'rare_key.json').write_text(json.dumps(key, indent=1), encoding='utf-8')
    print(len(pairs), 'pairs')


if __name__ == '__main__':
    {'run': lambda: run(sys.argv[2], sys.argv[3]), 'pairs': pairs}[sys.argv[1]]()
