"""Owner 12/7 「让仓鼠跑起来、动起来」: AnimateDiff (SD1.5, img2img) only shimmered or sprayed water (motion_test.py, a-e),
it can't act out a word. Animators' way instead: pose-to-pose. SDXL draws 4 key poses of the action from the same
still (img2img, same seed, so the hamster and kitchen stay), then they play as a flipbook with short in-betweens."""
import shutil, sys
from PIL import Image
import pipeline as p, overlay

D = p.OUT / 'keyframes'
POSES = {'boire': [
    'a hamster reaching both paws toward a glass of water standing on the table, in a kitchen',
    'a hamster lifting a glass of water up to its chest with both paws, in a kitchen',
    'drinking: a hamster with the glass pressed to its mouth, glass tilted up high, head tilted back, gulping, in a kitchen',
    'a happy hamster holding an empty glass, cheeks puffed and round, eyes closed, satisfied, in a kitchen',
]}


def i2i_graph(image, prompt, seed, denoise):
    g = p.key_graph(prompt, seed)
    g['10'] = {'class_type': 'LoadImage', 'inputs': {'image': image}}
    g['11'] = {'class_type': 'VAEEncode', 'inputs': {'pixels': ['10', 0], 'vae': ['1', 2]}}
    g['6']['inputs'].update(latent_image=['11', 0], denoise=denoise)
    del g['5']
    return g


def work(word, base, dens):
    D.mkdir(exist_ok=True)
    inp = p.rt.COMFY / 'ComfyUI' / 'input'
    Image.open(base).convert('RGB').resize((p.XW, p.XH), Image.LANCZOS).save(inp / f'kf_{word}.png')
    for den in dens:
        for k, pose in enumerate(POSES[word]):
            src, sec = p.run(i2i_graph(f'kf_{word}.png', pose, 7, den), 'images')
            shutil.copy(src, D / f'{word}_{int(den * 100)}_{k}.png')
            p.n.log('keyframe', word, den, k, sec, 's')


def flipbook(word, den, hold=4, mid=2):
    """key poses held `hold` frames, `mid` cross-faded frames between, looped back to the first pose."""
    ks = [Image.open(D / f'{word}_{den}_{k}.png').convert('RGB').resize(overlay.SIZE, Image.LANCZOS) for k in range(len(POSES[word]))]
    fr = []
    for a, b in zip(ks, ks[1:] + ks[:1]):
        fr += [a] * hold + [Image.blend(a, b, (j + 1) / (mid + 1)) for j in range(mid)]
    tmp = D / f'{word}_{den}_raw.gif'
    fr[0].save(tmp, save_all=True, append_images=fr[1:], duration=120, loop=0)
    return overlay.make(tmp, word, None, D / f'final_{word}_{den}.gif', punch=False)


if __name__ == '__main__':
    dens = (0.6, 0.75)
    p.with_comfy(lambda: work('boire', p.OUT / 'keys' / 'boire_1.png', dens))
    for d in dens:
        print(flipbook('boire', int(d * 100)))
