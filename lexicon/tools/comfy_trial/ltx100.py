"""Owner 12/8 「畫風…都用 TROUVER 的那個畫風為主」+「再做100字」: all scenes100 words as LTX-Video clips.

Style = out2/video/start_trouver_0.png: soft 3D, fluffy realistic-looking fur, big glossy eyes, warm natural light,
blurred real background. Start stills show the moment *before* the action with the object big (ltx_start_test.py:
stills already showing the end state gave no motion), LTX gets one guide-style paragraph (ltx_prompt_test.py).

Phases (each ComfyUI phase is one 4B swap, pipeline.with_comfy; GPU paced to 80 % by pipeline.run):
    python ltx100.py stills [words]   # 2 stills per word            -> out2/ltx100/start/<w>_<i>.png
    python ltx100.py pickstill        # 4B judge picks one per word  -> out2/ltx100/pick.json
    python ltx100.py video [words]    # LTX seed 1 on the still -> out2/ltx100/clip/<w>_1.gif
    python ltx100.py finals           # 4B judges one late frame per clip, best -> out2/ltx100/final/<w>.gif + .webp
    (all: seed 2 is drawn only for words whose seed-1 clip failed the judge)
    python ltx100.py all              # all four, skipping work already done (safe to rerun)
    python ltx100.py fast --set paw --paw [--mascot hamster] [--style current|chibi] [--benchmark]
        # #1679: mascot look/negatives/judge wording from mascots/<name>.json (mascot.py); --benchmark = the 10 words of
        # mascots/benchmark.json; another mascot/style writes to out2/ltxpaw_paw_<mascot>_<style>/
"""
import json, re, shutil, sys
from pathlib import Path
from PIL import Image, ImageSequence
import pipeline as p, video_test as vt, judge, mascot as ms

# Owner 12/8 #1653 「剩下再繼續做動畫 做100個」: `--set 200` works on scenes200.json -> out2/ltx200/ (scenes carry their
# own hand-written start still + action, written by Claude); default set 100 = scenes100.json -> out2/ltx100/.
SET = sys.argv[sys.argv.index('--set') + 1] if '--set' in sys.argv else '100'
D = p.OUT / f'ltx{SET}'
START, CLIP, FINAL = D / 'start', D / 'clip', D / 'final'
# #1679 (owner 12/14 other animals later): look, negatives, physics and judge wording come from mascots/<name>.json
# (--mascot hamster, --style current|chibi, see mascot.py); hamster/current gives the same strings as before.
STYLE = ms.style()
NEG = ms.neg()
TAIL = ms.M.get('motion_tail', ' The camera is static. Soft 3D animation, smooth natural motion.')  # 12/23 owner: bigger moves
# Owner 12/14 #1679 「倉鼠的手指太像人類…包含之前的也改掉」: --paw draws tiny round pink paws, no separate fingers,
# objects hugged with both front paws; outputs go to out2/ltx<SET>_paw/ so the old clips stay until the new ones pass.
PAW = '--paw' in sys.argv
# 12/14 owner 「手指不要張太開…老鼠好像都沒有遵從物理定律」: paws closed, gravity and contact spelled out, one action.
PAW_NEG = ms.paw_neg()  # every animal: no human hands, no broken physics (playbook 通則 3-4)
if PAW:
    # another mascot or style gets its own folder, so the hamster/current clips are never overwritten
    D = p.OUT / (f'ltx{SET}_paw' + ('' if ms.NAME == 'hamster' else f'_{ms.NAME}') + ('' if ms.STYLE_NAME == 'current' else f'_{ms.STYLE_NAME}')
             + ('_bench' if '--benchmark' in sys.argv else ''))  # benchmark never mixes into the deck set
    START, CLIP, FINAL = D / 'start', D / 'clip', D / 'final'
    HIDE = '--hidepaws' in sys.argv  # round 3 (Card Manager 12/15): front paws tucked away, never shown
    STYLE = ms.style(paw=True, hidden=HIDE)
    if HIDE:
        PAW_NEG += ', ' + ms.M['negative_hidden']
    NEG += PAW_NEG
    vt.NEG += PAW_NEG
    TAIL = ms.physics_tail(hidden=HIDE) + TAIL
    judge.PAW = True


def _paws(text):
    """Holding with one paw / fingers -> hugging with both tiny front paws (#1679)."""
    if not PAW:
        return text
    text = re.sub(r'\b(?:in|with) (?:one|its|a|both|his|her)(?: front)? (?:paw|hand)s?\b', 'hugged in both tiny round front paws', text)
    text = re.sub(r'\b(fingers?|hands?)\b', 'paws', text)
    return text


def _one_action(act):
    """#1679: one simple action per word - the first sentence, cut before 'then' / ', and <verb>s'."""
    if not PAW:
        return act
    s = re.split(r'(?<=\.)\s', act.strip())[0]
    verb = r'(?=(?!its\b|is\b|as\b|was\b|this\b|has\b)[a-z]+s\b)'  # a second 'verb-s' starts a second action
    s = re.split(r',? (?:and then|then)\b|,? and ' + verb + r'|, ' + verb, s)[0].rstrip('.,') + '.'
    return s
