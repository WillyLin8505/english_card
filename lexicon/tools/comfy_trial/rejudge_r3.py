"""#1688 (Card Manager 12/16): judge every round-3 clip again with today's Q8 (owner 「仓鼠可以拿东西，只是手指不要张开」),
no redrawing. Reads out2/ltxpaw3_paw_chibi/clip, writes out2/ltxpaw3_paw_chibi_rj1216/clipjudge35(.json|_detail.json);
the round-3 folder itself is not touched. One 35B session of its own (judge.with_judge), 4B restored after.
    python rejudge_r3.py
"""
import sys, time
sys.argv = ['ltx100.py', 'judge', '--set', 'paw3', '--paw', '--hidepaws']  # same scenes / checks as round 3
import ltx100 as L  # noqa: E402

src = L.D  # out2/ltxpaw3_paw_chibi
d = L.p.OUT / 'ltxpaw3_paw_chibi_rj1216'
d.mkdir(exist_ok=True)
L.D, L.CLIP = d, src / 'clip'
t0 = time.time()
res = L.judge_clips()
print('round 3 rejudged', len(res), 'clips in', round(time.time() - t0), 's;', sum(res.values()), 'pass')
