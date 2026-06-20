#!/usr/bin/env python3
"""
refine_loop.py — autonomous, regression-proof image-to-image refinement.

The rest of this repo renders a *fresh* batch and stops; you (or a skill) then
pick the best. This adds the missing third move: take an already-good image and
make it **strictly better, over and over, without ever going backwards** — with
Claude as the eye, no human in the picking step.

THE LOOP (per shot)
-------------------
A monotonic **champion / challenger** hill-climb:

  1. Score the current CHAMPION with the visual judge (judge.py) — per-dimension
     rubric scores + a concrete critique + edit instructions.
  2. Render N CHALLENGERS by **image-to-image from the champion** at moderate
     denoise (structure preserved → no wild divergence), with the judge's
     edit_instructions appended to the prompt to fix exactly what was weak, and
     identity locked (SDXL IP-Adapter / Z-Image LoRA + the seed images).
  3. Score every challenger on the SAME rubric.
  4. GATE — promote the best challenger to champion **only if** it BOTH
       (a) beats the champion's weighted total by a margin, AND
       (b) does not regress on any LOCKED dimension (identity, anatomy, prompt
           adherence) beyond a tolerance.
     Otherwise the champion stands. The champion therefore never gets worse:
     quality is non-decreasing across generations *by construction*. That is the
     "improve only / prevent regression" guarantee — it is a property of the
     gate, not a hope about the model.
  5. Repeat until the score hits --target, plateaus for --plateau generations,
     or --max-generations is reached. Write the final champion + a full ledger
     (every generation, every challenger score, every gate decision).

Because step 2 is img2img off the champion (not a fresh text2img) and step 4 is a
strict ratchet, each pass can only refine — it cannot throw away a good frame and
roll the dice on a worse one.

BACKENDS — both models from the rest of the repo:
  --model sdxl    : SDXL + IP-Adapter img2img (champion source: shotNN.png)
  --model zimage  : Z-Image img2img            (champion source: shotNN_A.png)

JUDGES (see judge.py): --judge claude (autonomous, default) | manifest | heuristic.

Native run, no Docker — same as generate.py / zimage_curate.py. Stand up ComfyUI,
point --comfy-url at it. The judge (claude backend) additionally needs
ANTHROPIC_API_KEY and outbound HTTPS to api.anthropic.com from the pod.

Examples:
    # dry run: build + dump one img2img graph per shot, render/judge nothing
    python refine_loop.py --chapter "Book 1/Chapter 15 - The City of Splendors" \
        --model sdxl --dry-run

    # refine one shot autonomously: 4 challengers/gen, up to 3 generations
    python refine_loop.py --chapter "Book 1/Chapter 15 - The City of Splendors" \
        --model sdxl --only 8 --comfy-url http://127.0.0.1:8188 \
        --challengers 4 --max-generations 3 --judge claude

    # Z-Image BEFORE assignment: the judge picks the best raw candidate of each
    # shot, then refines it (auto when no shotNN_A.png exists yet)
    python refine_loop.py --chapter "Book 1/Chapter 15 - The City of Splendors" \
        --model zimage --comfy-url http://127.0.0.1:8188 --judge claude

    # whole chapter, Z-Image, overwrite the A picks in place when improved
    python refine_loop.py --chapter "Book 1/Chapter 15 - The City of Splendors" \
        --model zimage --comfy-url http://127.0.0.1:8188 --overwrite
"""
from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
import uuid
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import generate as G           # noqa: E402  (Comfy, parsing, ref/mask helpers)
import zimage_curate as Z      # noqa: E402  (GraphBuilder, zimage parsing, queue_and_collect)
import judge as J              # noqa: E402  (DIMENSIONS, WEIGHTS, LOCKED_DEFAULT, judge_image)

REFINE_DIRNAME = "_refine"


# ---------------------------------------------------------------------------
# shot normalisation — give both backends one shape the loop can drive
# ---------------------------------------------------------------------------
def load_shots(args) -> tuple[Path, list[dict]]:
    """Return (prompt_md_path, [normalised shot dicts]) for the chosen model."""
    if args.model == "sdxl":
        md = G.resolve_cinema_md(args.chapter)
        raw = G.parse_shots(md)
        shots = [{
            "num": s["num"], "label": s["label"],
            "width": s["width"], "height": s["height"],
            "intent": s["positive"], "negative": s["negative"],
            "refs": s["refs"], "anchors": [],
            "settings": {"steps": args.steps, "cfg": args.cfg,
                         "sampler": args.sampler, "scheduler": args.scheduler},
        } for s in raw]
    else:
        md = Z.resolve_zimage_md(args.chapter)
        raw = Z.parse_shots(md)
        shots = [{
            "num": s["num"], "label": s["label"],
            "width": s["width"], "height": s["height"],
            "intent": s["prompt"], "negative": "",
            "refs": [], "anchors": s["anchors"], "settings": s["settings"],
        } for s in raw]
    return md, shots