# Hand-written start/action pairs where the plain scene gave no motion (12/8 tests); others are derived from scenes100.
OWN = {
    'boire': ('a hamster standing on a kitchen table next to a big glass of water',
              'The hamster grabs the glass of water with both front paws, raises it to its mouth, tilts its head back '
              'and drinks, its cheeks moving as it swallows, and the water level in the glass goes down.'),
    'prendre': ('a hamster sitting on a kitchen table next to a big shiny red apple',
                'The hamster picks up the big red apple from the table with both paws, lifts it to its mouth, takes a '
                'big bite and chews happily with its cheeks puffing out.'),
    'trouver': ('a hamster crouching on brown dirt in a park, the top of a big acorn poking out of the ground in front of it',
                'The hamster scratches the dirt quickly with both front paws, pulls the big acorn out of the ground, '
                'holds it up high and looks at it with a surprised, happy face.'),
    'marcher': ('side view, a hamster standing at the left side of a long park path, facing right, one foot lifted',
                'The hamster walks to the right along the park path, one step after another, its legs moving in a '
                'walking cycle, and it moves across the picture from left to right.'),
    'courir': ('side view, a hamster on a city sidewalk facing right, crouched and ready to run',
               'The hamster runs fast to the right along the sidewalk, its little legs moving quickly in a running '
               'cycle, ears and fur bouncing with each stride.'),
    'ouvrir': ('a hamster standing in front of a closed wooden door, one paw on the round door knob',
               'The hamster turns the door knob and pushes the wooden door open, the door swings wide open and bright '
               'light shines in, and the hamster peeks outside.'),
    'aimer': ('two hamsters sitting side by side on a bed, one big and one small, smiling at each other',
              'The two hamsters turn to each other and hug tightly with both arms, close their eyes and smile, '
              'swaying gently, and a little heart floats up above them.'),
    'parler': ('a hamster standing in a classroom holding a microphone in one paw near its chest',
               'The hamster raises the microphone to its mouth and talks, its mouth opening and closing as it speaks, '
               'and it waves its other paw while talking.'),
    'mettre': ('a hamster standing in a bedroom holding a pink cap in both paws in front of its chest',
               'The hamster lifts the pink cap and puts it on its head, then pulls it down firmly and smiles.'),
}
# Owner 12/8 「只重做具體動作字」: of the 18 words the judge failed, the drawable ones get a new start still + action
# (old files moved to ltx100/redo_backup_1208/); the abstract ones get no animation (finals.json no_anim, export skips).
REDO = {
    'prendre': ('a hamster standing on a kitchen table next to a big open glass cookie jar full of cookies',
                'The hamster reaches into the big cookie jar with one paw, takes out a big round cookie, holds it up '
                'and takes a big bite, chewing happily with its cheeks puffing out.'),
    'aimer': ('a hamster sitting on a sofa, a big red heart-shaped pillow lying on the sofa next to it',
              'The hamster picks up the big red heart pillow, hugs it tightly to its chest with both arms, closes its '
              'eyes and smiles lovingly, swaying from side to side, and little pink hearts float up.'),
    'ouvrir': ('a hamster standing in front of a big closed red gift box with a ribbon, both paws on the lid',
               'The hamster lifts the lid off the big red gift box with both paws, opens the box wide, and looks inside '
               'with a surprised, happy face.'),
    'compter': ('a hamster standing on a wooden table behind a row of five big acorns, one paw raised',
                'The hamster touches the acorns one by one from left to right with its paw, nodding its head with each '
                'acorn as it counts them.'),
    'mal': ('side view, a hamster walking in a living room toward a wooden table leg',
            'The hamster bumps its foot into the table leg, jumps up, grabs its hurt foot with both paws, hops on one '
            'leg and makes a painful face.'),
    'gens': ('many hamsters standing together on a busy city sidewalk, a crowd',
             'The crowd of hamsters walks along the busy sidewalk, many hamsters passing each other in both directions '
             'like a crowd of people in a city.'),
    'mort': ('a hamster sitting in a living room next to a big flower in a pot, the flower upright and red',
             'The flower in the pot slowly wilts, its petals fall off and its stem bends down until it is brown and '
             'dead, and the hamster looks at it with a sad face and lowers its head.'),
    'nouveau': ('a hamster standing in a bedroom holding a shiny brand-new red hat with a price tag in both paws',
                'The hamster puts the shiny new red hat on its head, turns to look at itself in a mirror and smiles '
                'proudly, the price tag swinging.'),
}
# 12/8 #1652 second round: 35B (one late frame) and Claude (5 frames) agreed these concrete words show no action ->
# new start still + action, run with the #1651 flow (old files in redo_backup_1208b/).
REDO.update({
    'aller': ('side view, a hamster with a small backpack standing at the left side of a long country road, facing right',
              'The hamster walks off to the right along the road, one step after another, and goes away into the distance.'),
    'boire': ('a hamster sitting at a kitchen table holding a big glass of orange juice with a straw in both paws, the straw '
              'touching its mouth', 'The hamster sips the orange juice through the straw, its cheeks moving as it '
              'swallows, and the juice level in the glass goes down.'),
    'coup': ('a hamster in a workshop holding a big hammer raised high above a nail sticking out of a wooden board',
             'The hamster swings the hammer down and hits the nail hard, the nail goes into the wood, and it hits it again.'),
    'jouer': ('a hamster in a living room standing next to a big red ball on the floor',
              'The hamster kicks the big red ball, the ball rolls away, and the hamster runs after it and jumps on it happily.'),
    'placer': ('a hamster standing at a bookshelf holding a big red book in both paws, an empty space on the shelf',
               'The hamster puts the red book onto the shelf into the empty space, pushes it in neatly and steps back.'),
    'prendre': ('a hamster sitting at a kitchen table, one big round cookie lying on the table right in front of its paws',
                'The hamster grabs the big cookie with both paws, lifts it up to its mouth and takes a big bite, crumbs falling.'),
    'trouver': ('a hamster in a bedroom holding up the corner of a pillow, a shiny golden key lying under the pillow',
                'The hamster lifts the pillow, sees the golden key underneath, picks it up and holds it high with a '
                'surprised, happy face.'),
    'tête': ('a hamster standing in a bedroom facing the viewer, both paws down',
             'The hamster pats the top of its head with both paws, then points at its head and nods it up and down.'),
    'demande': ('a hamster sitting at a desk in a classroom among other hamster students, facing a teacher hamster',
                'The hamster raises its paw high in the air to ask something, waving it, and the teacher hamster points at it.'),
    'question': ('a hamster standing in a hallway in front of two closed doors, one red and one blue',
                 'The hamster looks at one door, then the other, tilts its head, scratches it with one paw and shrugs, '
                 'looking puzzled.'),
    'compter': ('a hamster sitting behind a straight row of five big brown acorns on a white table, the five acorns big '
                'and clearly visible', 'The hamster touches the acorns one by one from left to right with its paw, '
                'nodding its head with each acorn as it counts them.'),
    'mal': ('a hamster sitting on a bed holding up its hurt paw, a big white bandage on the paw, a sad face',
            'The hamster blows on its hurt paw, winces in pain, a tear rolls down its cheek, and it rubs the bandage gently.'),
    'mort': ('a hamster in a living room next to a flower in a pot, the flower brown, dry and dead, petals on the floor',
             'The hamster looks at the dead flower, lowers its head sadly, and one more dry petal falls to the floor.'),
})
REDO2 = ['aller', 'boire', 'coup', 'jouer', 'placer', 'prendre', 'trouver', 'tête', 'demande', 'question', 'compter', 'mal', 'mort']
NO_ANIM = {'ce', 'avoir', 'faire', 'certain', 'chose', 'moment', 'état', 'penser', 'maintenir', 'saint',
           'être', 'voici', 'sauf', 'vie', 'mois', 'mourir', 'suite'}  # 12/8 #1652: abstract, 35B + Claude saw no action
