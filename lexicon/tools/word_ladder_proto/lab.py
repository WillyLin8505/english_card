"""Word-ladder lab (owner 11/30 「自動測試再驗十種不同的版本，自動迭代」, card #1497).

Every version fills the SAME fixed senses, so only the way words are found differs. Words are judged blind by
two models (Opus and Sonnet; Codex and Cursor had no quota) that see one alphabetical word list per sense,
pooled over all versions, with decoys mixed in. Judgments are cached per (sense, word).

Fixed before the first run (don't change between versions):
  labels  A = replaces the word in ordinary sentences; B = only in some sentences, or other preposition / strength;
          N = related but clearly narrower or broader; X = wrong meaning, wrong part of speech, not natural English
  valid   = both judges say A or B;  wrong = neither does;  disputed = they differ
  score   = mean over senses of 50*min(valid,12)/12 + 50*levels/6 (levels = CEFR levels that hold a valid word),
            minus 100 * wrong / all words.  Within 2 points, the cheaper version wins.
  dev set = used for all ten versions;  test set = other words, only for the final check.

    python lab.py setup
    python lab.py round dev spec.json     # run the versions in spec.json (cards), judge new words, print the table
    python lab.py table dev
"""
import json, os, random, re, subprocess, sys, time, glob
import datetime as dt
import psutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.stdout.reconfigure(encoding='utf-8')
import word_ladder as wl

LAB = os.path.join(wl.OUT, 'lab')
REL = 'lexicon/raw-data/word_ladder/lab'
AG = os.path.join(wl.ROOT, 'lexicon', 'logs', 'agents')
TP = dt.timezone(dt.timedelta(hours=8))
MODELS = {'haiku': ('claude-haiku-5-5', 1), 'sonnet': ('claude-sonnet-5-5', 2), 'opus': ('claude-opus-5-5', 4)}
JUDGES = ('opus', 'sonnet')
POSZH = {'noun': '名詞', 'verb': '動詞', 'adjective': '形容詞'}


def jload(*p, default=None):
    f = os.path.join(LAB, *p)
    return json.load(open(f, encoding='utf-8')) if os.path.exists(f) else default


