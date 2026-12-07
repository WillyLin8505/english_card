"""Owner 12/7: 「错的一塌糊涂…背景单调都可以…看那个使用场景…动作你也没有呈现…去参考人家怎么做，然后自动修正，
产生出来的图片你自己看到底正不正确」.

What went wrong in run_trial.py: AnimateDiff-Lightning at CFG 1 ignores the negative prompt, the style asked for
colourful backgrounds/confetti, and motion scale 1.3 turned backgrounds into swirls. Text-to-video also can't hold an action.
Common practice instead: a correct still first (normal SD sampling, negative prompt works), checked, then animated
from that still (img2img through AnimateDiff, low denoise) so scene and action stay.

    python pipeline.py keys  boire ouvrir courir     # 4 stills per word -> out2/keys/<word>_<n>.png (+ sheet)
    python pipeline.py anim  boire:2 ouvrir:0        # animate the chosen still -> out2/<word>.gif, out2/final/<word>.gif
Both stages swap our 4B out of the GPU and always put it back (run_trial.main's pattern)."""
import json, shutil, subprocess, sys, time, urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'qwen_bench'))
import night_ety35 as n  # noqa: E402
import run_trial as rt  # noqa: E402  (post, COMFY)
import overlay  # noqa: E402

OUT = HERE / 'out2'
n.LOG = n.ROOT / 'lexicon' / 'logs' / 'comfy_trial.log'
CKPT = 'DreamShaper_8_pruned.safetensors'
W, H, FRAMES = 512, 384, 16  # SD1.5 draws far better at its native 512 (12/7); shrunk to 240x180 after
# Owner 12/7 「仓鼠的风格一致化…可爱一点」: one fixed character, described the same way in every prompt.
# 12/7 SDXL test: a long hero description made every picture a front-facing standing mascot. Action first + side view
# + a short hero text gave real running/drinking poses (posetest.py), so prompts now lead with the action.
HERO = 'cute cartoon golden hamster with white belly and pink cheeks, '
STYLE = 'side view, dynamic action pose, full body, cute cartoon illustration, clean outlines, simple background, '
NEG = ('front view, standing still, looking at viewer, mascot pose, cat, dog, rat, mouse, long tail, realistic fur, scary, abstract, psychedelic, swirls, busy background, confetti, sparkles, bubbles, rainbow, text, letters, watermark, '
       'deformed, extra limbs, extra fingers, blurry, photo, realistic')
# Each word: the character doing the word's everyday action, in the place it usually happens (simple background).
SCENES = {
    'boire': 'a cute hamster drinking water from a glass, holding the glass with both paws, glass at its mouth, in a simple kitchen',
    # owner 12/7 「换场景」: SD1.5 never drew a box/door being opened (18 tries); these two show "open" as a clear state.
    'ouvrir': ['a cute hamster opening a big red umbrella in the rain, holding the umbrella handle up, umbrella wide open, simple rainy street',
               'a cute hamster pushing a window wide open with both paws, leaning out, curtains blowing, simple house wall'],
    'courir': 'a cute hamster running fast on a sidewalk, legs mid-stride, leaning forward, simple street with houses',
    'marcher': 'a cute hamster walking on a path in a park, one foot forward, calm, simple park with trees',
    'jouer': 'a cute hamster playing with a red ball, kicking the ball, simple living room floor',
    'femme': 'a cute lady hamster wearing a dress, standing and waving, simple living room',
    'fils': 'a big father hamster holding the paw of his small son hamster, walking home, simple street',
    'heure': 'a cute hamster pointing at a big wall clock, simple living room wall',
    'huit': 'a cute hamster counting eight apples on a table, simple kitchen',
    'sept': 'seven cute hamsters standing in a row, simple classroom',
}
# Owner 12/7 「更夸张…手变长、脚变长、头变长，或是变大变小…容易记忆就好，我不管那个仓鼠本来是什么样子」:
# the body part that does the action is blown up.
EXAGG = {
    'boire': 'giant oversized head, huge wide open mouth gulping, oversized glass, ',
    'courir': 'extremely long stretchy legs, body stretched forward, ',
    'ouvrir': 'extremely long stretchy arms reaching up, huge umbrella, ',
    'marcher': 'extremely long legs taking a giant step, ',
    'jouer': 'huge bouncing ball, very long stretchy arms, ',
    'femme': 'huge bow on the head, very big eyes, ',
    'fils': 'giant father next to a tiny son, ',
    'heure': 'giant wall clock, tiny hamster, ',
    'huit': 'huge pile of apples, ',
    'sept': '',
}
BIG = {'huit': '8', 'sept': '7', 'heure': '12:00'}


