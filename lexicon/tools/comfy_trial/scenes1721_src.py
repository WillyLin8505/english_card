"""Card #1721 (owner 12/25): redo the 38 animations marked 未過審 with the recipe from before 12/23 (small chibi hamster,
plain storyboard, no shot / place / pose, no --noshrink). In-place small actions only.
    python scenes1721_src.py   ->  scenes1721.json
"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
S = """
boîte | noun | a hamster sitting next to an open cardboard box on a wooden floor | The hamster sniffs the edge of the box. | a hamster next to a box
sourire | verb | a hamster sitting on a table with a big happy smile | The hamster smiles and tilts its head a little. | a hamster smiling
fleur | noun | a hamster sitting in a garden next to a big red flower | The hamster leans toward the flower and sniffs it. | a hamster next to a flower
nez | noun | a hamster sitting on a table, its pink nose big and clear | The hamster twitches its pink nose. | a hamster twitching its nose
salon | noun | a hamster sitting on a sofa in a cosy living room with a lamp and a rug | The hamster looks around the living room. | a hamster in a living room
docteur | noun | a hamster wearing a white doctor coat with a stethoscope around its neck, sitting on a desk | The hamster nods gently. | a hamster doctor
acteur | noun | a hamster wearing a small bow tie sitting on a theatre stage with red curtains and a spotlight | The hamster bows its head a little. | a hamster actor on a stage
baisser | verb | a hamster sitting on a table with its head held up | The hamster slowly lowers its head. | a hamster lowering its head
auto | noun | a golden orange hamster sitting next to (a small red toy car:1.4) on a wooden floor | The hamster pats the toy car with one paw. | a hamster next to a car
cadeau | noun | a hamster sitting next to a wrapped present with a red bow | The hamster sniffs the ribbon of the present. | a hamster next to a present
jaune | adj | a hamster sitting next to a big yellow lemon and a yellow banana on a yellow cloth | The hamster looks at the yellow lemon. | a hamster next to yellow things
sommet | noun | a hamster sitting on the rocky top of a mountain with clouds below and blue sky | The hamster looks around from the mountain top. | a hamster on a mountain top
bar | noun | a hamster sitting on a wooden bar counter with bottles on shelves behind it | The hamster looks left and right along the bar. | a hamster at a bar
croix | noun | a hamster sitting next to a small wooden cross standing on a table | The hamster looks up at the wooden cross. | a hamster next to a cross
repas | noun | a hamster sitting at a small table with a plate of food, bread and a bowl of soup | The hamster nibbles a small piece of bread. | a hamster with a meal
vêtement | noun | a hamster wearing a tiny blue knitted sweater, sitting on a table | The hamster looks down at its sweater. | a hamster wearing clothes
piste | noun | a hamster sitting on a red running track with white lane lines | The hamster looks along the track. | a hamster on a track
plage | noun | a hamster sitting on a sandy beach with blue sea and a small shell | The hamster looks at the sea. | a hamster on a beach
sale | adj | a hamster covered in brown mud sitting in a muddy puddle | The hamster shakes a little, mud dripping. | a dirty hamster
appartement | noun | a hamster sitting on the floor of a small apartment room with a sofa, a window and a door | The hamster looks around the room. | a hamster in an apartment
balle | noun | a hamster sitting next to a small red ball on a wooden floor | The hamster nudges the ball with its nose. | a hamster next to a ball
bibliothèque | noun | a hamster sitting in front of tall wooden bookshelves full of books | The hamster looks up at the books. | a hamster in a library
forêt | noun | a hamster sitting on moss in a green forest with tall trees | The hamster looks up at the tall trees. | a hamster in a forest
orange | noun | a hamster sitting next to one big orange fruit on a table | The hamster sniffs the orange. | a hamster next to an orange
dessin | noun | a hamster sitting next to a sheet of paper with a colourful drawing and some crayons | The hamster looks down at the drawing. | a hamster next to a drawing
étoile | noun | a golden orange hamster sitting on a hill at night under (one big bright yellow star:1.4) in the dark sky | The hamster looks up at the star. | a hamster looking at a star
chaleur | noun | a hamster sitting on hot sand under a blazing sun, cheeks red | The hamster pants a little in the heat. | a hamster feeling the heat
arbre | noun | a hamster sitting at the foot of a big tree with a thick trunk | The hamster looks up at the tree. | a hamster next to a tree
pluie | noun | a hamster sitting under a big green leaf while rain falls around it | The hamster watches the rain fall. | a hamster in the rain
caisse | noun | a hamster sitting next to a wooden crate | The hamster sniffs the wooden crate. | a hamster next to a crate
casser | verb | a hamster sitting next to a broken plate in pieces on the floor | The hamster looks down at the broken pieces. | a hamster next to a broken plate
portrait | noun | a hamster sitting next to a framed portrait painting of a hamster on a wall | The hamster looks up at the portrait. | a hamster next to a portrait
chocolat | noun | a hamster sitting next to a big bar of chocolate on a table | The hamster sniffs the chocolate bar. | a hamster next to chocolate
os | noun | a golden orange hamster sitting next to (a big white dog bone:1.4) on the ground | The hamster sniffs the bone. | a hamster next to a bone
pause | noun | a hamster sitting back in a tiny armchair next to a cup of tea | The hamster relaxes and blinks slowly. | a hamster taking a break
foot | noun | a hamster sitting next to a football on green grass | The hamster nudges the football with its nose. | a hamster next to a football
oiseau | noun | a golden orange hamster sitting next to (a small blue bird perched on a low branch:1.4) | The hamster looks up at the bird. | a hamster looking at a bird
oreille | noun | a hamster sitting on a table, its round ears big and clear | The hamster wiggles its round ears. | a hamster wiggling its ears
"""
N = {n['word']: n for n in json.load(open(HERE / 'out2' / 'abstract_plan' / 'notes_dump.json', encoding='utf-8'))['notes']}
out = {}
for ln in S.strip().splitlines():
    w, pos, scene, action, check = [x.strip() for x in ln.split(' | ')]
    out[w] = {'pos': pos, 'scene': scene, 'action': action, 'check': check, 'guid': N[w]['guid'], 'rank': int(N[w]['rank']),
              'by': 'Claude 12/25 (#1721: recipe from before 12/23, in-place small actions)'}
# seed 2 (12/25): "sniffs / looks down / lowers / bows" made LTX redraw the hamster as a realistic one in the last frames
# (16 of 35 clips). The second seed keeps the head up.
CALM = 'The hamster blinks and tilts its head a little.'
for w in 'auto bar boîte caisse casser chaleur dessin fleur foot pause piste pluie repas'.split():
    out[w]['action'] = CALM
out['acteur']['action'] = 'The hamster waves one paw a little.'
out['forêt']['action'] = 'The hamster blinks and twitches its nose.'
out['baisser']['action'] = 'The hamster slowly crouches down a little.'
json.dump(out, open(HERE / 'scenes1721.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out))
