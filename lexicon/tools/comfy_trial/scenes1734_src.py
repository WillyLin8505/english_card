"""Card #1734 (owner 12/28 「重做」): boire and ouvrir again, recipe from before 12/23, three storyboards each.
    python scenes1734_src.py [seed2]  ->  scenes1734.json   (keys boire_a.. are storyboard variants of one word)
boire: no water in the air in any frame (the old clip read as spitting). ouvrir: something goes from closed to open and stays open.
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
G = {'boire': ('frt6a3aec982109', 336), 'ouvrir': ('frta52ede37569b', 876)}
S = """
boire_a | verb | a golden orange hamster drinking from (a small white bowl of water:1.3) on a wooden floor, its mouth at the edge of the bowl | The hamster laps water from the bowl, its head moving a little. | a hamster drinking from a bowl
boire_b | verb | a golden orange hamster holding (a small blue cup:1.3) at its mouth with both paws, drinking, kitchen table | The hamster drinks from the cup, tilting it a little, its paws stay on the cup. | a hamster drinking from a cup held at its mouth
boire_c | verb | a golden orange hamster drinking through (a red straw from a tall glass of orange juice:1.3), the straw in its mouth | The hamster sips through the straw, its cheeks moving. | a hamster drinking through a straw
ouvrir_a | verb | a golden orange hamster standing behind (a closed red gift box with a lid:1.4), both paws on the lid | The hamster lifts the lid up, the box is open and the lid stays up. | a hamster with its paws on the lid of a box
ouvrir_b | verb | a golden orange hamster sitting behind (a big closed book lying on a table:1.4), its paws on the cover | The hamster opens the cover of the book and the book stays open. | a hamster with its paws on a closed book
ouvrir_c | verb | a golden orange hamster standing next to (a small closed wooden door in a wall:1.4), one paw on the door | The hamster pushes the door, the door swings open slowly and stays open. | a hamster with a paw on a small door
"""
out = {}
for ln in S.strip().splitlines():
    w, pos, scene, action, check = [x.strip() for x in ln.split(' | ')]
    g, r = G[w.split('_')[0]]
    out[w] = {'lemma': w.split('_')[0], 'pos': pos, 'scene': scene, 'action': action, 'check': check, 'guid': g, 'rank': r, 'by': 'Claude 12/28 (#1734)'}
if 'seed2' in sys.argv:  # seed 1: the door stayed shut and the hamster walked out of the frame; the bowl clip read as bathing
    out['ouvrir_c']['action'] = 'The wooden door swings open slowly and stays open. The hamster stays in place and watches the door.'
    out['boire_a']['action'] = 'The hamster keeps its mouth on the rim of the bowl and drinks, its body stays outside the bowl.'
json.dump(out, open(HERE / 'scenes1734.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out))
