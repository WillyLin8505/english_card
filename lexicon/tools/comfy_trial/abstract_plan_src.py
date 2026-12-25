"""Plan for the words that have no usable animation (card #1717, owner 12/25: scale up A 疊字 + B 情境圖, no contrast
pictures). Classifies every note whose Animation is empty or marked 未過審 into:

  A     static still + number / symbol pasted with PIL (never drawn by the model)
  B     static still of one fixed symbol or typical scene, one character
  none  no picture (function words, and abstract words with no scene that reads at a glance)
  anim  concrete word that was never tried as an animation (listed only, not made here)

    python abstract_plan_src.py     # reads out2/abstract_plan/notes_dump.json (abstract_dump.py), writes abstract_plan.json

Line format: word | badge | scene   (A)      word | scene   (B)
Badges starting with @ are drawn shapes (static_batch.py: week, months, grid, cal, flag, ...). `=set/word` as the scene
reuses the start still that already passed judging in an animation batch whose video failed.
"""
import json
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
T = 'a hamster sitting on a plain wooden table, soft plain background'

A = f"""
un | 1 | a hamster holding one sunflower seed, plain soft background
deux | 2 | {T}
trois | 3 | {T}
quatre | 4 | {T}
cinq | 5 | {T}
six | 6 | {T}
neuf | 9 | {T}
douze | 12 | a hamster next to (a closed egg carton:1.3) on a kitchen table
quinze | 15 | {T}
trente | 30 | a hamster next to (a big pile of hazelnuts:1.3)
zéro | 0 | a hamster looking into (an empty wooden bowl:1.4), nothing inside the bowl
million | 1 000 000 | a hamster in front of (a huge mountain of gold coins:1.4)
milliard | 1 000 000 000 | a hamster looking up at (a night sky full of countless stars:1.4)
centaine | ≈ 100 | a hamster next to (a big glass jar full of colourful buttons:1.4)
millier | ≈ 1000 | a hamster in (a huge field of red tulips:1.4)
demi | ½ | a hamster next to (one half of a cut orange:1.4) on a table
moitié | ½ | a hamster next to (a red apple cut in half:1.4) on a table
quart | ¼ | a hamster next to (a single triangular slice of round cheese:1.4) on a table
tiers | ⅓ | a hamster next to (a round pie with one big slice missing:1.4) on a table
double | ×2 | a hamster next to (two identical red cherries joined by their stems:1.4)
doubler | ×2 | a hamster next to (two identical stacks of pancakes:1.3)
deuxième | 2e | a hamster with (a silver medal around its neck:1.4)
second | 2e | a hamster standing on (a small silver podium block:1.3)
troisième | 3e | a hamster with (a bronze medal around its neck:1.4)
quatrième | 4e | {T}
cinquième | 5e | {T}
chiffre | 0–9 | a hamster next to (a wooden abacus:1.4)
nombre | 123 | a hamster next to (a pocket calculator:1.4) on a desk
numéro | N° 7 | a hamster standing in front of (a blue house door:1.4)
calcul | 2 + 2 = 4 | a hamster next to (a wooden abacus:1.4) on a school desk
somme | 2 + 3 = 5 | a hamster next to (a small pile of acorns:1.3) on a table
plus | + | a hamster next to (a big pile of sunflower seeds:1.3)
moins | − | a hamster next to (one tiny sunflower seed:1.3) on an empty table
ajouter | + 1 | a hamster putting (one more wooden block on top of a tower of blocks:1.4)
égalité | = | a hamster next to (a balance scale with two level pans:1.4)
pareil | = | a hamster between (two identical red apples:1.4)
différence | ≠ | a hamster between (one red apple and one green pear:1.4)
division | ÷ | a hamster next to (a round cake cut into equal slices:1.4)
environ | ≈ | a hamster next to (a glass jar of jelly beans:1.3)
maximum | MAX | a hamster next to (a glass filled to the brim with water:1.4)
minimum | MIN | a hamster next to (a big glass with only one drop of water at the bottom:1.4)
taux | % | a hamster next to (a pocket calculator:1.3) on a desk
positif | + | a happy hamster in a sunny garden with flowers
hausse | ↗ | a hamster climbing (a steep green hill:1.3)
augmentation | ↗ | a hamster next to (three stacks of coins, each taller than the last:1.4)
augmenter | ↗ | a hamster next to (a tower of wooden blocks getting taller:1.3)
croissance | ↗ | a hamster next to (a young green plant sprout growing in a pot:1.4)
réduction | ↘ | a hamster next to (a tiny shopping bag:1.3)
réduire | ↘ | a hamster next to (three stacks of coins, each smaller than the last:1.4)
gauche | ← | a hamster seen from behind standing at a fork in a forest path
droite | → | a hamster seen from behind standing at a fork in a country road
bas | ↓ | a hamster at the top of a small wooden staircase looking down
retour | ↩ | a hamster with a tiny backpack walking toward (a cosy little house:1.3)
échange | ⇄ | a hamster between (a red apple on one side and a yellow banana on the other side:1.3)
cycle | ↻ | a hamster next to (a bicycle wheel:1.3)
longueur | ↔ | a hamster next to (a very long baguette lying on a table:1.4)
hauteur | ↕ | a hamster next to (a very tall sunflower:1.4)
distance | ↔ | a hamster on a long straight path, (a tiny house far away on the horizon:1.3)
nord | N | a hamster next to (a big brass compass:1.4), snowy pine forest
sud | S | a hamster next to (a big brass compass:1.4), sunny beach with palm trees
ouest | O | a hamster next to (a big brass compass:1.4), sunset over the sea
minute | 1 min | a hamster next to (a small sand hourglass:1.4)
seconde | 1 s | a hamster next to (a silver stopwatch:1.4)
midi | 12:00 | a hamster having a picnic on grass under (a bright sun high in the blue sky:1.3)
tard | 23:00 | a hamster yawning at a window at night, (crescent moon and stars outside:1.3), a candle
semaine | @week:all | a hamster next to (a wall calendar:1.3)
lundi | @week:0 | a hamster with (a tiny school bag:1.3) at a front door in the morning
mardi | @week:1 | a hamster at a small desk with a book
mercredi | @week:2 | a hamster playing with (a red ball:1.3) in a garden
jeudi | @week:3 | a hamster at a small desk with a pencil
vendredi | @week:4 | a happy hamster leaving a tiny office door at sunset
samedi | @week:5 | a hamster lying on (a picnic blanket in a park:1.3)
dimanche | @week:6 | a hamster in a cosy armchair with (a cup of tea:1.3), relaxed
mois | @grid | a hamster next to (a wall calendar:1.3)
janvier | @months:0 | a hamster in deep snow next to (a snowman:1.4)
février | @months:1 | a hamster wearing a red scarf in a snowy street
mars | @months:2 | a hamster next to (the first small flowers coming up through melting snow:1.3)
avril | @months:3 | a hamster under (a small umbrella in light spring rain:1.3), tulips
mai | @months:4 | a hamster in a meadow full of (white lily of the valley flowers:1.3)
juin | @months:5 | a hamster next to (a basket of red cherries:1.4), sunny orchard
juillet | @months:6 | a hamster on a sunny beach with (a sand castle:1.3)
août | @months:7 | a hamster wearing sunglasses under (a beach umbrella:1.3)
septembre | @months:8 | a hamster with (a school bag and a pile of school books:1.3)
octobre | @months:9 | a hamster next to (an orange pumpkin:1.4), autumn leaves falling
novembre | @months:10 | a hamster holding a small umbrella in grey rain, bare trees
décembre | @months:11 | a hamster next to (a decorated Christmas tree with presents:1.4)
date | @cal:25 | a hamster next to (a wall calendar:1.3)
quand | ? | a hamster looking up at (a big round wall clock:1.4)
où | ? | a hamster looking at (a big open paper map on the ground:1.4)
combien | ? | a hamster looking at (a pile of gold coins:1.4) on a table
tonne | 1 t | a hamster next to (a huge black iron weight:1.4)
degré | 20° | a hamster next to (a big wall thermometer:1.4)
température | °C | a hamster next to (a big red glass thermometer:1.4)
euro | € | a hamster next to (a small pile of gold and silver coins:1.4)
cher | €€€ | a hamster looking at (a big sparkling diamond ring in a jewellery shop window:1.4)
coût | 5 € | a hamster next to (a red apple on a market stall:1.3)
vendre | 5 € | a hamster standing behind (a small market stall with baskets of apples:1.4)
gratuitement | 0 € | a hamster taking (a cookie from a full plate of cookies:1.3) on a table
promotion | −50 % | a hamster next to (a shopping bag with a red ribbon:1.3) in a shop
oui | @tick | a happy smiling hamster, plain soft green background
non | @cross | a hamster with (arms crossed, frowning:1.3), plain soft red background
ok | OK | a happy smiling hamster, plain soft blue background
vrai | 2 + 2 = 4 ✓ | a hamster in front of (an empty clean green school blackboard:1.3)
faux | 2 + 2 = 5 ✗ | a hamster in front of (an empty clean green school blackboard:1.3)
interdire | @ban | a hamster standing in front of (a closed wooden gate:1.3)
attention | @warn | a hamster stopping in front of (a wet slippery floor with a puddle:1.3)
dangereux | ☠ | a hamster looking at (a dark glass bottle with bubbling green liquid:1.4)
urgence | 112 | a hamster next to (a red telephone:1.4)
secours | SOS | a hamster next to (a red and white lifebuoy ring:1.4) on a beach
amour | @heart | a hamster holding (a red rose:1.4)
amoureux | @heart | a blushing hamster holding (a bouquet of pink flowers:1.4)
adorer | @heart | a happy hamster hugging (a giant sunflower seed:1.4)
qualité | @stars | a hamster next to (a shiny gold trophy cup:1.3)
excellent | 20/20 | a proud hamster holding (a sheet of paper:1.3) at a school desk
parfait | 100 % | a hamster next to (a perfect round layered cake with one cherry on top:1.4)
score | 3 – 1 | a hamster on a green football field next to (a football:1.4)
mail | @ | a hamster next to (an open laptop computer:1.4)
code | 1234 | a hamster next to (a closed metal safe with a round dial:1.4)
information | @info | a hamster standing at (a small reception desk:1.3)
hôpital | @hosp | a hamster in front of (a white hospital building:1.3)
arrêt | @stop | a hamster standing still at the side of a road, (a crossroads:1.2)
sortie | @exit | a hamster walking toward (an open door with bright light outside:1.4)
fin | FIN | a hamster in front of (a cinema screen with red curtains closing:1.3)
limite | @limit:50 | a hamster at the side of a country road, (a toy car on the road:1.2)
énergie | ⚡ | a hamster next to (a big green battery:1.4)
nucléaire | ☢ | a hamster seen from behind looking at (two big cooling towers with steam on the horizon:1.4)
numérique | 0101 | a hamster next to (an open laptop computer with a glowing blue screen:1.4)
formule | E = mc² | a hamster in front of (an empty clean green school blackboard:1.3)
traduction | Bonjour = Hello | a hamster next to (two thick dictionaries:1.4) on a desk
note | ♪ | a hamster next to (a small toy piano:1.4)
vidéo | @play | a hamster in front of (a big television screen:1.4)
statistique | @bars | a hamster next to (a pocket calculator and a notebook:1.3) on a desk
sondage | @pie | a hamster holding (a clipboard:1.4)
forme | @shapes | a hamster next to (wooden toy blocks: a ball, a cube and a pyramid:1.4)
angle | @angle | a hamster next to (a wooden set square triangle ruler:1.4) on a desk
ligne | @line | a hamster next to (a long wooden ruler:1.3) on a desk
point | @dot | a hamster next to (a sharp pencil:1.3) on a white desk
destination | @pin | a hamster with a tiny suitcase looking at (a big paper map:1.4)
allemand | @flag:de | {T}
italien | @flag:it | {T}
belge | @flag:be | {T}
russe | @flag:ru | {T}
japonais | @flag:jp | {T}
suisse | @flag:ch | {T}
européen | @flag:eu | {T}
anglais | @flag:en | {T}
gay | @flag:rainbow | a happy hamster, plain soft background
citer | « » | a hamster next to (an open thick book:1.4) on a desk
dormir | Zzz | a hamster curled up in (a tiny bed under a blue blanket:1.4), night, seen from the side
sommeil | Zzz | a hamster wearing (a tiny night cap:1.3) lying on (a big soft pillow:1.3), night
garer | @park | =1351r/garer
"""

