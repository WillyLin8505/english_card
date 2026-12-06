"""Compare local models on the project's translation tasks (owner 12/6: 35B vs 4B).

    python lexicon/tools/qwen_bench/bench.py build            # 100 items with human references
    python lexicon/tools/qwen_bench/bench.py run NAME URL     # e.g. run q4b http://127.0.0.1:8790
    python lexicon/tools/qwen_bench/bench.py report           # speed table + blind pairs for judging

Items (all references are human, is_ai = false):
  A 50 English senses -> short Traditional Chinese (Taiwan) gloss
  B 30 English example sentences -> Traditional Chinese (Taiwan)
  C 20 French example sentences -> English
Requests are sent one at a time (speed = one user waiting), temperature 0, no thinking."""
from __future__ import annotations

import json
import random
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out'
ITEMS = OUT / 'items.json'


def build() -> None:
    sys.path.insert(0, str(HERE.parents[1] / 'backend'))
    from sqlalchemy import text
    from app import db
    with db.session_scope() as s:
        a = s.execute(text(
            "SELECT l.lemma, l.pos, d.text, t.text FROM sense_translations t"
            " JOIN senses se ON se.id=t.sense_id JOIN lexemes l ON l.id=se.lexeme_id"
            " JOIN definitions d ON d.sense_id=se.id AND d.language='en'"
            " WHERE t.native_language='zh-TW' AND NOT t.is_ai AND l.language='en' AND l.status='full'"
            " AND length(d.text) BETWEEN 20 AND 160 ORDER BY md5(t.id::text || 'bench1') LIMIT 50")).all()
        b = s.execute(text(
            "SELECT e.text, x.text FROM example_translations x JOIN examples e ON e.id=x.example_id"
            " WHERE x.native_language='zh-TW' AND NOT x.is_ai AND e.language='en'"
            " AND length(e.text) BETWEEN 30 AND 140 ORDER BY md5(x.id::text || 'bench1') LIMIT 30")).all()
        c = s.execute(text(
            "SELECT e.text, x.text FROM example_translations x JOIN examples e ON e.id=x.example_id"
            " WHERE x.native_language='en' AND NOT x.is_ai AND e.language='fr'"
            " AND length(e.text) BETWEEN 30 AND 140 ORDER BY md5(x.id::text || 'bench1') LIMIT 20")).all()
    items = []
    for w, pos, d, ref in a:
        items.append({'id': f'A{len(items)}', 'kind': 'sense', 'ref': ref, 'prompt':
                      f'English word: "{w}" ({pos}). Meaning: {d}\nGive the Traditional Chinese translation of this '
                      f'one meaning as a learner\'s dictionary would: a few words, Taiwan usage (not Mainland). '
                      f'Reply with the translation only.'})
    for en, ref in b:
        items.append({'id': f'B{len(items)}', 'kind': 'en-zh', 'ref': ref, 'src': en, 'prompt':
                      f'Translate into natural Traditional Chinese as used in Taiwan (not Mainland wording). '
                      f'Reply with the translation only.\n\n{en}'})
    for fr, ref in c:
        items.append({'id': f'C{len(items)}', 'kind': 'fr-en', 'ref': ref, 'src': fr, 'prompt':
                      f'Translate this French sentence into natural English. Reply with the translation only.\n\n{fr}'})
    OUT.mkdir(exist_ok=True)
    ITEMS.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding='utf-8')
    print(len(a), len(b), len(c), '->', ITEMS)


def run(name: str, url: str) -> None:
    items = json.loads(ITEMS.read_text(encoding='utf-8'))
    out = OUT / f'{name}.json'
    done = json.loads(out.read_text(encoding='utf-8')) if out.exists() else {}
    for it in items:
        if it['id'] in done:
            continue
        body = {'messages': [{'role': 'user', 'content': it['prompt']}], 'temperature': 0, 'max_tokens': 300,
                'chat_template_kwargs': {'enable_thinking': False}}
        req = urllib.request.Request(url.rstrip('/') + '/v1/chat/completions', json.dumps(body).encode(),
                                     {'Content-Type': 'application/json'})
        t = time.time()
        with urllib.request.urlopen(req, timeout=600) as r:
            j = json.loads(r.read())
        sec = time.time() - t
        tim = j.get('timings') or {}
        done[it['id']] = {'answer': j['choices'][0]['message']['content'].strip(), 'sec': round(sec, 2),
                          'out_tokens': (j.get('usage') or {}).get('completion_tokens'),
                          'gen_tps': tim.get('predicted_per_second'), 'prompt_tps': tim.get('prompt_per_second')}
        out.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding='utf-8')
        print(it['id'], f'{sec:.1f}s', done[it['id']]['answer'][:60], flush=True)


def report() -> None:
    items = json.loads(ITEMS.read_text(encoding='utf-8'))
    runs = {p.stem: json.loads(p.read_text(encoding='utf-8')) for p in OUT.glob('*.json') if p.stem != 'items'
            and not p.stem.startswith('pairs')}
    for name, r in runs.items():
        secs = [v['sec'] for v in r.values()]
        tps = [v['gen_tps'] for v in r.values() if v.get('gen_tps')]
        print(f'{name}: {len(r)} items, avg {sum(secs)/len(secs):.2f}s/item, total {sum(secs)/60:.1f} min, '
              f'gen {sum(tps)/len(tps):.1f} tok/s' if tps else '')
    names = sorted(runs)
    if len(names) == 2:  # blind pairs: X/Y order varies by item, key kept apart
        pairs, key = [], {}
        for i, it in enumerate(items):
            a, b = names if i % 2 == 0 else names[::-1]
            pairs.append({'id': it['id'], 'kind': it['kind'], 'task': it['prompt'], 'reference': it['ref'],
                          'X': runs[a][it['id']]['answer'], 'Y': runs[b][it['id']]['answer']})
            key[it['id']] = {'X': a, 'Y': b}
        (OUT / 'pairs.json').write_text(json.dumps(pairs, ensure_ascii=False, indent=1), encoding='utf-8')
        (OUT / 'pairs_key.json').write_text(json.dumps(key, indent=1), encoding='utf-8')
        print('blind pairs ->', OUT / 'pairs.json')


if __name__ == '__main__':
    cmd = sys.argv[1]
    {'build': build, 'report': report}.get(cmd, lambda: run(sys.argv[2], sys.argv[3]))()
