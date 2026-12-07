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
STYLE = ('exaggerated funny expressive cartoon, cute kawaii chibi hamster, round fluffy body, big shiny eyes, pink cheeks, '
         'thick clean outlines, flat pastel colors, simple colorful background, children book illustration, ')
NEG = 'realistic, photo, ugly, deformed, extra limbs, text, watermark, blurry, dark, scary'
# Owner 12/7: 越誇張越好記, show how the word is used. One scene per word (its meaning), exaggerated.
PROMPTS = {
    'heure': 'a shocked hamster staring at a giant wall clock, the clock hands spinning wildly, alarm bells ringing, motion lines',
    'huit': 'a hamster proudly holding a giant golden number 8 balloon above its head, eight cupcakes around, party, confetti',
    'sept': 'a hamster holding seven colorful balloons floating up into the sky, lifting off the ground, surprised, rainbow',
    'fils': 'a big father hamster tossing his tiny baby son hamster high in the air, both laughing, cozy living room',
    'femme': 'an elegant lady hamster in a red dress and big pink bow, dancing, hearts and sparkles around, ballroom',
    'courir': 'a hamster sprinting super fast on a running track, huge dust cloud behind, speed lines, sweat drops flying',
    'marcher': 'a hamster marching with giant steps in a sunny park, swinging its arms high, big footprints, birds',
    'boire': 'a hamster drinking from a giant glass of water through a straw, cheeks bulging, water splashing everywhere',
    'ouvrir': 'a hamster pulling open a giant door, bright light and gift boxes and stars bursting out, amazed face',
    'jouer': 'a hamster jumping with joy while playing with a big bouncing beach ball, confetti, playground',
}
SEEDS = (7, 21, 42)
# Owner 12/7 「做的时间再更快一点」: final GIF is 240x180, so draw at 384x288 (SD1.5 needs multiples of 64)
W, H, FRAMES = 384, 288, 16


def post(path, body=None):
    req = urllib.request.Request('http://127.0.0.1:8188' + path, json.dumps(body).encode() if body else None,
                                 {'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def graph(word, prompt, seed=7, scale=1.0):
    return {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': 'DreamShaper_8_pruned.safetensors'}},
        '2': {'class_type': 'ADE_AnimateDiffLoaderGen1', 'inputs': {
            'model': ['1', 0], 'model_name': 'animatediff_lightning_4step_comfyui.safetensors',
            'beta_schedule': 'sqrt_linear (AnimateDiff)', 'scale_multival': ['9', 0]}},
        '9': {'class_type': 'ADE_MultivalDynamic', 'inputs': {'float_val': scale}},  # motion strength (owner: 越誇張越好)
        '3': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['1', 1], 'text': STYLE + prompt}},
        '4': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['1', 1], 'text': NEG}},
        '5': {'class_type': 'EmptyLatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': FRAMES}},
        '6': {'class_type': 'KSampler', 'inputs': {
            'model': ['2', 0], 'positive': ['3', 0], 'negative': ['4', 0], 'latent_image': ['5', 0],
            'seed': seed, 'steps': 4, 'cfg': 1.0, 'sampler_name': 'euler', 'scheduler': 'sgm_uniform', 'denoise': 1.0}},
        '7': {'class_type': 'VAEDecode', 'inputs': {'samples': ['6', 0], 'vae': ['1', 2]}},
        '8': {'class_type': 'VHS_VideoCombine', 'inputs': {
            'images': ['7', 0], 'frame_rate': 8, 'loop_count': 0, 'filename_prefix': f'anki_{word}',
            'format': 'image/gif', 'pingpong': False, 'save_output': True}},
    }


def small(path):
    """Owner 12/7: small GIFs are enough -> 240x180, 64 colours (~200-300 KB)."""
    from PIL import Image, ImageSequence
    im = Image.open(path)
    fr = [f.convert('RGB').resize((240, 180), Image.LANCZOS).quantize(64, method=Image.Quantize.MEDIANCUT)
          for f in ImageSequence.Iterator(im)]
    fr[0].save(path.with_name(path.stem + '_small.gif'), save_all=True, append_images=fr[1:], duration=120, loop=0, optimize=True)


def make(word, prompt, seed=7, scale=1.0):
    t0 = time.time()
    pid = post('/prompt', {'prompt': graph(word, prompt, seed, scale)})['prompt_id']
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
    small(dst)
    return round(time.time() - t0, 1), dst.stat().st_size // 1024


def main(words, seeds=SEEDS, scales=(1.0,)):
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
            for seed in seeds:
             for sc in scales:
              k = f'{w}_s{seed}' + (f'_m{sc}' if sc != 1.0 else '')
              try:
                times[k] = make(k, PROMPTS[w], seed, sc)
                n.log(k, times[k], 's / KB', '| GPU', n.ps('nvidia-smi --query-gpu=memory.used,temperature.gpu --format=csv,noheader'))
              except Exception as e:
                n.log('fail', w, seed, e)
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
    import argparse
    a = argparse.ArgumentParser()
    a.add_argument('words', nargs='*')
    a.add_argument('--seeds', default=','.join(map(str, SEEDS)))
    a.add_argument('--scales', default='1.0')
    o = a.parse_args()
    main(o.words or list(PROMPTS), [int(x) for x in o.seeds.split(',')], [float(x) for x in o.scales.split(',')])