KEEP = {'famille', 'groupe', 'homme', 'français', 'genre', 'son'}  # 35B said no (no action), Claude: the noun is shown
CROWD = {'gens', 'demande'}  # scenes that need many hamsters: no 'extra hamster' in the negative
# Owner 12/8 「跑的時間還是太久 優化50%」: the card shows 240x180, so LTX renders 512x384 (was 768x576, 0.44x pixels)
# and 73 frames = 3 s (was 97 = 4 s).
VW, VH, VLEN = 512, 384, 73
SCN = json.loads((p.HERE / f'scenes{SET}.json').read_text(encoding='utf-8'))
WORDS = list(SCN)
OWN_SCENES = ('fix', 'rest', 'fix2', 'paw', 'paw3')  # paw: #1679 storyboards (scene + one action + what the paw touches)  # 12/13 #1676 owner 「繼續做完」: rest = the remaining drawable deck words, fix2 = the 19
# that failed twice, drawn another way (meaning in the still, small motion) — see scenes_rest_src.py
if SCN and all('action' in v and 'check' in v for v in SCN.values()):  # #1692: any Claude-written set (scenes<set>.json)
    OWN_SCENES += (SET,)
judge.POS.update({w: v['pos'] for w, v in SCN.items() if v.get('pos')})
if SET in OWN_SCENES:  # 12/9 #1663 owner 「重劃並且併入到流程」: the judge checks each scene's own end state
    judge.CHECK.update({w: v['check'] for w, v in SCN.items()})
    CROWD |= {'merci', 'père', 'aider', 'ami', 'livrer'}
    CROWD |= {w for w, v in SCN.items() if re.search(r'\b(' + ms.M['crowd_word'] + r'|two|another|other|crowd|several|patient|nurse|teacher|waiter|seller|shopkeeper|receptionist|postman|customer|audience)\b', v['scene'])}


def pair(w):
    sc, act = (_paws(x) for x in _pair(w))
    # hand-written storyboards are already one action; 12/23 composition storyboards (shot/place/pose) keep their whole
    # big movement ("runs up to the wall, jumps and scrambles onto it") - owner: movements were too small
    keep = SET in ('paw', 'paw3') or (SCN.get(w) or {}).get('shot')
    return sc, (act if keep else _one_action(act))


def _pair(w):
    if SET in OWN_SCENES:  # 12/9 #1663 / 12/13 #1676: these scene files carry their own still + action, ahead of REDO/OWN
        return SCN[w]['scene'], SCN[w]['action']
    if w in REDO:
        return REDO[w]
    if w in OWN:
        return OWN[w]
    if 'action' in SCN[w]:  # scenes200: start still + action written together
        return SCN[w]['scene'], SCN[w]['action']
    sc = SCN[w]['scene']
    act = sc.split(':', 1)[1].strip() if ':' in sc[:40] else sc  # drop the "drinking:" label
    act = re.sub(r'^(a|the) (cute |small |cartoon )*hamster', 'The hamster', act.rstrip('.'), flags=re.I)
    return sc, act[0].upper() + act[1:] + '. The hamster moves clearly and expressively, acting this out from start to finish.'


def run(graph, kind, tries=3):
    """12/8: the batch died on 'hostbuf_file_reader_read failed' (SDXL load while RAM was at 83 %). Retrying in the same
    ComfyUI failed every time (18 words x 3 tries, 26 min lost), so #1651: restart ComfyUI, then retry."""
    for t in range(tries):
        try:
            return p.run(graph, kind)
        except Exception as e:
            p.n.log('ltx100 retry', t + 1, str(e)[-160:])
            if t == tries - 1:
                raise
            p.restart_comfy()


