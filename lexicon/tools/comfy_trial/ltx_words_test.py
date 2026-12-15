"""Owner 12/8 「先多試幾個字」: LTX-Video with the guide-style prompt (main action first, then the movements in order,
static camera) on 8 more words, start = the SDXL still picked by eye, 97 frames (4 s), 2 seeds each.

    python ltx_words_test.py [word ...]   # -> out2/video/ltxw_<word>_<seed>.gif + final_ltxw_...
"""
import shutil, sys
from PIL import Image
import pipeline as p, video_test as vt

TAIL = ' The camera is static. 2D cartoon animation, smooth motion.'
WORDS = {  # word: (start still, prompt)
    'courir': ('courir_1', 'A cartoon hamster runs fast along the city sidewalk. Its little legs move quickly in a running '
               'cycle, its ears and fur bounce with each stride, and it keeps running forward with an excited face.'),
    'ouvrir': ('ouvrir_1', 'A cartoon hamster opens an umbrella. It holds the closed umbrella handle with both paws, '
               'pushes the umbrella open, and the canopy spreads wide above its head as rain falls on the street.'),
    'prendre': ('prendre_0', 'A cartoon hamster eats a cookie. It lifts the cookie in its paws to its mouth, takes a big '
                'bite, and chews happily with its cheeks puffing out, crumbs falling.'),
    'aimer': ('aimer_0', 'A cartoon hamster hugs its small teddy bear lovingly. It squeezes the teddy bear tightly to its '
              'chest with both arms, closes its eyes, smiles and sways gently side to side.'),
    'trouver': ('trouver_1', 'A cartoon hamster digs in the dirt and finds an acorn. It scratches the soil with both front '
                'paws, pulls out the acorn, lifts it up and looks at it with a surprised, happy face.'),
    'mettre': ('mettre_0', 'A cartoon hamster puts on a pink cap. It takes the cap off its head with both paws, then puts '
               'it back on and pulls it down firmly, smiling.'),
    'marcher': ('marcher_0', 'A cartoon hamster walks along the park path. It steps forward one foot after the other, '
                'swinging its arms, walking steadily down the path between the trees.'),
    'parler': ('parler_0', 'A cartoon hamster talks into a microphone. It holds the microphone up to its mouth, its mouth '
               'opens and closes as it speaks, and it waves one paw while talking to the class.'),
}
SEEDS = (1, 2)


def work(words):
    vt.D.mkdir(parents=True, exist_ok=True)
    inp = p.rt.COMFY / 'ComfyUI' / 'input'
    for w in words:
        still, prompt = WORDS[w]
        Image.open(p.OUT / 'keys' / f'{still}.png').convert('RGB').resize((768, 576), Image.LANCZOS).save(inp / f'ltxw_{still}.png')
        for s in SEEDS:
            name = f'ltxw_{w}_{s}'
            try:
                src, sec = p.run(vt.ltx_graph(f'ltxw_{still}.png', prompt + TAIL, s, length=97), 'gifs')
            except Exception as e:
                p.n.log('ltxw', name, 'FAILED', str(e)[:300]); continue
            shutil.copy(src, vt.D / f'{name}.gif')
            vt.small(src, vt.D / f'final_{name}.gif', word=w)
            p.n.log('ltxw', name, sec, 's')


if __name__ == '__main__':
    ws = [a for a in sys.argv[1:] if a in WORDS] or list(WORDS)
    p.with_comfy(lambda: work(ws))
