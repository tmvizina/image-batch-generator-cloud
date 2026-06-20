# Autonomous Refinement Loop

`refine_loop.py` + `judge.py` add a third move to this repo. The base pipeline
**renders** (best-of-N) and you **curate**; this **refines** — it takes an
already-good frame and makes it *strictly better, repeatedly, without ever going
backwards*, with Claude as the eye and no human in the picking step.

> TL;DR: a monotonic **champion/challenger** hill-climb. Each generation renders
> image-to-image challengers off the current champion, has Claude score them on a
> fixed rubric, and **promotes a challenger only if it beats the champion AND
> doesn't regress identity / anatomy / prompt-adherence.** Quality is
> non-decreasing by construction.

---

## Why this is "improve only / prevent regression" and not just "re-roll"

Two design choices, together, make regression structurally impossible:

1. **Image-to-image off the champion, not a fresh text2img.** Each challenger is
   the champion VAE-encoded to latent and denoised *partway* (default 0.40; the
   judge tunes it 0.15–0.70 per pass). Low/moderate denoise preserves the
   composition, pose, and identity that already work and only reworks detail.
   The loop refines a frame; it never throws a good one away to gamble on a blank
   canvas.

2. **A strict ratchet gate** (`refine_loop.gate`). The best challenger replaces
   the champion **only if both** hold:
   - its weighted rubric total beats the champion's by `--margin` (default 0.5), **and**
   - it does not drop on any **locked** dimension beyond `--tolerance` (default 0).
     Locked by default: `identity_fidelity, anatomy_hands_faces, prompt_adherence`.

   A prettier frame with the wrong face or melted hands has a *higher* raw score
   on some axes but is rejected — that is a regression, not an improvement. The
   champion's score is therefore non-decreasing across generations, so the output
   can only get better or stay put. Verified: a challenger scoring +8 overall is
   rejected if identity drops from 6→4.

The loop stops when the score reaches `--target`, plateaus for `--plateau`
generations, or hits `--max-generations`.

```
champion ──score──▶ critique + edit_instructions + suggested_denoise
   ▲                         │
   │                  img2img × N challengers  (denoise<1, edits appended, identity locked)
   │                         │
   └──promote if gate──── score each ──── pick best ──── GATE (beat + no locked regression)
        passes                                              │ fails → champion stands
```

Every generation, every challenger score, and every gate decision is written to
`<chapter>/_refine/shotNN/refine.json`; the refined frame lands as
`<chapter>/shotNN_refined.png` (add `--overwrite` to replace the original).

---

## The judge (`judge.py`)

For one image the judge returns per-dimension scores (0–10), a critique, and —
crucially — `edit_instructions` that are appended verbatim to the next img2img
prompt, plus a `suggested_denoise` and `suggested_tools`. The rubric
(`DIMENSIONS` / `WEIGHTS` / `LOCKED_DEFAULT`) is the single source of truth shared
by the judge and the gate. Three backends:

| `--judge`   | What it is | Autonomous? | Needs |
|---|---|---|---|
| `claude` (default) | Claude vision (`claude-opus-4-8`) inspects the render **and the character seed images**, returns structured JSON scores + actionable edits | **Yes** | `ANTHROPIC_API_KEY`, `anthropic` package, outbound HTTPS to api.anthropic.com from the pod |
| `manifest` | Writes `judge_request_*.json`; the `zimage-render-curator` skill or a person fills `judge_response_*.json` | No (human/skill in loop) | nothing |
| `heuristic` | Deterministic PIL metrics (exposure/contrast/sharpness); can't see identity or semantics | No (plumbing/tests only) | `pillow` |

The `claude` backend is what makes the loop unattended: it is given the shot's
textual intent, the candidate, and one seed thumbnail per character (reusing the
same `seed images/<Char>/` folders the renderer uses), so identity scoring is
grounded in the canonical reference, not a guess.

---

## Usage

```bash
# dry run — build + dump one img2img graph per shot, render/judge nothing (no GPU)
python refine_loop.py --chapter "Book 1/Chapter 15 - The City of Splendors" \
    --model sdxl --dry-run

# refine one shot autonomously (4 challengers/gen, up to 3 generations)
python refine_loop.py --chapter "Book 1/Chapter 15 - The City of Splendors" \
    --model sdxl --only 8 --comfy-url http://127.0.0.1:8188 \
    --challengers 4 --max-generations 3 --judge claude

# whole chapter, Z-Image, overwrite the A picks in place once improved
python refine_loop.py --chapter "Book 1/Chapter 15 - The City of Splendors" \
    --model zimage --comfy-url http://127.0.0.1:8188 --overwrite

# whole BOOK: render then refine each chapter in one pod session
python run_book.py --model sdxl --comfy-url http://127.0.0.1:8188 \
    --refine --refine-challengers 4 --refine-generations 3
```

**Champion source.** Resolved in this order:
1. `--champion PATH` — explicit.
2. The assigned/final render — `shotNN.png` (SDXL) or `shotNN_A.png` (Z-Image).
3. The **raw best-of-N candidates, before assignment** (`_candidates/shotNN/cand_*.png`):
   the judge scores every candidate and the highest-scoring one becomes the
   champion — so the Z-Image loop can run *before* `zimage_curate.py assign`,
   picking the best raw candidate itself and refining it. `--candidate N` forces
   a specific one (and skips the scoring pass).

