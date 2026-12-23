"""Piper fr_FR-siwis for this session's own sentences (one thread, mono mp3). Runs in the ttsenv python.
    ttsenv/python piper_run.py todo.json outdir model.onnx"""
import json, os, sys
from pathlib import Path
import numpy as np, onnxruntime as ort, soundfile as sf
_o = ort.InferenceSession
def _one(*a, **k):
    so = ort.SessionOptions(); so.intra_op_num_threads = so.inter_op_num_threads = 1; k['sess_options'] = so; return _o(*a, **k)
ort.InferenceSession = _one
from piper import PiperVoice
todo, out, model = sys.argv[1:4]
out = Path(out); out.mkdir(exist_ok=True)
v = PiperVoice.load(model, use_cuda=False)
made = 0
for r in json.load(open(todo, encoding='utf-8')):
    d = out / (r['text_hash'] + '.mp3')
    if d.exists():
        continue
    ch = list(v.synthesize(r['text']))
    a = np.concatenate([c.audio_float_array for c in ch])
    if np.max(np.abs(a)) < 0.001:
        print('silent', r['text']); continue
    t = d.with_suffix('.tmp.mp3'); sf.write(str(t), a, ch[0].sample_rate, format='MP3'); os.replace(t, d); made += 1
print('made', made)
