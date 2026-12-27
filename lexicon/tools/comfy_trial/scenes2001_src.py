"""Card #1730 (Manager 12/27): pictures for the 7 new words of ranks 2001-2007, recipe from before 12/23.
    python scenes2001_src.py   ->  scenes2001.json (3 animations) + static_rows_n1.json (4 static pictures, static_batch set n1)
Manager's first storyboards (shot / place / pose) are kept in out2/scenes2001_manager_orig.json.
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
NOTES = {n['lemma']: n for n in json.load(open(HERE.parent.parent / 'exports/new_words_2001/work/web_deliv/notes_2001_2007.json', encoding='utf-8'))}
ANIM = """
ballon | noun | a golden orange hamster sitting next to (a big red ball:1.4) on green grass | The hamster pats the red ball gently with one paw. | a hamster next to a ball
caméra | noun | a golden orange hamster standing next to (a black video camera on a tripod:1.4), plain background | The hamster blinks and tilts its head a little. | a hamster next to a video camera on a tripod
brancher | verb | a golden orange hamster holding (a white electric plug with a cable:1.4) next to (a wall socket:1.3) on a white wall | The hamster moves the plug toward the wall socket. | a hamster holding a plug next to a wall socket
"""
STATIC = """
apparition | B | | a golden orange hamster looking surprised at (a small white cartoon ghost floating in the air:1.4), dark blue room
arrondissement | A | 1er | a golden orange hamster standing next to (a big colourful city map with districts in different colours:1.4), plain background
artistique | B | | a golden orange hamster wearing a beret, holding a paintbrush, next to (a colourful painting on a wooden easel:1.4)
bio | B | | a golden orange hamster next to (a wicker basket full of fresh carrots, tomatoes and green leafy vegetables:1.3), green vegetable garden
"""
SEED2 = {'ballon': 'The hamster blinks and tilts its head a little.',
         'caméra': 'The hamster blinks and twitches its nose.',
         'brancher': 'The hamster blinks and tilts its head a little.'}
out = {}
for ln in ANIM.strip().splitlines():
    w, pos, scene, action, check = [x.strip() for x in ln.split(' | ')]
    if 'seed2' in sys.argv:
        action = SEED2[w]
    out[w] = {'pos': pos, 'scene': scene, 'action': action, 'check': check, 'guid': NOTES[w]['guid'],
              'rank': int(NOTES[w]['fields']['Rank']), 'by': 'Claude 12/27 (#1730: recipe from before 12/23)'}
json.dump(out, open(HERE / 'scenes2001.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
rows = []
for ln in STATIC.strip().splitlines():
    w, cls, ov, sb = [x.strip() for x in ln.split('|')]
    rows.append({'word': w, 'guid': NOTES[w]['guid'], 'rank': int(NOTES[w]['fields']['Rank']), 'class': cls,
                 'overlay': None if ov in ('', '-') else ov, 'storyboard': sb, 'replaces': None})
p = HERE / 'static_rows_n1.json'
if not p.exists() or 'rows' in sys.argv:
    json.dump(rows, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), len(rows))
