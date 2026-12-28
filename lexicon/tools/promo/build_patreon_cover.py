"""Patreon header (4:1, 2500x625, < 3 MB) and avatar (1024) from the deck's own unlabelled start stills."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
L = Path(__file__).resolve().parents[2]
O = L / 'tools/comfy_trial/out2'; D = L / 'exports/patreon_cover'
st = lambda s, w: Image.open(O / f'{s}_paw_chibi/start/{w}_0.png').convert('RGB')
W, H = 2500, 625

def panel(im, cx, w=625):           # full height, w wide, centred on cx (0..1)
    im = im.resize((round(im.width * H / im.height), H), Image.LANCZOS)
    x = min(max(0, round(im.width * cx - w / 2)), im.width - w)
    return im.crop((x, 0, x + w, H))

def scenes():
    c = Image.new('RGB', (W, H))
    for i, (s, w, cx) in enumerate([('ltx1801', 'feuille', .5), ('ltx1001', 'prince', .5), ('ltx1501', 'vélo', .6), ('ltx2001', 'ballon', .5)]):
        c.paste(panel(st(s, w), cx), (i * 625, 0))
    return c

def title():
    c = Image.new('RGB', (W, H), '#f6e9d8')
    c.paste(panel(st('ltx1001', 'prince'), .5), (1250, 0)); c.paste(panel(st('ltx2001', 'ballon'), .5), (1875, 0))
    d = ImageDraw.Draw(c); f = lambda n, z: ImageFont.truetype('C:/Windows/Fonts/' + n, z)
    d.text((150, 165), 'Little Animal', font=f('georgiab.ttf', 132), fill='#3a1d17')
    d.text((150, 305), 'Flashcards', font=f('georgiab.ttf', 132), fill='#3a1d17')
    return c

D.mkdir(parents=True, exist_ok=True)
scenes().save(D / 'cover_A_scenes.jpg', quality=93); title().save(D / 'cover_B_title.jpg', quality=93)
s = st('ltx1001', 'secrétaire'); s.crop((215, 60, 675, 520)).resize((1024, 1024), Image.LANCZOS).save(D / 'avatar.jpg', quality=93)
v = Image.new('RGB', (1250, 1050), 'white')
for i, n in enumerate(('cover_A_scenes', 'cover_B_title')): v.paste(Image.open(D / f'{n}.jpg').resize((1250, 312)), (0, i * 325))
v.paste(Image.open(D / 'avatar.jpg').resize((390, 390)), (0, 655)); v.save(D / '_preview.jpg')

# owner 12/28: one hamster per picture, with the French word printed like on the cards (overlay.py: Arial Black, white, dark outline)
def labelled(im, word, size=(1664, 1248)):
    k = size[0] / 240; im = im.resize(size, Image.LANCZOS)
    ImageDraw.Draw(im).text((size[0] // 2, size[1] - 24 * k), word, font=ImageFont.truetype('C:/Windows/Fonts/ariblk.ttf', round(30 * k)),
                            fill='white', anchor='mm', stroke_width=round(30 * k / 9), stroke_fill=(40, 25, 50))
    return im

WORDS = [('ltx1001', 'prince'), ('ltx2001', 'ballon'), ('ltx1801', 'feuille'), ('ltx1501', 'vélo'), ('ltxbench', 'livre'), ('ltxbench', 'manger'),
         ('ltx1721', 'plage'), ('ltx1501', 'neige')]
v = Image.new('RGB', (4 * 410, 2 * 310), 'white')
for i, (s, w) in enumerate(WORDS):
    im = labelled(st(s, w), w); im.save(D / f'word_{w.replace("é", "e")}.jpg', quality=93); v.paste(im.resize((400, 300), Image.LANCZOS), (i % 4 * 410, i // 4 * 310))
v.save(D / '_words.jpg')
