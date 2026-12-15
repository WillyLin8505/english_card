"""Card #1647: lossy_gif.encode round-trips exactly at tolerance 0 and stays close at the deck tolerances."""
import io
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageSequence

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools' / 'comfy_trial'))
import lossy_gif  # noqa: E402


def _frames(n=8, size=(96, 72)):
    out = []
    for i in range(n):
        im = Image.new('RGB', size, (40 + 10 * i, 120, 200))
        d = ImageDraw.Draw(im)
        d.ellipse((10 + 5 * i, 10, 50 + 5 * i, 50), fill=(250, 200, 60))
        d.rectangle((0, 60, size[0], size[1]), fill=(90, 160, 70))
        noise = np.random.default_rng(i).integers(-12, 13, (size[1], size[0], 3))  # AnimateDiff-like shimmer
        out.append(Image.fromarray(np.clip(np.asarray(im, np.int32) + noise, 0, 255).astype(np.uint8)))
    return out


def _decode(data):
    return [np.asarray(f.convert('RGB'), np.int32) for f in ImageSequence.Iterator(Image.open(io.BytesIO(data)))]


def test_lossless_matches_quantised_frames():
    fr = _frames()
    pal = lossy_gif.palette_of(fr, 63)
    dec = _decode(lossy_gif.encode(fr, 120, 63, 0, 0))
    assert len(dec) == len(fr)
    for got, f in zip(dec, fr):
        want = np.asarray(f.quantize(palette=pal, dither=Image.Dither.NONE).convert('RGB'), np.int32)
        assert (got == want).all()


def test_lossy_is_smaller_and_within_tolerance():
    fr = _frames()
    exact = lossy_gif.encode(fr, 120, 63, 0, 0)
    lossy = lossy_gif.encode(fr, 120, 63, 50, 30)
    assert len(lossy) <= len(exact)
    for got, f in zip(_decode(lossy), fr):
        err = np.sqrt(((got - np.asarray(f, np.int32)) ** 2).sum(-1))
        assert err.mean() < 30


def test_frame_delay_kept():
    im = Image.open(io.BytesIO(lossy_gif.encode(_frames(4), 120, 63, 20, 12)))
    assert im.n_frames == 4 and im.info.get('duration') == 120
