"""Owner 12/7 「为什么一直上下跳…你要的应该是让仓鼠跑起来、动起来」: AnimateDiff can't act out a word and SDXL can't
draw pose sequences of the same hamster (keyframes.py). Cut-out animation instead (like paper puppets): rembg cuts
the hamster out of the SDXL still, the background stays still, only the hamster moves along a per-word motion path."""
import math, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image
from rembg import remove
import overlay

SIZE = overlay.SIZE


def cut(src, scale=2):
    """-> (background with the hamster painted out, RGBA hamster), both at SIZE*scale."""
    im = Image.open(src).convert('RGB').resize((SIZE[0] * scale, SIZE[1] * scale), Image.LANCZOS)
    fg = remove(im)  # RGBA
    a = np.array(fg)[:, :, 3]
    mask = cv2.dilate((a > 20).astype(np.uint8) * 255, np.ones((9, 9), np.uint8))
    bg = cv2.inpaint(np.array(im)[:, :, ::-1], mask, 7, cv2.INPAINT_TELEA)[:, :, ::-1]
    return Image.fromarray(bg), fg


def drink(t):
    """one loop, t in [0,1): lift and tilt back, two gulps, back down. -> (angle deg, dx, dy, sx, sy)"""
    up = math.sin(math.pi * min(1, t / 0.8)) ** 0.7 if t < 0.8 else 0  # tilt back and hold, then return
    gulp = max(0, math.sin(2 * math.pi * 3 * t)) * up * 0.06              # throat gulps while tilted
    return 22 * up, -3 * up, -16 * up, 1 + gulp * 0.6, 1 - gulp * 1.3


MOTIONS = {'drink': drink}


def animate(src, word, motion, out, frames=20, scale=2):
    bg, fg = cut(src, scale)
    box = fg.getbbox()
    pivot = ((box[0] + box[2]) / 2, box[3])  # feet
    res = []
    for i in range(frames):
        ang, dx, dy, sx, sy = MOTIONS[motion](i / frames)
        w, h = fg.size
        g = fg.resize((int(w * sx), int(h * sy)), Image.LANCZOS)
        px, py = pivot[0] * sx, pivot[1] * sy
        g = g.rotate(ang, Image.BICUBIC, center=(px, py), translate=(pivot[0] - px + dx * scale, pivot[1] - py + dy * scale))
        f = bg.copy()
        f.paste(g, (0, 0), g)
        res.append(f.resize(SIZE, Image.LANCZOS))
    tmp = Path(out).with_suffix('.raw.gif')
    res[0].save(tmp, save_all=True, append_images=res[1:], duration=90, loop=0)
    return overlay.make(tmp, word, None, out, punch=False)


if __name__ == '__main__':
    print(animate(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]))
