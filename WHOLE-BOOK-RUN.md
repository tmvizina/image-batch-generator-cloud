# Whole-Book Run — prepare locally, mass-generate in one pod session

This is the **production** companion to [`README.md`](README.md). The README explains
the per-chapter path; this explains how to **prep the entire book on your laptop
(no GPU)** so that a single RunPod session renders every scene in the book.

Two scripts added for this:

| Script | Where it runs | What it does |
|---|---|---|
| [`preflight.py`](preflight.py) | **Local, no GPU** | Validates every chapter the way the pod will — parses each `image-prompts.cinema.md`, checks every referenced seed folder exists and has images, flags thin identities. Gates the pod run. |
| [`run_book.py`](run_book.py) | **On the pod** (or `--plan`/`--dry-run` locally) | Wraps `generate.py` over **every** chapter in reading order. Resumes (skips finished chapters), continues past errors, prints a summary. |

---

## The mental model — three layers

```
IDENTITY        seed images/<Character>/        IP-Adapter averages the folder
  (who)         (canonical seed + turnarounds)  → the face/body stays consistent
                          │
INTENT          image-prompts.cinema.md         the cinematographer skill: per shot,
  (what/where)  (Positive / Negative /          a Positive+Negative, the IP-Adapter
                 IP-Adapter refs / camera)      refs that MAP each character to a
                          │                      folder + weight + region
PIXELS          generate.py  →  ComfyUI         the ONLY step that needs a GPU.
  (render)      run_book.py over all chapters    Everything above is prepared locally.
```

**Everything except the pixels is local.** Writing prompts, curating seed images,
mapping characters into shots, and validating the whole book all happen on your
Mac. The pod is pure execution — which is exactly the goal.

> **Where you are right now** (run `preflight.py` for the live numbers): ~45
> chapters already have `image-prompts.cinema.md`; the six character seed folders
> exist but hold only the **single canonical seed** each. So the big remaining
> local task is **seeds** (§1), then **validate** (§3), then **one pod run** (§4).

---

## 1. Seeds — create the per-character reference folders

IP-Adapter takes its identity from **every image in `seed images/<Character>/`** and
averages them. One seed works; **3–6 on-model angles work much better** (tighter
face, fewer drift artifacts across 200+ scenes). You already have the *prompts* to
make them — they live in
`Generated Images/seed images/_seed-prompts/_turnarounds/<Character>.md` and are
written in the same shot format `generate.py` reads.

**This is the one step that needs the GPU but also needs your eye** (you curate
which angles are on-model), so do it as a short **first** pod session, before the
big scene run.

```bash
# on the pod, ComfyUI up — generate a 6-angle turnaround per character.
# Output PNGs land next to each turnaround .md.
for c in Gilbert Charlie Aaric Dossi Oolong Skwerker; do
  python image-generation/generate.py \
    --chapter "Generated Images/seed images/_seed-prompts/_turnarounds/$c.md" \
    --comfy-url http://127.0.0.1:8188 \
    --checkpoint juggernautXL_v9.safetensors --batch 2
done
```

Then **curate locally** (this is the important part):

1. Look at the candidates in each `_turnarounds/` output.
2. Copy the **3–6 best, on-model** ones into `Generated Images/seed images/<Character>/`.
3. Keep front + ¾ + profile + a couple of expressions; **head-and-shoulders plus
   one full-body** is the ideal spread.
4. **Honor the author corrections** (Oolong darker, Dossi grayer, Skwerker
   pale→iron-green). A bad/off-model reference *poisons the average* — delete it,
   don't keep it "just in case."
5. **Skwerker grows in stages, and the scene prompts reference a separate seed
   folder per stage** — this is the current gating blocker. `preflight.py` lists
   the exact set it expects (right now: `Skwerker-pre-skyreach/`,
   `-post-skyreach/`, `-post-tomb/`, `-transformed/`, `-aftermath/`, and
   `-ironbgreen/` for Book 2). Generate each stage from
   `_seed-prompts/Skwerker-growth-ladder.md`, curate the on-model results into the
   matching `seed images/Skwerker-<stage>/` folder, and **keep the stages
   separate** — no dragon-tells / human-size before the Ch-39 transformation. The
   base `Skwerker/` folder is his smallest Book 1 form. Create these stage folders
   before the mass run, then re-run `preflight.py` until it says READY.

