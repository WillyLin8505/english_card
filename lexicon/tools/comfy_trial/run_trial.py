"""Owner 12/6 「Comfy UI 应该就够用了，帮我下载并且实测」: local low-res GIFs for the Anki 聯想 cards.

ComfyUI (D:\\ComfyUI\\ComfyUI_windows_portable) + DreamShaper 8 (SD1.5) + AnimateDiff-Lightning 4-step.
The GPU is shared with our 4B llama-server (5.4 GB of 8 GB), so like night_ety35.py this:
pauses Grokbot and Qwen, turns the GPU guard off, stops the 4B, starts ComfyUI on :8188,
makes the GIFs, then ALWAYS stops ComfyUI and puts the 4B, guard and bots back.

    python run_trial.py                 # all PROMPTS
    python run_trial.py sept boire      # only these
Output: lexicon/tools/comfy_trial/out/<word>.gif + timing in out/times.json, log lexicon/logs/comfy_trial.log."""
import json, os, subprocess, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'qwen_bench'))
import night_ety35 as n  # noqa: E402  (stop_4b / start_4b / guard / wait / api / ps)

COMFY = Path(r'D:\ComfyUI\ComfyUI_windows_portable')
OUT = HERE / 'out'
n.LOG = n.ROOT / 'lexicon' / 'logs' / 'comfy_trial.log'
STYLE = ('cute kawaii chibi cartoon hamster, round fluffy body, big shiny eyes, pink cheeks, '
         'thick clean outlines, flat pastel colors, simple colorful background, children book illustration, ')
NEG = 'realistic, photo, ugly, deformed, extra limbs, text, watermark, blurry, dark, scary'
PROMPTS = {
    'sept': 'seven cute hamsters in sports jerseys jumping together on a green stadium field, cheering, confetti',
    'boire': 'a cute hamster gulping water from a giant glass in a sunny desert, water splashing, sweat drops',
    'courir': 'a cute hamster wearing sunglasses running very fast on a road, speed lines, trees passing',
    'ouvrir': 'a cute hamster opening a big door, gifts and sparkling stars bursting out, surprised happy face',
}


def post(path, body=None):
    req = urllib.request.Request('http://127.0.0.1:8188' + path, json.dumps(body).encode() if body else None,
                                 {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def graph(word, prompt, seed=7):
    return {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': 'DreamShaper_8_pruned.safetensors'}},
        '2': {'class_type': 'ADE_AnimateDiffLoaderGen1', 'inputs': {
            'model': ['1', 0], 'model_name': 'animatediff_lightning_4step_comfyui.safetensors',
            'beta_schedule': 'sqrt_linear (AnimateDiff)'}},
        '3': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['1', 1], 'text': STYLE + prompt}},
        '4': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['1', 1], 'text': NEG}},
        '5': {'class_type': 'EmptyLatentImage', 'inputs': {'width': 512, 'height': 384, 'batch_size': 16}},
        '6': {'class_type': 'KSampler', 'inputs': {
            'model': ['2', 0], 'positive': ['3', 0], 'negative': ['4', 0], 'latent_image': ['5', 0],
            'seed': seed, 'steps': 4, 'cfg': 1.0, 'sampler_name': 'euler', 'scheduler': 'sgm_uniform', 'denoise': 1.0}},
        '7': {'class_type': 'VAEDecode', 'inputs': {'samples': ['6', 0], 'vae': ['1', 2]}},
        '8': {'class_type': 'VHS_VideoCombine', 'inputs': {
            'images': ['7', 0], 'frame_rate': 8, 'loop_count': 0, 'filename_prefix': f'anki_{word}',
            'format': 'image/gif', 'pingpong': False, 'save_output': True}},
    }


def make(word, prompt):
    t0 = time.time()
    pid = post('/prompt', {'prompt': graph(word, prompt)})['prompt_id']
    while True:
        time.sleep(2)
        h = post(f'/history/{pid}')
        if pid in h:
            st = h[pid].get('status', {})
            if st.get('status_str') == 'error':
                raise RuntimeError(json.dumps(st.get('messages', []))[-800:])
            if st.get('completed'):
                break
        if time.time() - t0 > 900:
            raise TimeoutError('no result after 15 min')
    gifs = [g for o in h[pid]['outputs'].values() for g in o.get('gifs', [])]
    src = COMFY / 'ComfyUI' / 'output' / gifs[0].get('subfolder', '') / gifs[0]['filename']
    dst = OUT / f'{word}.gif'
    dst.write_bytes(src.read_bytes())
    return round(time.time() - t0, 1), dst.stat().st_size // 1024


def main(words):
    OUT.mkdir(exist_ok=True)
    times, proc = {}, None
    try:
        n.api('POST', '/api/agents/Grokbot/pause', {'by': 'comfy_trial'})
        n.api('POST', '/api/agents/Qwen/pause', {'by': 'comfy_trial'})
        n.guard(True)
        n.stop_4b()
        time.sleep(5)
        proc = subprocess.Popen([str(COMFY / 'python_embeded' / 'python.exe'), '-s', 'ComfyUI\\main.py',
                                 '--port', '8188', '--disable-auto-launch', '--preview-method', 'none'],
                                cwd=COMFY, stdout=open(n.ROOT / 'lexicon' / 'logs' / 'comfy.log', 'w'),
                                stderr=subprocess.STDOUT, creationflags=0x08000000)
        for _ in range(120):
            try:
                post('/system_stats')
                break
            except Exception:
                time.sleep(3)
        n.log('ComfyUI ready', n.ps('nvidia-smi --query-gpu=memory.used --format=csv,noheader'))
        for w in words:
            try:
                times[w] = make(w, PROMPTS[w])
                n.log(w, times[w], 's / KB', '| GPU', n.ps('nvidia-smi --query-gpu=memory.used,temperature.gpu --format=csv,noheader'))
            except Exception as e:
                n.log('fail', w, e)
        (OUT / 'times.json').write_text(json.dumps(times, indent=1), encoding='utf-8')
    finally:
        if proc:
            proc.kill()
            proc.wait()
        time.sleep(3)
        if not n.healthy(8790):
            n.start_4b()
        ok = n.wait(8790, 600)
        n.guard(False)
        n.api('POST', '/api/agents/Qwen/resume', {'by': 'comfy_trial'})
        n.api('POST', '/api/agents/Grokbot/resume', {'by': 'comfy_trial'})
        n.log('restored: 4B healthy' if ok else 'restored, BUT 4B NOT HEALTHY after 10 min')


if __name__ == '__main__':
    main(sys.argv[1:] or list(PROMPTS))