# Owner 12/23 「直溜溜地站在畫面正中間」 round 2 (Card Manager): for storyboards with shot/place/pose the still is drawn
# 1216x624 and cropped to 832x624 at the storyboard's place (SDXL centres the subject, so cropping moves it to a third);
# the pose and view go first, the chibi 'full body / very big round head' words are dropped, and 'front view, facing
# camera' goes into the negative unless the shot is a front view.
WIDE_W = 1216
SHOT_FIRST = {'side': 'side profile of', 'behind': 'seen from behind,', 'three_quarter': 'three-quarter view of',
              'low': 'low angle view of', 'wide': 'wide shot of', 'close': 'close-up of', 'front': 'front view of'}
CROP_X = {'left': 384, 'low_left': 384, 'right': 0, 'far_right': 0, 'center': 192, 'entering': 384}


def _composed(w):
    v = SCN.get(w) or {}
    return v if v.get('shot') and ms.M.get('compose_wide', True) else None


# Round 3 (owner 12/23 「繼續修第 2 輪」): round 2 cropped every still, so the hamster got big and was cut (soldat) and far
# shots never looked far. Now only close-ups are cropped; every other shot keeps the WHOLE wide still, scaled down
# (FAR_W for wide / far_right shots, MID_W otherwise) and the missing top/bottom (and sides) painted by an SDXL outpaint
# pass. --r2crop brings back round 2. QSTYLE picks how the chibi head-to-body words come back (round 2 dropped them and
# the hamster turned realistic): 'A' = the full style after the pose words, 'B' = head ratio kept, 'full body' dropped.
R2CROP = '--r2crop' in sys.argv
QSTYLE = sys.argv[sys.argv.index('--qstyle') + 1] if '--qstyle' in sys.argv else 'B'
MID_W, FAR_W = 960, 640
# round 3 seed 301: '(side profile of:1.3)' alone still gave 8/8 hamsters facing the camera -> a strong body-direction tag
VIEW_W = {'side': '(in profile facing right, body turned sideways:1.4), ', 'behind': '(back view, facing away from the camera, back of the head:1.5), ',
          'three_quarter': '(body turned to the side:1.3), ', 'low': '', 'wide': '', 'close': '', 'front': ''}
PLACE_X = {'left': 0.0, 'low_left': 0.0, 'entering': 0.0, 'center': 0.5, 'right': 1.0, 'far_right': 1.0}
# share of the empty height above the picture. 1201 try 2: any empty band BELOW the shrunk picture was outpainted as
# the rest of the hamster's body - human legs in shoes, a dress, a doll under the machine -> always bottom-aligned.
PLACE_Y = {}
PLACE_Y_DEFAULT = 1.0


# Round 3 clips (12/23): the stills were turned away from the camera but LTX turned soldat / château back to the camera,
# spread soldat's arms and zoomed into chaud's face -> every composition clip says to keep the view, and the video
# negative names those three faults (round 3b, Card Manager option 1).
KEEP_VIEW = {'side': ' The hamster stays in profile facing the same direction the whole time and never turns toward the camera.',
             'behind': ' The hamster keeps its back to the camera the whole time and never turns around.',
             'three_quarter': ' The hamster keeps its body turned to the side and never turns toward the camera.'}
KEEP_CAM = ' The camera stays wide and does not zoom in.'
VNEG_VIEW = ', turning to face the camera, looking at the camera, arms spread wide, open arms raised, camera zoom in, close-up of the face'


def _vneg(g):
    for n in g.values():
        t = n.get('inputs', {}).get('text')
        if isinstance(t, str) and t.startswith(vt.NEG[:30]):
            n['inputs']['text'] = t + VNEG_VIEW
    return g


def motion_text(w):
    """Video prompt: storyboard action + keep-the-view sentence (composition storyboards) + TAIL."""
    v = _composed(w)
    extra = '' if (not v or R2CROP) else KEEP_VIEW.get(v['shot'], '') + KEEP_CAM
    return pair(w)[1] + extra + TAIL


# 12/23 1201/1201b: shrunk, off-centre stills gave ~40 % usable clips (LTX 2B) -> --noshrink crops every shot like a
# close-up (hamster stays big, position still varies by place). Card Manager option-1 test on 1351's first 12 words.
NOSHRINK = '--noshrink' in sys.argv


def _shrink(v):
    return not R2CROP and not NOSHRINK and v['shot'] != 'close'


def still_for(w, seed, qstyle=None):
    """Start-still graph for word w (composition storyboards: wide canvas, pose first)."""
    v = _composed(w)
    if not v:
        return still_graph(pair(w)[0], seed, w in CROWD)
    C = ms.M['composition']
    pose = C['pose'][v['pose']]
    q = qstyle or QSTYLE
    if R2CROP:
        far = ', a small hamster in the distance' if v['place'] == 'far_right' else ''
        lead = f"{SHOT_FIRST[v['shot']]} a chibi hamster {pose}{far}, "
        style = STYLE.replace('full body, ', '').replace('very big round head on a small round body', 'round head')
    else:  # view words weighted: SDXL turned every hamster to the camera in round 2
        lead = f"({SHOT_FIRST[v['shot']]}:1.3) a (cute chibi:1.3) hamster ({pose}:1.2), {VIEW_W.get(v['shot'], '')}"
        style = STYLE if q == 'A' else STYLE.replace('full body, ', '')
    g = still_graph(pair(w)[0], seed, w in CROWD)
    g['3']['inputs']['text'] = lead + pair(w)[0].replace(f'a cute {ms.N}', f'a {ms.N}') + \
        ', the objects big and clearly visible. ' + style
    if v['shot'] != 'front':
        g['4']['inputs']['text'] += ', front view, facing camera, looking at viewer'
    if not R2CROP:  # 1201 try 1: 'mid-stride' grew human legs in shoes / a dress (palais, jardin, arme)
        g['4']['inputs']['text'] += ', human legs, shoes, boots, dress, skirt, person, human body'
        if v['shot'] != 'front':
            g['3']['inputs']['text'] = g['3']['inputs']['text'].replace(lead, lead + '(looking away from the viewer:1.2), ', 1)
    g['5']['inputs']['width'] = WIDE_W
    return g