Identity comes from the seed; the turnaround text only sets the **angle**. If a
character drifts, add more good angles rather than fighting it in the scene prompt.

> Want to skip turnarounds for a first pass? You can — the single canonical seed
> still generates. Just expect slightly looser faces; add angles later and
> re-run affected chapters (`run_book.py` resume will only redo what you delete).

---

## 2. Prompts & mapping — how characters get into each shot

The `image-prompt-cinematographer` skill already writes this per chapter. The
**mapping** you asked about *is* the `**IP-Adapter references:**` block in each
shot — for example (real, from Ch 15):

```
**IP-Adapter references:**
- Gilbert → `seed images/Gilbert/` · weight 0.55 · face+body · region foreground-left — chain shirt, agape.
- Charlie → `seed images/Charlie/` · weight 0.5  · face      · region center — quiet, half-knowing the city.
- Dossi   → `seed images/Dossi/`   · weight 0.45 · face      · region foreground-right — dry, reading the gates.
```

`generate.py` parses each line into: **folder** (which seed set), **weight** (how
hard IP-Adapter pulls toward that identity, 0.4–0.85), **face vs face+body**, and
**region** (turned into a rectangular attention mask so two characters in one
frame keep their own faces — see `REGIONS` in `generate.py`). Multiple characters
become **chained `IPAdapterAdvanced` nodes**, each masked to its region; name the
**lead** (whose face matters most) and let the rest sit at lower weight.

To write or fill gaps, run the skill on a chapter:

```
/image-prompt-cinematographer Book 1 Ch 6 — 6 photoreal shots of The Battle for Greenest.
```

It writes `Generated Images/Book 1/Chapter 06 - …/image-prompts.cinema.md`.
`preflight.py` tells you which chapters still lack one.

**Mapping rules of thumb** (the skill follows these; good to know when hand-tuning):
- Solo hero shot → one ref, `region full`, weight ~0.7–0.8.
- Crowd/party shot → each character their own `region`, weights 0.4–0.55, lead a
  touch higher. Lower weights let the scene breathe; too-high weights on everyone
  fight each other.
- `face` for distant/partial figures, `face+body` when the whole figure is in frame.

---

## 3. Prepare & validate everything locally (no GPU)

This is the heart of "prepare locally." Both commands run on your Mac.

```bash
cd /Users/tmvizina/RiderProjects/RoadBeneathDragonsWings

# A) Coverage + integrity check across the whole book.
#    Lists every character, how many seed images back it, and any BLOCKER
#    (missing/empty seed folder, unparseable cinema.md). Exit != 0 if not ready.
python image-generation/preflight.py --list

# B) Build every shot's ComfyUI graph without a GPU — proves the prompts parse and
#    the graph wiring is valid for the entire book before you pay for a pod.
python image-generation/run_book.py --dry-run        # uses generate.py --dry-run
#    (writes api_shotNN.json next to each chapter; delete them after if you like)

# C) See the exact ordered run plan + what resume will skip.
python image-generation/run_book.py --plan
```

Fix every **BLOCKER** before renting a pod:
- *seed folder MISSING/EMPTY* → add at least the canonical seed (§1).
- *cinema.md failed to parse / no shots* → re-run the cinematographer for it.
- *thin (add turnaround angles)* is a **warning**, not a blocker — fine for a
  first pass.

When `preflight.py` prints **READY**, the pod session is pure execution.

---

## 4. The one pod run

### 4a. Stand up ComfyUI (native, no Docker — same style as `cloud_gpu_audit`)

```bash
# on a 24 GB pod (RTX 4090 / A40)
git clone https://github.com/comfyanonymous/ComfyUI && cd ComfyUI
pip install --break-system-packages -r requirements.txt
cd custom_nodes && git clone https://github.com/cubiq/ComfyUI_IPAdapter_plus && cd ..
python main.py --listen 0.0.0.0 --port 8188
```

