"""#1679: Claude's review of Qwen's 119 storyboards (owner 「A 倉鼠動作」, Card Manager: Claude reads every one).

KEEP: Qwen's storyboard is fine. SKIP: the meaning is the gesture itself (waving, nodding, pointing) or too abstract for
a hamster action -> no redo, the old clip stays (listed in the report). FIX: Claude's rewrite.
    python scenespaw_fix119.py   -> updates scenespaw.json, writes paw_redo_words.json (words to run)
"""
import json
from pathlib import Path

H = Path(__file__).resolve().parent
KEEP = {'gant', 'heureux', 'part', 'tomate', 'partie', 'courir', 'seul', 'nuit', 'terre', 'carotte', 'fraise', 'soupe',
        'manger', 'lit', 'hiver', 'bois', 'sur', 'petit', 'ouvrir', 'écharpe', 'bonnet', 'jeu', 'dehors', 'noir',
        'argent', 'montre', 'chemise', 'cochon_no'}
SKIP = {'bonjour': 'the meaning is a wave', 'oui': 'the meaning is a nod', 'ok': 'the meaning is a thumbs-up gesture',
        'ne': 'grammar word, no action shows it', 'voilà': 'the meaning is a presenting gesture',
        'montrer': 'the meaning is pointing', 'vrai': 'too abstract', 'point': 'too abstract',
        'demande': 'too abstract', 'demander': 'the meaning is raising a paw to ask',
        'bras': 'the word is the arm itself', 'autre': 'too abstract', 'temps': 'too abstract',
        'parti': 'too abstract (political party)', 'politique': 'too abstract', 'société': 'too abstract',
        'expérience': 'too abstract', 'besoin': 'too abstract', 'coup': 'the meaning is a hit with the hand',
        'procès': 'too abstract (court case)', 'compte': 'too abstract', 'fort': 'the meaning is showing muscles'}
