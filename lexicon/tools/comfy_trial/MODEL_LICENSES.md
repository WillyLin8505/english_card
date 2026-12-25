# ComfyUI models used for deck GIFs: licences (card #1647, checked 2026-12-09)

Rule (lexicon/docs/research/deck_licensing.md §3): a model may draw pictures for the paid deck only if its licence
lets us sell what it generates. Checked from the Hugging Face model API / model card and the Civitai model API on
2026-12-09. Re-check when a model file changes (compare the sha256 below).

## 2026-12-25 update: what the deck really uses now

Since 12/15 every hamster animation in the owner's deck (462 approved + 73 marked 未過審) is made by `ltx100.py`:
**DreamShaper XL Lightning SFW** draws the still (OpenRAIL++-M, row below) and **LTX-Video 2B 0.9.8 distilled** animates it.
So LTX-Video **is** in the deck now (the table further down still says "not used in the deck"; that was true on 12/09).
- LTXV Open Weights License as read on 2026-12-09: commercial use allowed while yearly revenue is under US$10 M; AI generation
  must be disclosed. We are far below the cap; every animation carries the "AI" badge on the card, and the Patreon copy
  (`lexicon/docs/promo/patreon_copy_en.md`) and credits say the animations are AI-generated.
- Not re-read on 12/25 (the licence page was not opened again). Re-check the licence text before the first paid release.
- DreamShaper 8 + AnimateDiff-Lightning (the 12/09 "decision" below) are no longer used for new animations.

## Models in the deck flow (`pipeline.py keys` → `pipeline.py anim` → `deck_gif.py`)

| Model (local file, `D:\ComfyUI\ComfyUI_windows_portable\ComfyUI\models\`) | Step | Licence | Sell outputs? |
|---|---|---|---|
| DreamShaper XL Lightning SFW — `checkpoints/DreamShaperXL_Lightning-SFW.safetensors` (6,939,220,250 B, sha256 `832e7bb2302c3cd6…`) | still frame | CreativeML **OpenRAIL++-M** (HF `Lykon/dreamshaper-xl-lightning`, `license: openrail++`); Civitai #112902: `allowCommercialUse: Image, RentCivit, Rent`, `allowNoCredit: true` | ✅ yes |
| DreamShaper 8 — `checkpoints/DreamShaper_8_pruned.safetensors` (2,132,625,894 B, sha256 `879db523c30d3b90…`) | animation base (SD 1.5) | CreativeML **OpenRAIL-M** (HF `Lykon/dreamshaper-8`, `license: creativeml-openrail-m`); Civitai #4384: `allowCommercialUse: Image, RentCivit, Rent` ("sell images they generate" allowed), `allowNoCredit: true` | ✅ yes |
| AnimateDiff-Lightning **4-step** — `animatediff_models/animatediff_lightning_4step_comfyui.safetensors` (908,929,664 B, sha256 `aeb66ae8ff4a868d…`) | motion module | CreativeML **OpenRAIL-M** (HF `ByteDance/AnimateDiff-Lightning`); distilled from AnimateDiff v2 (`guoyww/animatediff`, Apache 2.0). Model card: "Our 1-step model is only provided for research purposes" — we use 4-step | ✅ yes (never switch to the 1-step file) |

What OpenRAIL-M / OpenRAIL++-M say about outputs (§6 "The Output You Generate"): the licensor claims no rights in
the output; we are accountable for it, and it must not be used for the Attachment A uses (breaking laws, harming
minors, disinformation, harassment, discrimination, medical advice, etc.). Cartoon hamster word pictures are fine.
No revenue cap, no credit required; we still name the models in `credits.html` (deck_gif.py writes them into
`out2/deck/manifest.json`, key `models`).

**Decision: keep DreamShaper 8 + AnimateDiff-Lightning 4-step.** No switch to DreamShaper XL + Wan 2.2 is needed
(subscription_setup.md §4 card B asked for the switch only if the check failed).

## Models tried but not in the deck flow

| Model | Used in | Licence | Sell outputs? |
|---|---|---|---|
| Wan 2.2 TI2V 5B — `diffusion_models/wan2.2_ti2v_5B_fp16.safetensors` (9,999,658,848 B, sha256 `456f901338bd9ead…`), VAE `vae/wan2.2_vae.safetensors` | `video_test.py` trials | **Apache 2.0** (HF `Wan-AI/Wan2.2-TI2V-5B`): "We claim no rights over the your generated contents"; must not share content that breaks laws, harms people, spreads misinformation | ✅ yes (fallback if the above ever changes) |
| LTX-Video 2B 0.9.8 distilled fp8 — `checkpoints/ltxv-2b-0.9.8-distilled-fp8.safetensors` (sha256 `d6d8fa8ed3a98346…`) | `ltx100.py`, `video_test.py` trials | LTXV Open Weights License: commercial use only under US$10 M yearly revenue; disclose AI generation | 🔶 yes for us now; not used in the deck |

## Links
- https://huggingface.co/Lykon/dreamshaper-xl-lightning · https://civitai.com/models/112902
- https://huggingface.co/Lykon/dreamshaper-8 · https://civitai.com/models/4384
- https://huggingface.co/ByteDance/AnimateDiff-Lightning · https://huggingface.co/guoyww/animatediff
- https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B
- https://huggingface.co/spaces/CompVis/stable-diffusion-license (CreativeML OpenRAIL-M text)