def identity_thumbs(shot: dict, ref_size: int = 512) -> list[tuple[str, bytes]]:
    """One representative seed image per character, for the judge to check
    identity against. Reuses the same seed folders generate.py renders from."""
    thumbs: list[tuple[str, bytes]] = []
    if shot["refs"]:                       # sdxl
        sources = [(r["name"], r["folder"]) for r in shot["refs"]]
    else:                                  # zimage
        sources = [(a["name"], a["ip_folder"]) for a in shot["anchors"] if a.get("ip_folder")]
    for name, folder_spec in sources:
        imgs = G.load_refs(G.char_folder(folder_spec), ref_size)
        if imgs:
            thumbs.append((name, imgs[0][1]))
    return thumbs


# ---------------------------------------------------------------------------
# image-to-image graph builders (denoise < 1 from an uploaded champion)
# ---------------------------------------------------------------------------
def _positive_text(shot: dict, edit: str) -> str:
    base = shot["intent"]
    edit = (edit or "").strip().strip(",").strip()
    return f"{base}, {edit}" if edit else base


def build_sdxl_img2img(shot: dict, champion: str, uploaded: dict,
                       edit: str, denoise: float, seed: int, args) -> dict:
    """SDXL IP-Adapter img2img: encode the champion to latent, denoise partway,
    keep identity locked through the same chained IPAdapterAdvanced nodes
    generate.py uses. `uploaded` = {char: {'refs':[names], 'mask':name|None}}."""
    b = Z.GraphBuilder()
    ckpt = b.add("CheckpointLoaderSimple", {"ckpt_name": args.checkpoint})
    pos = b.add("CLIPTextEncode", {"text": _positive_text(shot, edit), "clip": [ckpt, 1]})
    neg = b.add("CLIPTextEncode", {"text": shot["negative"], "clip": [ckpt, 1]})
    enc = b.add("VAEEncode", {"pixels": [b.add("LoadImage", {"image": champion}), 0],
                              "vae": [ckpt, 2]})

    model = [ckpt, 0]
    if any(uploaded.get(r["name"], {}).get("refs") for r in shot["refs"]):
        iploader = b.add("IPAdapterUnifiedLoader", {"model": [ckpt, 0], "preset": args.ip_preset})
        for ref in shot["refs"]:
            up = uploaded.get(ref["name"], {})
            names = up.get("refs", [])
            if not names:
                continue
            batch = None
            for n in names:
                li = b.add("LoadImage", {"image": n})
                batch = [li, 0] if batch is None else [b.add("ImageBatch", {"image1": batch, "image2": [li, 0]}), 0]
            ip_inputs = {
                "model": model, "ipadapter": [iploader, 1], "image": batch,
                "weight": ref["weight"], "weight_type": "linear",
                "combine_embeds": "average", "start_at": 0.0, "end_at": 1.0,
                "embeds_scaling": "V only",
            }
            if up.get("mask"):
                ip_inputs["attn_mask"] = [b.add("LoadImageMask", {"image": up["mask"], "channel": "red"}), 0]
            model = [b.add("IPAdapterAdvanced", ip_inputs), 0]

    st = shot["settings"]
    ks = b.add("KSampler", {
        "model": model, "positive": [pos, 0], "negative": [neg, 0], "latent_image": [enc, 0],
        "seed": seed, "steps": st["steps"], "cfg": st["cfg"],
        "sampler_name": st["sampler"], "scheduler": st["scheduler"], "denoise": denoise,
    })
    dec = b.add("VAEDecode", {"samples": [ks, 0], "vae": [ckpt, 2]})
    b.add("SaveImage", {"images": [dec, 0], "filename_prefix": f"refine_shot{shot['num']:02d}"})
    return b.g


