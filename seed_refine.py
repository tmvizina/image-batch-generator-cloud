#!/usr/bin/env python3
"""
seed_refine.py — turn the limited, rough seed images you already have (the earlier
GPT/DALL·E generations) into clean, on-model, **cinema-grade production seeds** that
IP-Adapter / LoRA training can lean on for the whole-book run.

It's an img2img refine: for each existing image in seed images/<Character>/ it runs a
controlled repaint (low/medium denoise, default 0.45) through a photoreal SDXL
checkpoint on the pod's ComfyUI, steered by a per-character **seed-upgrade prompt
template** (samples/seed-prompts/<Character>.md). The template's identity lock keeps
the face/build/continuity fixed; the cinema-realism language ("film still, ARRI
Alexa, soft key, skin pores, natural grain…") lifts the GPT seed to production
fidelity. An optional upscale-model pass delivers a crisp high-res seed.

Low denoise = stays true to your GPT seed (recommended for identity). Higher denoise
= more cinematic but more drift — push it only if the GPT seed is rough and the
template's identity lock is strong.

Outputs land in seed images/<Character>/_cinema/up_<stem>.png — NON-destructive; your
originals are untouched. You then eyeball them and copy the on-model winners up into
seed images/<Character>/ (a bad seed poisons the IP-Adapter average — curate hard).

This is the pod-side worker; the local orchestrator drives it as the opt-in "seeds"
phase (python orchestrate.py --config run.toml --only seeds). Reuses generate.py's
ComfyUI client + repo layout, so it's the same native, no-Docker path.

Requirements (pip install --break-system-packages if needed): requests, pillow

Examples:
    # dry-run: build + dump the img2img graph for each seed, render nothing
    python seed_refine.py --character Charlie --dry-run

    # refine every Charlie seed against the pod's ComfyUI
    python seed_refine.py --character Charlie --comfy-url http://127.0.0.1:8188 \
        --checkpoint juggernautXL_v9.safetensors --denoise 0.45
"""
from __future__ import annotations

import argparse
import io
import json
import random
import sys
import uuid
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))
import generate as G  # noqa: E402  (Comfy, char_folder, SEED_ROOT, VALID_EXT, expand_base, _section)

CINEMA_DIRNAME = "_cinema"


# ---------------------------------------------------------------------------
# per-character seed-upgrade prompt template
# ---------------------------------------------------------------------------
def resolve_template(prompts_dir: str, character: str) -> Path:
    p = Path(prompts_dir) / f"{character}.md"
    if p.exists():
        return p
    p2 = SCRIPT_DIR / prompts_dir / f"{character}.md"
    if p2.exists():
        return p2
    sys.exit(f"no seed-upgrade template for {character}: looked for {p}\n"
             f"  write samples/seed-prompts/{character}.md (see samples/seed-prompts/seed-upgrade.md "
             f"for the format and the Charlie example).")


def parse_template(md: Path, args) -> dict:
    raw = md.read_text(encoding="utf-8")
    pos = G._section(raw, "**Prompt:**", ["**Negative:**", "**Refine", "\n---"])
    neg = G._section(raw, "**Negative:**", ["**Refine", "\n---", "\n## "])
    settings = G._section(raw, "**Refine settings:**", ["\n---", "\n## "])
    # template settings override the CLI defaults when present
    import re
    den = re.search(r"denoise\s*([0-9.]+)", settings, re.I)
    stp = re.search(r"(\d+)\s*steps", settings, re.I)
    cfg = re.search(r"cfg\s*([0-9.]+)", settings, re.I)
    return {
        "positive": " ".join(pos.split()),
        "negative": G.expand_base(" ".join(neg.split())),
        "denoise": float(den.group(1)) if den else args.denoise,
        "steps": int(stp.group(1)) if stp else args.steps,
        "cfg": float(cfg.group(1)) if cfg else args.cfg,
    }


