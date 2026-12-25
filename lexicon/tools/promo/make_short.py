"""15-second vertical promo video from deck animations (board card #1718, owner 12/25 「短影片你做一下，我看一下感覺」).

    python lexicon/tools/promo/make_short.py [out.mp4]

Hook word: animation first, question on top; then the answer with audio; three more words; end card.
Uses the 512x384 LTX clips (out2/<set>/clip/<word>_<seed>.gif), the word audio from the owner's Anki media
(read only), and the ffmpeg binary that ships with ComfyUI's imageio_ffmpeg. Nothing is uploaded.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageSequence

ROOT = Path(__file__).resolve().parents[3]
OUT2 = ROOT / "lexicon" / "tools" / "comfy_trial" / "out2"
MEDIA = Path(os.environ["APPDATA"]) / "Anki2" / "User 1" / "collection.media"
FFMPEG = Path(r"D:\ComfyUI\ComfyUI_windows_portable\python_embeded\Lib\site-packages\imageio_ffmpeg\binaries\ffmpeg-win-x86_64-v9.0.2.exe")
W, H, FPS = 1080, 1920, 24
BG, INK, SOFT, ACCENT = (255, 247, 236), (52, 38, 28), (140, 116, 98), (214, 108, 52)
FB, FR = "C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/segoeui.ttf"

# (word shown, set, clip seed, IPA, English, audio file)
HOOK = ("le chocolat", "ltx1651_paw_chibi", "chocolat_1", "/ʃɔ.kɔ.la/", "chocolate", "frtop_ce62cb7cd593ccf8.mp3")
MORE = [
    ("la pluie", "ltx1501_paw_chibi", "pluie_1", "/plɥi/", "rain", "frtop_f17b9494903ee3b3.mp3"),
    ("la douche", "ltx1951_paw_chibi", "douche_1", "/duʃ/", "shower", "frtop_756cf17dba69743f.mp3"),
    ("le trésor", "ltx1951_paw_chibi", "trésor_1", "/tʁe.zɔʁ/", "treasure", "frtop_4ed079cfc6457b25.mp3"),
]
ANIM_Y, ANIM_H = 470, 810


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def clip(set_: str, name: str) -> list[Image.Image]:
    im = Image.open(OUT2 / set_ / "clip" / f"{name}.gif")
    return [f.convert("RGB").resize((W, ANIM_H), Image.LANCZOS) for f in ImageSequence.Iterator(im)]


def centered(d: ImageDraw.ImageDraw, y: int, text: str, f: ImageFont.FreeTypeFont, fill) -> None:
    w = d.textlength(text, font=f)
    d.text(((W - w) / 2, y), text, font=f, fill=fill)


def frame(anim: Image.Image, top: list[tuple[str, int, tuple]], bottom: list[tuple[str, str, int, tuple]]) -> Image.Image:
    im = Image.new("RGB", (W, H), BG)
    im.paste(anim, (0, ANIM_Y))
    d = ImageDraw.Draw(im)
    y = 210
    for text, size, fill in top:
        centered(d, y, text, font(FB, size), fill)
        y += int(size * 1.25)
    y = ANIM_Y + ANIM_H + 70
    for text, path, size, fill in bottom:
        centered(d, y, text, font(path, size), fill)
        y += int(size * 1.35)
    d.text((40, H - 90), "Hamster French Cards", font=font(FB, 38), fill=SOFT)
    d.text((W - 40 - d.textlength("AI animation", font=font(FR, 32)), H - 84), "AI animation", font=font(FR, 32), fill=SOFT)
    return im


def main() -> int:
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "lexicon" / "exports" / "promo_video" / "hamster_short_v1.mp4"
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="short_"))
    n = 0
    cues: list[tuple[float, str]] = []  # (seconds, audio file)

    def emit(im: Image.Image) -> None:
        nonlocal n
        im.save(tmp / f"f{n:05d}.jpg", quality=92)
        n += 1

    word, set_, name, ipa, en, snd = HOOK
    frames = clip(set_, name)
    for a in frames:  # question
        emit(frame(a, [("How do you say this", 76, INK), ("in French?", 76, ACCENT)], []))
    cues.append((n / FPS + 0.15, snd))
    for a in frames:  # answer
        emit(frame(a, [("How do you say this", 76, SOFT), ("in French?", 76, SOFT)],
                   [(word, FB, 128, INK), (ipa, FR, 60, SOFT), (en, FB, 68, ACCENT)]))
    for word, set_, name, ipa, en, snd in MORE:
        cues.append((n / FPS + 0.25, snd))
        for a in clip(set_, name)[:60]:
            emit(frame(a, [("One hamster.", 76, INK), ("One word.", 76, ACCENT)],
                       [(word, FB, 128, INK), (ipa, FR, 60, SOFT), (en, FB, 68, ACCENT)]))
    last = frames[0]
    for _ in range(int(FPS * 3)):  # end card
        emit(frame(last, [("2,000 French words", 84, INK), ("for Anki", 84, ACCENT)],
                   [("200 words free", FB, 104, INK), ("link in bio", FB, 64, ACCENT)]))

    cmd = [str(FFMPEG), "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(tmp / "f%05d.jpg")]
    for _, snd in cues:
        cmd += ["-i", str(MEDIA / snd)]
    mix = "".join(f"[{i + 1}:a]adelay={int(t * 1000)}:all=1,volume=1.6[a{i}];" for i, (t, _) in enumerate(cues))
    mix += "".join(f"[a{i}]" for i in range(len(cues))) + f"amix=inputs={len(cues)}:normalize=0,apad[a]"
    cmd += ["-filter_complex", mix, "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
            "-c:a", "aac", "-b:a", "128k", "-t", f"{n / FPS:.3f}", "-movflags", "+faststart", str(out)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        print(r.stderr[-800:], file=sys.stderr)
        return 1
    print(f"{out} | {n} frames, {n / FPS:.1f} s, {out.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