def build_zimage_img2img(shot: dict, champion: str, uploaded: dict,
                         edit: str, denoise: float, seed: int, args) -> dict:
    """Z-Image img2img: encode champion to latent, denoise partway, keep identity
    via per-character LoRAs (and the prompt). `uploaded` is reserved for an
    optional Z-Image IP-Adapter node (off by default, like zimage_curate.py)."""
    b = Z.GraphBuilder()
    st = shot["settings"]
    ckpt = b.add("CheckpointLoaderSimple", {"ckpt_name": args.checkpoint})
    model, clip, vae = [ckpt, 0], [ckpt, 1], [ckpt, 2]

    if args.use_loras:
        for a in shot["anchors"]:
            if not a.get("lora"):
                continue
            ll = b.add("LoraLoader", {
                "model": model, "clip": clip,
                "lora_name": a["lora"] if a["lora"].endswith(".safetensors") else a["lora"] + ".safetensors",
                "strength_model": a["lora_weight"], "strength_clip": a["lora_weight"],
            })
            model, clip = [ll, 0], [ll, 1]

    pos = b.add("CLIPTextEncode", {"text": _positive_text(shot, edit), "clip": clip})
    neg = b.add("CLIPTextEncode", {"text": "", "clip": clip})
    enc = b.add("VAEEncode", {"pixels": [b.add("LoadImage", {"image": champion}), 0], "vae": vae})
    ks = b.add("KSampler", {
        "model": model, "positive": [pos, 0], "negative": [neg, 0], "latent_image": [enc, 0],
        "seed": seed, "steps": st["steps"], "cfg": st["cfg"],
        "sampler_name": st["sampler"], "scheduler": st["scheduler"], "denoise": denoise,
    })
    dec = b.add("VAEDecode", {"samples": [ks, 0], "vae": vae})
    b.add("SaveImage", {"images": [dec, 0], "filename_prefix": f"refine_shot{shot['num']:02d}"})
    return b.g


def build_img2img(shot, champion, uploaded, edit, denoise, seed, args) -> dict:
    if args.model == "sdxl":
        return build_sdxl_img2img(shot, champion, uploaded, edit, denoise, seed, args)
    return build_zimage_img2img(shot, champion, uploaded, edit, denoise, seed, args)


# ---------------------------------------------------------------------------
# uploads (refs/seeds + the champion itself) to ComfyUI input
# ---------------------------------------------------------------------------
def upload_refs(comfy, shot: dict, args) -> dict:
    """For SDXL: upload seed images + region masks exactly as generate.py does.
    For Z-Image: only needed if an IP node is wired (off by default) -> empty."""
    if args.model != "sdxl":
        return {}
    uploaded = {}
    for ref in shot["refs"]:
        imgs = G.load_refs(G.char_folder(ref["folder"]), args.ref_size)
        entry = {"refs": [], "mask": None}
        for stem, data in imgs:
            entry["refs"].append(comfy.upload(f"ref_{ref['name']}_{stem}_{uuid.uuid4().hex[:8]}.png", data))
        if ref["region"] != "full" and entry["refs"]:
            mdata = G.make_mask_png(ref["region"], shot["width"], shot["height"])
            entry["mask"] = comfy.upload(
                f"mask_{ref['name']}_{ref['region']}_{uuid.uuid4().hex[:8]}.png", mdata)
        uploaded[ref["name"]] = entry
    return uploaded


# ---------------------------------------------------------------------------
# the gate — the heart of "improve only / prevent regression"
# ---------------------------------------------------------------------------
def gate(challenger: dict, champion: dict, locked: list[str],
         margin: float, tol: int) -> tuple[bool, str]:
    """Promote the challenger ONLY if it beats the champion overall AND does not
    regress on any locked dimension. Returns (promote?, reason)."""
    if challenger["total"] < champion["total"] + margin:
        return False, (f"total {challenger['total']:.1f} < champion "
                       f"{champion['total']:.1f} + margin {margin}")
    for d in locked:
        if challenger["scores"][d] < champion["scores"][d] - tol:
            return False, (f"regressed on locked '{d}': "
                           f"{challenger['scores'][d]} < {champion['scores'][d]} - {tol}")
    return True, (f"+{challenger['total'] - champion['total']:.1f} total, "
                  f"no locked-dimension regression")


# ---------------------------------------------------------------------------
# per-shot refinement
# ---------------------------------------------------------------------------
def candidate_files(md: Path, nn: str) -> list[Path]:
    """The raw best-of-N renders zimage_curate.py writes, before assignment."""
    cdir = md.parent / Z.CANDIDATES_DIRNAME / f"shot{nn}"
    return sorted(cdir.glob("cand_*.png")) if cdir.is_dir() else []


