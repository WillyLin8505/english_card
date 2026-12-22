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
import mascot
HERO = mascot.M['hero']  # #1679 mascots/<name>.json
STYLE = 'side view, dynamic action pose, full body, cute cartoon illustration, clean outlines, simple background, '
NEG = ('front view, standing still, looking at viewer, mascot pose, cat, dog, rat, mouse, long tail, realistic fur, scary, abstract, psychedelic, swirls, busy background, confetti, sparkles, bubbles, rainbow, text, letters, watermark, '
       'deformed, extra limbs, extra fingers, blurry, photo, realistic')
# Each word: the character doing the word's everyday action, in the place it usually happens (simple background).
SCENES = {  # owner 12/7 picked v1 平實: the word's everyday action, action first (SDXL draws it then), simple place
    'boire': 'drinking: a hamster tilting its head back and drinking from a glass held to its mouth with both paws, water going into its mouth, in a kitchen',
    'courir': 'running: a hamster sprinting to the right, legs stretched far apart mid-stride, body leaning forward, ears flying back, motion lines, on a street',
    'ouvrir': 'opening: a hamster opening a big umbrella above its head with both paws, umbrella wide open, on a rainy street',
    'marcher': 'walking: a hamster walking calmly to the right, one leg forward, on a park path with trees',
    'jouer': 'playing: a hamster kicking a red ball, the ball flying, on a living room floor',
    'femme': 'a woman: a lady hamster wearing a long dress and a necklace, walking, in a living room',
    'fils': 'son: a big father hamster holding the paw of his small son hamster, walking together, on a sidewalk',
    'heure': 'hour: a hamster pointing at a big round wall clock, in a living room',
    'huit': 'eight: a hamster counting eight red apples lined up on a table, in a kitchen',
    'sept': 'seven: seven small hamsters standing in a row, in a classroom',
}
# Owner 12/7 「更夸张…手变长、脚变长、头变长，或是变大变小…容易记忆就好，我不管那个仓鼠本来是什么样子」:
# the body part that does the action is blown up.
EXAGG = {}  # owner 12/7 chose 平實 (v1); the exaggerated/contrast versions were not drawn by SDXL anyway
BIG = {'huit': '8', 'sept': '7', 'heure': '12:00'}
# Owner 12/7 「先做100個」: Qwen drafted a scene per word, Claude read all 108 and rewrote 72 (scenes100.json, `by`).
# The hand-tuned trial scenes above win.
ALL = json.loads((HERE / 'scenes100.json').read_text(encoding='utf-8'))
for _w, _v in ALL.items():
    SCENES.setdefault(_w, _v['scene'])


# Owner 12/7 「Try SDXL」: SD1.5 could not draw actions/objects on request. Stills now come from DreamShaper XL
# Lightning (model card: 4-6 steps, CFG 2, dpmpp_sde karras, ~1 MP); the SD1.5 AnimateDiff step animates a shrunk copy.
KEY_XL = 'DreamShaperXL_Lightning-SFW.safetensors'
XW, XH = 832, 624  # owner 12/7 「加快」: final GIF is 240x180, ~0.5 MP is plenty (was 1024x768)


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


# Owner 12/7 「把 GPU 使用率定义在八十趴」 (PC lagged at GPU 99 %): after a T-second job the GPU rests T*(1-d)/d s,
# so it averages d. Never suspend the process (0x116, AGENTS.md GPU_SUSPEND); just wait before the next job.
GPU_DUTY = 0.8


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
    time.sleep((time.time() - t0) * (1 - GPU_DUTY) / GPU_DUTY)
    return rt.COMFY / 'ComfyUI' / 'output' / o.get('subfolder', '') / o['filename'], round(time.time() - t0, 1)


PROC = {}


def start_comfy(mode='w'):
    proc = subprocess.Popen([str(rt.COMFY / 'python_embeded' / 'python.exe'), '-s', 'ComfyUI/main.py', '--port', '8188',
                             '--disable-auto-launch', '--preview-method', 'none'], cwd=rt.COMFY,
                            stdout=open(n.ROOT / 'lexicon' / 'logs' / 'comfy.log', mode), stderr=subprocess.STDOUT,
                            creationflags=0x08000000)
    PROC['comfy'] = proc
    for _ in range(120):
        try:
            rt.post('/system_stats')
            break
        except Exception:
            time.sleep(3)
    return proc