# Owner 12/7 「Try SDXL」: SD1.5 could not draw actions/objects on request. Stills now come from DreamShaper XL
# Lightning (model card: 4-6 steps, CFG 2, dpmpp_sde karras, ~1 MP); the SD1.5 AnimateDiff step animates a shrunk copy.
KEY_XL = 'DreamShaperXL_Lightning-SFW.safetensors'
XW, XH = 1024, 768


def key_graph(prompt, seed, xl=True):
    if xl:
        return {
            '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': KEY_XL}},
            '3': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['1', 1], 'text': STYLE + HERO + prompt.replace('a cute hamster', 'the hamster').replace('cute ', '')}},
            '4': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['1', 1], 'text': NEG}},
            '5': {'class_type': 'EmptyLatentImage', 'inputs': {'width': XW, 'height': XH, 'batch_size': 1}},
            '6': {'class_type': 'KSampler', 'inputs': {
                'model': ['1', 0], 'positive': ['3', 0], 'negative': ['4', 0], 'latent_image': ['5', 0], 'seed': seed,
                'steps': 6, 'cfg': 2.0, 'sampler_name': 'dpmpp_sde', 'scheduler': 'karras', 'denoise': 1.0}},
            '7': {'class_type': 'VAEDecode', 'inputs': {'samples': ['6', 0], 'vae': ['1', 2]}},
            '8': {'class_type': 'SaveImage', 'inputs': {'images': ['7', 0], 'filename_prefix': 'keyxl'}},
        }
    return {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': CKPT}},
        '3': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['1', 1], 'text': STYLE + HERO + prompt.replace('a cute hamster', 'the hamster').replace('cute ', '')}},
        '4': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['1', 1], 'text': NEG}},
        '5': {'class_type': 'EmptyLatentImage', 'inputs': {'width': W, 'height': H, 'batch_size': 1}},
        '6': {'class_type': 'KSampler', 'inputs': {
            'model': ['1', 0], 'positive': ['3', 0], 'negative': ['4', 0], 'latent_image': ['5', 0], 'seed': seed,
            'steps': 25, 'cfg': 7.0, 'sampler_name': 'dpmpp_2m', 'scheduler': 'karras', 'denoise': 1.0}},
        '7': {'class_type': 'VAEDecode', 'inputs': {'samples': ['6', 0], 'vae': ['1', 2]}},
        '8': {'class_type': 'SaveImage', 'inputs': {'images': ['7', 0], 'filename_prefix': 'key'}},
    }


def anim_graph(image_name, prompt, seed, denoise=0.55, scale=1.0):
    return {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': CKPT}},
        '2': {'class_type': 'ADE_AnimateDiffLoaderGen1', 'inputs': {
            'model': ['1', 0], 'model_name': 'animatediff_lightning_4step_comfyui.safetensors',
            'beta_schedule': 'sqrt_linear (AnimateDiff)', 'scale_multival': ['9', 0]}},
        '9': {'class_type': 'ADE_MultivalDynamic', 'inputs': {'float_val': scale}},
        '3': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['1', 1], 'text': STYLE + HERO + prompt.replace('a cute hamster', 'the hamster').replace('cute ', '')}},
        '4': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['1', 1], 'text': NEG}},
        '10': {'class_type': 'LoadImage', 'inputs': {'image': image_name}},
        '11': {'class_type': 'VAEEncode', 'inputs': {'pixels': ['10', 0], 'vae': ['1', 2]}},
        '12': {'class_type': 'RepeatLatentBatch', 'inputs': {'samples': ['11', 0], 'amount': FRAMES}},
        '6': {'class_type': 'KSampler', 'inputs': {
            'model': ['2', 0], 'positive': ['3', 0], 'negative': ['4', 0], 'latent_image': ['12', 0], 'seed': seed,
            'steps': 4, 'cfg': 1.0, 'sampler_name': 'euler', 'scheduler': 'sgm_uniform', 'denoise': denoise}},
        '7': {'class_type': 'VAEDecode', 'inputs': {'samples': ['6', 0], 'vae': ['1', 2]}},
        '8': {'class_type': 'VHS_VideoCombine', 'inputs': {
            'images': ['7', 0], 'frame_rate': 8, 'loop_count': 0, 'filename_prefix': 'anim',
            'format': 'image/gif', 'pingpong': True, 'save_output': True}},
    }


def run(graph, kind):
    pid = rt.post('/prompt', {'prompt': graph})['prompt_id']
    t0 = time.time()
    while True:
        time.sleep(1)
        h = rt.post(f'/history/{pid}')
        if pid in h and h[pid].get('status', {}).get('completed'):
            break
        if pid in h and h[pid].get('status', {}).get('status_str') == 'error':
            raise RuntimeError(json.dumps(h[pid]['status'].get('messages', []))[-600:])
        if time.time() - t0 > 600:
            raise TimeoutError(kind)
    o = [x for v in h[pid]['outputs'].values() for x in v.get(kind, [])][0]
    return rt.COMFY / 'ComfyUI' / 'output' / o.get('subfolder', '') / o['filename'], round(time.time() - t0, 1)


