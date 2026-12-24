"""Write Claude's verdicts for a batch: python judge_write.py <set> start|video "<word>=<try-or-seed>:<ok 1/0>:<why>;..."
start: value = try index (0-based) picked; video: value = seed. Merges into claude_judge_start.json / claude_judge.json."""
import json, sys
from pathlib import Path
D = Path(__file__).resolve().parent / 'out2' / f'ltx{sys.argv[1]}_paw_chibi'
start = sys.argv[2] == 'start'
f = D / ('claude_judge_start.json' if start else 'claude_judge.json')
v = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
for item in Path(sys.argv[3]).read_text(encoding='utf-8').split(';'):
    item = item.strip()
    if not item:
        continue
    w, rest = item.split('=', 1)
    n, ok, why = rest.split(':', 2)
    v[w.strip()] = {'ok': ok == '1', 'why': why.strip(), ('try' if start else 'seed'): int(n), 'by': 'Claude · 影片 GIF'}
f.write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding='utf-8')
print(len(v), 'verdicts,', sum(x['ok'] for x in v.values()), 'ok')