def _outpaint(w, canvas, keep, seed):
    """Paint the empty part of `canvas` (alpha 0 = paint) with SDXL, the kept picture as context. Call inside ComfyUI."""
    name = 'r3pad_' + re.sub(r'[^a-z]', '', w.encode('ascii', 'ignore').decode()) + f'_{seed}.png'
    rgba = canvas.copy()
    rgba.putalpha(keep)
    rgba.save(p.rt.COMFY / 'ComfyUI' / 'input' / name)
    g = still_graph(pair(w)[0], seed, w in CROWD)
    # 1201 try 3: with the chibi style words ('adorable chibi, very big round head, huge sparkling eyes') in this prompt
    # the outpaint drew a new character - a chibi girl's face above the hamster (machine, jardin). Background words only.
    bg = re.sub(r'\b(?:the|a) (?:small |cute |chibi )*' + ms.N + r'\b', '', _paws(SCN[w]['scene']))
    g['3']['inputs']['text'] = 'empty background scenery, no characters, ' + bg + \
        '. 3D animated film still, soft rounded shapes, warm soft light, gentle colors, softly blurred simple background'
    g['4']['inputs']['text'] += (f', {ms.N}, animal, second {ms.N}, extra {ms.N}, character, girl, boy, child, face, head, eyes, '
                                 'doll, person, border, frame, seam, horizontal line')
    del g['5']
    g['10'] = {'class_type': 'LoadImage', 'inputs': {'image': name}}
    g['11'] = {'class_type': 'VAEEncode', 'inputs': {'pixels': ['10', 0], 'vae': ['1', 2]}}
    g['12'] = {'class_type': 'SetLatentNoiseMask', 'inputs': {'samples': ['11', 0], 'mask': ['10', 1]}}
    g['6']['inputs']['latent_image'] = ['12', 0]
    g['6']['inputs']['denoise'] = 0.9
    src, _ = run(g, 'images')
    out = Image.open(src).convert('RGB')
    return Image.composite(canvas, out, keep)  # the kept picture stays pixel-exact


