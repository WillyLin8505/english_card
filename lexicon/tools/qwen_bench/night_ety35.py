"""Owner 12/6 「好，今晚重做」: redo the French deck's 991 etymology translations with Qwen 35B at night.

35B needs the GPU the 4B tagger uses and ~20 GB RAM, so for ~1 hour it:
  pauses Grokbot (no new CLIs) and Qwen, turns the GPU guard off, stops our 4B llama-server,
  starts 35B on :8793 (:8791 is photo_tidy_up's laptop_ai), translates, then ALWAYS puts everything back (4B via start_llm.py, guard, resume).

    python night_ety35.py            # full run (Task Scheduler EnglishCard_Ety35, 00:30)
    python night_ety35.py --limit 3  # quick check
Output: out/ety_35b.json (lemma -> English), log lexicon/logs/night_ety35.log.
Card #1654 (12/8): after the etymologies it also answers out/deck_jobs_35b.json ([{id, system, user, max_tokens}])
into out/deck_jobs_35b_done.json (id -> reply): French deck checks and AI synonym/antonym fills."""
import json, os, re, subprocess, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent / 'out' / 'ety_35b.json'
LOG = ROOT / 'lexicon' / 'logs' / 'night_ety35.log'
JOBS = Path(__file__).resolve().parent / 'out' / 'deck_jobs_35b.json'
JOBS_DONE = Path(__file__).resolve().parent / 'out' / 'deck_jobs_35b_done.json'
PREP = Path(__file__).resolve().parent / 'out' / 'ety_fr.json'  # the deck build's French etymologies (copied 12/6)
CFG = ROOT / 'lexicon' / 'tools' / 'dispatch_config.json'
LIB = Path(os.environ['LOCALAPPDATA']) / 'Programs' / 'Ollama' / 'lib' / 'ollama'
MODEL = Path(r'D:\models\qwen3.6-35b-a3b\Qwen3.6-35B-A3B-UD-Q4_K_M.gguf')
PORT = 8793  # 8791 belongs to photo_tidy_up's laptop_ai (12/7: 35B could not bind it)
SE = "Translate the French dictionary etymology into English. Faithfully, nothing added, nothing dropped. Reply with the translation only."
GUARD = ',\n  "qwen_gpu_guard": false,\n  "_qwen_gpu_guard_note": "night_ety35.py: off only while 35B runs; removed again when it ends"\n}\n'
sys.path.insert(0, str(ROOT / 'lexicon' / 'tools' / 'word_ladder_proto'))
import lab  # noqa: E402
api = lab.wl.api


def log(*a):
    line = time.strftime('%m-%d %H:%M:%S ') + ' '.join(str(x) for x in a)
    print(line, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def ps(cmd):
    return subprocess.run(['powershell', '-NoProfile', '-Command', cmd], capture_output=True, text=True).stdout.strip()


def healthy(port):
    try:
        with urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=5) as r:
            return json.load(r).get('status') == 'ok'
    except Exception:
        return False


def wait(port, secs):
    end = time.time() + secs
    while time.time() < end:
        if healthy(port):
            return True
        time.sleep(5)
    return False


def guard(off):
    s = CFG.read_text(encoding='utf-8')
    if off and 'qwen_gpu_guard' not in s:
        CFG.write_text(s.rstrip().rstrip('}').rstrip() + GUARD, encoding='utf-8')
    elif not off and 'qwen_gpu_guard' in s:  # match loosely: mac_sync may change line endings
        CFG.write_text(re.sub(r',\s*"qwen_gpu_guard": false,\s*"_qwen_gpu_guard_note": "[^"]*"\s*\}\s*$', '\n}\n', s), encoding='utf-8')
    json.loads(CFG.read_text(encoding='utf-8'))


def stop_4b():
    log(ps("$c = Get-NetTCPConnection -LocalPort 8790 -State Listen -ErrorAction SilentlyContinue; if ($c) { $s = $c.OwningProcess;"
           " $pp = (Get-CimInstance Win32_Process -Filter \"ProcessId=$s\").ParentProcessId;"
           " if ((Get-CimInstance Win32_Process -Filter \"ProcessId=$pp\").CommandLine -match 'start_llm\\.py') { Stop-Process -Id $pp -Force };"
           " Stop-Process -Id $s -Force; \"stopped 4B $s\" } else { 'no 4B running' }"))


def start_4b():
    # 12/7: the old `cmd /c start "title" ...` list form got its quoting mangled and the 4B never came back
    # (twice). Same call that works by hand: a new minimized console running cmd /k start_llm.py.
    ps(f"Start-Process cmd -ArgumentList '/k','python \"{ROOT / 'tagger' / 'start_llm.py'}\" >> "
       f"\"{ROOT / 'lexicon' / 'logs' / 'llm.log'}\" 2>&1' -WorkingDirectory '{ROOT / 'tagger'}' -WindowStyle Minimized")


def serve(env, vision=False):
    return subprocess.Popen([str(LIB / 'llama-server.exe'), '--model', str(MODEL), '--host', '127.0.0.1', '--port', str(PORT),
                             '-c', '8192', '-np', '1', '--fit', 'on', '--fit-target', '2048', '--jinja', '--no-webui',
                             '--reasoning', 'off', '--cache-ram', '1024']
                            + (['--mmproj', str(MODEL.parent / 'mmproj-F16.gguf'), '--image-max-tokens', '1024'] if vision else []),
                            env=env, stdout=open(ROOT / 'lexicon' / 'logs' / 'llm35b.log.out', 'a'),
                            stderr=open(ROOT / 'lexicon' / 'logs' / 'llm35b.log', 'a'), creationflags=0x08000000)