def select_champion(shot: dict, md: Path, args, thumbs, intent: str) -> tuple[Path | None, dict | None]:
    """Resolve the starting champion and (when known) its score.

    Order of preference:
      1. --champion PATH (explicit).
      2. The assigned/final render (sdxl: shotNN.png; zimage: shotNN_A.png) —
         unless --from-candidates always.
      3. The raw candidates from the best-of-N render, BEFORE assignment:
         --candidate N forces one; otherwise the judge scores every candidate
         and the highest-scoring one becomes the champion (autonomous "pick the
         best raw candidate, then refine it"). This is the default for Z-Image
         when no A pick exists yet.
    Returns (champion_path|None, champion_score|None). A preset score is only
    returned when the candidate was judged during selection (so refine_shot can
    reuse it as the gen-0 baseline instead of re-scoring the same bytes)."""
    nn = f"{shot['num']:02d}"
    if args.champion:
        p = Path(args.champion)
        return (p, None) if p.exists() else (None, None)

    assigned = md.parent / (f"shot{nn}.png" if args.model == "sdxl" else f"shot{nn}_A.png")
    use_candidates = args.from_candidates == "always" or (
        args.from_candidates == "auto" and not assigned.exists())
    if not use_candidates:
        return (assigned, None) if assigned.exists() else (None, None)

    cands = candidate_files(md, nn)
    if not cands:
        return (assigned, None) if assigned.exists() else (None, None)

    if args.candidate:
        chosen = cands[0].parent / f"cand_{args.candidate:02d}.png"
        return (chosen, None) if chosen.exists() else (None, None)

    print(f"  selecting the best of {len(cands)} raw candidate(s) with the "
          f"{args.judge} judge (no A pick yet)...")
    best_path, best_score = None, None
    for c in cands:
        sc = J.judge_image(c, intent, backend=args.judge, ref_images=thumbs,
                           tag=f"shot{nn}_sel_{c.stem}")
        print(f"     {c.name}: total {sc['total']:.1f}")
        if best_score is None or sc["total"] > best_score["total"]:
            best_path, best_score = c, sc
    print(f"  champion = {best_path.name} (best raw candidate, total {best_score['total']:.1f})")
    return best_path, best_score


