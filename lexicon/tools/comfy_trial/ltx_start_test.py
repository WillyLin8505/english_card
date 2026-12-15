"""Owner 12/8 「重畫起始圖再試」: the SDXL stills were drawn as finished-action pictures (umbrella already open, tiny
teddy bear), so LTX had nothing to act out. Here each word gets a still of the moment *before* the action, with the
object big and clear, then LTX animates it with the guide-style prompt (ltx_words_test.py).
One ComfyUI swap: 2 stills per word, then 2 seeds per still.

    python ltx_start_test.py [word ...]   # -> out2/video/start_<word>_<i>.png, ltxs_<word>_<i>_<seed>.gif + final_
"""
import shutil, sys
from PIL import Image
import pipeline as p, video_test as vt

STYLE = 'full body, cute cartoon illustration, clean outlines, simple background, '
NEG = ('cat, dog, rat, mouse, long tail, realistic fur, scary, abstract, busy background, confetti, text, letters, '
       'watermark, deformed, extra limbs, extra fingers, blurry, photo, realistic, tiny objects')
TAIL = ' The camera is static. 2D cartoon animation, smooth motion.'
WORDS = {  # word: (start still = the moment before the action, LTX prompt = the action in order)
    'ouvrir': ('a hamster standing on a rainy street holding a big closed folded umbrella upright in both paws, '
               'the umbrella is closed and rolled up, rain falling',
               'A cartoon hamster opens its umbrella. It pushes the closed umbrella open with both paws, the canopy '
               'slides up and spreads wide open above its head, and the hamster smiles as the rain falls on the umbrella.'),
    'aimer': ('a hamster sitting on a bed next to a big teddy bear as big as itself, looking at the teddy bear '
              'lovingly, in a cozy bedroom',
              'A cartoon hamster hugs its big teddy bear. It turns to the teddy bear, wraps both arms around it, '
              'squeezes it tightly to its chest, closes its eyes and smiles, swaying gently.'),
    'prendre': ('a hamster sitting at a kitchen table holding a big red apple in both paws in front of its chest, '
                'mouth closed, side view',
                'A cartoon hamster eats an apple. It lifts the big red apple to its mouth, takes a big bite out of it, '
                'and chews happily with its cheeks puffing out. A bite mark appears in the apple.'),
    'marcher': ('side view, a hamster standing at the left side of a long park path, facing right, one foot lifted '
                'to take a step, the path stretching to the right, trees',
                'A cartoon hamster walks to the right along the park path. It takes one step after another, its legs '
                'moving in a walking cycle, and it moves across the picture from left to right.'),
    'trouver': ('a hamster crouching on brown dirt in a park, both front paws on the soil, the top of a big acorn '
                'just poking out of the ground in front of it',
                'A cartoon hamster digs up an acorn. It scratches the dirt quickly with both front paws, pulls the big '
                'acorn out of the ground, holds it up high and looks at it with a surprised, happy face.'),
}
STILLS, SEEDS = (201, 202), (1, 2)


def still_graph(text, seed):
    g = p.key_graph('', seed)
    g['3']['inputs']['text'] = STYLE + p.HERO + text
    g['4']['inputs']['text'] = NEG
    return g


def work(words):
    vt.D.mkdir(parents=True, exist_ok=True)
    inp = p.rt.COMFY / 'ComfyUI' / 'input'
    for w in words:
        for i, s in enumerate(STILLS):
            if (vt.D / f'start_{w}_{i}.png').exists():  # rerun keeps the stills already drawn
                continue
            src, sec = p.run(still_graph(WORDS[w][0], s), 'images')
            shutil.copy(src, vt.D / f'start_{w}_{i}.png')
            p.n.log('ltxs still', w, i, sec, 's')
    try:  # /free answers with an empty body (12/8 crash); it still unloads SDXL
        p.rt.post('/free', {'unload_models': True, 'free_memory': True})
    except Exception:
        pass
    for w in words:
        for i in range(len(STILLS)):
            Image.open(vt.D / f'start_{w}_{i}.png').convert('RGB').resize((768, 576), Image.LANCZOS).save(inp / f'ltxs_{w}_{i}.png')
            for s in SEEDS:
                name = f'ltxs_{w}_{i}_{s}'
                try:
                    src, sec = p.run(vt.ltx_graph(f'ltxs_{w}_{i}.png', WORDS[w][1] + TAIL, s, length=97), 'gifs')
                except Exception as e:
                    p.n.log('ltxs', name, 'FAILED', str(e)[:300]); continue
                shutil.copy(src, vt.D / f'{name}.gif')
                vt.small(src, vt.D / f'final_{name}.gif', word=w)
                p.n.log('ltxs', name, sec, 's')


if __name__ == '__main__':
    ws = [a for a in sys.argv[1:] if a in WORDS] or list(WORDS)
    p.with_comfy(lambda: work(ws))
