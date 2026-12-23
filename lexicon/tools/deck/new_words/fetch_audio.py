"""Download the recordings offline_build.py planned (card #1701): plain file downloads, nothing else.

    python fetch_audio.py <audio_plan_A_B.json> <media dir>

Each plan entry of kind "download" has the Commons mp3 URL and the file name the card uses. Files already there are skipped.
Every request waits in the shared wikimedia_gate (1 request a second for the whole PC, shared 429 back-off), like the other
deck scripts. What could not be fetched goes to <media dir>/../audio_failed.json {file name: reason}; exit 0 either way
(pipeline.py decides: a failed second recording gets a Piper stand-in, a failed first recording fails word_check).
"""
import json, os, sys, urllib.error, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..', '..', 'backend')))
UA = {'User-Agent': 'english-card-deck-tool/1.0'}


def fetch(url, dest, gate):
    for _ in range(4):
        gate.wait_turn()
        try:
            data = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60).read()
            gate.succeeded()
            tmp = dest + '.part'
            open(tmp, 'wb').write(data)
            os.replace(tmp, dest)
            return ''
        except urllib.error.HTTPError as ex:
            if ex.code in (429, 503):
                gate.penalize(ex.headers.get('Retry-After'))
                continue
            return 'HTTP %d' % ex.code
        except Exception as ex:  # noqa: BLE001 - a network error is a reason, not a crash
            return type(ex).__name__
    return 'kept being refused (429/503)'


def main(argv=None):
    plan_path, media = (argv or sys.argv[1:])[:2]
    plan = json.load(open(plan_path, encoding='utf-8'))
    os.makedirs(media, exist_ok=True)
    todo = {n: p for n, p in plan.items() if p.get('kind') == 'download' and not os.path.exists(os.path.join(media, n))}
    failed = {}
    if todo:
        from app import wikimedia_gate as gate
        for i, (n, p) in enumerate(todo.items()):
            why = fetch(p['url'], os.path.join(media, n), gate)
            if why:
                failed[n] = why
            if i % 25 == 24:
                print(i + 1, 'of', len(todo), flush=True)
    json.dump(failed, open(os.path.join(os.path.dirname(os.path.abspath(media)), 'audio_failed.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('downloaded', len(todo) - len(failed), 'failed', len(failed), 'already there', len(plan) - len(todo))
    return 0


if __name__ == '__main__':
    sys.exit(main())
