"""python zoom8.py <set> <clip-name> -> out2/zoom_<clip>.jpg : 8 frames of one clip at 384x288 (closer look than strip6)."""
import sys
from pathlib import Path
from PIL import Image
HERE = Path(__file__).resolve().parent
g = Image.open(HERE / 'out2' / f'ltx{sys.argv[1]}_paw_chibi' / 'clip' / f'{sys.argv[2]}.gif')
sh = Image.new('RGB', (4 * 388, 2 * 292), 'white')
for i in range(8):
    g.seek(round(i * (g.n_frames - 1) / 7))
    sh.paste(g.convert('RGB').resize((384, 288), Image.LANCZOS), ((i % 4) * 388, (i // 4) * 292))
sh.save(HERE / 'out2' / f'zoom_{sys.argv[2]}.jpg', quality=88)
