#!/usr/bin/env python3
"""
estimate_storage.py — answer ONE question before you rent a pod or kick off a run:
**will the images this batch produces actually fit on my local disk when I pull them
back?**

A whole-book Z-Image run at 10 candidates/shot is thousands of PNGs and can be many
GB. This counts every shot across the book (locally, no GPU, no pod), multiplies by
the per-image average sizes for the pull flow you've chosen (A/B-only vs. every
candidate), adds a safety margin, and compares the total to the FREE space on the
volume your pulled output will land on (local.dest_root).

If it won't fit it prints a loud CLEAR-SPACE alert and exits non-zero, so the
orchestrator can refuse to start the run before any pod time (or your evening) is
spent. orchestrate.py calls this FIRST; you can also run it by hand:

    python estimate_storage.py --config run.toml
    python estimate_storage.py --config run.toml --pull all     # check the heavy pull
    python estimate_storage.py --config run.toml --dest /Volumes/Big   # check another disk

Exit code 0 = fits, 1 = would NOT fit (clear space), 2 = config/usage error.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover
    try:
        import tomli as tomllib  # type: ignore
    except ModuleNotFoundError:
        sys.exit("estimate_storage.py needs Python 3.11+ (stdlib tomllib) "
                 "or `pip install tomli` on older Pythons.")

GB = 1024 ** 3
MB = 1024 ** 2

# which prompt file backs each model (mirrors run_book.py's MODEL_CFG)
MODEL_GLOB = {
    "zimage": "image-prompts.zimage.md",
    "sdxl": "image-prompts.cinema.md",
}


def load_config(path: Path) -> dict:
    if not path.exists():
        sys.exit(f"config not found: {path}  (cp config/run.example.toml run.toml)")
    with path.open("rb") as f:
        return tomllib.load(f)


def count_shots(src_root: Path, model: str, only_book: str = "") -> list[tuple[str, int]]:
    """[(chapter_relpath, shot_count)] for every prompt file of this model under src_root."""
    glob = MODEL_GLOB.get(model)
    if not glob:
        sys.exit(f"unknown model '{model}' (expected zimage or sdxl)")
    if not src_root.is_dir():
        sys.exit(f"local.src_root not found: {src_root}\n"
                 f"  point it at the manuscript repo's 'Generated Images/' dir in your config.")
    out = []
    for md in sorted(src_root.rglob(glob)):
        rel = md.relative_to(src_root)
        if only_book and rel.parts[:1] != (only_book,):
            continue
        n = len(re.findall(r"(?m)^###\s+Shot\s+", md.read_text(encoding="utf-8")))
        out.append((str(rel.parent), n))
    return out


def bytes_per_shot(model: str, pull_mode: str, s: dict) -> float:
    """Average bytes a single shot contributes to the pull, given mode + sizes."""
    final = s["avg_final_mb"] * MB
    cand = s["avg_candidate_mb"] * MB
    up = s["avg_upscale_mb"] * MB
    contact = s["avg_contact_mb"] * MB
    ups = s["upscales_per_shot"]

    if pull_mode == "ab":
        if model == "sdxl":
            return final                      # one shotNN.png
        return 2 * final                      # shotNN_A + shotNN_B (+ tiny json, ignored)
    # pull_mode == "all"
    if model == "sdxl":
        return final                          # sdxl heavy pull is still just the finals
    return s["candidates"] * cand + ups * up + contact + 2 * final


def storage_defaults(cfg: dict) -> dict:
    st = dict(cfg.get("storage", {}))
    st.setdefault("avg_candidate_mb", 2.5)
    st.setdefault("avg_upscale_mb", 9.0)
    st.setdefault("avg_final_mb", 9.0)
    st.setdefault("avg_contact_mb", 1.5)
    st.setdefault("upscales_per_shot", 2)
    st.setdefault("safety_margin", 1.25)
    st.setdefault("min_free_gb_floor", 2.0)
    st["candidates"] = int(cfg.get("run", {}).get("candidates", 10))
    return st


def estimate(cfg: dict, *, model: str | None = None, pull_mode: str | None = None,
             dest_override: str | None = None, only_book: str | None = None) -> dict:
    """The reusable core. Returns a dict the orchestrator inspects (and 'ok')."""
    run = cfg.get("run", {})
    local = cfg.get("local", {})
    model = model or run.get("model", "zimage")
    pull_mode = pull_mode or cfg.get("pull", {}).get("mode", "ab")
    only_book = (only_book if only_book is not None else run.get("only_book", "")) or ""
    if pull_mode not in ("ab", "all"):
        sys.exit(f"pull.mode must be 'ab' or 'all', got '{pull_mode}'")

    src_root = Path(local.get("src_root", ".")).expanduser()
    dest = Path(dest_override or local.get("dest_root", "./pulled")).expanduser()
    st = storage_defaults(cfg)

    chapters = count_shots(src_root, model, only_book)
    total_shots = sum(n for _, n in chapters)
    per = bytes_per_shot(model, pull_mode, st)
    raw = total_shots * per
    needed = raw * float(st["safety_margin"])

    # free space on the volume that will actually hold dest (walk up to an existing parent)
    probe = dest
    while not probe.exists():
        if probe.parent == probe:
            break
        probe = probe.parent
    free = shutil.disk_usage(probe).free if probe.exists() else 0
    floor = float(st["min_free_gb_floor"]) * GB
    ok = free >= max(needed, floor)

    return {
        "ok": ok,
        "model": model, "pull_mode": pull_mode, "only_book": only_book,
        "chapters": chapters, "n_chapters": len(chapters), "total_shots": total_shots,
        "bytes_per_shot": per, "raw_bytes": raw, "needed_bytes": needed,
        "safety_margin": float(st["safety_margin"]),
        "dest": str(dest), "probe": str(probe),
        "free_bytes": free, "floor_bytes": floor,
        "shortfall_bytes": max(0.0, max(needed, floor) - free),
    }


def human(n: float) -> str:
    return f"{n / GB:.2f} GB" if n >= GB else f"{n / MB:.0f} MB"


def report(e: dict) -> None:
    print(f"\nStorage estimate · model={e['model']} · pull={e['pull_mode']}"
          + (f" · {e['only_book']}" if e["only_book"] else " · whole book"))
    print(f"  {e['n_chapters']} chapter(s) · {e['total_shots']} shots "
          f"· ~{human(e['bytes_per_shot'])}/shot pulled")
    print(f"  estimated pull     : {human(e['raw_bytes'])}  "
          f"(×{e['safety_margin']:.2f} margin → need {human(e['needed_bytes'])})")
    print(f"  free on {e['probe']} : {human(e['free_bytes'])}")
    if e["ok"]:
        print(f"\n  OK — {human(e['free_bytes'])} free covers the ~{human(e['needed_bytes'])} this pull needs.")
    else:
        print("\n" + "!" * 72)
        print(f"  NOT ENOUGH SPACE — short by ~{human(e['shortfall_bytes'])}.")
        print(f"  CLEAR SPACE on {e['dest']} (or point local.dest_root at a bigger volume,")
        print(f"  or set pull.mode = \"ab\" for the light pull) BEFORE starting the run.")
        print("!" * 72)


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="run.toml", help="path to the TOML config (default run.toml)")
    ap.add_argument("--model", choices=["zimage", "sdxl"], default=None, help="override run.model")
    ap.add_argument("--pull", choices=["ab", "all"], default=None, help="override pull.mode")
    ap.add_argument("--dest", default=None, help="override local.dest_root (check a different disk)")
    ap.add_argument("--only-book", default=None, help="override run.only_book")
    args = ap.parse_args()

    cfg = load_config(Path(args.config))
    e = estimate(cfg, model=args.model, pull_mode=args.pull,
                 dest_override=args.dest, only_book=args.only_book)
    report(e)
    sys.exit(0 if e["ok"] else 1)


if __name__ == "__main__":
    main()