def main(limit=None):
    P = json.load(open(PREP, encoding='utf-8'))
    ety = {l: t for l, t in P['ety'].items() if t}
    done = json.loads(OUT.read_text(encoding='utf-8')) if OUT.exists() else {}
    todo = [l for l in ety if l not in done][:limit]
    jobs = json.loads(JOBS.read_text(encoding='utf-8')) if JOBS.exists() else []
    jdone = json.loads(JOBS_DONE.read_text(encoding='utf-8')) if JOBS_DONE.exists() else {}
    jtodo = [j for j in jobs if j['id'] not in jdone][:limit]
    log('start', len(todo), 'to do,', len(done), 'already done;', len(jtodo), 'deck jobs to do')
    if not todo and not jtodo:
        return
    # 12/8: ComfyUI (video session, :8188) may hold the GPU; 35B on top of it risks the 0x116 GPU-memory crash. Wait up to 2 h.
    for _ in range(25):
        # per-process GPU memory is N/A under WDDM, so: total used minus what our 4B normally holds (~5.4 GB)
        used = int(ps("nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits") or 0)
        if used < (6500 if healthy(8790) else 1500):
            break
        log(f'GPU busy ({used} MiB used, 4B', 'up)' if healthy(8790) else 'down)', '- waiting 5 min')
        time.sleep(300)
    else:
        log('GPU still busy after 2 h, skipping tonight')
        return
    srv = None
    # 12/8: put back only what this run changed — another session (video/ComfyUI) may have paused the 4B, the bots or the guard itself
    was_4b = healthy(8790)
    try:
        was_paused = set(json.loads((ROOT / 'lexicon' / 'state' / 'paused_agents.json').read_text(encoding='utf-8')))
    except Exception:
        was_paused = set()
    was_guard_off = 'qwen_gpu_guard' in CFG.read_text(encoding='utf-8')
    log('before: 4B', 'up' if was_4b else 'down', '| paused', sorted(was_paused), '| guard off' if was_guard_off else '| guard on')
    try:
        api('POST', '/api/agents/Grokbot/pause', {'by': 'night_ety35'})
        api('POST', '/api/agents/Qwen/pause', {'by': 'night_ety35'})
        guard(True)
        stop_4b()
        time.sleep(5)
        cuda = LIB / 'cuda_v12'
        env = dict(os.environ, PATH=f'{cuda};{LIB};' + os.environ['PATH'], GGML_BACKEND_PATH=str(cuda / 'ggml-cuda.dll'))
        srv = serve(env)
        if not wait(PORT, 600):
            log('35B did not start')
            return
        log('35B ready', ps("nvidia-smi --query-gpu=memory.used --format=csv,noheader"))
        t0 = time.time()
        for i, l in enumerate(todo, 1):
            b = {'messages': [{'role': 'system', 'content': SE}, {'role': 'user', 'content': ety[l]}], 'temperature': 0,
                 'max_tokens': 400, 'chat_template_kwargs': {'enable_thinking': False}}
            try:
                with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%d/v1' % PORT + '/chat/completions', json.dumps(b).encode(),
                                                                   {'Content-Type': 'application/json'}), timeout=300) as r:
                    a = json.load(r)['choices'][0]['message']['content'].strip()
            except Exception as e:
                log('fail', l, e)
                continue
            done[l] = a
            if i % 25 == 0 or i == len(todo):
                OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding='utf-8')
                log(f'{i}/{len(todo)}', round(time.time() - t0), 's')
            if time.localtime().tm_hour == 6 and time.localtime().tm_min >= 30:
                log('06:30 reached, stopping; the rest waits for the next run')
                break
        OUT.write_text(json.dumps(done, ensure_ascii=False, indent=1), encoding='utf-8')
        t0 = time.time()
        for i, j in enumerate(jtodo, 1):
            if time.localtime().tm_hour == 6 and time.localtime().tm_min >= 30:
                log('06:30 reached, stopping deck jobs; the rest waits for the next run')
                break
            b = {'messages': [{'role': 'system', 'content': j['system']}, {'role': 'user', 'content': j['user']}], 'temperature': 0,
                 'max_tokens': j.get('max_tokens', 300), 'chat_template_kwargs': {'enable_thinking': False}}
            try:
                with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%d/v1/chat/completions' % PORT, json.dumps(b).encode(),
                                                                   {'Content-Type': 'application/json'}), timeout=300) as r:
                    jdone[j['id']] = json.load(r)['choices'][0]['message']['content'].strip()
            except Exception as e:
                log('job fail', j['id'], e)
                continue
            if i % 50 == 0 or i == len(jtodo):
                JOBS_DONE.write_text(json.dumps(jdone, ensure_ascii=False, indent=0), encoding='utf-8')
                log(f'jobs {i}/{len(jtodo)}', round(time.time() - t0), 's')
        JOBS_DONE.write_text(json.dumps(jdone, ensure_ascii=False, indent=0), encoding='utf-8')
        # Owner 12/8 「不用判圖了 只要翻譯就好」: the 12/7 GIF-still judging step (35B vision) was removed after one run
        # (results: out2/keys/judge35.json). serve(vision=True) stays for a future need.
    finally:
        if srv:
            srv.kill()
            srv.wait()
        time.sleep(3)
        if was_4b and not healthy(8790):
            start_4b()
        ok = wait(8790, 600) if was_4b else True
        if not was_guard_off:
            guard(False)
        for a in ('Qwen', 'Grokbot'):
            if a not in was_paused:
                api('POST', f'/api/agents/{a}/resume', {'by': 'night_ety35'})
        log('restored: 4B healthy' if ok else 'restored, BUT 4B NOT HEALTHY after 10 min', '| done', len(done), 'of', len(ety))


if __name__ == '__main__':
    main(int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[1] == '--limit' else None)
