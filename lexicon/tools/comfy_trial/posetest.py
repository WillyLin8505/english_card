"""12/7: SDXL drew a front-facing standing mascot whatever the action. Test: action first, side view, short hero text."""
import pipeline as p
p.HERO = 'cute cartoon golden hamster with white belly and pink cheeks, '
p.STYLE = 'side view, dynamic action pose, full body, cute cartoon illustration, clean outlines, simple background, '
p.NEG = 'front view, standing still, looking at viewer, mascot pose, ' + p.NEG
A = {
    'boire~p': ('', 'drinking: a hamster tilting its head back and drinking from a glass held to its mouth with both paws, water going into its mouth, in a kitchen'),
    'courir~p': ('', 'running: a hamster sprinting to the right, legs stretched far apart mid-stride, body leaning forward, ears flying back, motion lines, on a street'),
}
for k, (ex, sc) in A.items():
    p.SCENES[k], p.EXAGG[k] = sc, ex
p.keys(list(A), seeds=(5, 6, 7, 8))
