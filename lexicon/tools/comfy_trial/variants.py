"""Owner 12/7 「什么样的东西更适合大脑去记忆…多给我几个版本，让我比较」: one word, one version per memory principle.

v1 plain        picture superiority: just the meaning, clearly
v2 bizarre      bizarreness / distinctiveness: the acting body part blown up
v3 contrast     isolation (von Restorff): grey world, the key thing in one bright colour
v4 keyword      keyword method + interactive image: the Chinese sound-alike acted out with the meaning
v5 funny        humour / emotion
    python variants.py boire courir   -> out2/final/<word>~v<n>.gif"""
import sys
import pipeline as p

V = {
    'boire': {
        'v1': ('', 'a cute hamster drinking water from a glass, glass at its mouth, normal proportions, simple kitchen'),
        'v2': ('giant oversized head, huge wide open mouth gulping, oversized glass, ', 'a cute hamster drinking water from a glass, simple kitchen'),
        'v3': ('black and white grayscale picture, only the water is bright blue, ', 'a cute hamster drinking water from a glass, simple kitchen'),
        'v4': ('', 'a cute hamster drinking from a glass while a huge ocean wave splashes out of the glass, hamster shouting wow with surprised face, simple kitchen'),  # 波哇
        'v5': ('', 'a cute hamster drinking water from a glass too fast, water spraying out of its nose, funny laughing face, simple kitchen'),
    },
    'courir': {
        'v1': ('', 'a cute hamster running on a sidewalk, legs mid-stride, normal proportions, simple street'),
        'v2': ('extremely long stretchy legs, body stretched forward, ', 'a cute hamster running on a sidewalk, simple street'),
        'v3': ('black and white grayscale picture, only the running shoes are bright red, ', 'a cute hamster running on a sidewalk, simple street'),
        'v4': ('', 'a cute hamster wearing cool black sunglasses running fast on a sidewalk, giving a thumbs up, simple street'),  # 酷里: 酷 = cool
        'v5': ('', 'a cute hamster running away in panic from a giant cucumber, sweating, funny scared face, simple street'),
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
