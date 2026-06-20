# Cloud Image Batch Generator

The **rented-pod, run-everything** image generator for *The Road Beneath Dragon
Wings*. You prepare prompts and seed images locally, push them to a rented GPU pod,
and this renders the **whole book unattended**: for every shot in every chapter it
does a **best-of-N render (10) → pick the 2 best → upscale → assign A (hero) + B
(alternate)**. Then you pull the results back.

It is built for the **expensive, all-at-once** pass on a pod you are paying for by
the hour — render hundreds of shots in one session, then shut the box down.

> **This is NOT the interactive, one-chapter-at-a-time tool.** Hand-tuning a single
> chapter on your own hardware (Mac SDXL, or the 3080 Ti Z-Image rig) lives in the
> two **local image repos**. This repo is the opposite ergonomics on purpose:
> push → batch → pull, no babysitting, rented hardware. If you want to fiddle with
> one chapter live, use a local repo. If you want to render everything cheaply in
> one pod session, you're in the right place.

---

## How it fits together

There are three layers; **only the last needs a GPU**:

```
IDENTITY   seed images/<Character>/        who: canonical seed + turnaround angles.
 (who)                                     SDXL averages them via IP-Adapter; Z-Image
                                           uses per-character LoRAs / IP reference.
              │
INTENT     image-prompts.cinema.md (SDXL)  what/where: one prompt block per shot,
 (what)    image-prompts.zimage.md (Z-Img) authored locally by the cinematographer
              │                            skills in the LOCAL repos. NOT authored here.
              │
PIXELS     run_book.py --model {zimage|sdxl}  render on the pod's ComfyUI. THIS repo.
 (render)  → ComfyUI on the rented pod     The only step that costs GPU money.
```

You author IDENTITY and INTENT in the local repos. This repo takes those finished
inputs and turns them into PIXELS at scale on a rented pod.

---

## Native run, no Docker

Same convention as the audio pod (`cloud_gpu_audit`): the pod runs ComfyUI and these
scripts **natively** with plain `python` — there is no Dockerfile and nothing to
build. You stand up ComfyUI, point the scripts at its HTTP port, and go.

---

## Inputs and outputs

**Inputs** (you push these up):

| Input | What it is |
|---|---|
| `image-prompts.zimage.md` | per-chapter Z-Image prompts (one natural-language prompt per shot) |
| `image-prompts.cinema.md` | per-chapter SDXL prompts (Positive / Negative / IP-Adapter refs) |
| `seed images/<Character>/` | the identity reference images for each character |

**Outputs** (you pull these back):

| Output | Written by | What it is |
|---|---|---|
| `shotNN.png` | `run_book.py` | the SDXL whole-book final, one per shot |
| `_candidates/shotNN/cand_01..10.png` | `zimage_curate.py render` | the best-of-N candidate renders |
| `_candidates/shotNN/_contact.png` | `zimage_curate.py render` | a labelled contact sheet for eyeballing |
| `_candidates/shotNN/up_cNN.png` | `zimage_curate.py upscale` | upscales of the shortlisted picks |
| `shotNN_A.png` / `shotNN_B.png` | `zimage_curate.py assign` | the chosen hero (A) + alternate (B) |
| `_candidates/candidates.json` | `zimage_curate.py` | provenance ledger: candidates → upscales → final |

---

## The scripts

| File | Runs on | Purpose |
|---|---|---|
| `preflight.py` | **local, no GPU** | Validate the whole book before you rent: every chapter parses, every referenced seed folder exists and has images. Exit ≠ 0 gates the pod run. |
| `run_book.py` | **pod** (or `--plan`/`--dry-run` local) | **Unified whole-book batch driver** — every chapter in reading order, resumes finished chapters, continues past errors. Pick the backend with `--model` (**default `zimage`**): `--model zimage` runs `zimage_curate.py render --candidates N` per chapter (checkpoint `eventHorizon_zitV30`); `--model sdxl` runs `generate.py` per chapter (checkpoint `eventHorizon_xlV60`). Override either with `--checkpoint`. |
| `zimage_curate.py` | **pod** (the `zimage` backend of `run_book.py`) | The Z-Image best-of-N → 2-best → upscale → A/B curate flow (`render` / `upscale` / `assign` subcommands). `run_book.py --model zimage` invokes its `render` step over every chapter; you do `upscale`/`assign` after pulling. |
| `generate.py` | **pod** (called by `run_book.py`) | The SDXL + IP-Adapter render backend for one chapter. **Required dependency** — `run_book.py`, `preflight.py`, and `zimage_curate.py` all `import generate`. |
| `refine_loop.py` | **pod** (or `--dry-run` local; called by `run_book.py --refine`) | **Autonomous, regression-proof refinement.** Takes an already-rendered frame and image-to-images it to a *strictly better* one over several generations, with Claude as the judge and no human picking. Monotonic champion/challenger gate — promotes only on improvement that doesn't regress identity/anatomy/prompt-adherence. SDXL + Z-Image. See `REFINEMENT-LOOP.md`. |
| `judge.py` | **pod** (imported by `refine_loop.py`) | The visual judge: scores one render on a fixed rubric + returns actionable edit instructions. Backends: `claude` (autonomous, `claude-opus-4-8` vision — needs `ANTHROPIC_API_KEY`), `manifest` (skill/human in loop), `heuristic` (offline plumbing). |
| `scripts/push_prompts_and_seeds.sh` | **local** | Push the prompts + seed images up to the pod. |
| `scripts/pack_for_upload.sh` | **local** | Push the scripts **and** the inputs in one shot (first-time setup). |
| `scripts/verify_gpu.sh` | **pod** | Prove GPU + CUDA + ComfyUI are live before an unattended batch. |
| `scripts/pull_ab.sh` | **local** | **Cheap pull** — only the chosen A/B (and SDXL finals) + ledgers. |
| `scripts/pull_all_images.sh` | **local** | **Heavy pull** — every candidate, contact sheet, upscale, final, ledger. |