def with_comfy(work):
    """Swap the 4B out, run ComfyUI, always restore (same steps as run_trial.main)."""
    proc = None
    try:
        n.api('POST', '/api/agents/Grokbot/pause', {'by': 'comfy_pipeline'})
        n.api('POST', '/api/agents/Qwen/pause', {'by': 'comfy_pipeline'})
        n.guard(True)
        n.stop_4b()
        time.sleep(5)
        proc = subprocess.Popen([str(rt.COMFY / 'python_embeded' / 'python.exe'), '-s', 'ComfyUI\\main.py', '--port', '8188',
                                 '--disable-auto-launch', '--preview-method', 'none'], cwd=rt.COMFY,
                                stdout=open(n.ROOT / 'lexicon' / 'logs' / 'comfy.log', 'w'), stderr=subprocess.STDOUT,
                                creationflags=0x08000000)
        for _ in range(120):
            try:
                rt.post('/system_stats')
                break
            except Exception:
                time.sleep(3)
        work()
    finally:
        if proc:
            proc.kill()
            proc.wait()
        time.sleep(3)
        if not n.healthy(8790):
            n.start_4b()
        ok = n.wait(8790, 600)
        n.guard(False)
        n.api('POST', '/api/agents/Qwen/resume', {'by': 'comfy_pipeline'})
        n.api('POST', '/api/agents/Grokbot/resume', {'by': 'comfy_pipeline'})
        n.log('pipeline restored: 4B healthy' if ok else 'pipeline restored, BUT 4B NOT HEALTHY')


def keys(words, seeds=(11, 22, 33, 44)):
    seeds = tuple(seeds)
    from PIL import Image
    d = OUT / 'keys'
    d.mkdir(parents=True, exist_ok=True)

    def work():
        for w in words:
            for i, s in enumerate(seeds):
                sc = SCENES[w] if isinstance(SCENES[w], str) else SCENES[w][i % len(SCENES[w])]
                src, sec = run(key_graph(EXAGG.get(w, '') + sc, s), 'images')
                shutil.copy(src, d / f'{w}_{i}.png')
                n.log('key', w, i, sec, 's | GPU', n.ps('nvidia-smi --query-gpu=memory.used,temperature.gpu --format=csv,noheader'))
    with_comfy(work)
    sheet = Image.new('RGB', (len(seeds) * W // 2, len(words) * H // 2), 'white')  # for Claude's own check
    for r, w in enumerate(words):
        for c in range(len(seeds)):
            sheet.paste(Image.open(d / f'{w}_{c}.png').resize((W // 2, H // 2)), (c * W // 2, r * H // 2))
    sheet.save(d / 'sheet.png')


def anim(picks, denoise=0.38):  # 0.55 let the scene drift (courir grew flying junk, 12/7)
    inp = rt.COMFY / 'ComfyUI' / 'input'

    def work():
        for w, i in picks:
            name = f'key_{w}_{i}.png'
            from PIL import Image  # SDXL stills are 1024x768; AnimateDiff (SD1.5) works at 512x384
            Image.open(OUT / 'keys' / f'{w}_{i}.png').convert('RGB').resize((W, H), Image.LANCZOS).save(inp / name)
            sc = SCENES[w] if isinstance(SCENES[w], str) else SCENES[w][i % len(SCENES[w])]
            src, sec = run(anim_graph(name, EXAGG.get(w, '') + sc, 5, denoise), 'gifs')
            shutil.copy(src, OUT / f'{w}.gif')
            overlay.make(OUT / f'{w}.gif', w.split('~')[0], BIG.get(w.split('~')[0]), OUT / 'final' / f'{w}.gif')
            n.log('anim', w, i, sec, 's')
    with_comfy(work)


def auto(words, rounds=3, per_round=6):
    """Draw stills, let Qwen (judge.py) check them, redraw the failures with new seeds, then animate the winners."""
    import judge
    picks, todo = {}, list(words)
    for r in range(rounds):
        if not todo:
            break
        for f in (OUT / 'keys').glob('*.png'):  # fresh round: old stills of these words go
            if f.stem.rsplit('_', 1)[0] in todo:
                f.unlink()
        keys(todo, seeds=tuple(100 * (r + 1) + i for i in range(per_round)))
        res = judge.judge(todo)
        for w in list(todo):
            b = judge.best(w, res)
            if b:
                picks[w] = int(b.rsplit('_', 1)[1])
                todo.remove(w)
        n.log('auto round', r, 'picked', picks, 'still failing', todo)
    if picks:
        anim(sorted(picks.items()))
    return picks, todo


if __name__ == '__main__':
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == 'keys':
        keys(args)
    elif cmd == 'auto':
        print(auto(args))
    else:
        anim([(a.split(':')[0], int(a.split(':')[1])) for a in args])