B = """
sur | a hamster sitting (on top of a wooden box:1.4)
dessus | a hamster sitting (on top of a big red mushroom:1.4)
dessous | a hamster sitting (underneath a wooden table:1.4), table above its head
dedans | a hamster sitting (inside an open cardboard box:1.4), only its head and paws showing over the edge
compter | a hamster moving the beads of (a wooden abacus:1.4)
craie | a hamster holding (a white stick of chalk:1.4) in front of a green blackboard
bonjour | a happy hamster (waving one paw:1.3) at a window with morning sunrise
image | a hamster looking at (a framed painting on a wall:1.4)
source | a hamster next to (a small spring of clear water flowing out of mossy rocks:1.4)
appel | a hamster next to (a ringing red telephone:1.4)
message | a hamster holding (a white envelope with a red wax seal:1.4)
carte | a hamster looking at (a big unfolded paper map:1.4)
payer | a hamster putting (a gold coin on a shop counter:1.4)
page | a hamster turning (a page of a big open book:1.4)
vol | a hamster watching (a white paper airplane flying in the blue sky:1.4)
lumière | a hamster sitting in the dark under (a glowing desk lamp, a bright cone of light:1.4)
règle | a hamster next to (a long yellow wooden ruler:1.4) on a desk
signer | a hamster holding (a feather quill pen over a sheet of paper:1.4)
album | a hamster looking at (an open photo album:1.4)
maladie | a hamster in bed under a blanket with (an ice bag on its head and a thermometer:1.4), medicine bottle on the bedside table
malade | a hamster wrapped in a blanket in an armchair with (a thermometer and a cup of hot tea:1.4), a box of tissues
avion | a hamster next to (a white toy airplane:1.4) on a table, blue sky background
froid | a hamster wearing (a woolly hat and a scarf:1.3) in deep snow, snowflakes falling
siège | a hamster sitting on (a small red armchair:1.4)
vent | a hamster holding its hat in (a strong wind, autumn leaves flying, grass bent sideways:1.4)
papier | a hamster next to (a stack of blank white paper sheets:1.4)
coin | a hamster sitting (in the corner of an empty room where two walls meet:1.4)
loi | a hamster next to (a wooden judge gavel and a thick book:1.4)
justice | a hamster next to (a golden balance scale of justice:1.4)
juger | a hamster wearing (a judge wig:1.2) holding (a wooden gavel:1.4) behind a desk
problème | a worried hamster looking at (a broken flower pot in pieces on the floor, soil spilled:1.4)
idée | a hamster with (a glowing light bulb above its head:1.4), dark background
meilleur | a hamster holding (a big gold trophy cup:1.4)
plan | a hamster looking at (a big blue architect blueprint spread on a table:1.4)
but | a hamster next to (a football inside a white goal net:1.4) on green grass
nouvelle | a hamster reading (a big newspaper:1.4)
art | a hamster wearing a beret painting on (a canvas on a wooden easel:1.4)
sécurité | a hamster next to (a big closed golden padlock on a door:1.4)
force | a strong hamster lifting (a small black dumbbell above its head:1.4)
recherche | a hamster looking through (a big magnifying glass:1.4)
rechercher | a hamster holding (a big magnifying glass over a paper map:1.4)
mesurer | a hamster holding (a yellow measuring tape along a wooden plank:1.4)
mesure | a hamster next to (a yellow measuring tape:1.4) on a workbench
direction | a hamster looking up at (a wooden signpost with arrows pointing different ways:1.4)
âge | a hamster next to (a birthday cake with lit candles:1.4)
confiance | a hamster calmly walking across (a narrow wooden plank bridge over a stream:1.4)
liberté | a happy hamster walking out of (an open golden cage with its door wide open:1.4) into a sunny meadow
lien | a hamster next to (two big metal chain links joined together:1.4)
poste | a hamster putting a letter into (a yellow mailbox:1.4)
succès | a happy hamster on (the top step of a winners podium:1.3) holding a gold trophy
victoire | a happy hamster crossing (a finish line ribbon:1.3) with confetti falling
nature | a hamster in (a green forest with ferns, moss and a small stream:1.4)
annoncer | a hamster holding (a red megaphone:1.4)
différent | a hamster looking at (a row of green apples with one red apple among them:1.4)
espace | a hamster wearing (an astronaut helmet:1.3) floating in (outer space with planets and stars:1.4)
presse | a hamster next to (a tall stack of folded newspapers:1.4)
université | a hamster wearing (a black graduation cap:1.4) holding a rolled diploma
voie | a hamster seen from behind sitting next to (railway tracks leading to the horizon:1.4)
honneur | a proud hamster with (a gold medal with a red ribbon on its chest:1.4)
arme | a hamster holding (a small wooden sword and a round wooden shield:1.4)
arrivée | a hamster running under (a finish line banner with black and white checkered flags:1.4)
voyager | a hamster with (a tiny brown suitcase and a globe:1.4)
défense | a hamster hiding behind (a big round metal shield:1.4)
contrat | a hamster next to (a rolled paper scroll with a red wax seal and a pen:1.4)
mondial | a hamster hugging (a big world globe:1.4)
élection | a hamster putting (a folded paper into a ballot box with a slot:1.4)
durée | a hamster watching (a big sand hourglass:1.4)
vacance | a hamster wearing sunglasses on (a beach chair under a parasol by the sea:1.4)
protection | a hamster staying dry under (a big red umbrella in the rain:1.4)
protéger | a hamster wearing (a tiny yellow safety helmet:1.4)
industrie | a hamster seen from behind looking at (a factory with tall smoking chimneys:1.4)
application | a hamster next to (a big smartphone with colourful app icons on its screen:1.4)
fermer | a hamster in front of (a closed wooden door with a big padlock:1.4)
cool | a relaxed hamster wearing (black sunglasses:1.4), leaning back
enquêter | a hamster wearing (a detective hat:1.3) holding (a magnifying glass over footprints:1.3)
transport | a hamster next to (a red toy bus and a toy train:1.4)
dossier | a hamster next to (a thick yellow cardboard folder full of papers:1.4)
marin | a hamster wearing (a white sailor hat and a striped shirt:1.4) next to an anchor
science | a hamster looking into (a microscope:1.4) in a laboratory
scientifique | a hamster wearing a white lab coat next to (glass flasks with coloured liquids:1.4)
royaume | a hamster seen from behind looking at (a big fairy tale castle on a hill:1.4)
tombe | a hamster next to (a grey stone gravestone with flowers:1.4) in a quiet garden
découvrir | a surprised hamster opening (a wooden treasure chest glowing with golden light:1.4)
surprise | a surprised hamster next to (an open gift box with confetti bursting out:1.4)
naissance | a hamster looking at (a tiny baby cradle with a blue blanket:1.4)
riche | a hamster wearing a gold crown sitting on (a pile of gold coins and jewels:1.4)
identité | a hamster holding (a small identity card with a tiny photo:1.4)
champ | a hamster seen from behind at the edge of (a wide golden wheat field:1.4)
conférence | a hamster standing behind (a wooden lectern with a microphone:1.4) on a stage
collection | a hamster next to (a glass display box of colourful butterflies pinned in rows:1.4)
exposition | a hamster in (a museum gallery with framed paintings on white walls:1.4)
lecture | a hamster reading (a big open book:1.4) in an armchair
propriété | a hamster holding a big key in front of (a small house with a white fence:1.4)
spectacle | a hamster on (a theatre stage with red curtains and a spotlight:1.4)
appareil | a hamster next to (a black photo camera:1.4)
crédit | a hamster holding (a blue credit card:1.4)
don | a hamster holding out (a wrapped present with a red bow:1.4)
revue | a hamster reading (a colourful glossy magazine:1.4)
univers | a hamster seen from behind looking at (a huge spiral galaxy in the night sky:1.4)
vision | a hamster looking through (big black binoculars:1.4)
classement | a hamster next to (a three step winners podium with gold, silver and bronze medals:1.4)
document | a hamster next to (a sheet of paper with a paper clip and a pen:1.4)
exercice | a hamster running in (a hamster exercise wheel:1.4)
soin | a hamster next to (a white first aid kit with a red cross, bandages and plasters:1.4)
domicile | a hamster standing at the door of (a tiny cosy house with a doormat and a mailbox:1.4)
examen | a hamster at a school desk with (a test paper and a pencil:1.4), a wall clock behind
achat | a hamster carrying (a paper shopping bag:1.4) out of a shop
matériel | a hamster next to (an open red toolbox full of tools:1.4)
prise | a hamster next to (a white electric wall socket and a plug:1.4)
sauver | a hamster holding (a red and white lifebuoy ring:1.4) at the edge of a pond
scolaire | a hamster next to (a red school bag, notebooks and pencils:1.4)
accueil | a hamster behind (a hotel reception desk with a small golden bell:1.4)
hasard | a hamster next to (two white dice:1.4) on a green table
électricité | a hamster next to (a glowing light bulb and an electric plug:1.4)
enfance | a hamster next to (a teddy bear and colourful wooden toy blocks:1.4)
informatique | a hamster typing on (an open laptop computer:1.4)
policier | a hamster wearing (a dark blue police cap with a badge:1.4)
stratégie | a hamster thinking in front of (a chess board with chess pieces:1.4)
définition | a hamster next to (a thick open dictionary:1.4) with a magnifying glass
médecine | a hamster next to (a stethoscope and a bottle of pills:1.4)
tenue | a hamster wearing (a tiny black suit jacket and a red bow tie:1.4) in front of a mirror
véhicule | a hamster next to (a toy truck and a toy car:1.4)
frontière | a hamster stopped in front of (a red and white striped barrier gate across a road:1.4)
blesser | a hamster with (a white bandage wrapped around one paw:1.4)
littérature | a hamster sitting on top of (a tall stack of old books:1.4)
tranquille | a calm hamster lying in (a small hammock between two trees:1.4)
écriture | a hamster holding (a pencil over an open notebook:1.4)
travailleur | a hamster wearing (a yellow hard hat:1.3) holding (a small hammer:1.3)
alliance | a hamster next to (two gold wedding rings on a small cushion:1.4)
royal | a hamster next to (a gold crown on a red velvet cushion:1.4)
circulation | a hamster waiting at (a traffic light next to a road with toy cars:1.4)
coucher | a hamster awake in (a tiny bed under a blanket, a crescent moon in the window:1.4)
entraîneur | a hamster wearing a cap with (a whistle around its neck and a clipboard:1.4) on a sports field
rythme | a hamster playing (a small drum with two drumsticks:1.4)
plateau | a hamster carrying (a serving tray with two cups:1.4)
tourisme | a hamster wearing a sun hat with (a camera around its neck:1.3) in front of a famous monument
archives | a hamster in front of (shelves full of old cardboard boxes and folders:1.4)
scénario | a hamster holding (a black and white movie clapperboard:1.4)
surveillance | a hamster looking up at (a white security camera on a wall:1.4)
technologie | a hamster next to (a small friendly toy robot:1.4)
étudier | a hamster at a desk with (a pile of books, a notebook and a desk lamp:1.4)
équilibre | a hamster balancing on (a stack of smooth round stones:1.4)
mélanger | a hamster stirring (a big mixing bowl with a wooden spoon:1.4)
piloter | a hamster wearing (aviator goggles:1.3) sitting in (the cockpit of a small toy plane:1.4)
cibler | a hamster next to (an archery target with an arrow in the bullseye:1.4)
courses | a hamster pushing (a tiny shopping cart full of vegetables:1.4)
essence | a hamster next to (a red fuel jerrycan and a fuel pump:1.4)
fixer | a hamster holding (a small hammer next to a nail in a wooden plank:1.4)
interview | a hamster with (a hand microphone held in front of its face:1.4)
recette | a hamster wearing a chef hat next to (an open cookbook, eggs and flour:1.4)
voile | a hamster on (a small sailboat with a white sail:1.4) on a lake
rock | a hamster playing (a red electric guitar:1.4) on a stage
agricole | a hamster sitting on (a green toy tractor:1.4) in a field
trace | a hamster looking at (a line of small paw prints in the sand:1.4)
automobile | a hamster next to (a shiny red toy car:1.4)
luxe | a hamster next to (a big diamond necklace in an open velvet jewellery box:1.4)
prof | a hamster wearing glasses holding (a wooden pointer in front of a green blackboard:1.4)
pétrole | a hamster next to (a black oil barrel:1.4)
repos | a hamster lying back on (a big soft cushion:1.4), relaxed, a cup of tea beside it
fuite | a hamster looking at (a metal pipe with water dripping from it into a bucket:1.4)
mine | a hamster wearing (a miner helmet with a lamp:1.3) at (the entrance of a mine tunnel with a cart:1.3)
électronique | a hamster next to (a green electronic circuit board:1.4)
parisien | a hamster wearing a beret in front of (the Eiffel Tower:1.4)
résoudre | a hamster putting (the last piece into a jigsaw puzzle:1.4)
alimentation | a hamster next to (a basket full of vegetables, fruit and bread:1.4)
noël | a hamster wearing a red Santa hat next to (a decorated Christmas tree with presents:1.4)
machine | a hamster next to (a small machine with turning metal gears:1.4)
cheval | a hamster next to (a wooden rocking horse toy:1.4)
moteur | a hamster looking at (a car engine on a workbench:1.4)
cerveau | a hamster next to (a pink model of a brain on a stand:1.4)
conduire | a hamster sitting in (a red toy car holding the steering wheel:1.4)
alcool | a hamster next to (a bottle of red wine and a wine glass:1.4)
jeter | a hamster next to (a metal waste bin with crumpled paper balls:1.4)
écran | a hamster in front of (a big computer monitor with a glowing screen:1.4)
reine | a hamster wearing (a gold crown and a red royal cape:1.4) sitting on a throne
palais | a hamster seen from behind in front of (a grand palace with golden gates:1.4)
bâtiment | a hamster seen from behind looking up at (a tall modern building:1.4)
lac | a hamster seen from behind sitting on a small wooden pier at (a calm blue lake with mountains:1.4)
champion | a happy hamster holding (a gold trophy:1.3) with (a gold medal around its neck:1.3)
glace | =1351r/glace
station | =1351r/station
aventure | =1501/aventure
bain | =1501/bain
trou | =1651/trou
princesse | =1651/princesse
portable | =1651/portable
bloc | =1651/bloc
lourd | =1801/lourd
incendie | =1801/incendie
"""