def refine_shot(shot, md, comfy, args, out_dir: Path) -> dict | None:
    nn = f"{shot['num']:02d}"
    shot_dir = out_dir / f"shot{nn}"
    shot_dir.mkdir(parents=True, exist_ok=True)
    locked = args.locked.split(",") if args.locked else J.LOCKED_DEFAULT
    intent = shot["intent"]

    # ---- dry run: just dump one img2img graph and bail ----
    if args.dry_run:
        # synthesize placeholder refs so the dumped SDXL graph shows the full
        # IP-Adapter identity-lock chain a real run would build.
        stub = {r["name"]: {"refs": [f"<seed:{r['name']}>"],
                            "mask": (None if r["region"] == "full" else f"<mask:{r['region']}>")}
                for r in shot["refs"]}
        graph = build_img2img(shot, "CHAMPION.png", stub, "<edit_instructions>",
                              args.denoise, 0, args)
        (shot_dir / "api_refine.json").write_text(json.dumps(graph, indent=2), encoding="utf-8")
        print(f"  [dry-run] wrote {(shot_dir/'api_refine.json').relative_to(md.parent)} "
              f"({len(graph)} nodes)")
        return None

    thumbs = identity_thumbs(shot, args.ref_size)
    champ_path, preset_score = select_champion(shot, md, args, thumbs, intent)
    if not champ_path or not champ_path.exists():
        print(f"  ! no champion image for shot {nn} (no assigned render and no raw "
              f"candidates); render it first (run_book.py) or pass --champion. Skipping.")
        return None

    # working copy of the champion lives in the refine dir; gen0 is the baseline.
    # Reuse the selection score if we already judged this image while picking it.
    work = shot_dir / "gen00_champion.png"
    shutil.copyfile(champ_path, work)
    champ_score = preset_score or J.judge_image(work, intent, backend=args.judge,
                                                ref_images=thumbs, tag=f"shot{nn}_gen00")
    print(f"  champion {champ_path.name}: total {champ_score['total']:.1f}/"
          f"{J.MAX_TOTAL:.0f}  {champ_score['scores']}")

    led = {"shot": nn, "label": shot["label"], "model": args.model,
           "judge": args.judge, "locked": locked, "margin": args.margin,
           "tolerance": args.tolerance, "source_champion": str(champ_path.name),
           "generations": [{"gen": 0, "file": work.name, "scores": champ_score["scores"],
                            "total": champ_score["total"], "kept": True,
                            "critique": champ_score.get("critique", "")}]}

    uploaded = upload_refs(comfy, shot, args)
    plateau = 0

    for gen in range(1, args.max_generations + 1):
        if champ_score["total"] >= args.target:
            print(f"  target {args.target} reached — stopping.")
            break
        edit = champ_score.get("edit_instructions", "")
        denoise = max(0.15, min(0.7, float(champ_score.get("suggested_denoise", args.denoise))))
        champ_up = comfy.upload(f"champ_shot{nn}_g{gen}_{uuid.uuid4().hex[:6]}.png", work.read_bytes())
        print(f"  -- generation {gen}: {args.challengers} challenger(s) "
              f"@ denoise {denoise:.2f}; fix -> \"{(edit or '(none)')[:70]}\"")

        challengers = []
        for k in range(args.challengers):
            seed = random.randint(0, 2**32 - 1)
            graph = build_img2img(shot, champ_up, uploaded, edit, denoise, seed, args)
            blobs = Z.queue_and_collect(comfy, graph)
            if not blobs:
                print("     ! no image returned — check ComfyUI logs "
                      "(missing model / IP-Adapter node?)")
                break
            cfile = shot_dir / f"gen{gen:02d}_c{k+1:02d}.png"
            cfile.write_bytes(blobs[0])
            sc = J.judge_image(cfile, intent, backend=args.judge, ref_images=thumbs,
                               prior=champ_score, tag=f"shot{nn}_gen{gen:02d}_c{k+1}")
            challengers.append({"file": cfile.name, "path": cfile, "seed": seed,
                                "scores": sc["scores"], "total": sc["total"],
                                "critique": sc.get("critique", ""),
                                "edit_instructions": sc.get("edit_instructions", ""),
                                "suggested_denoise": sc.get("suggested_denoise", args.denoise)})
            print(f"     {cfile.name}: total {sc['total']:.1f}  {sc['scores']}")

        if not challengers:
            break
        best = max(challengers, key=lambda c: c["total"])
        promote, reason = gate(best, champ_score, locked, args.margin, args.tolerance)
        print(f"     best = {best['file']} ({best['total']:.1f}); "
              f"{'PROMOTE' if promote else 'reject'} — {reason}")

        if promote:
            shutil.copyfile(best["path"], work)
            champ_score = {"scores": best["scores"], "total": best["total"],
                           "critique": best["critique"],
                           "edit_instructions": best["edit_instructions"],
                           "suggested_denoise": best["suggested_denoise"]}
            plateau = 0
        else:
            plateau += 1

        led["generations"].append({
            "gen": gen, "denoise": denoise, "edit_instructions": edit,
            "challengers": [{kk: vv for kk, vv in c.items() if kk != "path"} for c in challengers],
            "promoted": promote, "promoted_from": best["file"] if promote else None,
            "reason": reason, "champion_total_after": champ_score["total"],
        })
        if plateau >= args.plateau:
            print(f"  plateau ({plateau} gen(s) with no improvement) — stopping.")
            break

    # ---- write the final champion ----
    final = md.parent / f"shot{nn}_refined.png"
    shutil.copyfile(work, final)
    led["final"] = {"file": final.name, "total": champ_score["total"],
                    "scores": champ_score["scores"],
                    "improved_over_source": round(
                        champ_score["total"] - led["generations"][0]["total"], 3)}
    (shot_dir / "refine.json").write_text(json.dumps(led, indent=2), encoding="utf-8")
    if args.overwrite:
        dest = md.parent / (f"shot{nn}.png" if args.model == "sdxl" else f"shot{nn}_A.png")
        shutil.copyfile(work, dest)
        print(f"  overwrote {dest.name} with the refined champion")
    print(f"  -> {final.name}  (total {led['generations'][0]['total']:.1f} "
          f"-> {champ_score['total']:.1f}, +{led['final']['improved_over_source']:.1f})")
    return led


