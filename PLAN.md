# PLAN — Cloud Image Batch Generator repo

> Build guide for the worker. READ-ONLY access to the POC; never modify it.
> This repo is the RENTED-POD batch generator ONLY. Local rendering lives in the two
> local image repos (SDXL/Mac, Z-Image/PC); do NOT duplicate their interactive flows.

## Constants
- **POC root:** `/Users/tmvizina/RiderProjects/RoadBeneathDragonsWings`
- **This repo root:** `/Users/tmvizina/RiderProjects/Cleaner Split Purpose Repos/cloud-image-batch-generator`

## Purpose / Inputs / Outputs
- **Purpose:** Run the EXPENSIVE batch image flow on a rented pod, over ALL N prompts
  from ALL chapters: 10-pass render → pick 2 best → upscale → A/B.
- **Inputs:** PREPPED prompts (`image-prompts.*.md`) + seed images, pushed to the pod.
- **Outputs:** generated images pulled back, via TWO distinct pull flows:
  - (a) pull ONLY the final A and B images,
  - (b) pull ALL generated images (when the user wants everything).

## What to mine from the POC
Batch/run logic (copy from `<POC>/image-generation/`):
- `run_book.py`  ← whole-book wrapper (orders all chapters, resumes, continues-on-error)
- `WHOLE-BOOK-RUN.md`  ← the whole-book run playbook (adapt for the pod)
- `zimage_curate.py`  ← the best-of-N → 2-best → upscale → A/B flow to adapt for batch
- `preflight.py`
> You are ADAPTING these for a rented pod + batch-over-all-chapters. Keep the
> 10-pass/2-best/upscale/A-B logic; wrap it so it runs unattended across every chapter.

Push/pull plumbing — model on the audio repo's shells (copy as TEMPLATES and rewrite
for images), from `<POC>/cloud_gpu_audit/scripts/`:
- `push_audio.sh` → adapt to `scripts/push_prompts_and_seeds.sh`
  (push `image-prompts.*.md` + `seed images/` to the pod's workspace)
- `pull_audio.sh` / `fetch_results.sh` → adapt to TWO pull scripts:
  - `scripts/pull_ab.sh`        ← pulls only the chosen A/B images
  - `scripts/pull_all_images.sh`← pulls every generated candidate
- `pack_for_upload.sh`, `verify_gpu.sh` → adapt as needed.

Config:
- `<POC>/cloud_gpu_audit/.env.example` → `config/.env.example` (NO real `.env`).

## Sample artifacts to copy (SAMPLES ONLY)
- **One prepped prompt input:** copy one `image-prompts.zimage.md` (and/or
  `image-prompts.cinema.md`) from a chapter → `samples/prompts/`.
- **One seed-image input:** copy ONE character folder from
  `<POC>/Generated Images/seed images/<Character>/` → `samples/seed-images/<Character>/`.
- **Example A/B vs all-images output:** create `samples/output/` showing BOTH:
  - `samples/output/ab/shot08_A.png` + `shot08_B.png` (the two-image pull), and
  - `samples/output/all/_candidates/shot08/cand_01.png … cand_10.png` (the all pull).
  Use a few small real PNGs if available under `<POC>/Generated Images/`, else
  `.placeholder` files whose NAMES demonstrate the two output shapes.

## Target flattened structure
```
cloud-image-batch-generator/
  README.md  PLAN.md  DESIGN-DECISIONS.md
  run_book.py  zimage_curate.py  preflight.py
  WHOLE-BOOK-RUN.md
  scripts/
    push_prompts_and_seeds.sh
    pull_ab.sh
    pull_all_images.sh
    pack_for_upload.sh  verify_gpu.sh
  config/
    .env.example
  samples/
    prompts/                 <- one prepped image-prompts.*.md
    seed-images/<Character>/ <- one seed folder
    output/
      ab/                    <- shotNN_A.png + shotNN_B.png
      all/_candidates/shotNN/<- cand_01..cand_10
```

## README requirements
Explain: this is the expensive, unattended, rented-pod batch path over ALL chapters
(10-pass → 2-best → upscale → A/B); native run on the pod (no Docker, per repo
convention); push prompts+seeds → run batch → pull; the TWO pull flows (A/B only vs
all candidates) and when to use each; pod paths/.env setup. Sample-driven walkthrough.
State clearly that interactive single-chapter rendering is the two LOCAL image repos,
not this one. Written for someone who has never seen the POC.

## Self-check (Definition of done)
- [ ] run_book.py / zimage_curate.py / WHOLE-BOOK-RUN.md / preflight.py copied.
- [ ] push + the TWO pull scripts (A/B and all) present and image-oriented.
- [ ] `.env.example` copied; no real `.env`.
- [ ] Samples show prepped prompt, seed folder, AND both output shapes (A/B and all).
- [ ] README covers pod batch, 10/2-best/upscale/A-B, and the two pull flows.
- [ ] PLAN.md + DESIGN-DECISIONS.md present. POC untouched.