def save_still(w, src, dst, seed=301):
    """Copy a drawn still; composition stills: close-ups cropped at the place, other shots scaled down whole and the
    empty border outpainted (round 3; needs ComfyUI running for the outpaint)."""
    from PIL import ImageFilter
    v = _composed(w)
    im = Image.open(src).convert('RGB')
    if not (v and im.width == WIDE_W):
        shutil.copy(src, dst)
        return
    if not _shrink(v):
        x0 = CROP_X.get(v['place'], 192)
        im.crop((x0, 0, x0 + 832, im.height)).save(dst)
        return
    far = v['shot'] == 'wide' or v['place'] == 'far_right'
    sw = FAR_W if far else MID_W
    sh = round(im.height * sw / im.width)
    small = im.resize((sw, sh), Image.LANCZOS)
    H = 624
    if sw > 832:  # mid shot: crop the sides at the place, pad top/bottom
        x0 = round((sw - 832) * (1 - PLACE_X.get(v['place'], 0.5)))
        small, sw, xo = small.crop((x0, 0, x0 + 832, sh)), 832, 0
    else:
        xo = round((832 - sw) * PLACE_X.get(v['place'], 0.5))
    yo = round((H - sh) * PLACE_Y.get(v['place'], PLACE_Y_DEFAULT))
    # first guess for the border: the picture stretched and blurred, so the outpaint continues its colours
    canvas = im.resize((832, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(24))
    canvas.paste(small, (xo, yo))
    keep = Image.new('L', (832, H), 0)
    keep.paste(255, (xo + 16, yo + 16, xo + sw - 16, yo + sh - 16))  # wider feather: seed 301 left seams
    keep = keep.filter(ImageFilter.GaussianBlur(10))
    _outpaint(w, canvas, keep, seed).save(dst)


def still_graph(text, seed, crowd=False):
    g = p.key_graph('', seed)
    # scene first: with the style first SDXL drew a front-facing mascot and dropped the props (12/8 style_test.png)
    g['3']['inputs']['text'] = text.replace(f'a cute {ms.N}', f'a {ms.N}') + ', the objects big and clearly visible. ' + STYLE
    g['4']['inputs']['text'] = (NEG.replace(f', extra {ms.N}', '') if crowd else NEG) + ms.M.get('still_neg_extra', '')
    return g


def stills(words):
    START.mkdir(parents=True, exist_ok=True)
    todo = [w for w in words if not (START / f'{w}_0.png').exists()]

    def work():
        for w in todo:
            for i, s in enumerate((301,)):  # 12/8 「優化50%」: one still (was 2 + a 4B pick); the 2 video seeds are the retry
                if (START / f'{w}_{i}.png').exists():
                    continue
                src, sec = run(still_graph(pair(w)[0], s, w in CROWD), 'images')
                shutil.copy(src, START / f'{w}_{i}.png')
                p.n.log('ltx100 still', w, i, sec, 's')
    if todo:
        p.with_comfy(work)


def _yes(v):
    return v.get('action', 0) >= 7 and ms.N in v.get('what_it_shows', '').lower()


def pickstill():
    f = D / 'pick.json'
    pick = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    for w in WORDS:
        if w in pick or not (START / f'{w}_0.png').exists():
            continue
        if not (START / f'{w}_1.png').exists():  # one still: nothing to choose, no judge call
            pick[w] = {'still': 0, 'passed': None}
            f.write_text(json.dumps(pick, ensure_ascii=False, indent=1), encoding='utf-8')
            continue
        vs = {i: judge.score(START / f'{w}_{i}.png', w, judge.URLS['4b']) for i in (0, 1)}  # legacy 2-still words only
        ok = [i for i in (0, 1) if _yes(vs[i])]
        pick[w] = {'still': ok[0] if ok else 0, 'judge': {str(k): v for k, v in vs.items()}, 'passed': bool(ok)}
        f.write_text(json.dumps(pick, ensure_ascii=False, indent=1), encoding='utf-8')
        p.n.log('ltx100 pickstill', w, pick[w]['still'], 'pass' if ok else 'none passed')
    return pick


def video(words, seed):
    """One seed for every word that lacks it (12/8: two samplers in one prompt took 250-380 s under RAM pressure,
    single prompts ~45 s; the second seed is only drawn for words whose first clip failed the judge)."""
    CLIP.mkdir(parents=True, exist_ok=True)
    pick = json.loads((D / 'pick.json').read_text(encoding='utf-8'))
    todo = [w for w in words if w in pick and not (CLIP / f'{w}_{seed}.gif').exists()]

    def work():
        inp = p.rt.COMFY / 'ComfyUI' / 'input'
        for w in todo:
            name = 'ltx100_' + re.sub(r'[^a-z]', '', w.encode('ascii', 'ignore').decode()) + '.png'
            # ascii-only input name (12/7 annee crash) + word hash so two accent-stripped words never collide
            name = name.replace('.png', f'_{abs(hash(w)) % 9999}.png')
            Image.open(START / f"{w}_{pick[w]['still']}.png").convert('RGB').resize((VW, VH), Image.LANCZOS).save(inp / name)
            try:
                g = vt.ltx_graph(name, motion_text(w), seed, w=VW, h=VH, length=VLEN)
                if _composed(w) and not R2CROP:
                    g = _vneg(g)
                src, sec = run(g, 'gifs')
            except Exception as e:
                p.n.log('ltx100 video', w, seed, 'FAILED', str(e)[:300])
                continue
            shutil.copy(src, CLIP / f'{w}_{seed}.gif')
            p.n.log('ltx100 video', w, seed, sec, 's')
    if todo:
        p.with_comfy(work)


ENC = D / 'encoded.json'


def lemma(w):
    """The word shown on the clip. 12/28 #1734: storyboard variants (keys boire_a, boire_b, same guid) were burned in as
    "boire_b"; a scenes entry with several storyboards per word carries 'lemma'."""
    return SCN.get(w, {}).get('lemma') or w


def _encode(w, seed):
    """final/<w>.gif + .webp from clip seed (CPU only)."""
    vt.small(CLIP / f'{w}_{seed}.gif', FINAL / f'{w}.gif', word=lemma(w))
    (FINAL / f'{w}.raw.gif').unlink(missing_ok=True)
    with _LOCK:
        lf = D / 'labels.json'  # the text burned into final/<w>.webp; delivery scripts refuse a label != lemma
        lb = json.loads(lf.read_text(encoding='utf-8')) if lf.exists() else {}
        lb[w] = lemma(w)
        lf.write_text(json.dumps(lb, ensure_ascii=False, indent=1), encoding='utf-8')
        e = json.loads(ENC.read_text(encoding='utf-8')) if ENC.exists() else {}
        e[w] = seed
        ENC.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding='utf-8')


import threading
_LOCK = threading.Lock()


STILL_SEEDS = (301, 302, 303)
# Card Manager 12/14 (option 1): who ranks the 3 stills - '4b' (no model swap) or '35b' (old way). Set after compare_rank.py.
import os
STILL_RANK = os.environ.get('STILL_RANK', '4b')  # 12/15 #1679 compare_rank: 4B picks as well as 35B (6/10 same, 2 better, 2 a bit worse), no 35B swap


def paw_stills(words):
    """#1679: draw up to 3 start stills per word (seeds 301-303) in one ComfyUI session, then one 35B session checks
    them (paws touching the object, object visible, not just standing, no human hands, nothing floating); the first
    still that passes becomes <w>_0.png for gen(). If none passes, the one with the most points is used and
    stillcheck.json says so."""
    START.mkdir(parents=True, exist_ok=True)
    cf = D / 'stillcheck.json'
    chk = json.loads(cf.read_text(encoding='utf-8')) if cf.exists() else {}
    todo = [w for w in words if w not in chk]
    if not todo:
        return chk
    need = [(w, i, s) for w in todo for i, s in enumerate(STILL_SEEDS) if not (START / f'{w}_s{i}.png').exists()]

    def draw():
        for w, i, s in need:
            src, sec = run(still_graph(pair(w)[0], s, w in CROWD), 'images')
            shutil.copy(src, START / f'{w}_s{i}.png')
            p.n.log('ltx paw still', w, s, sec, 's')
    if need:
        p.with_comfy(draw)

    def check(url):
        for w in todo:
            vs = []
            for i in range(len(STILL_SEEDS)):
                v = judge.score_still(START / f'{w}_s{i}.png', w, url)
                vs.append(v)
                if v['ok']:
                    break
            best = next((i for i, v in enumerate(vs) if v['ok']), max(range(len(vs)), key=lambda i: vs[i]['points']))
            shutil.copy(START / f'{w}_s{best}.png', START / f'{w}_0.png')
            chk[w] = {'still': best, 'ok': vs[best]['ok'], 'tries': vs}
            cf.write_text(json.dumps(chk, ensure_ascii=False, indent=1), encoding='utf-8')
            p.n.log('ltx paw stillcheck', w, best, 'ok' if vs[best]['ok'] else f"best {vs[best]['points']}/6")
    if STILL_RANK == '4b':  # #1679: the 4B (back after ComfyUI) ranks the stills - no 35B swap
        if not p.n.wait(8790, 600):
            raise RuntimeError('4B not healthy for the still ranking')
        check(judge.URLS['4b'])
    else:
        judge.with_judge(check)
    return chk


