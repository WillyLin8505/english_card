# Card Manager handoff (2026-12-23 afternoon)

Written by the previous Manager session so a new, short session can take over (owner approved: the old one re-read
~360 k tokens of history every turn). Read this, `AGENTS.md`, and your memory index; nothing else is needed to start.

## Who you are
"Claude · Manager" / Card Manager, PM for english_card. Reply to the owner in Traditional Chinese (Taiwan wording, plain
language). The owner works over Remote Control: end every tool turn with wrap_up and a full closing message that restates
any question with its choices. Log owner requests with `python lexicon/tools/task.py start|progress|waiting|done ... --agent "Claude · Manager"`
(never `--issues`). Side sessions send questions/results to you; only you ask the owner; you decide technical questions.
Every owner decision/action also goes on the 主人待辦 artifact (db `todos/<id>`, slug `71371f65-339d-47fc-8f65-701271916673`;
fields: added, by, category, done, priority, title, time, where, why, steps[]). db merge replaces arrays whole.

## Hard rules
- Never read/print `tagger/.api_key`, `*.local.json`, `lexicon/.env`. No passwords, no AnkiWeb credentials.
- Only Manager imports into Anki, with `python lexicon/tools/deck/import_batch.py <delivery folder>...` (backs up, closes
  Anki politely, imports, reopens, rebuilds the dashboard). Finished, checked batches import without asking; report after.
- No commit/push unless the owner says. Other agents' auto-sync commits the worktree; verify edits with grep.
- GPU ≤ 80 %, ≥ 1.5 GB VRAM free; Qwen is paused (don't unpause). App work is on hold (Anki only). Downloads need consent.
- Windows shell: commands over ~1 KB fail; write a script file and run it with `PYTHONIOENCODING=utf-8`.
- Every mistake fixed is also written into the flow (flow page `flows/word-pipeline` on the same artifact, mascot_playbook.md, word_check).

## State of the deck
Anki deck 5法文: 2000 words × 3 cards (English → French, Spelling, Listening) = 6000 cards. word_check: text fields 100 %,
anim 25.3 %. 12 words still have a Piper second recording (no human recording exists). Dashboard artifact 「法文牌組進度」
slug `9d504100-696d-4d20-9095-324aebda6cbc` (publish_files `lexicon/exports/word_check_dashboard.html`; get the live version
with get_artifact first).

## Open cards
- **#1699 animation composition** (owner 12/23: hamster always upright in the centre). Owner chose "改寫分鏡再跑": varied
  framing, but only actions the video model does well (run, jump, climb, roll, push, walk towards, turn away, peek).
  Video session `local_b25bde37-6fd4-4b72-aef8-6d89bd315304` is running batch 1201 (34 words, v2 flow, stills first).
  Gate: after 1201 is delivered, import it, send the owner the review sheets, and continue to 1351 / 1501+ only if ≥ 70 %
  usable; below that, stop and find out why. Comparison sheets so far: `lexicon/exports/anim_review/`.
- **#1702 optimisations 4/5/7/8/9** (owner 12/23): (4) this handoff; (5) find-house timing, see below; (7) 49 vs 73 frames
  test, (8) two stills pick one on batch 1351, (9) the video session judges its own sheets and Manager spot-checks at
  delivery (over 10 % wrong → Manager judges again). The video session reports only on delivery / blocked / test verdicts.
- **#1701 pipeline**: `lexicon/tools/deck/pipeline.py` = one stateless command (text via `new_words/run.py` by default →
  storyboards → animation → import → dashboard; state in `batch_state.json`; stops with exit codes where AI or a person is
  needed; `--stop-before import` default). 20 tests pass; never run for real past the dry run. Verification B (tokens for a
  whole batch in one fresh session, target < 3 M per 150 words) waits for the next batch of new words. Owner rejected the
  offline text build (89.2 % vs 95 %): new words keep fetching Wiktionnaire pages, etymology = French + AI English.
  `--text-source offline` stays as an option. Details: `lexicon/docs/flow_first_principles_1223.md` (sections 6–7),
  `lexicon/docs/offline_build_verify_A_1223.md`.
- **#1693** 1000 new words: text done and imported; close it when the animations are in.
- **#1700** first-principles review: delivered; P4 (learning side) is undecided.

## Waiting on the owner
1. Learning side (the real bottleneck: 5,826 of 5,850 French cards never seen; ~101 cards started in 90 days): AnkiWeb
   login (owner must do it; no sync since 11/18), open only one card type for new words first, a daily new-card number.
2. Words whose animation fails twice: static image instead, or nothing (asked, not answered).
3. Push when the owner says.

## Token facts (measured 12/22 18:00 → 12/23 13:00, Taipei)
english_card ≈ 215 M tokens, find-house ≈ 778 M in the same window (its subagents carry ~970 k-token contexts; it ran
03:00–07:00 right after the 5-hour reset, which is why the 2 am batch had no quota). 97 % of english_card's use is long
sessions re-reading their history. Keep sessions short; state lives in files; ask side sessions for fewer, denser reports.
Audit scripts: scratchpad of the old session (`tok_audit.py`, `fh_hours.py`, `learn_audit.py`) — re-create if gone.

## Side sessions
- video-gif `local_b25bde37-6fd4-4b72-aef8-6d89bd315304` — working (batch 1201).
- translation `local_c0dc0c32-509d-44f3-8d7e-3f901b98bfd1` — finished, idle; context is long, prefer a fresh agent.
