"""Owner 12/8 「LTX 最順也最快，改提示詞能不能喝到水？」: LTX-Video 2B distilled, boire, several prompt styles.
LTX wants one detailed, chronological paragraph that starts with the main action (its prompt guide); 49 frames = 2 s
may also be too short for pick up -> drink -> put down, so some tries use 97 frames (4 s).

    python ltx_prompt_test.py      # -> out2/video/ltxp_<tag>_<seed>.gif + final_ltxp_...
"""
import shutil
from PIL import Image
import pipeline as p, video_test as vt

PROMPTS = {
    # A: LTX guide style - main action first, then movements in order, then look/camera.
    'guide': ('A cartoon hamster drinks water from a glass. It grabs the glass on the table with both front paws, '
              'raises the glass up to its mouth, tilts its head back and drinks, its cheeks moving as it swallows. '
              'The glass rim touches its mouth and the water level in the glass goes down. The hamster stands in a '
              'bright kitchen. The camera is static. 2D cartoon animation.'),
    # B: only the core motion, nothing else to get distracted by.
    'short': ('The hamster lifts the glass to its mouth and drinks water. Static camera.'),
    # C: guide prompt, but the cup is already at the mouth for most of the clip.
    'hold': ('A cartoon hamster holds a glass of water to its mouth with both paws and keeps drinking, tilting its '
             'head back further and further as it gulps the water down. Its throat and cheeks move with each '
             'swallow. Bright kitchen, static camera, 2D cartoon animation.'),
}
RUNS = [('guide', 49), ('guide', 97), ('short', 97), ('hold', 97)]
SEEDS = (1, 2)


def work():
    vt.D.mkdir(parents=True, exist_ok=True)
    inp = p.rt.COMFY / 'ComfyUI' / 'input'
    Image.open(vt.START).convert('RGB').resize((768, 576), Image.LANCZOS).save(inp / 'vt_ltx.png')
    for tag, n in RUNS:
        for s in SEEDS:
            name = f'ltxp_{tag}{n}_{s}'
            try:
                src, sec = p.run(vt.ltx_graph('vt_ltx.png', PROMPTS[tag], s, length=n), 'gifs')
            except Exception as e:
                p.n.log('ltxp', name, 'FAILED', str(e)[:300]); continue
            shutil.copy(src, vt.D / f'{name}.gif')
            vt.small(src, vt.D / f'final_{name}.gif')
            p.n.log('ltxp', name, sec, 's')


if __name__ == '__main__':
    p.with_comfy(work)
