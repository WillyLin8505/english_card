"""New French Top words, one command: word list -> delivery folders (owner 12/23, #1692/#1693).

    python lexicon/tools/deck/new_words/run.py --work <dir> --words <words_A_B.json> --range 1651-2000 --deliver <folder> [--usage "5h%,weekly%"]
Time / tokens (owner 12/23): every step's seconds go to <work>/timing_<range>.json; each batch gets stats_<a>_<b>.json in
--deliver (step seconds, seconds per word, AI subagents + tokens from ai_done/_usage.json, plan usage before/after from --usage).

<words_A_B.json> comes from pick2.py + finish2.py (lemma, pos, rank, guid, meaning_en, concrete). The work dir keeps every
intermediate file, so a rerun skips what is done. Steps (no AI budget unless marked):
  1 lexicon data (words.json)        2 fr.wiktionary pages (frhtml/)     3 second recording (find_audio2_fast: 50 titles a request)
  4 prep (sentences, related words, etymology)   5 Piper for sentences with no recording   6 kaikki English for related words
  7 AI text  [AI]  related-word English, etymology English, extra sentences for words with < 10:
       --ai claude (default): writes ai_todo/*.json and exits 10; Claude runs one Sonnet subagent per file (prompts in
         ai_todo/README.md), writing ai_done/<same name>; rerun -> merged (all marked AI). Claude spot-checks 50 before rerun.
       --ai qwen: Qwen (llama-server :8790) drafts into ai_done/, writes ai_review.json (50 random items) and exits 11;
         Claude checks them: <10 % wrong -> rerun with --accept; otherwise delete ai_done/ and rerun with --ai claude.
  8 per batch of --batch words (default 150): Piper for words with no second recording, build, word_check (fields, audio,
    examples, derived, forms; animation pending). A failing batch stops with exit 12 and the report path. Passing batches go to
    --deliver as notes_<a>_<b>.json + media_<a>_<b>/ + list_<a>_<b>.json (for animation storyboards) + word_check_<a>_<b>.json.
Exit 0 = all delivered.
"""
import argparse, glob, hashlib, json, os, random, re, shutil, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..'))
PIPER = os.path.join(ROOT, 'lexicon', 'raw-data', 'card879_piper')
PIPER_PY, PIPER_MODEL = os.path.join(PIPER, 'ttsenv', 'Scripts', 'python.exe'), os.path.join(PIPER, 'fr_FR-siwis-medium.onnx')
ap = argparse.ArgumentParser()
ap.add_argument('--work', required=True); ap.add_argument('--words', required=True); ap.add_argument('--range', required=True)
ap.add_argument('--deliver', required=True); ap.add_argument('--batch', type=int, default=150)
ap.add_argument('--ai', choices=['claude', 'qwen'], default='claude'); ap.add_argument('--accept', action='store_true')
ap.add_argument('--skip-audio2', action='store_true', help='do not wait for the Commons search: Piper stands in, --supplement swaps later')
ap.add_argument('--supplement', action='store_true', help='only: real recordings found since delivery -> guid_fields_<a>_<b>.json + media_<a>_<b>_audio2/')
ap.add_argument('--usage', help='plan usage now as "5h%%,weekly%%" (Claude reads get_usage); first run = before, last run = after')
a = ap.parse_args()
LO, HI = map(int, a.range.split('-'))
W = os.path.abspath(a.work); os.makedirs(W, exist_ok=True); os.chdir(W)
WORDS = os.path.abspath(a.words)
ENV = dict(os.environ, PYTHONIOENCODING='utf-8', WORDS=WORDS)
words = [o for o in json.load(open(WORDS, encoding='utf-8')) if LO <= o['rank'] <= HI]
j = lambda p, d=None: json.load(open(p, encoding='utf-8')) if os.path.exists(p) else d
dump = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
h16 = lambda t: hashlib.sha1(t.encode()).hexdigest()[:16]
# owner 12/23: time and token use per step. timing_<range>.json in the work dir adds up across reruns (the AI step exits
# and Claude reruns); each delivered batch gets stats_<a>_<b>.json. AI tokens: Claude writes ai_done/_usage.json
# {file: {"agents": n, "tokens": n, "model": "sonnet"}} from the subagents' reported usage.
TIMING = os.path.join(os.path.abspath(a.work), 'timing_%s.json' % a.range.replace('-', '_'))
os.makedirs(os.path.abspath(a.work), exist_ok=True)
TM = json.load(open(TIMING, encoding='utf-8')) if os.path.exists(TIMING) else {'steps': {}, 'usage': {}}
if a.usage:
    TM['usage'].setdefault('before', a.usage); TM['usage']['after'] = a.usage