def gen(words, seed=1, new_still=False):
    """#1651 (owner 「再優化50% 但是品質不要掉」): stills and seed-`seed` clips in ONE ComfyUI session (was two 4B swaps),
    no 4B pick for single stills, and each clip's GIF/WebP is encoded on a CPU thread while the GPU draws the next clip
    (was a separate finals pass). Same models, steps, size and seeds as before, so the pictures are the same."""
    from concurrent.futures import ThreadPoolExecutor
    START.mkdir(parents=True, exist_ok=True); CLIP.mkdir(parents=True, exist_ok=True); FINAL.mkdir(parents=True, exist_ok=True)
    pf = D / 'pick.json'
    pick = json.loads(pf.read_text(encoding='utf-8')) if pf.exists() else {}
    # #1692 12/22: seed 2 gets a NEW start still (seed 302 -> <w>_1.png) - in the benchmark most seed-1 failures came from
    # the still (paws clasped at the chest, object not in the paws), which another clip seed on the same still can't fix.
    si = seed - 1 if new_still else 0
    todo_s = [w for w in words if not (START / f'{w}_{si}.png').exists()]
    todo_v = [w for w in words if not (CLIP / f'{w}_{seed}.gif').exists()]
    if not (todo_s or todo_v):
        return
    pool = ThreadPoolExecutor(1)

    def work():
        import time
        for w in todo_s:
            t0 = time.time()
            src, sec = run(still_for(w, 300 + seed if new_still else 301), 'images')
            save_still(w, src, START / f'{w}_{si}.png')
            p.n.log('ltx100 still', w, si, sec, 's')
        try:  # SDXL out before LTX (8 GB card)
            p.rt.post('/free', {'unload_models': True, 'free_memory': True})
        except Exception:
            pass
        inp = p.rt.COMFY / 'ComfyUI' / 'input'
        for w in todo_v:
            pick.setdefault(w, {'still': 0, 'passed': None})
            if new_still:
                pick[w]['still'] = si
            name = 'ltx100_' + re.sub(r'[^a-z]', '', w.encode('ascii', 'ignore').decode()) + f'_{abs(hash(w)) % 9999}.png'
            Image.open(START / f"{w}_{pick[w]['still']}.png").convert('RGB').resize((VW, VH), Image.LANCZOS).save(inp / name)
            try:
                g = vt.ltx_graph(name, motion_text(w), seed, w=VW, h=VH, length=VLEN)
                if _composed(w) and not R2CROP:
                    g = _vneg(g)
                src, sec = run(g, 'gifs')
            except Exception as e:
                p.n.log('ltx100 video', w, seed, 'FAILED', str(e)[:300])
                continue
            shutil.copy(src, CLIP / f'{w}_{seed}.gif')
            p.n.log('ltx100 video', w, seed, sec, 's')
            if seed == 1:
                pool.submit(_encode, w, 1)
        pf.write_text(json.dumps(pick, ensure_ascii=False, indent=1), encoding='utf-8')
    p.with_comfy(work)
    pool.shutdown(wait=True)


# #1688 (Card Manager 12/16): 35B judges one 3-frame strip (25/50/85 %) per clip instead of Q1-Q8 on 85 % + Q8 on
# 25/50 %. strip_test.py on 111 clips Claude had decided: agreement with Claude 76 vs 75, 12.5 s vs 17.2 s per clip,
# but 9 vs 6 clips passed that Claude rejected -> Claude still glances at the passes. --perframe brings back the old way.
JUDGE_STRIP = '--perframe' not in sys.argv


def judge_clips(model=None):
    """Judge looks at one late frame (85 %) of every clip not judged yet -> clipjudge.json {word_seed: 0|1}.
    Owner 12/8 「先換 35B 判斷」: default judge is 35B (judge.MODEL) -> clipjudge35.json, details in clipjudge35_detail.json;
    JUDGE_MODEL=4b keeps the old clipjudge.json. The 35B swap only happens when something is left to judge."""
    model = model or judge.MODEL
    f = D / ('clipjudge35.json' if model == '35b' else 'clipjudge.json')
    fd = f.with_name(f.stem + '_detail.json')
    res = json.loads(f.read_text(encoding='utf-8')) if f.exists() else {}
    det = json.loads(fd.read_text(encoding='utf-8')) if fd.exists() else {}
    todo = [g for g in sorted(CLIP.glob('*.gif')) if g.stem not in res]
    if not todo:
        return res
    tmp = D / '_frame.png'

    def work(url):
        import time
        for g in todo:
            w = g.stem.rsplit('_', 1)[0]
            fr = [x.convert('RGB') for x in ImageSequence.Iterator(Image.open(g))]
            t0 = time.time()
            if JUDGE_STRIP:  # #1688: one call on the 25/50/85 % strip
                judge.strip_image([fr[int(c * (len(fr) - 1))] for c in (0.25, 0.5, 0.85)], tmp)
                v = judge.score_strip(tmp, w, url)
                v['sec'] = round(time.time() - t0, 1)
                v['strip'] = True
                res[g.stem], det[g.stem] = int(_yes(v)), v
                f.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
                fd.write_text(json.dumps(det, ensure_ascii=False, indent=1), encoding='utf-8')
                continue
            fr[int(0.85 * (len(fr) - 1))].save(tmp)
            v = judge.score(tmp, w, url)
            if SET in ('paw', 'paw3') and _yes(v):  # 12/15 #1679: human hands show up mid-clip -> Q8 alone on 25/50 %
                v['hands_25_50'] = []
                for c in (0.25, 0.5):
                    fr[int(c * (len(fr) - 1))].save(tmp)
                    v['hands_25_50'].append(judge.hands(tmp, url))
            v['sec'] = round(time.time() - t0, 1)
            res[g.stem], det[g.stem] = int(_yes(v) and not any(v.get('hands_25_50', ()))), v
            f.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
            fd.write_text(json.dumps(det, ensure_ascii=False, indent=1), encoding='utf-8')
        p.n.log('ltx100 judged', len(todo), 'clips with', model)
    judge.with_judge(work, model)
    return res


