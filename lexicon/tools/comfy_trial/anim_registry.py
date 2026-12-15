"""Owner 12/9 #1663 「重劃並且併入到流程」: which animation each deck word gets, in one place.

Every word-animation batch (out2/ltx100, ltx200, ltxfix, ...) writes finals.json {word: {seed, passed, no_anim?, claude_pass?}}
and final/<word>.webp. This merges them: later batches win when they passed; a word gets an animation only if the 35B
judge passed it or Claude looked and passed it (claude_pass), never if it is abstract (no_anim) or Claude rejected it.

    python anim_registry.py        # -> out2/anim_pick.json {word: {"webp": path, "set": "ltx200", "why": "35b"}}, prints counts
Used by lexicon/tools/deck/add_anim.py (the deck step). A new batch only needs to be added to SETS.
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'out2'
SETS = ['ltx100', 'ltx200', 'ltxfix', 'ltxrest', 'ltxfix2', 'ltxpaw_paw']  # oldest first; a later batch that passed replaces an earlier one
# Claude's own look at 5 frames overrides the one-frame 35B judge (12/8 #1652/#1653 reviews, 12/9 #1663):
CLAUDE_OK = {'trouver', 'aller', 'aimer', 'ouvrir', 'nouveau', 'gens'}  # 35B said no (one frame), 5 frames show the action
CLAUDE_NO = {'cuillère', 'miel', 'non', 'livrer'}       # 35B said yes, but the object/action is missing
# 12/9 #1663 redraw (ltxfix), Claude looked at 6 frames of all 45 clips:
# Per batch: 'ok' = 35B said no but Claude's frames show it, 'no' = 35B said yes but the object/action is missing.
# 12/13 #1676 (owner-approved token saving): Claude looks at every 35B failure and 1 in 5 of the passes.
REVIEW = {
    'ltxfix': {'ok': {'merci', 'trousse', 'canapé', 'coup'},  # gift handed over / pencils out / lies down / hammer swing
               'no': {'porter', 'père', 'pierre', 'fourchette', 'mort'}},  # box blurred, hamsters merge, fork/flower missing
    'ltxfix2': {'ok': {'argent', 'montre', 'livrer', 'placer', 'porter', 'mort'}, 'no': {'non'}},
    'ltxrest': {'ok': {'singe', 'cochon', 'laisse', 'pantalon', 'valise', 'voiture', 'bois', 'poster', 'banque',
                       'couple', 'perdre', 'attendre', 'charger', 'construction', 'rapide', 'tomber', 'secret', 'fêter'},
                'no': {'carte', 'rêver', 'pied'}},  # rêver: yellow blob covers it; pied: body blurs
    # 12/15 #1679 paw redo (119 words with human-like hands; 22 skipped in scenespaw_fix119.SKIP). 35B passed 29.
    # Its q6 「真的在做動作」 failed 63 of 68: places/clothes/adjectives show the hamster in the scene without a big action.
    # Claude looked at 6 frames of all 68 failures + 6 of the passes: 'ok' = no human hands, scene fits the word, no morphing.
    'ltxpaw_paw': {'ok': {'appeler', 'journal', 'radio', 'parc', 'fête', 'écrire', 'français', 'petit', 'place', 'ville',
                          'seul', 'passer', 'fils', 'huit', 'ouvrir', 'livre', 'jeune', 'nuit', 'film', 'matin', 'rue',
                          'musique', 'casserole', 'lampe', 'derrière', 'peur', 'crayon', 'singe', 'presser', 'valise',
                          'bois', 'lit', 'gaz', 'hôtel', 'prison', 'théâtre', 'enquête', 'travailler', 'fêter',
                          'chanson', 'sport', 'argent'},
                   'no': set()},  # the 26 others keep their old clip (reasons in out2/ltxpaw_paw/keep_old.json)
}


def pick():
    res, no_anim = {}, set()
    for s in SETS:
        fj = OUT / s / 'finals.json'
        if not fj.exists():
            continue
        for w, v in json.loads(fj.read_text(encoding='utf-8')).items():
            webp = OUT / s / 'final' / f'{w}.webp'
            if v.get('no_anim'):
                no_anim.add(w)
                continue
            rv = REVIEW.get(s, {})
            if w in rv.get('no', ()):
                continue
            if v.get('passed'):
                why = '35b'
            elif w in rv.get('ok', ()):
                why = 'claude'
            elif v.get('claude_pass') or (w in CLAUDE_OK and s not in ('ltxfix', 'ltxpaw_paw')):
                why = 'claude'
            else:
                continue
            if s == 'ltx200' and w in CLAUDE_NO:  # only their ltx200 clips were rejected
                continue
            if webp.exists():
                res[w] = {'webp': str(webp), 'set': s, 'why': why}
    for w in no_anim:
        res.pop(w, None)
    return res


if __name__ == '__main__':
    r = pick()
    (OUT / 'anim_pick.json').write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding='utf-8')
    from collections import Counter
    print(len(r), 'words with an animation', dict(Counter(v['set'] for v in r.values())), dict(Counter(v['why'] for v in r.values())))
    sys.exit(0)