`--from-candidates` controls step 3: `auto` (default — candidates only when no
assigned render exists), `always` (even if an A pick exists), `never` (require the
assigned render). With `--overwrite` on Z-Image the refined best-candidate is
written to `shotNN_A.png`, so "select best → refine → assign" happens in one pass.
Shots with neither an assigned render nor candidates are skipped, not failed.

Key knobs: `--margin`, `--tolerance`, `--locked`, `--target`, `--plateau`,
`--denoise`. Defaults are tuned to be conservative (high bar to promote, zero
tolerance on locked dimensions) — loosen `--margin`/`--tolerance` for faster,
more aggressive climbs; tighten for archival-grade caution.

---

## Image-to-image tooling to add (beyond the base checkpoint)

The loop works today with just the base checkpoint's img2img + (for SDXL)
IP-Adapter. But "refine without regression" gets dramatically stronger with
*targeted, structure-preserving* edit tools the current repo does **not** install.
The judge already emits `suggested_tools` hints for each of these; install the
nodes/models below and they become the actual fix mechanisms. All are ComfyUI
custom nodes installed the same native way as `ComfyUI_IPAdapter_plus`
(`git clone` into `custom_nodes/`, download weights into `models/`).

### 1. ControlNet — Tile (highest value)
- **What:** `ControlNet` + the **Tile** model (SDXL: `controlnet-tile-sdxl`; the
  Tile/Blur ControlNets). Conditions the img2img on the champion's own structure.
- **Why it matters here:** lets you raise denoise to add real detail while the
  Tile ControlNet *pins* layout/identity — exactly the "improve detail without
  drifting" the gate wants. This is the single best anti-regression upscale/refine
  tool. Also the backbone of "Ultimate SD Upscale" tiled refinement.
- **Nodes:** `comfyui_controlnet_aux` (preprocessors) + `ControlNetLoader` /
  `ControlNetApplyAdvanced` (core). `judge` hint: `controlnet_tile`.

### 2. Face/region detailers — ADetailer / Impact-Pack FaceDetailer
- **What:** **ComfyUI-Impact-Pack** (`FaceDetailer`, `DetailerForEach`,
  `UltralyticsDetectorProvider` with `bbox/face_yolov8` + `SAM`).
- **Why:** auto-detects faces/hands, inpaints just those regions at higher
  resolution, and composites back. This is the precise fix for the two most
  common locked-dimension failures — `anatomy_hands_faces` and `identity_fidelity`
  — without touching the rest of a frame that already passed. `judge` hint:
  `facedetailer` / `inpaint_hands`.

### 3. Stronger identity locks — InstantID / PuLID
- **What:** **ComfyUI_InstantID** (SDXL) and **PuLID** (`cubiq/PuLID_ComfyUI`;
  PuLID-FLUX for the FLUX/Z-Image track). Face-embedding identity injection that
  is tighter than IP-Adapter for *faces specifically*.
- **Why:** when `identity_fidelity` is the limiting locked dimension, IP-Adapter
  averaging can plateau. InstantID/PuLID drive identity from a face embedding and
  hold likeness far better across refinement passes. `judge` hint:
  `ip_adapter_boost`. (Note from WHOLE-BOOK-RUN.md: Z-Image consistency wants
  PuLID/Redux rather than SDXL IP-Adapter — this is where it lands.)

### 4. Region-targeted edits — Differential Diffusion + inpainting
- **What:** **Differential Diffusion** (soft-mask denoise, core in recent ComfyUI)
  and a proper inpaint model/`InpaintModelConditioning` (SDXL inpaint, or
  Fooocus/BrushNet inpaint nodes).
- **Why:** apply the judge's fix to *only* the weak region with a feathered mask
  (fix the hand, leave the face), so a passing area literally cannot regress —
  it isn't re-diffused. The cleanest possible "improve only" primitive.

### 5. Detail/upscale finishers — Real-ESRGAN / 4x-UltraSharp + tiled refine
- **What:** `4x-UltraSharp.pth` (already referenced by `zimage_curate.py upscale`)
  and **Real-ESRGAN** models in `models/upscale_models/`, optionally driven by
  **Ultimate SD Upscale** (tiled low-denoise refine, pairs with ControlNet Tile).
- **Why:** the final, lowest-risk pass — adds texture/resolution at very low
  denoise. `judge` hint: `upscale_refine`. (Upscale graph already exists in
  `zimage_curate.build_upscale_graph`; the refine loop can hand its champion to it.)

### 6. Objective second-opinion scorer — aesthetic / CLIP
- **What:** an **aesthetic predictor** (LAION aesthetic / ImageReward) and/or
  CLIP image-text similarity, as ComfyUI scoring nodes or a small local model.
- **Why:** a cheap, deterministic co-judge. Blend it with (or gate behind) the
  Claude score to cut API cost and add a tie-breaker that never hallucinates.
  Slots in as a fourth `--judge` backend.

### Suggested install priority
`ControlNet Tile` → `Impact-Pack FaceDetailer` → `InstantID`/`PuLID` →
`Differential Diffusion`/inpaint → `Real-ESRGAN`/Ultimate SD Upscale →
aesthetic scorer. The first two cover ~80% of the regressions the gate catches;
the rest are sharper instruments for the last mile.

> These are recommendations, not yet wired into the graph builders. `judge.py`
> already emits the matching `suggested_tools` tags, so wiring each one is a
> localized change to `build_*_img2img` (branch on the tag) rather than a rewrite.
