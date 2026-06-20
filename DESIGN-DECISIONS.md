# DESIGN DECISIONS — Cloud Image Batch Generator repo

Persisted rationale. Not build steps.

## What this repo is
The rented-pod, run-everything image batch generator. It takes prepped prompts +
seed images (authored in the two local image repos), pushes them to a pod, runs the
expensive 10-pass → 2-best → upscale → A/B flow across ALL chapters unattended, and
pulls results back.

## Why it's separate from the local image repos
Confirmed decision ("local repos render too"): the SDXL/Mac and Z-Image/PC repos own
INTERACTIVE, one-chapter-at-a-time rendering on local hardware. This repo owns the
EXPENSIVE, unattended, all-chapters batch on rented GPU. Different cost profile,
different machine, different ergonomics (push/pull vs local ComfyUI). It reimplements
the curate flow for the pod rather than importing the local repos.

## The flow it preserves
Per shot: render N candidates (10) → judge/pick 2 best → upscale the 2 → assign A
(hero) + B (alternate). Sourced from `zimage_curate.py`; `run_book.py` provides the
"do every chapter in reading order, resume, continue-on-error" wrapper.

## Two pull flows (explicit requirement)
- `pull_ab.sh` — pulls ONLY the chosen A and B images. The normal, cheap pull.
- `pull_all_images.sh` — pulls EVERY generated candidate (`_candidates/shotNN/*`) when
  the author wants to review everything. Heavier transfer; opt-in.
Both modeled on the audio repo's `pull_audio.sh`/`fetch_results.sh`, rewritten for
image paths.

## Push flow
`push_prompts_and_seeds.sh` (modeled on `push_audio.sh`) uploads the prepped
`image-prompts.*.md` and the `seed images/` folders to the pod workspace before a run.

## Native run, not Docker
Same convention as the cloud audio repo: pods run natively; Docker files (if any) are
reference only.

## Secrets
Real `.env` not copied; only `.env.example`. Scrub any keys in samples.

## Deliberately left out
- Prompt AUTHORING (cinematographer v1/v2) → the local image repos.
- Interactive local rendering (generate.py local, zimage_curate local-only modes).
- Full Generated Images tree — samples only (just enough to show both output shapes).

## Changes applied during polish (2026-06-20)
- **Unified `--model {sdxl,zimage}` switch — RESOLVED (author chose Z-Image default).**
  `run_book.py` was refactored from an SDXL-only wrapper into a backend-agnostic
  whole-book batch driver:
  - `--model` (default **`zimage`**) selects the prompt glob, default checkpoint, and
    per-chapter driver via a `MODEL_CFG` table:
    `zimage` → glob `image-prompts.zimage.md`, checkpoint `eventHorizon_zitV30`,
    runs `zimage_curate.py render --candidates N` (+ optional `--use-loras`);
    `sdxl` → glob `image-prompts.cinema.md`, checkpoint `eventHorizon_xlV60`,
    runs `generate.py` with the SDXL sampler args.
  - `--checkpoint` now defaults to None and resolves to the per-model default unless
    overridden. The old hardcoded `juggernautXL_v9` default is gone.
  - Resume is model-aware: sdxl counts `shotNN.png`; zimage counts
    `_candidates/shotNN/` dirs that hold `cand_*.png`.
  - Verified: `--plan` works for both models against the sample tree (zimage → 9 shots
    @ eventHorizon_zitV30; sdxl → 5 shots @ eventHorizon_xlV60).

## Changes applied 2026-06-20 (orchestrator + storage guard + seed upgrade)
Added the missing orchestration layer the bash scripts + pod drivers only implied:

- **`orchestrate.py` — one config-driven, end-to-end local runner.** Reads a single
  TOML (`config/run.example.toml` → `run.toml`) holding the pod SSH, full-bootstrap
  provision commands, local input/output roots, **every render CLI argument**, and the
  pull mode. Phases: `estimate → bootstrap → push → run → pull` (plus opt-in `seeds`),
  selectable via `--only`/`--skip`, `--dry-run` to preview every ssh/rsync. Tees a
  timestamped log to `./logs/` locally. Author chose **full bootstrap** (clone THIS
  repo + ComfyUI + IPAdapter_plus, pip install) and **TOML** config.
  - Correctness note: the render scripts resolve `Generated Images/` as a **sibling**
    of the repo dir (`generate.py`: `GENERATED = <repo>/../Generated Images`). The
    orchestrator therefore pushes/pulls to `<remote_dir>/../Generated Images`, alongside
    the cloned ComfyUI — not inside the repo. (The legacy bash `push_*`/`pull_*` use
    `$REMOTE_DIR/Generated Images`; the orchestrator is the corrected, sanctioned path.)
- **`estimate_storage.py` — runs FIRST, gates the run.** Counts shots across the book,
  sizes the chosen pull flow (`ab` vs `all`), and compares to free space on
  `local.dest_root`. Insufficient → loud CLEAR-SPACE alert + non-zero exit, **before any
  pod time**. Importable (`estimate()`/`report()`) and standalone. The orchestrator runs
  it as phase 1 and aborts unless `--force-space`.
- **Seed upgrade (`seed_refine.py` + `samples/seed-prompts/`).** Author wanted **both** a
  prompt template and a runnable step. `seed_refine.py` img2img-refines the existing
  rough GPT seeds into cinema-grade production seeds, steered by a per-character template
  (`<Character>.md`: identity lock + cinema **Prompt** + `[base]` **Negative** + refine
  settings). Non-destructive (`seed images/<Char>/_cinema/`), reuses `generate.py`'s
  ComfyUI client. Driven by `orchestrate.py --only seeds`. This intentionally adds a
  seed-*upgrade* prompt artifact here even though scene-prompt AUTHORING stays in the
  local repos — it's a production-prep step the pod owns, not chapter authoring.

## Open questions
- Exact pod transport (rsync vs scp) — inherit from the audio repo's working shells.
  (orchestrate.py uses rsync-over-ssh with `-s/--protect-args` for the space in
  "Generated Images".)
- Per-image size averages in `[storage]` are rough defaults; tune them once a real run
  shows actual PNG sizes at your render resolutions.