Models (into `ComfyUI/models/…`, see README table for the full list):
- photoreal SDXL checkpoint → `models/checkpoints/` (e.g. `juggernautXL_v9.safetensors`)
- `ip-adapter-plus_sdxl_vit-h.safetensors` → `models/ipadapter/`
- `CLIP-ViT-H-14-laion2B-s32B-b79K.safetensors` → `models/clip_vision/`

### 4b. Get the repo onto the pod

You only need the prompts + seed images + the scripts (not the manuscript):

```bash
# from your Mac — push the prepared pieces (rsync style from the RunPod memory)
rsync -avz --include='*/' \
  --include='image-generation/***' \
  --include='Generated Images/***' \
  --exclude='*' \
  "/Users/tmvizina/RiderProjects/RoadBeneathDragonsWings/" \
  runpod:/workspace/RoadBeneathDragonsWings/
pip install --break-system-packages requests pillow   # generate.py deps
```

### 4c. Render the whole book

```bash
# on the pod
cd /workspace/RoadBeneathDragonsWings
python image-generation/run_book.py \
    --comfy-url http://127.0.0.1:8188 \
    --checkpoint juggernautXL_v9.safetensors \
    --steps 30 --cfg 5.0 --batch 1
```

It walks Book 1 → Book 2 → Prequel in chapter order, **skips** any chapter whose
`shotNN.png` already exist (so you can stop/restart the pod freely), and prints a
pass/fail summary. Outputs land as `shot01.png …` next to each chapter's
`image-prompts.cinema.md`.

### 4d. Pull results back

```bash
# from your Mac
rsync -avz --include='*/' --include='shot*.png' --exclude='*' \
  runpod:/workspace/RoadBeneathDragonsWings/"Generated Images/" \
  "/Users/tmvizina/RiderProjects/RoadBeneathDragonsWings/Generated Images/"
```

---

## Cost / time math

Roughly **`total_shots × seconds_per_shot`** of GPU time (preflight prints
`total_shots`). On a 4090, SDXL + a few IP-Adapter refs at 30 steps is ~8–20 s/shot
plus reference upload — call it ~15–25 s. ~45 chapters × ~6 shots ≈ **270 shots ≈
1.5–2 GPU-hours**, plus the seed turnaround session (~36 images). `--batch 2` for
variations roughly doubles it. Resume means a dropped connection costs nothing.

## Verify

- `preflight.py` after pulling back: every chapter should show `have == want`.
- Spot-check the **hero shot** of a few chapters for identity drift; if a
  character is off, add turnaround angles to their seed folder and re-run just
  that chapter (delete its `shotNN.png` first, or `--force`).

---

## Where Z-Image / FLUX fits (separate track, not this run)

This pipeline is **SDXL + IP-Adapter** — proven, and its character consistency is
the folder-of-seeds mechanism above. The Z-Image / FLUX models you were exploring
are a **higher-fidelity but different** track: they don't use SDXL IP-Adapter, so
character consistency needs different tooling (FLUX Redux/PuLID, or Z-Image's own).
For a *whole-book* run where identity must hold across hundreds of frames, this
SDXL+IP-Adapter path is the reliable one. If you later want to move the pipeline to
Z-Image, that's a real project (new consistency layer + a `generate.py` backend) —
worth doing as its own effort, not folded into the first mass run.

---

## Quick reference

```bash
# LOCAL (no GPU)
python image-generation/preflight.py --list      # is the whole book ready?
python image-generation/run_book.py --plan       # ordered plan + resume preview
python image-generation/run_book.py --dry-run    # build every graph, no pixels

# POD (GPU)
# 1) seeds first:
for c in Gilbert Charlie Aaric Dossi Oolong Skwerker; do \
  python image-generation/generate.py --chapter "Generated Images/seed images/_seed-prompts/_turnarounds/$c.md" \
  --comfy-url http://127.0.0.1:8188 --checkpoint juggernautXL_v9.safetensors --batch 2; done
#    → curate winners into seed images/<Character>/
# 2) then the whole book:
python image-generation/run_book.py --comfy-url http://127.0.0.1:8188 \
  --checkpoint juggernautXL_v9.safetensors --steps 30 --cfg 5.0
```