# ---------------------------------------------------------------------------
# load source seeds (preserve aspect; resize longest side to the work size)
# ---------------------------------------------------------------------------
def load_seeds(folder: Path, work: int):
    from PIL import Image
    if not folder.is_dir():
        sys.exit(f"seed folder missing: {folder}")
    out = []
    for f in sorted(folder.iterdir()):
        if f.suffix.lower() not in G.VALID_EXT or f.parent.name == CINEMA_DIRNAME:
            continue
        im = Image.open(f).convert("RGB")
        scale = work / max(im.size)
        if scale < 1.0:
            im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
        # SDXL VAE wants dims divisible by 8
        w, h = (im.width // 8) * 8, (im.height // 8) * 8
        if (w, h) != im.size:
            im = im.crop((0, 0, w, h))
        buf = io.BytesIO()
        im.save(buf, format="PNG")
        out.append((f.stem, buf.getvalue()))
    return out


# ---------------------------------------------------------------------------
# img2img refine graph
# ---------------------------------------------------------------------------
def build_refine_graph(image_name: str, tpl: dict, seed: int, args) -> dict:
    g, nid = {}, [0]

    def add(class_type, inputs):
        nid[0] += 1
        k = str(nid[0])
        g[k] = {"class_type": class_type, "inputs": inputs}
        return k

    ckpt = add("CheckpointLoaderSimple", {"ckpt_name": args.checkpoint})
    li = add("LoadImage", {"image": image_name})
    enc = add("VAEEncode", {"pixels": [li, 0], "vae": [ckpt, 2]})
    pos = add("CLIPTextEncode", {"text": tpl["positive"], "clip": [ckpt, 1]})
    neg = add("CLIPTextEncode", {"text": tpl["negative"], "clip": [ckpt, 1]})
    ks = add("KSampler", {
        "model": [ckpt, 0], "positive": [pos, 0], "negative": [neg, 0], "latent_image": [enc, 0],
        "seed": seed, "steps": tpl["steps"], "cfg": tpl["cfg"],
        "sampler_name": args.sampler, "scheduler": args.scheduler, "denoise": tpl["denoise"],
    })
    img = [add("VAEDecode", {"samples": [ks, 0], "vae": [ckpt, 2]}), 0]
    if args.upscale_model.lower() != "none":
        um = add("UpscaleModelLoader", {"model_name": args.upscale_model})
        img = [add("ImageUpscaleWithModel", {"upscale_model": [um, 0], "image": img}), 0]
    add("SaveImage", {"images": img, "filename_prefix": f"seed_{args.character}"})
    return g


# ---------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--character", required=True, help="seed images/<Character>/ to upgrade")
    ap.add_argument("--prompts-dir", default="samples/seed-prompts",
                    help="dir holding the per-character <Character>.md templates")
    ap.add_argument("--comfy-url", default="http://127.0.0.1:8188")
    ap.add_argument("--checkpoint", default="juggernautXL_v9.safetensors",
                    help="photoreal SDXL checkpoint for the refine pass")
    ap.add_argument("--denoise", type=float, default=0.45,
                    help="img2img strength: lower = truer to the GPT seed, higher = more cinematic (default 0.45)")
    ap.add_argument("--steps", type=int, default=30)
    ap.add_argument("--cfg", type=float, default=5.0)
    ap.add_argument("--sampler", default="dpmpp_2m_sde_gpu")
    ap.add_argument("--scheduler", default="karras")
    ap.add_argument("--work-size", type=int, default=1024,
                    help="resize the longest side of each seed to this before refining (default 1024)")
    ap.add_argument("--upscale-model", default="4x-UltraSharp.pth",
                    help="upscale model in models/upscale_models/ applied after the refine, or 'none'")
    ap.add_argument("--seed", type=int, default=-1, help="-1 = random per image")
    ap.add_argument("--dry-run", action="store_true", help="build + dump graphs; render nothing")
    args = ap.parse_args()

    template = resolve_template(args.prompts_dir, args.character)
    tpl = parse_template(template, args)
    folder = G.char_folder(f"seed images/{args.character}/")
    seeds = load_seeds(folder, args.work_size)
    if not seeds:
        sys.exit(f"no source seed images in {folder} (only {CINEMA_DIRNAME}/ outputs?).")
    out_dir = folder / CINEMA_DIRNAME
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"{args.character}: {len(seeds)} seed(s) from {folder.name}/ · template {template.name} · "
          f"denoise {tpl['denoise']} · steps {tpl['steps']} · cfg {tpl['cfg']}")

    comfy = None if args.dry_run else G.Comfy(args.comfy_url)
    for stem, data in seeds:
        seed = args.seed if args.seed >= 0 else random.randint(0, 2**32 - 1)
        if args.dry_run:
            graph = build_refine_graph("PLACEHOLDER.png", tpl, seed, args)
            (out_dir / f"api_up_{stem}.json").write_text(json.dumps(graph, indent=2), encoding="utf-8")
            print(f"  [dry-run] wrote api_up_{stem}.json ({len(graph)} nodes)")
            continue
        uploaded = comfy.upload(f"seedsrc_{args.character}_{stem}_{uuid.uuid4().hex[:6]}.png", data)
        graph = build_refine_graph(uploaded, tpl, seed, args)
        pid = comfy.queue(graph)
        hist = comfy.wait(pid)
        saved = False
        for node_out in hist.get("outputs", {}).values():
            for img in node_out.get("images", []):
                blob = comfy.fetch(img["filename"], img.get("subfolder", ""), img.get("type", "output"))
                dest = out_dir / f"up_{stem}.png"
                dest.write_bytes(blob)
                print(f"  upgraded {stem}  ->  {CINEMA_DIRNAME}/{dest.name}  (seed {seed})")
                saved = True
                break
            if saved:
                break
        if not saved:
            print(f"  ! no image returned for {stem} — check ComfyUI logs (missing checkpoint / upscale model?)")

    print(f"\nDone. Review {out_dir.relative_to(G.GENERATED)}/ and copy the on-model winners "
          f"up into seed images/{args.character}/ .")
    if args.dry_run:
        print("(dry-run: wrote api_up_*.json graphs, generated nothing)")


if __name__ == "__main__":
    main()
