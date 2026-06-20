#!/usr/bin/env python3
"""
run_book.py — the single-pod "mass create everything" batch driver.

Renders the WHOLE book on one rented pod, in reading order (Book 1, Book 2,
Prequel; by chapter number), resuming and continuing on error. This is the
unattended cloud counterpart to the interactive local image repos.

TWO MODEL BACKENDS — choose with --model (default: zimage)
----------------------------------------------------------
  --model zimage   (DEFAULT)  for each chapter, runs
        zimage_curate.py render --candidates N
     against image-prompts.zimage.md → renders the best-of-N candidates per shot
     into <chapter>/_candidates/shotNN/. Checkpoint default: eventHorizon_zitV30.
     The expensive part (the N renders) is what the pod does; the 2-best pick →
     upscale → A/B assign happen AFTER you pull the candidates (the
     zimage-render-curator skill, or `zimage_curate.py upscale` / `assign`).

  --model sdxl                for each chapter, runs
        generate.py
     against image-prompts.cinema.md → one shotNN.png per shot via SDXL +
     IP-Adapter. Checkpoint default: eventHorizon_xlV60.

Behavior (both backends):
  * RESUMES by default: skips a chapter whose outputs already exist
    (sdxl: shotNN.png count >= shots; zimage: a _candidates/shotNN dir with
    candidates for every shot). Use --force to redo.
  * CONTINUES ON ERROR: one bad chapter won't kill the run; failures are listed
    at the end and the exit code is non-zero.
  * --plan prints the ordered run plan and exits (works locally, no GPU).
  * --dry-run passes through to the backend (build graphs, render nothing).

Workflow:
    # 1) locally, no GPU:
    python preflight.py
    python run_book.py --plan                      # default --model zimage

    # 2) on the pod, with ComfyUI up (Z-Image batch, the default):
    python run_book.py --comfy-url http://127.0.0.1:8188 --candidates 10

    # SDXL whole-book instead:
    python run_book.py --model sdxl --comfy-url http://127.0.0.1:8188 \
        --checkpoint eventHorizon_xlV60.safetensors --steps 30 --cfg 5.0

Note: this renders chapter SCENES. Generate character turnaround seeds first
(see WHOLE-BOOK-RUN.md §1).
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate as G  # noqa: E402

SCRIPT_DIR = Path(__file__).resolve().parent
BOOK_ORDER = {"Book 1": 0, "Book 2": 1, "Prequel": 2}

# Per-model batch config: which prompt file to glob, default checkpoint, driver.
MODEL_CFG = {
    "zimage": {
        "glob": "image-prompts.zimage.md",
        "checkpoint": "eventHorizon_zitV30.safetensors",
        "driver": "zimage_curate.py",
    },
    "sdxl": {
        "glob": "image-prompts.cinema.md",
        "checkpoint": "eventHorizon_xlV60.safetensors",
        "driver": "generate.py",
    },
}


def sort_key(md: Path):
    rel = md.parent.relative_to(G.GENERATED)
    book = rel.parts[0] if rel.parts else ""
    m = re.search(r"Chapter\s+(\d+(?:\.\d+)?)", str(rel))
    return (BOOK_ORDER.get(book, 9), float(m.group(1)) if m else 9999.0, str(rel))


def shot_count(md: Path) -> int:
    return len(re.findall(r"(?m)^###\s+Shot\s+", md.read_text(encoding="utf-8")))


def existing_outputs(folder: Path, model: str) -> int:
    """How many shots already have outputs on disk (for resume)."""
    if model == "sdxl":
        return len(list(folder.glob("shot[0-9][0-9].png")))
    # zimage: count shot dirs under _candidates that hold at least one candidate
    cand_root = folder / "_candidates"
    if not cand_root.is_dir():
        return 0
    return sum(1 for d in sorted(cand_root.glob("shot*"))
               if d.is_dir() and any(d.glob("cand_*.png")))


def build_cmd(md: Path, args, checkpoint: str) -> list[str]:
    """The per-chapter subprocess command for the chosen backend."""
    driver = str(SCRIPT_DIR / MODEL_CFG[args.model]["driver"])
    if args.model == "zimage":
        cmd = [
            sys.executable, driver, "render",
            "--chapter", str(md),
            "--comfy-url", args.comfy_url,
            "--checkpoint", checkpoint,
            "--candidates", str(args.candidates),
        ]
        if args.use_loras:
            cmd.append("--use-loras")
        if args.dry_run:
            cmd.append("--dry-run")
        return cmd
    # sdxl
    cmd = [
        sys.executable, driver,
        "--chapter", str(md),
        "--comfy-url", args.comfy_url,
        "--checkpoint", checkpoint,
        "--steps", str(args.steps), "--cfg", str(args.cfg),
        "--sampler", args.sampler, "--scheduler", args.scheduler,
        "--ip-preset", args.ip_preset, "--batch", str(args.batch),
    ]
    if args.dry_run:
        cmd.append("--dry-run")
    return cmd


def build_refine_cmd(md: Path, args, checkpoint: str) -> list[str]:
    """Per-chapter command for the autonomous refinement post-pass."""
    cmd = [
        sys.executable, str(SCRIPT_DIR / "refine_loop.py"),
        "--chapter", str(md),
        "--model", args.model,
        "--comfy-url", args.comfy_url,
        "--checkpoint", checkpoint,
        "--judge", args.judge,
        "--challengers", str(args.refine_challengers),
        "--max-generations", str(args.refine_generations),
        "--target", str(args.refine_target),
    ]
    if args.model == "zimage" and args.use_loras:
        cmd.append("--use-loras")
    if args.overwrite_on_refine:
        cmd.append("--overwrite")
    if args.dry_run:
        cmd.append("--dry-run")
    return cmd


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", choices=["zimage", "sdxl"], default="zimage",
                    help="which backend to batch (default: zimage)")
    ap.add_argument("--comfy-url", default="http://127.0.0.1:8188")
    ap.add_argument("--checkpoint", default=None,
                    help="override the per-model default checkpoint "
                         "(zimage: eventHorizon_zitV30; sdxl: eventHorizon_xlV60)")
    ap.add_argument("--only-book", default=None,
                    help="limit to 'Book 1' | 'Book 2' | 'Prequel'")
    ap.add_argument("--force", action="store_true",
                    help="re-render chapters even if their outputs already exist")
    ap.add_argument("--plan", action="store_true",
                    help="print the run plan and exit (no generation)")
    ap.add_argument("--dry-run", action="store_true",
                    help="pass --dry-run to the backend (build graphs, no images)")
    # zimage-only
    ap.add_argument("--candidates", type=int, default=10,
                    help="[zimage] candidates per shot (default 10)")
    ap.add_argument("--use-loras", action="store_true",
                    help="[zimage] load per-character zimg-<char> LoRAs named in the anchors")
    # sdxl-only
    ap.add_argument("--steps", type=int, default=30, help="[sdxl] sampler steps")
    ap.add_argument("--cfg", type=float, default=5.0, help="[sdxl] CFG scale")
    ap.add_argument("--sampler", default="dpmpp_2m_sde_gpu", help="[sdxl] sampler")
    ap.add_argument("--scheduler", default="karras", help="[sdxl] scheduler")
    ap.add_argument("--ip-preset", default="PLUS (high strength)", help="[sdxl] IP-Adapter preset")
    ap.add_argument("--batch", type=int, default=1, help="[sdxl] images per shot")
    # refinement post-pass (refine_loop.py) — autonomous, regression-proof img2img
    ap.add_argument("--refine", action="store_true",
                    help="after rendering a chapter, run the autonomous refinement loop "
                         "(refine_loop.py) over its shots")
    ap.add_argument("--judge", choices=["claude", "manifest", "heuristic"], default="claude",
                    help="[--refine] visual judge backend (default claude — autonomous)")
    ap.add_argument("--refine-challengers", type=int, default=4,
                    help="[--refine] img2img renders per generation")
    ap.add_argument("--refine-generations", type=int, default=3,
                    help="[--refine] max hill-climb generations per shot")
    ap.add_argument("--refine-target", type=float, default=92.0,
                    help="[--refine] stop a shot once its judged total reaches this")
    ap.add_argument("--overwrite-on-refine", action="store_true",
                    help="[--refine] overwrite shotNN.png / shotNN_A.png in place when improved")
    args = ap.parse_args()

    cfg = MODEL_CFG[args.model]
    checkpoint = args.checkpoint or cfg["checkpoint"]

    files = sorted(G.GENERATED.rglob(cfg["glob"]), key=sort_key)
    if args.only_book:
        files = [f for f in files
                 if f.parent.relative_to(G.GENERATED).parts[:1] == (args.only_book,)]
    if not files:
        sys.exit(f"No {cfg['glob']} found under {G.GENERATED}. "
                 f"Push prompts (and run preflight.py) first.")

    plan = []
    for md in files:
        rel = md.parent.relative_to(G.GENERATED)
        want, have = shot_count(md), existing_outputs(md.parent, args.model)
        done = want > 0 and have >= want and not args.force
        plan.append((md, rel, want, have, done))

    todo = [p for p in plan if not p[4]]
    print(f"model={args.model}  checkpoint={checkpoint}")
    print(f"{len(plan)} chapter(s) with prompts · {sum(p[2] for p in plan)} shots total")
    print(f"{len(todo)} to render, {len(plan) - len(todo)} already complete\n")
    for _, rel, want, have, done in plan:
        print(f"  [{'skip ' if done else 'RENDER'}] {have}/{want}  {rel}")
    if args.plan:
        return

    failures, rendered = [], 0
    for md, rel, want, have, done in plan:
        if done:
            continue
        print(f"\n===== {rel}  ({want} shots) =====")
        rc = subprocess.run(build_cmd(md, args, checkpoint)).returncode
        if rc != 0:
            failures.append(str(rel))
            print(f"  ! {cfg['driver']} exited {rc} for {rel} (continuing)")
            continue
        rendered += 1
        if args.refine:
            print(f"  --- refining {rel} ---")
            rrc = subprocess.run(build_refine_cmd(md, args, checkpoint)).returncode
            if rrc != 0:
                failures.append(f"{rel} (refine)")
                print(f"  ! refine_loop.py exited {rrc} for {rel} (continuing)")

    print(f"\nDone. {rendered} chapter(s) processed, {len(failures)} failed.")
    if failures:
        print("Failed chapters (re-run later; resume will skip the good ones):")
        for f in failures:
            print("  -", f)
        sys.exit(1)


if __name__ == "__main__":
    main()
