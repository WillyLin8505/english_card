"""Owner 12/7 「直接試影片模型…比較兩個…生成喝水」: AnimateDiff/SDXL could not act out "drinking" (motion_test.py,
keyframes.py, cutout.py). Image-to-video models get one still plus the action in words and move arms/head/cup themselves.

    python video_test.py ltx wan      # boire, start still = out2/keyframes/boire_100_1.png -> out2/video/
Both run inside the usual ComfyUI swap (pipeline.with_comfy) and rest after every clip (pipeline.GPU_DUTY, ≤ 80 % GPU)."""
import shutil, sys, time
from pathlib import Path
from PIL import Image, ImageSequence
import pipeline as p, overlay

D = p.OUT / 'video'
START = p.OUT / 'keyframes' / 'boire_100_1.png'
ACT = ('The cute cartoon hamster picks up the glass of water from the table with both paws, lifts it to its mouth, '
       'tilts its head back and drinks the water, gulping, then lowers the glass and smiles. Static camera, kitchen, '
       '2D cartoon animation, smooth motion.')
NEG = 'blurry, distorted, deformed, extra limbs, morphing, text, watermark, camera shake, static image, no motion'


def ltx_graph(image, prompt, seed, w=768, h=576, length=49, steps=8):
    return {
        '1': {'class_type': 'CheckpointLoaderSimple', 'inputs': {'ckpt_name': 'ltxv-2b-0.9.8-distilled-fp8.safetensors'}},
        '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 't5xxl_fp8_e4m3fn_scaled.safetensors', 'type': 'ltxv'}},
        '3': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['2', 0], 'text': prompt}},
        '4': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['2', 0], 'text': NEG}},
        '5': {'class_type': 'LoadImage', 'inputs': {'image': image}},
        '6': {'class_type': 'LTXVImgToVideo', 'inputs': {'positive': ['3', 0], 'negative': ['4', 0], 'vae': ['1', 2], 'image': ['5', 0],
                                                         'width': w, 'height': h, 'length': length, 'batch_size': 1, 'strength': 1.0}},
        '7': {'class_type': 'LTXVConditioning', 'inputs': {'positive': ['6', 0], 'negative': ['6', 1], 'frame_rate': 24.0}},
        '8': {'class_type': 'ModelSamplingLTXV', 'inputs': {'model': ['1', 0], 'max_shift': 2.05, 'base_shift': 0.95, 'latent': ['6', 2]}},
        '9': {'class_type': 'KSampler', 'inputs': {'model': ['8', 0], 'positive': ['7', 0], 'negative': ['7', 1], 'latent_image': ['6', 2],
                                                   'seed': seed, 'steps': steps, 'cfg': 1.0, 'sampler_name': 'euler_ancestral',
                                                   'scheduler': 'linear_quadratic', 'denoise': 1.0}},
        '10': {'class_type': 'VAEDecode', 'inputs': {'samples': ['9', 0], 'vae': ['1', 2]}},
        '11': {'class_type': 'VHS_VideoCombine', 'inputs': {'images': ['10', 0], 'frame_rate': 24, 'loop_count': 0,
                                                            'filename_prefix': 'ltx', 'format': 'image/gif', 'pingpong': False, 'save_output': True}},
    }


def wan_graph(image, prompt, seed, w=640, h=480, length=49, steps=20):
    return {
        '1': {'class_type': 'UNETLoader', 'inputs': {'unet_name': 'wan2.2_ti2v_5B_fp16.safetensors', 'weight_dtype': 'default'}},
        '2': {'class_type': 'CLIPLoader', 'inputs': {'clip_name': 'umt5_xxl_fp8_e4m3fn_scaled.safetensors', 'type': 'wan'}},
        '12': {'class_type': 'VAELoader', 'inputs': {'vae_name': 'wan2.2_vae.safetensors'}},
        '3': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['2', 0], 'text': prompt}},
        '4': {'class_type': 'CLIPTextEncode', 'inputs': {'clip': ['2', 0], 'text': NEG}},
        '5': {'class_type': 'LoadImage', 'inputs': {'image': image}},
        '6': {'class_type': 'Wan22ImageToVideoLatent', 'inputs': {'vae': ['12', 0], 'width': w, 'height': h, 'length': length,
                                                                  'batch_size': 1, 'start_image': ['5', 0]}},
        '8': {'class_type': 'ModelSamplingSD3', 'inputs': {'model': ['1', 0], 'shift': 8.0}},
        '9': {'class_type': 'KSampler', 'inputs': {'model': ['8', 0], 'positive': ['3', 0], 'negative': ['4', 0], 'latent_image': ['6', 0],
                                                   'seed': seed, 'steps': steps, 'cfg': 5.0, 'sampler_name': 'uni_pc',
                                                   'scheduler': 'simple', 'denoise': 1.0}},
        '10': {'class_type': 'VAEDecode', 'inputs': {'samples': ['9', 0], 'vae': ['12', 0]}},
        '11': {'class_type': 'VHS_VideoCombine', 'inputs': {'images': ['10', 0], 'frame_rate': 24, 'loop_count': 0,
                                                            'filename_prefix': 'wan', 'format': 'image/gif', 'pingpong': False, 'save_output': True}},
    }


def small(src, out, word='boire', every=2, webp=True):
    """240x180 GIF with the word, every 2nd frame (24 -> 12 fps), no bounce.
    12/8: also writes <out>.webp (full colour, ≤ shrink.BUDGET) — the card format from now on; the GIF stays for preview."""
    fr = [f.convert('RGB') for f in ImageSequence.Iterator(Image.open(src))][::every]
    tmp = Path(out).with_suffix('.raw.gif')
    fr[0].save(tmp, save_all=True, append_images=fr[1:], duration=83, loop=0)
    if webp:
        overlay.make(tmp, word, None, Path(out).with_suffix('.webp'), punch=False, fmt='webp', duration=83)
    o = overlay.make(tmp, word, None, out, punch=False)
    im = Image.open(o)  # overlay saves at 120 ms; put the real speed back
    fs = [f.copy() for f in ImageSequence.Iterator(im)]
    fs[0].save(o, save_all=True, append_images=fs[1:], duration=83, loop=0, optimize=True)
    return o


def work(models, seeds):
    D.mkdir(parents=True, exist_ok=True)
    inp = p.rt.COMFY / 'ComfyUI' / 'input'
    for m in models:
        size = (768, 576) if m == 'ltx' else (640, 480)
        Image.open(START).convert('RGB').resize(size, Image.LANCZOS).save(inp / f'vt_{m}.png')
        for s in seeds:
            g = (ltx_graph if m == 'ltx' else wan_graph)(f'vt_{m}.png', ACT, s)
            try:
                src, sec = p.run(g, 'gifs')
            except Exception as e:
                p.n.log('video', m, s, 'FAILED', str(e)[:300])
                continue
            shutil.copy(src, D / f'boire_{m}_{s}.gif')
            small(src, D / f'final_boire_{m}_{s}.gif')
            p.n.log('video', m, s, sec, 's', p.n.ps('nvidia-smi --query-gpu=memory.used,temperature.gpu --format=csv,noheader'))


if __name__ == '__main__':
    models = [a for a in sys.argv[1:] if a in ('ltx', 'wan')] or ['ltx', 'wan']
    p.with_comfy(lambda: work(models, (1, 2, 3)))
