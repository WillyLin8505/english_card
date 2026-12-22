"""#1679 (owner 12/14 「接下來會用其他的動物」): one settings file per mascot -> every prompt and judge question.

    --mascot hamster   (default)  reads mascots/<name>.json
    --style current|chibi         (default: the mascot's default_style; hamster = chibi since 12/15. current = the look up to 12/14)
Animal-specific text lives in the JSON; the parts every animal shares (human-hands negative, physics, judge wording)
are built here, so a new animal only needs a new JSON file (lexicon/docs/mascot_playbook.md).
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def _arg(flag, default):
    return sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv[:-1] else default


NAME = _arg('--mascot', 'hamster')
M = json.loads((HERE / 'mascots' / f'{NAME}.json').read_text(encoding='utf-8'))
STYLE_NAME = _arg('--style', M.get('default_style', 'current'))  # hamster: chibi (owner 12/15)
BENCHMARK = json.loads((HERE / 'mascots' / 'benchmark.json').read_text(encoding='utf-8'))['words']
N = M['name']

# Render style: the frame around the animal, the same for every animal.
_RENDER = {'current': ('soft 3D animated film still, ',
                       'full body, warm natural sunlight, shallow depth of field, softly blurred real background, '),
           'chibi': ('cute chibi 3D animated film still, soft rounded shapes, simple clean details, ',
                     'full body, warm soft light, gentle colors, softly blurred simple background, ')}
_STYLE_NEG = {'current': '', 'chibi': ', realistic, photorealistic, detailed fur texture, sharp teeth, creepy'}


def style(paw=False, hidden=False):
    """Start-still positive prompt (ltx100 STYLE). hidden: round 3, front paws tucked away (--hidepaws)."""
    pre, post = _RENDER[STYLE_NAME]
    limbs = M['limbs_positive_hidden'] if hidden else M['limbs_positive_paw'] if paw else M['limbs_positive']
    look = M['look'].format(cute=M['cute'][STYLE_NAME], coat=M['coat'][STYLE_NAME], limbs=limbs)
    return pre + look + ', ' + post


def neg():
    return ('flat illustration, 2D, line art, outlines, anime, vector, cel shading, ' + M['negative_extra'] + ', scary, '
            'abstract, text, letters, watermark, deformed, extra limbs, extra fingers, extra ' + N + ', blurry subject, tiny objects'
            + _STYLE_NEG[STYLE_NAME])


def paw_neg():
    """Every animal: no human hands (通則 3) + no broken physics (通則 4)."""
    arms = ', human arms' if M.get('human_arms_negative', True) else ''
    return (', human hands, fingers, long fingers, spread fingers, ' + M['limbs_negative'] + ', knuckles, human-like hands, '
            'thumbs' + arms + ', floating objects, levitating, clipping, morphing, objects passing through, floating ' + N + ', sliding')


def physics_tail(hidden=False):
    c = M['contact_part']
    if hidden:  # round 3: the paws are not shown, so no 'the paws touch the object'
        return (' Nothing floats, passes through anything, appears, disappears or changes shape; liquids pour downward; '
                f'{M["ground_rule"]}.')
    return (f' The {c} touch the object the whole time it moves; it never floats, passes through anything, appears, '
            f'disappears or changes shape; liquids pour downward; {M["ground_rule"]}.')


# Judge wording (judge.py)
Q3 = f'Q3: Is the main character {M["judge_species"]}?\n'
Q4 = (f'Q4: Are {M["judge_limbs"]}, NOT human-like hands with separate long fingers or knuckles? '
      'Answer no only if you clearly see human-like fingers or a thumb.\n')  # loosened 12/15 with Q8
Q5 = ('Q5: Does the picture obey real physics: nothing floating in the air, every object resting on something or '
      f'held in the {M["contact_part"]}, nothing passing through the body or the table, {M["judge_ground"]}? '
      'Be strict: if anything breaks physics, answer no.\n')
# Q6 by part of speech (Card Manager 12/15): verbs -> is it doing the action; other words -> does the scene show the word.
Q6 = 'Q6: ' + M['judge_action_verb'] + '\n'
Q6_OTHER = 'Q6: ' + M['judge_action_other'] + '\n'  # contains {c}, filled by judge.score like Q1
# Card Manager 12/15 (owner 「主要是為了讓角色看起來更可愛」, 通則 0): no = fail.
Q7 = f'Q7: Does the {N} look cute and friendly (round, big eyes, soft), not scary, creepy or realistic-ugly?\n'
# 12/15 owner 「是被判的太严了吧」: only clearly human fingers count, unsure -> no (was: unsure -> yes, 52 of 71 flagged).
# 12/16 owner 「仓鼠可以拿东西，只是手指不要张开太像人的手就好了」: only spread human-like fingers -> yes; a paw holding something -> no.
_Q8_RULE = (' Answer yes only if the fingers are clearly spread open like a human hand; a paw holding or hugging something '
            'is fine; if unsure, answer no.')
Q8 = 'Q8: ' + M['judge_human_hands'] + _Q8_RULE + '\n'  # yes = fail
Q8_ONLY = ('Look only at the front paws of the ' + N + '. ' + M['judge_human_hands'] + _Q8_RULE +
           ' Reply in JSON only: {"q8": "yes|no"}')
S2 = f"S2: Are the {N}'s {M['contact_part']} actually touching the object it uses (not near it, not in the air)?\n"
S4 = f'S4: Is the {N} only standing with its arms open, waving, or posing for the camera?\n'
S5 = (f'S5: Are the {M["contact_part"]} spread open like human hands with separate long fingers '
      '(paws closed around an object are fine)?\n')  # 12/16 owner: holding is allowed
