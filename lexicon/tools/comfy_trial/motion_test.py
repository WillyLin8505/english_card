"""Owner 12/7 「为什么一直上下跳…你要的应该是让仓鼠跑起来、动起来…先做一张…喝水的」:
the bounce was overlay.py's whole-frame squash; now no bounce, and AnimateDiff itself must move the hamster.
Tries several denoise / motion-scale / motion-prompt settings on the same boire still -> out2/motion/."""
import shutil, sys
from PIL import Image
import pipeline as p, overlay

D = p.OUT / 'motion'
MOVE = ('drinking: a hamster lifting a glass to its mouth and tilting it up, gulping water, head tilting back, '
        'throat moving, paws moving the glass, in a kitchen')
TRIES = [('a', 0.5, 1.0, p.SCENES['boire']), ('b', 0.55, 1.2, MOVE), ('c', 0.62, 1.2, MOVE), ('d', 0.7, 1.1, MOVE), ('e', 0.6, 1.4, MOVE)]


def work():
    D.mkdir(exist_ok=True)
    inp = p.rt.COMFY / 'ComfyUI' / 'input'
    Image.open(p.OUT / 'keys' / 'boire_1.png').convert('RGB').resize((p.W, p.H), Image.LANCZOS).save(inp / 'mt_boire.png')
    for tag, den, sc, prompt in TRIES:
        src, sec = p.run(p.anim_graph('mt_boire.png', prompt, 5, den, sc), 'gifs')
        shutil.copy(src, D / f'boire_{tag}.gif')
        overlay.make(D / f'boire_{tag}.gif', 'boire', None, D / f'final_boire_{tag}.gif', punch=False)
        p.n.log('motion', tag, den, sc, sec, 's')


if __name__ == '__main__':
    p.with_comfy(work)
