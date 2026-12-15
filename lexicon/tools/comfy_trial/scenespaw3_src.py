"""#1679 round 3 (Card Manager 12/15, owner on île: 「這個手看起來還是很詭異」): storyboards where the front paws never show.

Claude looked at the old clips of the 48 kept-old words (paw_1679/old48/old1-4.jpg): 47 show human-like hands (only
courir is fine). REDO = 29 words redrawn with the paws tucked away (mouth / whole body, playbook 通則 2);
CLEAR = 18 gesture / abstract words that cannot be shown without hands -> Animation field emptied (owner: rather no
animation than strange hands). Words that fail round 3 are cleared too.
    python scenespaw3_src.py      # -> scenespaw3.json + paw3_words.json
    python ltx100.py fast --set paw3 --paw --hidepaws <words>
"""
import json
from pathlib import Path

H = Path(__file__).resolve().parent
T = ' The front paws stay tucked under its body.'
REDO = {
 'plusieurs': ('several hamsters curled up asleep together in one pile on soft wood shavings', 'The hamsters breathe slowly and one wiggles its nose.', 'several hamsters together'),
 'pays': ('a hamster lying on its belly on top of a big round globe of the world on a desk', 'The globe turns slowly under the hamster as it looks around.', 'a hamster on a world globe'),
 'partir': ('a hamster with a small backpack walking away along a long country road, seen from behind', 'The hamster walks away down the road, getting smaller.', 'a hamster walking away on a road'),
 'donner': ('two hamsters on a table, one carrying a big red strawberry in its mouth toward the other', 'The hamster sets the strawberry down in front of the other hamster, who sniffs it happily.', 'one hamster giving a strawberry to another'),
 'marché': ('a hamster sitting in a small wicker basket full of apples on a market stall under a striped awning', 'The hamster sniffs the apples and looks around the market.', 'a hamster at a fruit market stall'),
 'bonnet': ('a hamster wearing a blue knitted wool hat with a pompom, lying on its belly in the snow', 'The hamster wiggles its nose and the pompom bobs.', 'a hamster wearing a wool hat'),
 'jupe': ('side view, a hamster wearing a pink frilly skirt walking on a bedroom floor', 'The hamster walks slowly and the pink skirt sways.', 'a hamster wearing a pink skirt'),
 'pull': ('a hamster curled up asleep on a folded green knitted sweater on a bed', 'The hamster snuggles deeper into the soft sweater.', 'a hamster on a green sweater'),
 'cravate': ('a hamster lying on its belly on a desk, a big red necktie tied around its neck', 'The hamster lifts its head proudly and the tie swings.', 'a hamster wearing a red necktie'),
 'sur': ('a hamster sitting on top of a big wooden box', 'The hamster settles down on top of the box and looks around.', 'a hamster on top of a box'),
 'gomme': ('close-up, a hamster nibbling the corner of a big pink eraser lying on a sheet of paper', 'The hamster keeps nibbling the eraser and tiny pink crumbs fall.', 'a hamster with a pink eraser'),
 'tasse': ('a hamster sitting inside a big white teacup on a cafe table, only its head and shoulders above the rim', 'The hamster peeks over the rim of the cup and wiggles its nose.', 'a hamster in a teacup'),
 'soupe': ('side view, a hamster leaning down to sip from a shallow bowl of orange soup on a kitchen table', 'The hamster keeps sipping as steam rises from the soup.', 'a hamster eating soup from a bowl'),
 'pantalon': ('a pair of blue jeans folded on a bed, a hamster poking its head out of one trouser leg', 'The hamster wriggles a little further out of the trouser leg.', 'a hamster peeking out of trousers'),
 'chemise': ('a hamster curled up asleep on a white shirt laid flat on a bed', 'The hamster breathes slowly and the shirt wrinkles under it.', 'a hamster on a white shirt'),
 'île': ('a hamster lying on its belly on the sand of a tiny island with one palm tree in a blue sea', 'Small waves wash onto the sand around the island.', 'a hamster on a small island'),
 'port': ('a hamster sitting in a small wooden boat tied to a dock in a harbor with other boats', 'The boat bobs gently on the water.', 'a hamster in a boat at a harbor'),
 'hiver': ('a hamster with a pink scarf lying on its belly in deep snow, snowflakes falling', 'Snowflakes land on its fur and the hamster blinks.', 'a hamster in the snow in winter'),
 'auteur': ('a hamster sitting next to an open notebook full of handwriting and a feather quill on a desk', 'The hamster nudges the quill with its nose and looks at its writing.', 'a hamster with a notebook and a quill'),
 'dehors': ('side view, a hamster walking out of an open front door onto green grass in the sunshine', 'The hamster steps outside onto the grass.', 'a hamster going outside'),
 'construction': ('a hamster wearing a yellow hard hat pushing a toy brick with its head on a building site of stacked bricks', 'The hamster pushes the brick forward with its head.', 'a hamster on a building site'),
 'couleur': ('a hamster lying on its belly between open pots of bright red, yellow and blue paint', 'The hamster sniffs the red paint and a colorful drip runs down the pot.', 'a hamster with bright paint colors'),
 'noir': ('a golden hamster sitting on a big black velvet cushion in front of a black wall', 'The hamster sinks into the soft black cushion.', 'a hamster on a black cushion'),
 'fourchette': ('a hamster sniffing a big silver fork lying next to a slice of cake on a plate', 'The hamster sniffs along the fork toward the cake.', 'a hamster and a fork'),
 'mort': ('a hamster looking sadly at a brown wilted flower drooping in a pot, dry petals on the table', 'One more dry petal falls and the hamster lowers its head.', 'a dead flower'),
 'temps': ('a hamster sitting in a doorway watching heavy rain fall outside', 'The rain keeps falling and the hamster blinks at the gray sky.', 'a hamster watching rainy weather'),
 'fort': ('a hamster pushing a big heavy rock with its head and shoulders', 'The hamster pushes hard and the rock rolls forward a little.', 'a strong hamster pushing a big rock'),
 'expérience': ('a hamster sniffing a test tube of green liquid in a rack on a science lab table', 'The green liquid bubbles and the hamster leans closer.', 'a hamster in a science lab'),
 'besoin': ('a thirsty hamster lying in the desert sand next to a bottle of water', 'The hamster licks a drop of water from the bottle.', 'a thirsty hamster needing water'),
}
# 12/15 Card Manager (option A): 52 of the 71 imported clips show human-like hands in the 35B re-judge (25/50/85 % frames).
# Same hidden-paw approach: lying on its belly, inside an object, or mouth / nose / whole body - never holding.
REDO52 = {
 'appeler': ('a hamster lying on its belly on a desk, its cheek against a big red telephone receiver lying on the desk', 'The hamster squeaks into the receiver, its mouth opening and closing.', 'a hamster talking into a telephone'),
 'argent': ('a hamster lying on its belly on top of a pile of shiny gold coins on a wooden table', 'The hamster wiggles its nose and a few coins slide down the pile.', 'a hamster on a pile of gold coins'),
 'blanc': ('a white hamster lying on its belly in white snow next to a white snowball', 'The white hamster sniffs the white snowball.', 'a white hamster in white snow'),
 'bois': ('a hamster lying on its belly on a big brown log in a forest, gnawing the bark', 'The hamster gnaws the wood and small wood chips fall.', 'a hamster gnawing a wooden log'),
 'boulangerie': ('a hamster lying on its belly on a bakery counter next to fresh baguettes and croissants, nibbling the tip of a croissant', 'The hamster keeps nibbling the croissant, crumbs falling.', 'a hamster in a bakery eating a croissant'),
 'carotte': ('a hamster lying on its belly on a table, nibbling the tip of a big orange carrot lying in front of it', 'The hamster nibbles the carrot and orange crumbs fall.', 'a hamster eating a carrot'),
 'chanson': ('a hamster sitting inside a small flower pot on a stage, mouth open singing, music notes in the air', 'The hamster sings, its mouth opening and closing.', 'a hamster singing'),
 'couper': ('a hamster lying on its belly on a kitchen table next to a carrot cut into slices, biting through the carrot', 'The hamster bites another slice off the carrot.', 'a hamster biting a carrot into pieces'),
 'crayon': ('a hamster lying on its belly on a sheet of white paper, its nose against a big yellow crayon lying on the paper, a short yellow line on the paper', 'The hamster pushes the crayon forward with its nose and the yellow line grows longer.', 'a hamster pushing a yellow crayon across paper'),
 'cuillère': ('a hamster lying on its belly on a table, licking a big silver spoon full of honey lying in front of it', 'The hamster licks the honey from the spoon.', 'a hamster licking a spoon'),
 'cœur': ('a hamster curled up asleep on a big red heart-shaped pillow', 'The hamster snuggles its cheek into the heart pillow.', 'a hamster on a red heart pillow'),
 'derrière': ('a hamster hiding behind a big flower pot, only its head peeking out from behind the pot', 'The hamster peeks out a little more from behind the pot.', 'a hamster behind a flower pot'),
 'enquête': ('side view, a hamster walking along the floor sniffing a trail of small footprints, a big magnifying glass lying on the floor', 'The hamster follows the footprints, sniffing each one.', 'a hamster following footprints'),
 'envoyer': ('a hamster lying on its belly on a table, pushing a small brown parcel with its nose toward the open slot of a red mailbox', 'The hamster pushes the parcel into the mailbox slot with its nose.', 'a hamster pushing a parcel into a mailbox'),
 'film': ('a hamster sitting inside a big bucket of popcorn in a cinema, only its head above the popcorn, a bright movie screen in front', 'The hamster watches the screen and nibbles a popcorn.', 'a hamster watching a film in a cinema'),
 'fin': ('side view, a hamster running through a finish line ribbon on a race track', 'The hamster runs through the ribbon and it breaks and falls to the ground.', 'a hamster breaking a finish line ribbon'),
 'fraise': ('a hamster lying on its belly on a table, nibbling a big red strawberry lying in front of it', 'The hamster nibbles the strawberry and red juice drips onto the table.', 'a hamster eating a strawberry'),
 'français': ('a hamster lying on its belly on a table next to a small French flag, nibbling the end of a baguette', 'The hamster keeps nibbling the baguette, crumbs falling.', 'a hamster eating a baguette next to a French flag'),
 'fête': ('a hamster wearing a small party hat lying on its belly on a table in front of a birthday cake with lit candles, confetti around', 'The hamster leans toward the cake and blows, the candle flames flickering.', 'a hamster at a birthday party with a cake'),
 'gant': ('a hamster poking its head out of a big red woolen glove lying on a table', 'The hamster wriggles a little further out of the glove.', 'a hamster peeking out of a red glove'),
 'gaz': ('a hamster lying on its belly on a kitchen counter, looking at a gas stove with a blue flame under a pot', 'The hamster watches the blue flame flicker.', 'a hamster next to a blue gas flame'),
 'heureux': ('a hamster lying on its belly on a soft green cushion, eyes closed and smiling, little hearts in the air', 'The hamster wiggles happily and its cheeks puff out.', 'a happy hamster'),
 'huit': ('a hamster lying on its belly on a table behind a row of eight sunflower seeds, the number 8 written on a card', 'The hamster sniffs along the row of eight seeds.', 'a hamster with eight seeds and the number 8'),
 'hôtel': ('a hamster sitting on a tiny suitcase in front of a hotel reception desk with a bell on it', 'The hamster looks up at the reception desk and wiggles its nose.', 'a hamster at a hotel reception desk'),
 'joueur': ('side view, a hamster in a football shirt pushing a soccer ball with its head on green grass', 'The hamster pushes the ball forward across the grass.', 'a hamster playing football'),
 'juge': ('a hamster in a black judge robe peeking over a big wooden judge bench, only its head and shoulders visible, a gavel on the bench', 'The hamster nods seriously behind the bench.', 'a hamster judge behind a bench'),
 'lampe': ('a hamster lying on its belly on a desk at night right under a big glowing desk lamp, its nose lifted toward the light', 'The hamster sniffs up toward the glowing lamp, its fur lit by the warm light.', 'a hamster under a glowing desk lamp'),
 'lit': ('a hamster asleep in a tiny bed, tucked under a blanket up to its chin, only its head showing', 'The hamster breathes softly, the blanket rising and falling.', 'a hamster sleeping in a bed'),
 'livre': ('a hamster lying on its belly on top of a big open book, looking at the pages', 'The hamster nudges a page with its nose and the page turns.', 'a hamster reading an open book'),
 'manger': ('a hamster lying on its belly on a table, taking a bite of a big red apple lying in front of it', 'The hamster takes another bite of the apple, its cheeks puffing out.', 'a hamster eating an apple'),
 'montre': ('a hamster lying on its belly on a table next to a big silver wristwatch lying face up, its nose near the watch face', 'The watch hand ticks forward and the hamster sniffs it.', 'a hamster next to a wristwatch'),
 'musique': ('a hamster lying on its belly on top of an old record player with a spinning record, music notes in the air', 'The hamster sways its head to the music as the record turns.', 'a hamster listening to music on a record player'),
 'parc': ('side view, a hamster running on the green grass of a sunny park, trees and a park bench behind it', 'The hamster runs across the grass and sniffs a flower.', 'a hamster running in a park'),
 'partie': ('a hamster lying on its belly on a table next to a round pizza with one slice missing, nibbling the edge of the pizza', 'The hamster nibbles the pizza, crumbs falling onto the table.', 'a hamster eating a piece of pizza'),
 'passer': ('side view, a hamster walking across a small wooden bridge over a stream', 'The hamster walks from one end of the bridge to the other.', 'a hamster crossing a small bridge'),
 'petit': ('a hamster lying on its belly on a tiny wooden box next to a much larger wooden box, both on a table', 'The hamster looks up at the big box from its tiny box.', 'a hamster on a small box next to a large box'),
 'place': ('side view, a hamster walking on the cobblestones of a big town square with a fountain behind it', 'The hamster sniffs the cobblestones and looks at the fountain.', 'a hamster in a town square with a fountain'),
 'placer': ('a hamster lying on its belly, pushing a small red block with its nose into a matching hole in a toy board', 'The hamster pushes the block into the hole.', 'a hamster putting a block into place'),
 'poster': ('a hamster lying on its belly on a table, pushing a white envelope with its nose into the slot of a red mailbox', 'The hamster pushes the envelope all the way into the slot.', 'a hamster posting a letter'),
 'presser': ('a hamster lying on its belly on top of half an orange on a juicer, juice dripping into the glass below', 'The hamster wiggles and orange juice drips into the glass.', 'a hamster squeezing an orange'),
 'prison': ('a hamster lying on its belly behind the metal bars of a small cage, its nose between the bars', 'The hamster presses its nose between the bars and looks out sadly.', 'a hamster behind bars'),
 'radio': ('a hamster lying on its belly on a shelf next to a big old wooden radio, its ear turned toward the speaker, music notes in the air', 'The hamster sways its head gently to the music from the radio.', 'a hamster listening to a radio'),
 'singe': ('a hamster lying on its belly on a tree branch next to a big brown monkey eating a banana', 'The monkey eats the banana while the hamster watches.', 'a hamster next to a monkey'),
 'sport': ('side view, a hamster running on a red running track in a stadium', 'The hamster runs fast along the track.', 'a hamster running on a track'),
 'tenir': ('a hamster carrying a big sunflower seed in its mouth, walking on a table', 'The hamster walks forward with the seed held tightly in its mouth.', 'a hamster holding a seed in its mouth'),
 'terre': ('close up, a hamster lying on its belly on a large mound of brown soil with its nose buried in it', 'The hamster pushes the soft earth away with its nose.', 'a hamster pushing brown soil with its nose'),
 'théâtre': ('a hamster on a theater stage under a spotlight, red curtains open, rows of seats in front', 'The hamster lowers its head in a deep bow to the audience.', 'a hamster bowing on a theater stage'),
 'tomate': ('a hamster lying on its belly on a table, nibbling a big red tomato lying in front of it', 'The hamster nibbles the tomato and a drop of juice runs down.', 'a hamster eating a tomato'),
 'travailler': ('side view, a hamster running fast in a hamster wheel', 'The hamster keeps running and the wheel spins.', 'a hamster running in its wheel'),
 'trouver': ('a hamster with its head in a small hole in brown dirt in a park, pulling out a big acorn with its mouth', 'The hamster pulls the acorn out of the dirt with its mouth.', 'a hamster digging up an acorn'),
 'ville': ('a hamster lying on its belly on a windowsill high above a city with tall buildings and streets below', 'The hamster looks down at the busy city streets.', 'a hamster looking at a city from a window'),
 'écharpe': ('a hamster with a red scarf wrapped around its neck, lying on its belly on a bed', 'The hamster snuggles its chin into the soft red scarf.', 'a hamster wearing a red scarf'),
}

CLEAR = {w: '手勢或抽象字，不用手就畫不出來（通則 2 第 6 層）' for w in
         ('bonjour', 'oui', 'ok', 'ne', 'voilà', 'montrer', 'vrai', 'point', 'demande', 'demander', 'bras', 'autre',
          'parti', 'politique', 'société', 'coup', 'procès', 'compte')}

if __name__ == '__main__':
    out = {w: {'scene': s, 'action': a + T, 'check': c, 'by': 'Claude (AI), #1679 round 3'} for w, (s, a, c) in {**REDO, **REDO52}.items()}
    (H / 'scenespaw3.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    (H / 'paw3_words.json').write_text(json.dumps({'run': list(REDO) + list(REDO52), 'clear': CLEAR, 'keep_old_ok': ['courir']},
                                                  ensure_ascii=False, indent=1), encoding='utf-8')
    print(len(out), 'redo,', len(CLEAR), 'clear')