def jsave(obj, *p):
    f = os.path.join(LAB, *p)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    json.dump(obj, open(f + '.tmp', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    os.replace(f + '.tmp', f)


# ---------- fixed sets ----------
def setup():
    if os.path.exists(os.path.join(LAB, 'sets.json')):
        sys.exit('sets.json exists: the sets are fixed, not rebuilt')
    doc = json.load(open(os.path.join(wl.OUT, 'checked_batch_94_opus.json'), encoding='utf-8'))
    src = json.load(open(os.path.join(wl.OUT, 'qwen_batch_94.json'), encoding='utf-8'))
    gloss = {(e['word'], e['pos'], s['ssid']): s['gloss'].split(' / ')[0][:110]
             for e in src['entries'] for s in e['senses'] if s['ssid']}
    qw = {(e['word'], e['pos']): e for e in json.load(open(os.path.join(wl.OUT, 'qwen_batch_00.json'), encoding='utf-8'))['entries']}
    pool, cur = {}, None
    for line in open(os.path.join(wl.OUT, 'review_batch_94.txt'), encoding='utf-8'):
        m = re.match(r'([^\s/]+)/(noun|verb|adjective) [A-C][12]$', line.strip())
        if m:
            cur = (m[1], m[2])
        elif line.startswith(' pool:'):
            pool[cur] = [x.split(':')[0] for x in line[6:].split() if not x.endswith('~')]
    rng = random.Random(1497)
    by = {}
    for w in doc['words']:
        by.setdefault(w['pos'], []).append(w)
    sets, used, n = {}, set(), 0
    for name in ('dev', 'test'):
        sets[name] = {}
        for pos, k in (('noun', 6), ('verb', 6), ('adjective', 4)):
            opts = sorted((w for w in by[pos] if w['word'] not in used), key=lambda w: w['word'])
            for w in rng.sample(opts, k):
                used.add(w['word'])  # a word is in one set only, whatever its part of speech
                key = (w['word'], pos)
                for s in [s for s in w['senses'] if s.get('zh') and not s.get('shared')][:4]:
                    n += 1
                    e = qw.get(key) or {'senses': []}
                    same = [x for x in e['senses'] if s['ssid'] and x['ssid'] == s['ssid']]
                    cands = [c.split('|')[0] for x in (same or e['senses']) for c in x['cands'] if '|adv<-' not in c]
                    sets[name][str(n)] = {'word': w['word'], 'pos': pos, 'zh': s['zh'],
                                          'gloss': gloss.get((w['word'], pos, s['ssid']), ''),
                                          'qwen': list(dict.fromkeys(cands))[:40], 'pool': pool.get(key, [])}
    jsave(sets, 'sets.json')
    for name, d in sets.items():
        print(name, len({(x['word'], x['pos']) for x in d.values()}), 'entries', len(d), 'senses:',
              ' '.join(dict.fromkeys(x['word'] + '/' + x['pos'][0] for x in d.values())))


# ---------- cards ----------
def free_agents(n):
    busy = {b['agent'] for b in wl.api('GET', '/api/schedule/board')['bots']
            if b.get('doing') or b.get('assigned') or b.get('paused')}
    return [a for a in (f'Claude CLI {i}' for i in range(27, 4, -1)) if a not in busy][:n]


def start_card(title, body, model, agent):
    mid, diff = MODELS[model]
    t = wl.api('POST', '/api/tasks', {'title': title, 'detail': body, 'kind': 'once', 'status': 'queued', 'difficulty': diff,
                                      'difficulty_reason': f'測試指定 {model}', 'by': 'Claude · Manager', 'requested_by': 'owner'})
    i = t['id']
    pf = os.path.join(AG, f'card{i}.prompt.md')
    open(pf, 'w', encoding='utf-8').write(
        f'# 卡 #{i}：{title}\n\n一次性卡｜難度 {diff}\n\n## 卡片內容\n{body}\n\n## 規則\n- 只做這張卡。不用讀 PROJECT_MAP，'
        '也不用跑 golden／QC（沒有改詞庫資料）。卡片明寫由你自己判斷和寫中文，不用 Qwen，也不要呼叫其他模型或用程式挑字。\n'
        '- 不要讀 lab 資料夾裡其他檔案（會影響測試公平）。不要改程式、不要匯入資料庫。\n'
        '- 不要 commit/push；不要 git stash/reset/checkout --/restore/clean；不要讀 secrets。\n\n'
        f'## 結束前\n寫 lexicon/logs/agents/card{i}.result.md（≤ 6 行）：第一行「全部完成：…」加行數。\n')
    while psutil.virtual_memory().percent >= 80 or psutil.cpu_percent(2) >= 80:  # resource_guard's limit
        time.sleep(10)
    for _ in range(3):
        wl.api('POST', '/api/schedule/claim', {'agent': agent, 'task_id': i})
        r = subprocess.run([sys.executable, os.path.join(wl.ROOT, 'lexicon', 'tools', 'launch_agent.py'), '--card', str(i),
                            '--agent', agent, '--prompt', pf, '--model', mid], capture_output=True, cwd=wl.ROOT)
        if r.returncode == 0:
            print(f'  card {i} {model} {agent}: {title}', flush=True)
            return i
        time.sleep(3)
    raise RuntimeError(f'card {i} not started: ' + (r.stdout + r.stderr).decode('cp950', 'replace')[-300:])


def run_jobs(jobs, timeout=2400):
    """jobs: [{tag, title, body, out, model, n}] -> {tag: {card, usage}}; runs them in parallel, at most 6 at once."""
    todo, live, done = list(jobs), {}, {}
    while todo or live:
        if todo and len(live) < 6:
            for agent in [a for a in free_agents(6 - len(live)) if a not in {x['agent'] for x in live.values()}]:
                if not todo:
                    break
                j = todo.pop(0)
                j.update(agent=agent, t0=time.time())
                j['card'] = start_card(j['title'], j['body'], j['model'], agent)
                live[j['tag']] = j
        time.sleep(10)
        for tag, j in list(live.items()):
            pid = {}
            try:
                pid = json.load(open(os.path.join(AG, f"card{j['card']}.pid.json"), encoding='utf-8'))
            except (OSError, ValueError):
                pass
            ended = not psutil.pid_exists(pid.get('pid', -1))
            res = os.path.exists(os.path.join(AG, f"card{j['card']}.result.md"))
            if ended and res and os.path.exists(j['out']):
                done[tag] = {'card': j['card'], **usage(j['card'], MODELS[j['model']][0])}
            elif (ended and time.time() - j['t0'] > 60) or time.time() - j['t0'] > timeout:
                done[tag] = {'card': j['card'], 'error': 'ended without output' if ended else 'timeout'}
                wl.api('PUT', f"/api/tasks/{j['card']}", {'status': 'blocked', 'progress': '測試卡沒有輸出，不重跑',
                                                          'by': 'Claude · Manager'})
            else:
                continue
            print(f"  done {tag}: {done[tag]}", flush=True)
            del live[tag]
    return done


def usage(card, want_model, hours=3):
    """Tokens of the Claude transcript whose first prompt names this card's result file; flags a wrong model.
    (By card, not by output file: a rerun writes the same file name, and test V8 got the invalid run's tokens.)"""
    outname = f'card{card}.result.md'
    best = {'error_usage': 'transcript not found'}
    for f in glob.glob(os.path.expanduser('~/.claude/projects/*/*.jsonl')):
        if time.time() - os.path.getmtime(f) > hours * 3600:
            continue
        first, per, model, ts = '', {}, set(), []
        for line in open(f, encoding='utf-8', errors='replace'):
            try:
                d = json.loads(line)
            except ValueError:
                continue
            m = d.get('message') or {}
            if d.get('type') == 'user' and not first:
                first = json.dumps(m, ensure_ascii=False)
                if outname not in first or len(first) > 60000:
                    break
            if d.get('timestamp'):
                ts.append(d['timestamp'])
            if d.get('type') == 'assistant' and m.get('usage'):
                per[m.get('id')] = m['usage']
                model.add(m.get('model'))
        if outname in first and len(first) <= 60000 and per:
            g = lambda k: sum((u.get(k) or 0) for u in per.values())
            a, b = [dt.datetime.fromisoformat(x.replace('Z', '+00:00')) for x in (min(ts), max(ts))]
            best = {'models': sorted(x for x in model if x), 'cw': g('cache_creation_input_tokens'),
                    'cr': g('cache_read_input_tokens'), 'out': g('output_tokens'),
                    'min': round((b - a).total_seconds() / 60, 1)}
            if best['models'] != [want_model]:
                best['error_model'] = f'wanted {want_model}'
    return best


# ---------- versions ----------
def clean(q, words):
    """Same cleaning for every version: single lowercase words, no headword, forms or spelling doubles."""
    out = []
    for w, zh, g in words:
        w = w.strip().lower()
        if not re.fullmatch(r'[a-z]+', w) or w == q['word'] or w in {x[0] for x in out}:
            continue
        if wl.inflection_of(w, q['pos'], [q['word']] + [x[0] for x in out]) or wl.spelling_variant(w, q['word']) \
                or any(wl.spelling_variant(w, x[0]) for x in out):
            continue
        out.append((w, zh, g))
    return out


def question(i, q, show):
    line = f"{i}\t{q['word']}（{POSZH[q['pos']]}）\t{q['zh']}" + (f" [{q['gloss']}]" if q['gloss'] else '')
    return line + (('\t候選：' + ' '.join(show)) if show else '')


def write_input(inp, part, qs, shown):
    """Questions numbered 1..n on every card (models renumber lists that start elsewhere: test V7, judge round 2)."""
    open(inp, 'w', encoding='utf-8').write(
        '\n'.join(question(k, qs[i], shown[i]) for k, i in enumerate(part, 1)) + '\n')
    json.dump({str(k): i for k, i in enumerate(part, 1)}, open(inp.replace('.in.txt', '.map.json'), 'w'))


def to_ids(rows, out):
    """Local question numbers -> ids of the set; files written before the map existed already use the ids."""
    f = out.replace('.out.tsv', '.map.json')
    if not os.path.exists(f):
        return rows
    m = json.load(open(f))
    if set(rows) - set(m):
        raise RuntimeError(f'unknown question numbers {sorted(set(rows) - set(m))[:5]} in {os.path.basename(out)}')
    return {m[k]: v for k, v in rows.items()}


def parse(path):
    rows = {}
    for line in open(path, encoding='utf-8-sig').read().splitlines():
        f = line.split('\t')
        if not f[0].strip().isdigit():
            continue
        ws = []
        for tok in (f[1].replace('|', ' ').split() if len(f) > 1 else []):
            m = re.match(r"^([A-Za-z]+)(?:=([^:]*))?(?::([A-Za-z0-9]))?$", tok)
            if m:
                ws.append((m[1], m[2] or '', (m[3] or '').upper()))
        rows.setdefault(f[0].strip(), []).extend(ws)
    return rows


def parse_shown(inp, out):
    """parse() for answers about shown words. If the model renumbered the questions (judge round 2, Sonnet: 1-15),
    map the rows back by order, but only when every row holds exactly its question's words; else use nothing."""
    want = [(l.split('\t')[0], set(l.rstrip('\n').split('候選：')[-1].split()) if '候選：' in l else set())
            for l in open(inp, encoding='utf-8') if l.strip()]
    rows = parse(out)
    if set(rows) == {i for i, _ in want}:
        return rows
    lines = [l for l in open(out, encoding='utf-8-sig').read().splitlines() if l.split('\t')[0].strip().isdigit()]
    ids = [l.split('\t')[0].strip() for l in lines]
    if len(lines) == len(want) == len(rows) and all({w.lower() for w, _, _ in rows[k]} == {x.lower() for x in ws}
                                                    for k, (_, ws) in zip(ids, want)):
        print(f'  renumbered answer mapped back by row order (all words match): {os.path.basename(out)}', flush=True)
        return {i: rows[k] for k, (i, _) in zip(ids, want)}
    print(f'  !! question numbers differ and cannot be mapped back: {os.path.basename(out)}', flush=True)
    return {}


def source_words(setname, vid, i):
    """Words of a finished version ('V2') or of one of its raw answers before filtering ('raw:V7:1' = stage 1)."""
    if not vid.startswith('raw:'):
        return [x[0] for x in jload(setname, f'{vid}.json')['words'].get(i, [])]
    _, v, st = vid.split(':')
    rows = {}
    for f in sorted(glob.glob(os.path.join(LAB, 'io', f'{setname}_{v}_s{st}p*.out.tsv'))):
        rows.update(to_ids(parse(f), f))
    if i not in rows:  # test V8 silently lost its Sonnet words when V7 had failed
        raise RuntimeError(f'{vid} has no answer for question {i}')
    return [x[0] for x in clean(jload('sets.json')[setname][i], rows.get(i, []))]


def extra_cards(setname, v):
    """Cards of reused sources: 'V0' = all its cards, 'V7:1' = only its stage 1."""
    out = []
    for e in v.get('extra', []):
        vid, _, st = e.partition(':')
        out += [c for c in jload(setname, f'{vid}.json')['cards'] if not st or c['stage'] == int(st)]
    return out


def run_version(setname, v):
    """One version = stages run in order; each stage is one prompt on one model, split over `split` cards.
    cands: none | pool | qwen | prev (words of the stage before) | [version ids] (their union).
    keep: labels kept from 'word:label' answers (grading stages); mode 'grade' keeps only words that were shown."""
    qs = jload('sets.json')[setname]
    prev, meta = None, []
    for k, st in enumerate(v['stages'], 1):
        ids, split, jobs = list(qs), st.get('split', 1), []
        shown = {}
        for i in ids:
            c = st.get('cands', 'none')
            if c in ('pool', 'qwen'):
                shown[i] = qs[i][c]
            elif c == 'prev':
                shown[i] = [w for w, _, _ in prev[i]]
            elif isinstance(c, list):
                shown[i] = sorted({w for vid in c for w in source_words(setname, vid, i)})
            else:
                shown[i] = []
        for p in range(split):
            part = ids[len(ids) * p // split:len(ids) * (p + 1) // split]
            base = f"{setname}_{v['id']}_s{k}p{p + 1}"
            inp, out = os.path.join(LAB, 'io', base + '.in.txt'), os.path.join(LAB, 'io', base + '.out.tsv')
            os.makedirs(os.path.dirname(inp), exist_ok=True)
            if os.path.exists(out):
                raise RuntimeError(out + ' exists: use a new version id')
            write_input(inp, part, qs, shown)
            body = (f'只讀 {REL}/io/{base}.in.txt（{len(part)} 題），只寫 {REL}/io/{base}.out.tsv。'
                    '每題一行：編號、英文字（詞性）、這個意思的中文 [英文定義，和中文不一致時以中文為準]'
                    + ('、候選字' if any(shown.values()) else '') + '。\n' + st['prompt'] +
                    f'\n輸出 {len(part)} 行，每個編號剛好一行，編號照抄、不要重新編號，欄位用 Tab 分隔；沒有字就寫「編號<TAB>-」。寫完核對行數和編號。')
            jobs.append({'tag': base, 'title': f"[上下游測試] {setname} {v['id']} 第 {k} 步（{p + 1}/{split}）",
                         'body': body, 'out': out, 'model': st['model']})
        done = run_jobs(jobs)
        for j in jobs:
            meta.append({'stage': k, 'model': st['model'], **done[j['tag']]})
            if 'error' in done[j['tag']]:
                raise RuntimeError(f"{j['tag']}: {done[j['tag']]}")
        rows = {}
        for j in jobs:
            rows.update(to_ids(parse_shown(j['out'].replace('.out.tsv', '.in.txt'), j['out'])
                               if st.get('mode') == 'grade' else parse(j['out']), j['out']))
        miss = [i for i in ids if i not in rows]
        if miss:
            raise RuntimeError(f'stage {k}: no line for {miss}')
        keep = set(st.get('keep', ''))
        cur = {}
        for i in ids:
            ws = rows.get(i, [])
            if st.get('mode') == 'grade':
                ws = [x for x in ws if x[0].lower() in set(shown[i])]
            if keep:
                ws = [x for x in ws if x[2] in keep]
            cur[i] = clean(qs[i], ws)
        prev = cur
    wall = {}
    for m in meta:  # stages run one after another, cards of one stage side by side
        wall[m['stage']] = max(wall.get(m['stage'], 0), m.get('min', 0))
    jsave({'id': v['id'], 'desc': v['desc'], 'words': prev, 'cards': meta, 'wall': round(sum(wall.values()), 1),
           'extra': v.get('extra', [])}, setname, f"{v['id']}.json")


# ---------- blind judging ----------
RUBRIC = ('你是英文用字評分者。每題一行：編號、英文字（詞性）、這個意思的中文 [英文定義，和中文不一致時以中文為準]、候選字。'
          '候選字按字母排列，裡面混有明顯錯誤的字，請逐字判斷，不要整行給一樣的分數。\n'
          '判斷「在原字用這個意思的句子裡，換成候選字會怎樣」（可以做正常的時態、單複數變化）：\n'
          'A＝一般句子都能換，意思一樣或很接近；\n'
          'B＝意思對，但只有部分句子能換，或要換介系詞，或強弱、正式程度不同；\n'
          'N＝有關，但範圍明顯較窄或較廣，換了意思會不一樣；\n'
          'X＝意思不對、詞性不對、句子不通，或不是現在會用的英文字。\n'
          '輸出每行：編號<TAB>字:標記 字:標記 …，編號照抄、不要重新編號，候選字每個都要標，不能增減。')
DECOYS = {'noun': 'table river elbow carrot invoice umbrella gravity pencil'.split(),
          'verb': 'whisper bake borrow sneeze paint divorce inherit swim'.split(),
          'adjective': 'wooden Tuesday-like spicy nuclear bald salty muddy'.split()}
DECOYS['adjective'] = [w for w in DECOYS['adjective'] if w.isalpha()]


def versions(setname):
    d = os.path.join(LAB, setname)
    return sorted((jload(setname, f) for f in os.listdir(d) if re.fullmatch(r'V\d+\w*\.json', f)),
                  key=lambda v: (int(re.sub(r'\D', '', v['id'])), v['id'])) if os.path.isdir(d) else []


def judge(setname):
    qs = jload('sets.json')[setname]
    need = {i: {x[0] for v in versions(setname) for x in v['words'].get(i, [])} for i in qs}
    n = 1 + len(glob.glob(os.path.join(LAB, 'io', f'{setname}_judge*_opus_p1.out.tsv')))
    rng = random.Random(n)
    jobs, asked = [], {}
    for jn in JUDGES:
        cache = jload(setname, f'judge_{jn}.json', default={})
        new = {i: sorted(w for w in ws if f'{i}|{w}' not in cache) for i, ws in need.items()}
        new = {i: ws for i, ws in new.items() if ws}
        if not new:
            continue
        for i in new:  # about one decoy in every second sense
            if random.Random(f'{n}{i}').random() < 0.5:
                d = random.Random(f'{i}{n}d').choice(DECOYS[qs[i]['pos']])
                if d not in need[i]:
                    new[i] = sorted(new[i] + [d])
        asked[jn] = new
        ids, total, run, parts = list(new), sum(map(len, new.values())), 0, [[], []]
        split = 2 if total > 500 else 1
        for i in ids:
            parts[min(split - 1, run * split // total)].append(i)
            run += len(new[i])
        for p, part in enumerate(parts[:split], 1):
            base = f'{setname}_judge{n}_{jn}_p{p}'
            inp, out = os.path.join(LAB, 'io', base + '.in.txt'), os.path.join(LAB, 'io', base + '.out.tsv')
            write_input(inp, part, qs, new)
            jobs.append({'tag': base, 'jn': jn, 'title': f'[上下游測試] {setname} 遮名評分 {n}（{jn} {p}/{split}）', 'out': out,
                         'model': jn, 'body': f'只讀 {REL}/io/{base}.in.txt（{len(part)} 題、{sum(len(new[i]) for i in part)} 個字），'
                         f'只寫 {REL}/io/{base}.out.tsv。\n{RUBRIC}\n寫完核對：行數對，每題的候選字都標了。'})
    if not jobs:
        return
    done = run_jobs(jobs)
    for jn in JUDGES:
        cache = jload(setname, f'judge_{jn}.json', default={})
        log = jload(setname, 'judge_log.json', default=[])
        got = {}
        for j in jobs:
            if j['jn'] == jn and os.path.exists(j['out']):
                got.update(to_ids(parse_shown(j['out'].replace('.out.tsv', '.in.txt'), j['out']), j['out']))
        miss = 0
        dec = [0, 0]
        for i, ws in asked.get(jn, {}).items():
            lab = {w.lower(): g for w, _, g in got.get(i, []) if g in 'ABNX' and g}
            for w in ws:
                if w not in need[i]:
                    dec[1] += 1
                    dec[0] += lab.get(w) in ('X', 'N')
                elif w in lab:
                    cache[f'{i}|{w}'] = lab[w]
                else:
                    miss += 1
        jsave(cache, setname, f'judge_{jn}.json')
        log.append({'round': n, 'judge': jn, 'decoys_rejected': dec, 'missing': miss,
                    'cards': [done[j['tag']] for j in jobs if j['jn'] == jn]})
        jsave(log, setname, 'judge_log.json')
        print(f'  judge {jn}: decoys rejected {dec[0]}/{dec[1]}, words without a label {miss}', flush=True)


def score(setname, v, details=False):
    qs = jload('sets.json')[setname]
    J = [jload(setname, f'judge_{jn}.json', default={}) for jn in JUDGES]
    tot = {'words': 0, 'valid': 0, 'wrong': 0, 'disputed': 0, 'unjudged': 0}
    pts, lev, wrong = [], [], []
    for i, q in qs.items():
        ok = []
        for w, *_ in v['words'].get(i, []):
            labs = [j.get(f'{i}|{w}') for j in J]
            if None in labs:
                tot['unjudged'] += 1
                continue
            tot['words'] += 1
            good = sum(x in 'AB' for x in labs)
            tot[('wrong', 'disputed', 'valid')[good]] += 1
            if good == 2:
                ok.append(w)
            elif good == 0:
                wrong.append(f"{q['word']}【{q['zh']}】→{w}({''.join(labs)})")
        levels = len({wl.level(w, q['pos']) for w in ok})
        lev.append(levels)
        pts.append(50 * min(len(ok), 12) / 12 + 50 * levels / 6)
    n = max(tot['words'], 1)
    r = {**tot, 'valid_per_sense': tot['valid'] / len(qs), 'levels': sum(lev) / len(qs),
         'score': sum(pts) / len(qs) - 100 * tot['wrong'] / n, 'wrong_rate': tot['wrong'] / n}
    if details:
        r['wrong_list'] = wrong
    return r


def table(setname):
    print(f'\n[{setname}] id | score | words | valid/sense | levels/sense | wrong | disputed | out tok | cache write | cache read | min | how')
    for v in versions(setname):
        s = score(setname, v)
        more = extra_cards(setname, v)
        cards = v['cards'] + more
        wall = round(v['wall'] + max([c.get('min', 0) for c in more] or [0]), 1)  # reused sources run side by side
        t = lambda k: sum(c.get(k, 0) for c in cards)
        flag = ' !!' + ';'.join(str(c[k]) for c in cards for k in ('error_model', 'error_usage') if k in c) \
            if any(k in c for c in cards for k in ('error_model', 'error_usage')) else ''
        print(f"{v['id']} | {s['score']:.1f} | {s['words']} | {s['valid_per_sense']:.1f} | {s['levels']:.2f} | {s['wrong_rate']:.1%} | "
              f"{s['disputed'] / max(s['words'], 1):.1%} | {t('out')} | {t('cw')} | {t('cr')} | {wall} | {v['desc']}"
              + (f" (unjudged {s['unjudged']})" if s['unjudged'] else '') + flag)
    J = [jload(setname, f'judge_{jn}.json', default={}) for jn in JUDGES]
    both = [k for k in J[0] if k in J[1]]
    if both:
        acc = [sum(J[x][k] in 'AB' for k in both) / len(both) for x in (0, 1)]
        agree = sum((J[0][k] in 'AB') == (J[1][k] in 'AB') for k in both) / len(both)
        print(f'judges: {len(both)} words, accept {JUDGES[0]} {acc[0]:.0%} / {JUDGES[1]} {acc[1]:.0%}, agree {agree:.0%}')


if __name__ == '__main__':
    wl.ts()
    cmd = sys.argv[1]
    if cmd == 'setup':
        setup()
    elif cmd == 'table':
        table(sys.argv[2])
    elif cmd == 'round':
        setname, spec = sys.argv[2], json.load(open(sys.argv[3], encoding='utf-8'))
        for v in spec:  # one version after another: clean timing and no clash over free CLI names
            if jload(setname, f"{v['id']}.json"):
                continue
            print(f"== {v['id']} {v['desc']}", flush=True)
            try:
                run_version(setname, v)
            except Exception as e:  # a failed version is reported, the others still run
                print(f"  !! {v['id']} failed: {e}", flush=True)
        judge(setname)
        table(setname)