# the 11 usable words of the #1713 trial (drawn then in the 12/23 close-up recipe): redrawn in the old recipe as set x1
EXTRA_A = """
vingt | 20 | a golden orange hamster next to (a big pile of hazelnuts:1.3)
cent | 100 | a golden orange hamster next to (a glass jar full of gold coins:1.4)
mille | 1000 | a golden orange hamster in (a huge field of sunflowers:1.4)
dix | 10 | a golden orange hamster next to (an open egg carton with white eggs:1.4)
kilomètre | 1 km | a golden orange hamster sitting on a long straight country road
pourquoi | ? | a golden orange hamster looking at (a closed wooden box:1.4)
gratuit | 0 € | a golden orange hamster next to (a basket of red apples on a market stall:1.4)
"""
EXTRA_B = """
danger | a golden orange hamster standing at (the edge of a high rocky cliff, deep canyon below:1.4)
paix | a golden orange hamster sitting calmly in a sunny meadow next to (a small grey kitten:1.3), both calm
solution | a golden orange hamster next to (a big glowing light bulb:1.4), dark background
chance | a golden orange hamster holding (a green four leaf clover:1.4), green meadow
"""

# concrete words that never had an animation attempt (they sat on the no-animation list): listed only
ANIM = {
    'souris': '具體名詞：倉鼠旁邊一隻電腦滑鼠（畫真老鼠會把倉鼠畫成老鼠），倉鼠推滑鼠',
    'agenda': '具體名詞：倉鼠翻開一本記事本',
    'serviette': '具體名詞：倉鼠用小毛巾擦臉',
}