See `WHOLE-BOOK-RUN.md` for the long-form whole-book playbook (seed creation, the
mental model, cost/time math).

---

## The two pull flows — and when to use each

After a batch, you choose how much to bring home:

- **`pull_ab.sh` — the normal, cheap pull.** Fetches only the chosen **A and B** for
  each shot (`shotNN_A.png` / `shotNN_B.png`), the SDXL whole-book finals
  (`shotNN.png`), and the small `candidates.json` ledgers. The thousands of candidate
  PNGs stay on the pod. **Use this 95% of the time** — you already curated; you just
  want the winners.

- **`pull_all_images.sh` — the heavy, opt-in pull.** Fetches **every generated
  image**: all `_candidates/shotNN/cand_*.png`, contact sheets, upscales, and finals.
  Use this when you want to **re-judge the picks yourself**, archive the full render,
  or the on-pod judging didn't go the way you'd like. This can be **many GB** — opt in
  deliberately.

Pick the destination with `IMAGE_DEST_ROOT` in `.env` (defaults: `./pulled` and
`./pulled-all`); point it at the manuscript repo's `Generated Images/` to land finals
right next to their chapters.

---

## Setup

```bash
# 1) configure transport + paths
cp config/.env.example .env
$EDITOR .env        # set REMOTE_SSH, REMOTE_DIR, IMAGE_SRC_ROOT
```

`.env` keys (full list in `config/.env.example`):

| Key | Meaning |
|---|---|
| `REMOTE_SSH` | `user@host` of the rented pod |
| `REMOTE_DIR` | persistent dir on the pod (RunPod: under `/workspace`, **not** `/`) |
| `IMAGE_SRC_ROOT` | local manuscript repo's `Generated Images/` (the inputs) |
| `IMAGE_DEST_ROOT` | where pulled output lands (optional) |
| `COMFY_URL` | pod ComfyUI endpoint (default `http://127.0.0.1:8188`) |

Never commit `.env` — only `config/.env.example` is tracked.

---

## End-to-end run

```bash
# ── LOCAL: gate the run before you pay for a pod ──────────────────────────────
python preflight.py --list          # every chapter parses, every seed folder present?
python run_book.py --plan           # ordered run plan + what resume will skip
python run_book.py --dry-run        # build every ComfyUI graph, render nothing

# ── LOCAL: push inputs to the pod ────────────────────────────────────────────
./scripts/pack_for_upload.sh        # first time: scripts + inputs
# (later, to top up inputs only:)
./scripts/push_prompts_and_seeds.sh

# ── POD: stand up ComfyUI, verify, batch ─────────────────────────────────────
# (clone ComfyUI + IPAdapter_plus, drop in checkpoints/upscaler — see WHOLE-BOOK-RUN.md §4)
python main.py --listen 0.0.0.0 --port 8188 &     # ComfyUI
./scripts/verify_gpu.sh                            # GPU + CUDA + ComfyUI live?

# SDXL whole-book (one final per shot):
python run_book.py --comfy-url http://127.0.0.1:8188 \
    --checkpoint juggernautXL_v9.safetensors --steps 30 --cfg 5.0

# …or the Z-Image best-of-N curate flow, per chapter:
python zimage_curate.py render  --chapter "Book 1/Chapter 15 - The City of Splendors" \
    --comfy-url http://127.0.0.1:8188 --candidates 10
python zimage_curate.py upscale --chapter "Book 1/Chapter 15 - The City of Splendors" \
    --comfy-url http://127.0.0.1:8188 --shot 8 --picks 4,9
python zimage_curate.py assign  --chapter "Book 1/Chapter 15 - The City of Splendors" \
    --shot 8 --A 9 --B 4

# ── LOCAL: pull results back ─────────────────────────────────────────────────
./scripts/pull_ab.sh                # the chosen A/B (+ SDXL finals) — normal
# or, to bring home everything:
./scripts/pull_all_images.sh        # every candidate — heavy, opt-in
```

`run_book.py` **resumes**: a dropped connection or a stopped pod costs nothing —
re-running skips chapters whose `shotNN.png` already exist. It **continues on error**:
one bad chapter is listed at the end, not fatal.

### Optional: autonomous refinement (`--refine`)

