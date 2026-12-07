"""Owner 12/7 「什么样的东西更适合大脑去记忆…多给我几个版本，让我比较」: one word, one version per memory principle.

v1 plain        picture superiority: just the meaning, clearly
v2 bizarre      bizarreness / distinctiveness: the acting body part blown up
v3 contrast     isolation (von Restorff): grey world, the key thing in one bright colour
v4 keyword      keyword method + interactive image: the Chinese sound-alike acted out with the meaning
v5 funny        humour / emotion
    python variants.py boire courir   -> out2/final/<word>~v<n>.gif"""
import sys
import pipeline as p

DRINK = 'drinking: a hamster tilting its head back and drinking from a glass held to its mouth with both paws, water going into its mouth'
RUN = 'running: a hamster sprinting to the right, legs stretched far apart mid-stride, body leaning forward, ears flying back, motion lines'
V = {  # 12/7: action first (posetest.py showed SDXL then draws the action)
    'boire': {
        'v1': ('', DRINK + ', in a kitchen'),
        'v2': ('', DRINK + ', the hamster has a giant oversized head and a huge wide open mouth, oversized glass, in a kitchen'),
        'v3': ('', DRINK + ', black and white picture, only the water is bright blue, in a kitchen'),
        'v4': ('', DRINK + ', a huge ocean wave splashing out of the glass, the hamster shouting wow'),  # 波哇
        'v5': ('', DRINK + ' too fast, water spraying out of its nose, funny face, in a kitchen'),
    },
    'courir': {
        'v1': ('', RUN + ', on a street'),
        'v2': ('', RUN + ', the hamster has extremely long stretchy legs, on a street'),
        'v3': ('', RUN + ', black and white picture, only the running shoes are bright red, on a street'),
        'v4': ('', RUN + ', wearing cool black sunglasses, on a street'),  # 酷里: 酷 = cool
        'v5': ('', RUN + ' away in panic from a giant green cucumber chasing it, funny scared face, on a street'),
    },
}

if __name__ == '__main__':
    names = []
    for w in sys.argv[1:]:
        for v, (ex, scene) in V[w].items():
            k = f'{w}~{v}'
            p.SCENES[k], p.EXAGG[k] = scene, ex
            names.append(k)
    print(p.auto(names, rounds=2, per_round=4))
