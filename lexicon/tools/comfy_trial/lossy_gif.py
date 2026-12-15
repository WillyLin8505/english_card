"""Card #1647: small GIF encoder with gifsicle-style lossy compression (no gifsicle/ffmpeg on this PC, Pillow can't do it).

At 320x240 the overlay's zoom wobble and AnimateDiff's shimmer change every pixel every frame, so a plain 64-colour
GIF is ~1 MB. Two tricks, both bounded by a colour distance (RGB Euclidean, 0-441):
  * temporal: a pixel whose new colour is within `t_tol` of what is already on screen stays transparent
    (frame disposal "keep"), so unchanged areas cost almost nothing;
  * LZW: while growing a dictionary string, the next pixel may take any colour within `l_tol` of its own
    (gifsicle --lossy idea), so strings get longer and codes fewer.
One global palette of 63 colours + 1 transparent index (6-bit table = "64 colours"). Tolerance 0/0 is lossless.

    data = encode(frames_rgb, duration_ms, colors=63, l_tol=20, t_tol=12)
"""
import struct
import numpy as np
from PIL import Image


def palette_of(frames, colors):
    pick = frames[::3]
    w, h = pick[0].size
    strip = Image.new('RGB', (w, h * len(pick)))
    for i, f in enumerate(pick):
        strip.paste(f, (0, h * i))
    return strip.quantize(colors, method=Image.Quantize.MEDIANCUT)


def _lzw(pixels, ok, min_size):
    """pixels: list of palette indices. ok(i, pos, want) -> may pixel `pos` (wanting index `want`) be shown as i?
    Returns (data bytes, emitted indices) so the caller knows what is on screen."""
    clear, eoi = 1 << min_size, (1 << min_size) + 1
    out, acc, nbits = bytearray(), 0, 0

    def put(code, size):
        nonlocal acc, nbits
        acc |= code << nbits
        nbits += size
        while nbits >= 8:
            out.append(acc & 255)
            acc >>= 8
            nbits -= 8

    def reset():
        # children[code] = {value: child code}; value[code] = last pixel value of that string
        return [dict() for _ in range(4096)], list(range(clear)) + [None] * (4096 - clear), min_size + 1, eoi + 1

    children, value, size, nxt = reset()
    put(clear, size)
    shown = [0] * len(pixels)
    cur = pixels[0]
    shown[0] = cur
    for pos in range(1, len(pixels)):
        want = pixels[pos]
        kids = children[cur]
        nxt_code = kids.get(want)
        if nxt_code is None and kids:
            for v, c in kids.items():  # lossy: any existing extension whose colour is close enough
                if ok(v, pos, want):
                    nxt_code = c
                    break
        if nxt_code is not None:
            cur = nxt_code
            shown[pos] = value[cur]
            continue
        put(cur, size)
        if nxt < 4096:
            kids[want] = nxt
            value[nxt] = want
            nxt += 1
            if nxt > (1 << size) and size < 12:
                size += 1
        else:
            put(clear, size)
            children, value, size, nxt = reset()
        cur = want
        shown[pos] = want
    put(cur, size)
    put(eoi, size)
    if nbits:
        out.append(acc & 255)
    return bytes(out), shown


def _blocks(data):
    return b''.join(bytes([len(data[i:i + 255])]) + data[i:i + 255] for i in range(0, len(data), 255)) + b'\x00'


def encode(frames, duration, colors=63, l_tol=0, t_tol=0):
    colors = min(colors, 63)
    pal_img = palette_of(frames, colors)
    pal = np.array(pal_img.getpalette()[:colors * 3], dtype=np.int32).reshape(-1, 3)
    pal = np.vstack([pal, np.zeros((64 - len(pal), 3), np.int32)])
    T = 63  # transparent index
    d2 = ((pal[:, None, :] - pal[None, :, :]) ** 2).sum(-1)
    close = (d2 <= l_tol * l_tol).tolist()  # close[a][b]: palette colours a and b are interchangeable
    w, h = frames[0].size
    head = b'GIF89a' + struct.pack('<HHBBB', w, h, 0xF5, 0, 0) + pal.astype(np.uint8).tobytes()
    head += b'\x21\xff\x0bNETSCAPE2.0\x03\x01\x00\x00\x00'  # loop forever
    body, canvas = [], None
    for f in frames:
        idx = np.asarray(f.quantize(palette=pal_img, dither=Image.Dither.NONE), dtype=np.int32).ravel()
        if canvas is None:
            stay = np.zeros(len(idx), bool)
        else:
            stay = ((canvas - pal[idx]) ** 2).sum(-1) <= t_tol * t_tol
        want = np.where(stay, T, idx).tolist()
        stay_l = stay.tolist()
        idx_l = idx.tolist()

        def ok(v, pos, wnt):
            if v == T:
                return stay_l[pos]
            return close[v][idx_l[pos]]

        lzw, shown = _lzw(want, ok if (l_tol or t_tol) else (lambda v, p, x: False), 6)
        shown = np.array(shown)
        if canvas is None:
            canvas = pal[shown]
        else:
            m = shown != T
            canvas = canvas.copy()
            canvas[m] = pal[shown[m]]
        gce = b'\x21\xf9\x04' + struct.pack('<BHBB', (1 << 2) | 1, max(2, round(duration / 10)), T, 0)
        desc = b'\x2c' + struct.pack('<HHHHB', 0, 0, w, h, 0)
        body.append(gce + desc + b'\x06' + _blocks(lzw))
    return head + b''.join(body) + b'\x3b'