After rendering, you can have the pod **improve each frame by itself** — no human
in the picking step. `refine_loop.py` takes the rendered image and image-to-images
it toward a strictly better version over a few generations, with Claude inspecting
every candidate and a **monotonic gate** that promotes only genuine improvements
that don't regress identity, anatomy, or prompt adherence. Run it per shot, per
chapter, or fold it into the whole-book pass:

```bash
# whole book: render every chapter, then refine each one in the same session
python run_book.py --model sdxl --comfy-url http://127.0.0.1:8188 \
    --refine --judge claude --refine-challengers 4 --refine-generations 3

# or one shot, standalone
python refine_loop.py --chapter "Book 1/Chapter 15 - The City of Splendors" \
    --model sdxl --only 8 --comfy-url http://127.0.0.1:8188 --judge claude
```

The autonomous `claude` judge needs `ANTHROPIC_API_KEY` and outbound HTTPS to
api.anthropic.com from the pod (`pip install --break-system-packages anthropic`).
Without an API key, use `--judge manifest` (the `zimage-render-curator` skill /
a person fills in scores) or `--judge heuristic` (plumbing only). Full design and
the image-to-image tooling worth adding (ControlNet Tile, FaceDetailer,
InstantID/PuLID, …) are in **`REFINEMENT-LOOP.md`**.

---

## Folder map

```
cloud-image-batch-generator/
  README.md  PLAN.md  DESIGN-DECISIONS.md  WHOLE-BOOK-RUN.md
  run_book.py          SDXL whole-book wrapper (pod) — add --refine for the loop
  zimage_curate.py     Z-Image best-of-N → 2-best → upscale → A/B (pod)
  generate.py          SDXL render backend + shared parsing (imported by the others)
  refine_loop.py       autonomous champion/challenger img2img refinement (pod)
  judge.py             Claude-vision visual judge for the refinement loop
  REFINEMENT-LOOP.md   the loop design + img2img tooling to add
  preflight.py         local pre-rent validation
  scripts/
    push_prompts_and_seeds.sh   push inputs (local → pod)
    pack_for_upload.sh          push scripts + inputs (local → pod)
    pull_ab.sh                  pull only the chosen A/B (pod → local)   ← normal
    pull_all_images.sh          pull every candidate (pod → local)       ← heavy
    verify_gpu.sh               GPU + ComfyUI sanity check (pod)
  config/
    .env.example                copy to ../.env and fill in (transport + paths)
  samples/
    prompts/                    one real image-prompts.zimage.md + .cinema.md (Ch 15)
    seed-images/Charlie/        one real seed folder (the IDENTITY input shape)
    output/
      ab/                       shot08_A.png + shot08_B.png   (the pull_ab shape)
      all/_candidates/          candidates.json + shot08/cand_01..10 + upscales + contact
                                (the pull_all_images shape)
```

---

## Sample walkthrough

`samples/` shows the exact shapes the pipeline reads and writes, so you can see the
flow without a pod.

1. **Inputs.** `samples/prompts/image-prompts.zimage.md` and `…cinema.md` are real
   prompt files for *Book 1, Ch 15 — The City of Splendors* (the two prompt formats —
   Z-Image natural-language vs SDXL Positive/Negative/IP-Adapter). `preflight.py` and
   the render scripts parse exactly these.
   `samples/seed-images/Charlie/01-Charlie.png` is one real seed folder — the IDENTITY
   input. On a real run there are 3–6 angles per character across `seed images/`.

2. **The cheap-pull output shape** — `samples/output/ab/`:
   ```
   shot08_A.png    the hero pick
   shot08_B.png    the alternate
   ```
   This is everything `pull_ab.sh` brings home per shot.

3. **The heavy-pull output shape** — `samples/output/all/_candidates/`:
   ```
   candidates.json              the provenance ledger (candidates → upscales → A/B)
   shot08/cand_01.png … cand_10.png   the best-of-N renders
   shot08/up_c04.png  up_c09.png      upscales of the two shortlisted picks
   shot08/_contact.png                labelled contact sheet
   ```
   This is what `pull_all_images.sh` brings home — the full render for re-judging.

> The PNGs under `samples/output/` are `.placeholder` files: the POC had not yet
> produced real candidate/A-B output when this repo was built, so the **names**
> demonstrate the two output shapes. A real run writes actual PNGs in these exact
> paths. `candidates.json` is a representative example of the real ledger.

---

## Where the other repos fit

- **Prompt authoring** (the cinematographer skills, v1 SDXL / v2 Z-Image) →
  **local image repos**, not here.
- **Interactive single-chapter rendering** on your own hardware (Mac SDXL,
  3080 Ti Z-Image) → **local image repos**, not here.
- **This repo** → the expensive, unattended, all-chapters batch on a **rented pod**.

---

## Open question

`run_book.py` is the SDXL path; `zimage_curate.py` is the Z-Image path. They are both
shipped but invoked separately. A unified `--model {sdxl,zimage}` switch on a single
batch entry point is **proposed but not yet wired** — see `DESIGN-DECISIONS.md`. Until
the author confirms, choose the path explicitly as shown above.