def restart_comfy():
    """12/8: after 'hostbuf_file_reader_read failed' every later prompt in the same ComfyUI failed too (18 words x 3
    retries lost 26 min); a fresh ComfyUI loads the model files again cleanly. Only inside with_comfy."""
    proc = PROC.get('comfy')
    if proc:
        proc.kill()
        proc.wait()
    time.sleep(3)
    n.log('comfy restarted after an error')
    return start_comfy('a')


def paused_agents():
    """Agents paused on the board before we touch anything (lexicon/state/paused_agents.json)."""
    try:
        return set(json.loads((n.ROOT / 'lexicon' / 'state' / 'paused_agents.json').read_text(encoding='utf-8')))
    except Exception:
        return set()


def with_comfy(work):
    """Swap the 4B out, run ComfyUI, always restore (same steps as run_trial.main)."""
    proc = None
    # #1692 12/22: put back only what was there before (Qwen was paused and 4B stopped by someone else on 12/19;
    # the old code resumed Qwen and started 4B regardless).
    was_4b, was_paused = n.healthy(8790), paused_agents()
    try:
        n.api('POST', '/api/agents/Grokbot/pause', {'by': 'comfy_pipeline'})
        n.api('POST', '/api/agents/Qwen/pause', {'by': 'comfy_pipeline'})
        n.guard(True)
        n.stop_4b()
        time.sleep(5)
        proc = start_comfy()
        work()
    finally:
        proc = PROC.get('comfy') or proc
        if proc:
            proc.kill()
            proc.wait()
        PROC.pop('comfy', None)
        time.sleep(3)
        if was_4b and not n.healthy(8790):
            n.start_4b()
        ok = n.wait(8790, 600) if was_4b else True
        n.guard(False)
        for a in ('Qwen', 'Grokbot'):
            if a not in was_paused:
                n.api('POST', f'/api/agents/{a}/resume', {'by': 'comfy_pipeline'})
        n.log(('pipeline restored: 4B healthy' if ok else 'pipeline restored, BUT 4B NOT HEALTHY') if was_4b
              else 'pipeline restored: 4B was off before, left off')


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
        try:
            rt.post('/free', {'unload_models': True, 'free_memory': True})  # 12/7: SDXL stayed loaded, 7.3 of 8 GB used
        except Exception:
            pass
        for w, i in picks:
            import unicodedata  # ComfyUI input names stay ASCII (être, société...)
            name = 'key_' + unicodedata.normalize('NFKD', w).encode('ascii', 'ignore').decode() + f'_{i}.png'
            from PIL import Image  # SDXL stills are 1024x768; AnimateDiff (SD1.5) works at 512x384
            Image.open(OUT / 'keys' / f'{w}_{i}.png').convert('RGB').resize((W, H), Image.LANCZOS).save(inp / name)
            sc = SCENES[w] if isinstance(SCENES[w], str) else SCENES[w][i % len(SCENES[w])]
            src, sec = run(anim_graph(name, EXAGG.get(w, '') + sc, 5, denoise), 'gifs')
            shutil.copy(src, OUT / f'{w}.gif')
            overlay.make(OUT / f'{w}.gif', w.split('~')[0], BIG.get(w.split('~')[0]), OUT / 'final' / f'{w}.gif')
            n.log('anim', w, i, sec, 's')
    with_comfy(work)


def auto(words, rounds=3, per_round=2):  # 12/7 加快: SDXL passed most words in round 1 (was 6)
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
    elif cmd == 'all':  # every word in scenes100.json, in batches so a crash loses little
        t0, words = time.time(), [w for w in ALL if not (OUT / 'final' / f'{w}.gif').exists()]
        size = int(args[0]) if args else 20
        for b in range(0, len(words), size):
            print(auto(words[b:b + size]), flush=True)
            n.log('all: batch', b // size, 'done,', round(time.time() - t0), 's so far')
    else:
        anim([(a.split(':')[0], int(a.split(':')[1])) for a in args])