# ---------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chapter", required=True,
                    help="'Book 1/Chapter NN - Title' or a path to the prompt .md")
    ap.add_argument("--model", choices=["sdxl", "zimage"], default="sdxl",
                    help="which backend's images to refine (default sdxl)")
    ap.add_argument("--comfy-url", default="http://127.0.0.1:8188")
    ap.add_argument("--checkpoint", default=None,
                    help="override the per-model default checkpoint")
    ap.add_argument("--only", type=int, default=0, help="refine only this shot number")
    ap.add_argument("--champion", default="",
                    help="explicit champion image path (else the assigned render, "
                         "else the best raw candidate — see --from-candidates)")
    ap.add_argument("--from-candidates", choices=["auto", "always", "never"], default="auto",
                    help="when to start from the raw best-of-N candidates instead of the "
                         "assigned shotNN.png / shotNN_A.png. auto (default): only when no "
                         "assigned render exists yet (so Z-Image refines pre-assignment); "
                         "always: even if an A pick exists; never: require the assigned render")
    ap.add_argument("--candidate", type=int, default=0,
                    help="force this candidate index (cand_NN.png) as the champion instead of "
                         "letting the judge pick the best raw candidate")

    # loop controls
    ap.add_argument("--challengers", type=int, default=4, help="renders per generation")
    ap.add_argument("--max-generations", type=int, default=3, help="hill-climb steps")
    ap.add_argument("--denoise", type=float, default=0.40,
                    help="default img2img denoise (the judge can override per pass)")
    ap.add_argument("--target", type=float, default=92.0,
                    help=f"stop a shot once its total reaches this (max {J.MAX_TOTAL:.0f})")
    ap.add_argument("--plateau", type=int, default=2,
                    help="stop after this many generations with no promotion")
    ap.add_argument("--margin", type=float, default=0.5,
                    help="a challenger must beat the champion's total by at least this")
    ap.add_argument("--tolerance", type=int, default=0,
                    help="allowed drop on a locked dimension before it counts as regression")
    ap.add_argument("--locked", default="",
                    help="comma-separated locked dimensions (default: "
                         + ",".join(J.LOCKED_DEFAULT) + ")")
    ap.add_argument("--overwrite", action="store_true",
                    help="also overwrite shotNN.png / shotNN_A.png in place when improved")

    # judging
    ap.add_argument("--judge", choices=["claude", "manifest", "heuristic"], default="claude",
                    help="visual judge backend (default claude — autonomous)")
    ap.add_argument("--judge-model", default=J.JUDGE_MODEL)

    # backend knobs (mirror generate.py / zimage_curate.py)
    ap.add_argument("--ref-size", type=int, default=512)
    ap.add_argument("--ip-preset", default="PLUS (high strength)", help="[sdxl] IP-Adapter preset")
    ap.add_argument("--steps", type=int, default=30, help="[sdxl] sampler steps")
    ap.add_argument("--cfg", type=float, default=5.0, help="[sdxl] CFG")
    ap.add_argument("--sampler", default="dpmpp_2m_sde_gpu", help="[sdxl] sampler")
    ap.add_argument("--scheduler", default="karras", help="[sdxl] scheduler")
    ap.add_argument("--use-loras", action="store_true", help="[zimage] load per-character LoRAs")

    ap.add_argument("--dry-run", action="store_true",
                    help="build + dump one img2img graph per shot; render/judge nothing")
    args = ap.parse_args()

    if args.checkpoint is None:
        args.checkpoint = ("eventHorizon_xlV60.safetensors" if args.model == "sdxl"
                           else Z.DEFAULT_CHECKPOINT)
    J.JUDGE_MODEL = args.judge_model

    md, shots = load_shots(args)
    if args.only:
        shots = [s for s in shots if s["num"] == args.only]
    out_dir = md.parent / REFINE_DIRNAME
    print(f"Refining {len(shots)} shot(s) from {md}  (model={args.model}, "
          f"judge={args.judge}, checkpoint={args.checkpoint})")

    comfy = None if args.dry_run else G.Comfy(args.comfy_url)
    summaries = []
    for shot in shots:
        print(f"\n=== Shot {shot['num']:02d} :: {shot['label']}  ({shot['width']}x{shot['height']}) ===")
        led = refine_shot(shot, md, comfy, args, out_dir)
        if led:
            summaries.append((shot["num"], led["generations"][0]["total"], led["final"]["total"]))

    if summaries:
        print("\nSummary (source -> refined):")
        for n, before, after in summaries:
            print(f"  shot{n:02d}: {before:.1f} -> {after:.1f}  (+{after-before:.1f})")
    print(f"\nDone. Refinement artifacts + ledgers under "
          f"{out_dir.relative_to(G.GENERATED) if str(out_dir).startswith(str(G.GENERATED)) else out_dir}/")


if __name__ == "__main__":
    main()