class T:
    def __init__(s, name): s.n = name
    def __enter__(s): s.t = time.time()
    def __exit__(s, *e):
        TM['steps'][s.n] = round(TM['steps'].get(s.n, 0) + time.time() - s.t, 1)
        json.dump(TM, open(TIMING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)


def run(script, *args, env=None, cwd=None):
    print('>>', script, *args, flush=True)
    r = subprocess.run([sys.executable, os.path.join(HERE, script), *args], env=dict(ENV, **(env or {})), cwd=cwd or W)
    if r.returncode:
        sys.exit('step failed: %s (exit %d)' % (script, r.returncode))


def piper(todo):
    todo = [t for t in todo if not os.path.exists(os.path.join('piper', t['text_hash'] + '.mp3'))]
    if todo:
        dump(todo, 'piper_todo.json')
        subprocess.run([PIPER_PY, os.path.join(HERE, 'piper_run.py'), 'piper_todo.json', 'piper', PIPER_MODEL], check=True)


t0 = time.time()
# 1-3 downloads (each script skips what it already has)
have = j('words.json', {})
if any(o['lemma'] not in have for o in words):
    with T('1 字典'):
        run('fetch_words.py')
# the word list is the truth for rank / pos / guid: a word swapped out of the list shifts every later rank (12/23,
# micro-ordinateur -> alimentation left words.json one rank off), so sync it and drop words no longer listed
have, allw = j('words.json', {}), {o['lemma']: o for o in json.load(open(WORDS, encoding='utf-8'))}
lo_all, hi_all = min(o['rank'] for o in allw.values()), max(o['rank'] for o in allw.values())
for l in [l for l, v in have.items() if lo_all <= v['rank'] <= hi_all and l not in allw]:
    del have[l]
for l, o in allw.items():
    if l in have:
        have[l].update({k: o[k] for k in ('rank', 'pos', 'guid') if k in o})
dump(have, 'words.json')
if any(not os.path.exists('frhtml/%s.html' % o['lemma']) for o in words):
    with T('2 Wiktionnaire'):
        run('fetch_frwik.py')
a2 = j('audio2.json', {})
if any(o['lemma'] not in a2 for o in words) and not a.skip_audio2 and not a.supplement:
    with T('3 第二段發音'):
        run('find_audio2_fast.py', env={'RANGE': a.range})
if a.supplement:  # Piper stand-ins delivered earlier -> real recordings found since
    sent = j('delivered_audio2.json', {})
    for blo in range(LO, HI + 1, a.batch):
        bhi = min(blo + a.batch - 1, HI); t = '%d_%d' % (blo, bhi); out, md = {}, os.path.join(a.deliver, 'media_%s_audio2' % t)
        for o in words:
            f = (a2.get(o['lemma']) or {}).get('file')
            if blo <= o['rank'] <= bhi and f and str(sent.get(o['guid'], '')).startswith('frtop2_pp_'):
                os.makedirs(md, exist_ok=True); shutil.copy(os.path.join('audio2', f), os.path.join(md, f))
                out[o['guid']] = {'Audio2': '[sound:%s]' % f}; sent[o['guid']] = f
        if out:
            dump(out, os.path.join(a.deliver, 'guid_fields_%s.json' % t)); print('supplement', t, len(out))
    dump(sent, 'delivered_audio2.json'); sys.exit(0)
# 4 prep
PREP = 'prep_%d_%d.json' % (LO, HI)
if not os.path.exists(PREP):
    with T('4 例句準備'):
        run('build_1500.py', '.', 'x.apkg', env={'RANGE': a.range, 'PREP': '1'})
    shutil.copy('prep.json', PREP)
P = j(PREP)
# 5 Piper for sentences
with T('5 Piper'):
    piper([{'text_hash': h16(x['text']), 'text': x['text']} for xs in P['ex'].values() for x in xs if not x['audio']])
# 6 kaikki English
shutil.copy(PREP, 'prep.json')
if not os.path.exists('gloss_todo_%d_%d.json' % (LO, HI)):
    with T('6 kaikki'):
        run('gloss_kaikki.py')
    shutil.copy('gloss_todo.json', 'gloss_todo_%d_%d.json' % (LO, HI))
# 7 AI text
tag = '%d_%d' % (LO, HI)
os.makedirs('ai_todo', exist_ok=True); os.makedirs('ai_done', exist_ok=True)
todo_g = j('gloss_todo_%s.json' % tag, [])
GL, ETY, EXTRA = j('gloss.json', {}), j('ety_en.json', {}), j('extra_examples.json', {})
need_g = [x for x in todo_g if x['word'] not in GL]
need_e = {k: v for k, v in P['ety'].items() if k not in ETY and v}
short = {l: len(v) for l, v in P['ex'].items() if len(v) < 10 and l not in EXTRA}
jobs = {}
for i in range(0, len(need_g), 450):
    jobs['gloss_%s_%d.json' % (tag, i // 450)] = [{'id': k, 'word': x['word'], 'of': x['src'] if 'src' in x else x['of'], 'kind': x['kind']}
                                                  for k, x in enumerate(need_g[i:i + 450])]
ks = list(need_e)
for i in range(0, len(ks), 250):
    jobs['ety_%s_%d.json' % (tag, i // 250)] = {k: need_e[k] for k in ks[i:i + 250]}
if short:
    jobs['examples_%s.json' % tag] = {l: {'have': n, 'need': 10 - n, 'existing': [x['text'] for x in P['ex'][l]]} for l, n in short.items()}
PROMPTS = {
    'gloss': 'Each item {id, word, of, kind} is a synonym/antonym/derived word or expression on the French flashcard of `of`. Write ONE '
             'English gloss (<= 50 chars, idiomatic meaning for expressions, no parentheses, no final period). gloss null for Wiktionary '
             'labels, abbreviations, names/places, garbled or non-French text, rare obsolete coinages. Output [{"id","word","gloss"}] for EVERY id.',
    'ety': 'Object {headword: French etymology}. Faithful concise English translation (<= 300 chars), no invented facts; empty -> "". '
           'Output {headword: english} with the same keys.',
    'examples': 'Object {word: {need, existing}}. Write exactly `need` NEW natural everyday French sentences per word (6-14 words, common '
                'meaning, no real people), not duplicating `existing`, each with an English translation. Output {word: [{"text": French, '
                '"translation": {"text": English, "source": "ai"}, "status": "ok", "ai": true}]}.'}
open_jobs = {n: v for n, v in jobs.items() if not os.path.exists(os.path.join('ai_done', n))}
for n, v in open_jobs.items():
    if not os.path.exists(os.path.join('ai_todo', n)):
        dump(v, os.path.join('ai_todo', n))


def qwen(prompt, data):
    body = {'messages': [{'role': 'user', 'content': prompt + '\n\nInput:\n' + json.dumps(data, ensure_ascii=False) + '\n\nAnswer with JSON only.'}],
            'temperature': 0, 'max_tokens': 8000, 'chat_template_kwargs': {'enable_thinking': False}}
    t = time.time()
    r = json.load(urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8790/v1/chat/completions', json.dumps(body).encode(),
                                                                {'Content-Type': 'application/json'}), timeout=900))
    time.sleep((time.time() - t) * 0.25)  # GPU pacing (owner 12/7: <= 80 %)
    txt = r['choices'][0]['message']['content']
    return json.loads(txt[txt.find('[' if txt.lstrip().startswith('[') else '{'):])


_tq = time.time()
if open_jobs and a.ai == 'qwen':
    for n, v in open_jobs.items():
        kind = n.split('_')[0]
        out = []
        if kind == 'gloss':
            for i in range(0, len(v), 40):
                out += qwen(PROMPTS[kind], v[i:i + 40])
        else:
            out = {}
            items = list(v.items())
            for i in range(0, len(items), 20):
                out.update(qwen(PROMPTS[kind], dict(items[i:i + 20])))
        dump(out, os.path.join('ai_done', n))
    rev = []
    for n in jobs:
        d = j(os.path.join('ai_done', n))
        src = jobs[n]
        if n.startswith('gloss'):
            im = {x['id']: x for x in src}
            rev += [{'file': n, 'of': im.get(x['id'], {}).get('of'), 'word': x['word'], 'qwen': x['gloss']} for x in d]
        elif n.startswith('ety'):
            rev += [{'file': n, 'word': k, 'french': src.get(k), 'qwen': v} for k, v in d.items()]
    random.seed(1); dump(random.sample(rev, min(50, len(rev))), 'ai_review.json')
    print('Qwen drafts in ai_done/. Check ai_review.json (50 items): < 10 %% wrong -> rerun with --accept; else delete ai_done/ and rerun '
          'with --ai claude.'); sys.exit(11)
if open_jobs:
    open('ai_todo/README.md', 'w', encoding='utf-8').write(
        '# AI text for ranks %s — one Sonnet subagent per file\n\nFor each file below, read ai_todo/<file>, do the task, write ai_done/<file> '
        '(same name), then rerun run.py. Mark nothing yourself: the merge marks it AI. Then write ai_done/_usage.json '
        '{file: {"agents": 1, "tokens": <total_tokens the subagent reported>, "model": "sonnet"}} so stats count the cost.\n\n' % a.range +
        '\n'.join('- %s: %s' % (n, PROMPTS[n.split('_')[0]]) for n in open_jobs))
    print('AI step: %d files in %s\\ai_todo (see README.md). Run one Sonnet subagent per file, then rerun.' % (len(open_jobs), W))
    TM.setdefault('ai_wait_from', time.time()); json.dump(TM, open(TIMING, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    sys.exit(10)
if a.ai == 'qwen' and not a.accept and not os.path.exists('ai_accepted'):
    sys.exit('Qwen drafts not accepted yet: check ai_review.json, then rerun with --accept')
open('ai_accepted', 'w').write(time.ctime())
if 'ai_wait_from' in TM:  # Claude's subagents ran between the exit 10 and this rerun (wall time, other work included)
    TM['steps']['7 AI 文字（牆鐘，含等待）'] = round(time.time() - TM.pop('ai_wait_from'), 1)
TM['ai_usage'] = j(os.path.join('ai_done', '_usage.json'), TM.get('ai_usage', {}))
for n in jobs:
    d = j(os.path.join('ai_done', n))
    if n.startswith('gloss'):
        for x in d:
            GL[x['word']] = [x.get('gloss'), True]
    elif n.startswith('ety'):
        ETY.update({k: v for k, v in d.items() if k in jobs[n]})
    else:
        EXTRA.update(d)
        piper([{'text_hash': h16(x['text']), 'text': x['text']} for xs in d.values() for x in xs])
dump(GL, 'gloss.json'); dump(ETY, 'ety_en.json'); dump(EXTRA, 'extra_examples.json')
# 8 batches
os.makedirs(a.deliver, exist_ok=True)
for blo in range(LO, HI + 1, a.batch):
    bhi = min(blo + a.batch - 1, HI); t = '%d_%d' % (blo, bhi)
    if os.path.exists(os.path.join(a.deliver, 'notes_%s.json' % t)):
        continue
    bw = [o for o in words if blo <= o['rank'] <= bhi]
    bt = {}
    a2 = j('audio2.json', {}); a2p = j('audio2_piper.json', {})
    miss = [o['lemma'] for o in bw if not a2.get(o['lemma'], {}).get('file') and o['lemma'] not in a2p]
    if miss:  # Piper word recording, a different source from Audio; replaced later when a real one turns up
        todo = [{'text_hash': 'w2_' + h16(l), 'text': l} for l in miss]
        dump(todo, 'piper_a2.json')
        _t = time.time()
        subprocess.run([PIPER_PY, os.path.join(HERE, 'piper_run.py'), 'piper_a2.json', 'audio2_pp', PIPER_MODEL], check=True)
        bt['8a Piper 第二段'] = round(time.time() - _t, 1)
        for r in todo:
            f = 'frtop2_pp_' + r['text_hash'][3:] + '.mp3'
            shutil.copy('audio2_pp/%s.mp3' % r['text_hash'], 'audio2/' + f)
            a2p[r['text']] = {'file': f, 'from': 'piper', 'source_page': None, 'license': 'Piper fr_FR-siwis (synthetic)', 'artist': 'Piper TTS'}
        dump(a2p, 'audio2_piper.json')
    _t = time.time()
    run('build_1500.py', '.', 'out_%s.apkg' % t, env={'RANGE': '%d-%d' % (blo, bhi)})
    bt['8b 建卡'] = round(time.time() - _t, 1); _t = time.time()
    rep = os.path.join(W, 'wc_%s.json' % t)
    subprocess.run([sys.executable, os.path.join(ROOT, 'lexicon', 'tools', 'deck', 'word_check.py'), '--apkg', os.path.join(W, 'out_%s.apkg' % t),
                    '--pending', 'anim', '--report', rep, '--quiet'], env=ENV, cwd=ROOT)
    bt['8c word_check'] = round(time.time() - _t, 1)
    r = j(rep)
    bad = [x for x in r.get('for_owner', []) if any('動畫' not in p for p in x['problems'])]
    if bad:
        print('word_check failed for batch %s: %s' % (t, [(x['word'], x['problems']) for x in bad][:20]))
        print('fix (forms_1692.py MANUAL / manual.json in the work dir) and rerun'); sys.exit(12)
    m = j('media_%s.json' % t); md = os.path.join(a.deliver, 'media_' + t); os.makedirs(md, exist_ok=True)
    for k, v in m.items():
        shutil.copy(v, os.path.join(md, k))
    shutil.copy(rep, os.path.join(a.deliver, 'word_check_%s.json' % t))
    dump([{k: o[k] for k in ('rank', 'lemma', 'pos', 'guid', 'meaning_en', 'concrete')} for o in bw], os.path.join(a.deliver, 'list_%s.json' % t))
    sent = j('delivered_audio2.json', {})  # which Audio2 each guid got, for --supplement
    for n in j('notes_%s.json' % t):
        mm = re.search(r'\[sound:([^\]]+)\]', n['fields'].get('Audio2', ''))
        sent[n['guid']] = mm.group(1) if mm else ''
    dump(sent, 'delivered_audio2.json')
    shutil.copy('notes_%s.json' % t, a.deliver)  # last: its presence marks the batch delivered
    rs = TM['steps']; n_all = len(words)
    ai = TM.get('ai_usage', {})
    dump({'batch': t, 'words': len(bw), 'range_steps_s': rs, 'range_words': n_all, 'batch_steps_s': bt,
          'sec_per_word': round(sum(v for k, v in rs.items() if '牆鐘' not in k) / max(n_all, 1) + sum(bt.values()) / max(len(bw), 1), 2),
          'ai_subagents': sum(v.get('agents', 0) for v in ai.values()), 'ai_tokens': sum(v.get('tokens', 0) for v in ai.values()),
          'ai_usage_by_file': ai, 'plan_usage': TM['usage'], 'note': 'range_steps_s 為整段（%s）共用步驟；牆鐘含 Claude 其他工作' % a.range},
         os.path.join(a.deliver, 'stats_%s.json' % t))
    print('delivered', t, len(bw), 'words', len(m), 'media', flush=True)
print('all delivered in %.0f min' % ((time.time() - t0) / 60))
