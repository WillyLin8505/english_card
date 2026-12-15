"""#1679 12/15: redo the Q8-alone hand checks (frames 25 % and 50 %) of rejudge_q6.py.

The first run read 35B's bare 'no' answers as 'hands' (judge.hands only looked for JSON), so all 140 clips failed.
Uses the 35B already up on :8793 (held by rejudge_q6.py --hold); does not start or stop any model.
    python rehands.py
Updates rejudge_q6.json / rejudge_q6_detail.json in out2/ltxpaw_paw and out2/ltxpaw_paw_bench.
"""
import json, sys
from pathlib import Path
from PIL import Image, ImageSequence
sys.argv = [sys.argv[0], 'judge', '--set', 'paw', '--paw']
import ltx100 as L, judge  # noqa: E402

def work(URL):
  for d in (L.p.OUT / 'ltxpaw_paw', L.p.OUT / 'ltxpaw_paw_bench'):
      f, fd = d / 'rejudge_q6.json', d / 'rejudge_q6_detail.json'
      res = json.loads(f.read_text(encoding='utf-8'))
      det = json.loads(fd.read_text(encoding='utf-8'))
      tmp = d / '_frame.png'
      for k, v in det.items():
          if v.get('hands_fixed'):
              continue
          fr = [x.convert('RGB') for x in ImageSequence.Iterator(Image.open(d / 'clip' / f'{k}.gif'))]
          hands = []
          for c in (0.25, 0.5):
              fr[int(c * (len(fr) - 1))].save(tmp)
              hands.append(judge.hands(tmp, URL))
          v['hands_25_50'], v['hands_fixed'] = hands, True
          res[k] = int(L._yes(v) and not any(hands))
          f.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
          fd.write_text(json.dumps(det, ensure_ascii=False, indent=1), encoding='utf-8')
          print(d.name, k, res[k], hands, flush=True)


# 12/15: the first redo was cut off when the 3 h hold ended (74/123 + 0/17 done); runs its own 35B window now.
judge.with_judge(work, '35b')
print('done')