def parse(block, cls):
    out = {}
    for ln in block.strip().splitlines():
        parts = [x.strip() for x in ln.split(' | ')]
        if cls == 'A':
            w, badge, scene = parts
        else:
            (w, scene), badge = parts, None
        assert w not in out, w
        out[w] = {'class': cls, 'badge': badge, 'scene': scene}
    return out


def main():
    notes = json.load(open(HERE / 'out2' / 'abstract_plan' / 'notes_dump.json', encoding='utf-8'))['notes']
    todo = [n for n in notes if n['state'] != 'have']
    plan = {**parse(A, 'A'), **parse(B, 'B')}
    extra = {**parse(EXTRA_A, 'A'), **parse(EXTRA_B, 'B')}
    assert not set(extra) & set(plan)
    plan.update(extra)
    for w, why in ANIM.items():
        plan[w] = {'class': 'anim', 'badge': None, 'scene': why}
    known = {n['word'] for n in todo}
    missing = [w for w in plan if w not in known]
    assert not missing, missing
    rows = []
    for n in sorted(todo, key=lambda n: int(n['rank'] or 0)):
        p = plan.get(n['word'], {'class': 'none', 'badge': None, 'scene': None})
        rows.append({'word': n['word'], 'guid': n['guid'], 'rank': int(n['rank'] or 0), 'pos': n['pos'], 'state': n['state'],
                     'class': p['class'], 'extra': n['word'] in extra, 'overlay': p['badge'], 'storyboard': p['scene'],
                     'replaces': n['media'] if n['state'] == 'marked' and p['class'] in 'AB' else None})
    cnt = Counter(r['class'] for r in rows)
    out = {'card': 1717, 'made': '2026-12-25', 'by': 'Claude · 影片 GIF',
           'classes': {'A': '疊字／符號（數字、單位、符號用 PIL 貼）', 'B': '情境圖（一個固定符號或典型場景，單一角色）',
                       'none': '不放圖', 'anim': '具體字、沒做過動畫，可以做動畫（只列出，不做）'},
           'counts': dict(cnt), 'marked_replaced': sum(1 for r in rows if r['replaces']),
           'marked_kept': sum(1 for r in rows if r['state'] == 'marked' and not r['replaces']), 'words': rows}
    json.dump(out, open(HERE / 'abstract_plan.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(rows), dict(cnt), 'marked replaced', out['marked_replaced'], 'kept', out['marked_kept'])


if __name__ == '__main__':
    main()