def failed_first(words, seed=1):
    """Words whose every clip up to `seed` failed the judge."""
    j = judge_clips()
    return [w for w in words if all(j.get(f'{w}_{s}') == 0 for s in range(1, seed + 1))]


def finals(words):
    """Best clip per word (passed > seed 1) -> final/<w>.gif + .webp."""
    FINAL.mkdir(parents=True, exist_ok=True)
    j = judge_clips()
    fj = D / 'finals.json'
    out = json.loads(fj.read_text(encoding='utf-8')) if fj.exists() else {}  # keep words not in this run
    cp = D / 'claude_pick.json'  # #1688: Claude's review after seed 1 (and seed 2) - {word: seed}, wins over the judge
    pickc = json.loads(cp.read_text(encoding='utf-8')) if cp.exists() else {}
    for w in words:
        seeds = [s for s in (1, 2, 3) if (CLIP / f'{w}_{s}.gif').exists()]
        if not seeds:
            continue
        best = max(seeds, key=lambda s: (j.get(f'{w}_{s}', 0), -s))
        if pickc.get(w) in seeds:
            best = pickc[w]
        enc = json.loads(ENC.read_text(encoding='utf-8')) if ENC.exists() else {}
        if not (FINAL / f'{w}.webp').exists() or enc.get(w, out.get(w, {}).get('seed')) != best:
            _encode(w, best)
        out[w] = {'seed': best, 'passed': bool(j.get(f'{w}_{best}', 0))}
        if pickc.get(w) == best:
            out[w]['claude_pass'] = True
    for w in KEEP:
        if w in out:
            out[w]['claude_pass'] = True
    for w in NO_ANIM:  # owner 12/8: abstract words get no animation; files kept, deck export skips them
        if w in out:
            out[w]['no_anim'] = True
    fj.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    p.n.log('ltx100 finals', len(out), 'words,', sum(v['passed'] for v in out.values()), 'passed the judge,',
            sum(bool(v.get('no_anim')) for v in out.values()), 'no_anim')
    return out


if __name__ == '__main__':
    cmd, args = sys.argv[1], [a for a in sys.argv[2:] if a in SCN]
    if '--benchmark' in sys.argv:  # playbook 通則 8: the same 10 words for every mascot / style (mascots/benchmark.json)
        args = [w for w in ms.BENCHMARK if w in SCN]
    ws = REDO2 if 'redo2' in sys.argv[2:] else list(REDO) if 'redo' in sys.argv[2:] else (args or WORDS)
    if cmd == 'fast':
        # #1688 (Card Manager 12/16, owner 「再優化五十趴」, A/B ab_speed.py): ONE start still (seed 301, no 4B ranking -
        # 3 stills + ranking did not pick better clips), clip seed 1, 35B judge, finals. NO automatic seed 2: Claude
        # reviews the 35B failures first (review.json, 25/50/85 % frames, loosened standard) and only the words Claude
        # still rejects get `seed2 <words>`. --stills3 brings back the old 3 stills + 4B ranking.
        if PAW and '--stills3' in sys.argv:
            paw_stills(ws)
        gen(ws, 1)
        j = judge_clips()
        fin = finals(ws)
        review = [w for w in ws if w in fin and not fin[w]['passed']]
        (D / 'review.json').write_text(json.dumps({'for_claude': review, 'note': 'seed-1 clips 35B failed; Claude looks '
                                       'at 25/50/85 %, writes usable ones to claude_pick.json {word: 1}, runs '
                                       '`ltx100.py seed2 <rejected words>` for the rest'}, ensure_ascii=False, indent=1),
                                       encoding='utf-8')
        p.n.log(f'ltx{SET} fast done: {len(ws) - len(review)} passed 35B, {len(review)} for Claude review (review.json)')
    if cmd == 'batch':  # #1692: whole batch in stages, Claude judges (see batch.py); rerun after each Claude verdict
        import batch
        sys.exit(batch.main(sys.modules[__name__], args or WORDS))
    if cmd == 'seed2':  # #1688: only the words Claude rejected after the seed-1 review
        gen(args, 2)
        finals(args)
        p.n.log(f'ltx{SET} seed2 done for', len(args), 'words; Claude reviews the seed-2 clips that 35B failed')
    if cmd in ('stills', 'all'):
        stills(ws)
    if cmd in ('pickstill', 'all'):
        pickstill()
    if cmd in ('video', 'all'):
        video(ws, 1)
    if cmd == 'all':
        video(failed_first(ws), 2)  # retry seed only where the first clip failed (12/8 「優化50%」)
        video([w for w in failed_first(ws, 2) if w in REDO], 3)  # redo words get a third try
    if cmd == 'judge':  # owner 12/8 #1652: (re)judge every clip with the default judge (35B)
        judge_clips()
    if cmd in ('finals', 'all'):
        finals(ws)
    if cmd == 'all':
        p.n.log('ltx100 all done')