C = 'qwen 4B (AI), rewritten by Claude, #1679'
FIX = {
 'plusieurs': ('a hamster sitting on a table behind several sunflower seeds spread in front of it, its nose touching one seed', 'The hamster sniffs from one seed to the next along the row.', 'a hamster with several seeds in front of it'),
 'tomate': None,
 'téléphone': ('a hamster sitting on a desk next to a big old red telephone, its ear pressed against the receiver lying on the desk', 'The hamster keeps its ear on the receiver and its whiskers twitch as it listens.', 'a hamster listening at a telephone receiver'),
 'appeler': ('a hamster sitting on a desk with its cheek pressed against a big red telephone receiver lying on the desk, mouth open', 'The hamster squeaks into the receiver, its mouth opening and closing.', 'a hamster talking into a telephone receiver'),
 'radio': ('a hamster sitting on a shelf right next to a big old wooden radio, its ear turned toward the speaker, a few music notes in the air', 'The hamster sways its head gently to the music from the radio.', 'a hamster listening to a radio'),
 'journal': ('a hamster sitting on a big newspaper spread open flat on a table, looking down at the printed page', 'The hamster leans down and sniffs along the lines of the newspaper.', 'a hamster on an open newspaper'),
 'parc': ('a hamster running on the green grass of a sunny park, trees and a park bench behind it', 'The hamster runs across the grass and sniffs a flower.', 'a hamster running in a park'),
 'envoyer': ('a hamster on a table pushing a small brown parcel with its nose into the open slot of a red mailbox', 'The hamster pushes the parcel all the way into the mailbox slot.', 'a hamster pushing a parcel into a mailbox'),
 'fête': ('a hamster wearing a small party hat sitting at a table with a birthday cake with lit candles, confetti on the table', 'The hamster leans toward the cake and blows, the candle flames flickering.', 'a hamster at a birthday party with a cake'),
 'écrire': ('a hamster sitting on an open notebook on a desk, a big pencil lying on the page next to a line of handwriting, its nose touching the pencil', 'The hamster pushes the pencil along with its nose and the line of writing grows longer.', 'a hamster writing in a notebook'),
 'bon': ('a hamster sitting on a table eating a small cookie held in both paws, eyes closed with pleasure', 'The hamster chews happily, crumbs falling on the table.', 'a hamster enjoying a tasty cookie'),
 'pays': ('a hamster sitting on a big globe standing on a table, its nose touching one country on the globe', 'The hamster sniffs the globe as it turns slowly under its paws.', 'a hamster on a globe'),
 'français': ('a hamster sitting on a table next to a small French flag and a baguette, nibbling the end of the baguette', 'The hamster keeps nibbling the baguette, crumbs falling.', 'a hamster eating a baguette next to a French flag'),
 'fin': ('a hamster crossing a finish line ribbon on a race track, the ribbon touching its chest', 'The hamster runs through the ribbon and it breaks and falls to the ground.', 'a hamster breaking a finish line ribbon'),
 'place': ('a hamster sitting on a big town square with a fountain behind it, cobblestones under its feet', 'The hamster sniffs the cobblestones and looks at the fountain.', 'a hamster in a town square with a fountain'),
 'ville': ('a hamster sitting on a windowsill high above a city with tall buildings and streets below', 'The hamster leans forward and looks down at the busy city streets.', 'a hamster looking at a city from a window'),
 'partir': ('side view, a hamster with a tiny backpack walking away down a country road toward the horizon', 'The hamster keeps walking away along the road, getting smaller.', 'a hamster walking away with a backpack'),
 'trouver': ('a hamster on brown dirt in a park digging with both paws, a big acorn half out of the ground in front of it', 'The hamster pulls the acorn out of the dirt with its mouth.', 'a hamster digging up an acorn'),
 'passer': ('side view, a hamster walking across a small wooden bridge over a stream', 'The hamster walks from one end of the bridge to the other.', 'a hamster crossing a small bridge'),
 'fils': ('a big hamster and a small young hamster sitting together, the big one licking the small one\'s head', 'The big hamster nuzzles the little hamster, who snuggles closer.', 'a parent hamster with its baby'),
 'huit': ('a hamster sitting on a table behind a row of eight sunflower seeds, the number 8 written on a card', 'The hamster sniffs along the row of eight seeds.', 'a hamster with eight seeds and the number 8'),
 'livre': ('a hamster sitting on a table in front of a big open book lying flat, both tiny paws resting on the pages', 'The hamster leans over the book and its eyes move along the lines.', 'a hamster reading an open book'),
 'donner': ('two hamsters on a table, one pushing a sunflower seed with its nose toward the other', 'The second hamster takes the seed in its mouth.', 'a hamster giving a seed to another hamster'),
 'jeune': ('a tiny baby hamster sleeping curled up in a nest of soft hay next to its big mother', 'The baby hamster stretches a little in its sleep.', 'a baby hamster next to its mother'),
 'film': ('a hamster sitting in a cinema seat with a big bucket of popcorn, a bright movie screen in front of it', 'The hamster nibbles a popcorn while watching the screen.', 'a hamster watching a film in a cinema'),
 'matin': ('a hamster waking up in a small bed by a window, the sun rising outside', 'The hamster stretches and yawns as the sunlight falls on it.', 'a hamster waking up in the morning'),
 'rue': ('a hamster walking along the sidewalk of a city street with houses and a road beside it', 'The hamster walks along the sidewalk past the houses.', 'a hamster walking along a street'),
 'musique': ('a hamster sitting on top of an old record player with a spinning record, music notes in the air', 'The hamster sways its head to the music as the record turns.', 'a hamster listening to music on a record player'),
 'lire': ('a hamster sitting on a table in front of a big open book lying flat, its head bent over the page', 'The hamster leans closer and its eyes move along the lines of the page.', 'a hamster reading a book'),
 'marché': ('a hamster sitting on a market stall among red apples, carrots and grapes, sniffing a carrot', 'The hamster nibbles the carrot on the market stall.', 'a hamster at a market stall'),
 'boulangerie': ('a hamster inside a bakery sitting on the counter next to fresh baguettes and croissants, nibbling a croissant', 'The hamster keeps nibbling the croissant, crumbs falling.', 'a hamster in a bakery eating a croissant'),
 'casserole': ('a hamster on a kitchen stove next to a big metal saucepan with steam rising, sniffing the steam', 'The hamster leans toward the saucepan and sniffs the steam.', 'a hamster next to a steaming saucepan'),
 'jupe': ('a hamster wearing a short pink skirt standing on a bedroom floor', 'The hamster turns around once and the pink skirt swings out.', 'a hamster wearing a pink skirt'),
 'pull': ('a hamster wearing a red knitted sweater sitting on a sofa', 'The hamster snuggles down into its warm sweater.', 'a hamster wearing a sweater'),
 'pantalon': ('side view, a hamster wearing blue trousers walking across a bedroom floor', 'The hamster walks along, its little trouser legs moving.', 'a hamster wearing trousers'),
 'cravate': ('a hamster wearing a white collar and a red necktie sitting at an office desk', 'The hamster lifts its chin proudly, the red tie hanging straight.', 'a hamster wearing a necktie'),
 'lampe': ('a hamster sitting on a desk at night right under a big glowing desk lamp, its nose lifted toward the lampshade, a warm circle of light around it', 'The hamster sniffs up toward the glowing lamp, its fur lit by the warm light.', 'a hamster under a glowing desk lamp'),
 'derrière': ('a hamster hiding behind a big flower pot, only its head peeking out from behind the pot', 'The hamster peeks out a little more from behind the pot.', 'a hamster behind a flower pot'),
 'peur': ('a hamster with wide eyes hiding in the corner of a room, a big black cat shadow on the wall', 'The hamster trembles and presses itself against the wall.', 'a frightened hamster'),
 'gomme': ('a hamster sitting on a sheet of paper next to a big pink eraser, pushing the eraser with its nose over a pencil line', 'The hamster pushes the eraser and the pencil line disappears.', 'a hamster erasing a line with an eraser'),
 'crayon': ('a hamster sitting on a sheet of white paper next to a big yellow crayon lying on the paper, its nose touching the crayon, a short yellow line on the paper', 'The hamster pushes the crayon forward with its nose and the yellow line grows longer.', 'a hamster pushing a yellow crayon across paper'),
 'tasse': ('close-up, a hamster sitting at a cafe table with both front paws around a big white cup standing on the table, steam rising', 'The hamster leans over the cup and blows, the steam drifting away.', 'a hamster with a cup of hot chocolate'),
 'cuillère': ('a hamster on a table leaning down to lick a big silver spoon full of honey lying on the table', 'The hamster licks the honey from the spoon.', 'a hamster licking a spoon'),
 'singe': ('a hamster sitting on a tree branch next to a big brown monkey eating a banana', 'The monkey peels the banana while the hamster watches.', 'a hamster next to a monkey'),
 'cochon': ('a hamster on a farm next to a big pink pig standing in mud', 'The pig sniffs the hamster with its snout.', 'a hamster next to a pink pig'),
 'presser': ('a hamster on a kitchen table pressing down with both paws on half an orange on a juicer, juice in the glass below', 'The hamster presses down and orange juice drips into the glass.', 'a hamster squeezing an orange'),
 'valise': ('a hamster climbing into a small open suitcase on a bedroom floor, clothes folded inside', 'The hamster settles down inside the suitcase.', 'a hamster in an open suitcase'),
 'cœur': ('a hamster sitting on a table hugging a big red heart-shaped pillow with both paws', 'The hamster snuggles its cheek against the heart pillow.', 'a hamster hugging a red heart'),
 'poster': ('a hamster on a table pushing a white envelope with its nose into the slot of a red mailbox', 'The hamster pushes the envelope all the way into the slot.', 'a hamster posting a letter'),
 'gaz': ('a hamster sitting on a kitchen counter looking at a gas stove with a blue flame burning under a pot', 'The hamster watches the blue flame flicker.', 'a hamster next to a blue gas flame'),
 'île': ('a hamster sitting on a tiny sandy island with one palm tree in the middle of blue sea', 'The hamster digs a little in the sand, waves around the island.', 'a hamster on a small island'),
 'port': ('a hamster sitting on a wooden dock in a harbor with fishing boats tied up beside it', 'The boats rock gently on the water as the hamster looks at them.', 'a hamster on a dock in a harbor'),
 'hôtel': ('a hamster with a tiny suitcase in front of a hotel reception desk with a bell on it', 'The hamster presses the bell on the desk with its paw.', 'a hamster at a hotel reception desk'),
 'prison': ('a hamster sitting behind the metal bars of a small cage', 'The hamster presses its nose between the bars and looks out sadly.', 'a hamster behind bars'),
 'théâtre': ('a hamster on a theater stage under a spotlight, red curtains open, rows of seats in front', 'The hamster bows low to the audience.', 'a hamster bowing on a theater stage'),
 'juge': ('a hamster in a black judge robe sitting behind a big wooden judge bench with a gavel lying on it', 'The hamster nods seriously behind the bench.', 'a hamster judge behind a bench'),
 'joueur': ('a hamster in a football shirt pushing a soccer ball with its nose on green grass', 'The hamster pushes the ball forward across the grass.', 'a hamster playing football'),
 'auteur': ('a hamster sitting on a pile of books with its name on the cover, a pen lying next to it', 'The hamster sits proudly on its books and looks around.', 'a hamster author on a pile of books'),
 'enquête': ('a hamster sniffing along the floor next to a big magnifying glass and small footprints', 'The hamster follows the footprints, sniffing each one.', 'a hamster following footprints'),
 'couper': ('a hamster on a kitchen table next to a carrot cut into slices, nibbling the carrot into pieces', 'The hamster bites another slice off the carrot.', 'a hamster biting a carrot into pieces'),
 'travailler': ('a hamster running fast in a hamster wheel', 'The hamster keeps running and the wheel spins.', 'a hamster running in its wheel'),
 'construction': ('a hamster wearing a tiny yellow hard hat pushing a small brick with its nose onto a little brick wall', 'The hamster pushes the brick into place on the wall.', 'a hamster building a small brick wall'),
 'tenir': ('a hamster sitting on a table holding a big sunflower seed tightly in both paws against its chest', 'The hamster holds the seed and turns it a little in its paws.', 'a hamster holding a seed'),
 'fêter': ('three hamsters wearing party hats around a cake with lit candles, confetti falling', 'The hamsters lean in and the candles flicker as confetti falls.', 'hamsters celebrating with a cake'),
 'chanson': ('a hamster standing on a small stage in front of a microphone on a stand, mouth open singing, music notes in the air', 'The hamster sings, its mouth opening and closing.', 'a hamster singing into a microphone'),
 'sport': ('a hamster running on a red running track in a stadium', 'The hamster runs fast along the track.', 'a hamster running on a track'),
 'couleur': ('a hamster sitting among open paint pots of red, blue, yellow and green paint, its nose touching the blue paint', 'The hamster sniffs from one paint pot to the next.', 'a hamster among colorful paint pots'),
 'blanc': ('a white hamster sitting in white snow next to a white snowball', 'The white hamster sniffs the white snowball.', 'a white hamster in white snow'),
 'placer': ('a hamster pushing a small red block with its nose into a matching hole in a toy board', 'The hamster pushes the block into the hole.', 'a hamster putting a block into place'),
 'fourchette': ('a hamster on a table sniffing a big silver fork with a piece of cheese stuck on its prongs', 'The hamster nibbles the cheese off the fork.', 'a hamster eating cheese from a fork'),
 'mort': ('a hamster sitting next to a flower pot with a dead brown wilted flower drooping over', 'The hamster lowers its head sadly next to the dead flower.', 'a hamster next to a dead flower'),
 'nuit': None,
}


def main():
    f = H / 'scenespaw.json'
    d = json.loads(f.read_text(encoding='utf-8'))
    words = json.loads((H / 'humanhands_redo119.json').read_text(encoding='utf-8'))['words']
    run, fixed = [], 0
    for w in words:
        if w in SKIP:
            continue
        if FIX.get(w):
            sc, act, chk = FIX[w]
            d[w] = {'scene': sc, 'action': act, 'check': chk, 'by': C}
            fixed += 1
        elif w not in KEEP:
            raise SystemExit(f'not reviewed: {w}')
        run.append(w)
    f.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8')
    (H / 'paw_redo_words.json').write_text(json.dumps({'run': run, 'skip': SKIP}, ensure_ascii=False, indent=1), encoding='utf-8')
    print(len(words), 'words:', len(run), 'to run (', fixed, 'rewritten,', len(run) - fixed, 'kept from Qwen ),', len(SKIP), 'skipped')


if __name__ == '__main__':
    main()
