#!/usr/bin/env python3
"""
preflight.py — validate the WHOLE book's image-generation prep LOCALLY, with no
GPU and no ComfyUI. Run this on your laptop before you ever rent a pod.

It finds every image-prompts.cinema.md under "Generated Images/", parses each the
*exact* way generate.py will on the pod (it imports generate.py's parser), and
reports:

  * how many chapters have prompts and how many shots total,
  * every character referenced and how many seed images back each one,
  * hard blockers that would waste pod time: a cinema.md that won't parse, a shot
    with no IP-Adapter refs, or a ref pointing at a MISSING / EMPTY seed folder,
  * soft warnings: a referenced character with only the single canonical seed
    (identity will be weaker — add turnaround angles).

Exit code is non-zero if there are hard blockers, so you can gate a pod run on it
(e.g. `python preflight.py && python run_book.py ...`).

    python image-generation/preflight.py            # summary + problems
    python image-generation/preflight.py --list     # per-chapter detail too
    python image-generation/preflight.py --min-seeds 3
"""
from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path

# Reuse generate.py's exact parsing so preflight == pod behavior.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import generate as G  # noqa: E402


def count_seed_images(folder: Path) -> int:
    if not folder.is_dir():
        return -1  # missing
    return sum(1 for f in folder.iterdir() if f.suffix.lower() in G.VALID_EXT)


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="print per-chapter detail")
    ap.add_argument("--min-seeds", type=int, default=2,
                    help="warn if a referenced character has fewer than this many "
                         "seed images (default 2)")
    args = ap.parse_args()

    files = sorted(G.GENERATED.rglob("image-prompts.cinema.md"))
    if not files:
        sys.exit("No image-prompts.cinema.md found under 'Generated Images/'. "
                 "Run the image-prompt-cinematographer skill first.")

    total_shots = 0
    char_refs: dict[str, int] = defaultdict(int)      # name -> times referenced
    char_spec: dict[str, str] = {}                    # name -> seed-folder spec
    folder_imgs: dict[str, int] = {}                  # spec -> image count (cache)
    blockers: list[str] = []
    warnings: list[str] = []
    per_chapter: list[tuple] = []

    for md in files:
        rel = md.parent.relative_to(G.GENERATED)
        try:
            shots = G.parse_shots(md)
        except Exception as e:  # noqa: BLE001
            blockers.append(f"{rel}: cinema.md failed to parse ({e})")
            continue
        if not shots:
            blockers.append(f"{rel}: no shots parsed (missing '### Shot' headers?)")
            continue

        existing = len(list(md.parent.glob("shot[0-9][0-9].png")))
        chap_chars: set[str] = set()
        for s in shots:
            total_shots += 1
            if not s["refs"]:
                warnings.append(f"{rel} · {s['label']}: no IP-Adapter references")
            for ref in s["refs"]:
                name = ref["name"]
                char_refs[name] += 1
                char_spec.setdefault(name, ref["folder"])
                chap_chars.add(name)
                spec = ref["folder"]
                if spec not in folder_imgs:
                    folder_imgs[spec] = count_seed_images(G.char_folder(spec))
                n = folder_imgs[spec]
                if n == -1:
                    blockers.append(f"{rel} · {name}: seed folder MISSING -> {spec}")
                elif n == 0:
                    blockers.append(f"{rel} · {name}: seed folder EMPTY -> {spec}")
        per_chapter.append((str(rel), len(shots), existing, sorted(chap_chars)))

    # ---- report -----------------------------------------------------------
    print(f"\nChapters with prompts : {len(per_chapter)}")
    print(f"Total shots           : {total_shots}")
    already = sum(1 for _, want, have, _ in per_chapter if have >= want and want)
    print(f"Chapters already rendered (resume-skippable): {already}\n")

    print("Characters referenced (seed images backing each):")
    for name in sorted(char_refs):
        n = folder_imgs.get(char_spec[name], -1)
        state = "MISSING" if n == -1 else (f"{n} img" + ("s" if n != 1 else ""))
        mark = ""
        if n == -1 or n == 0:
            mark = "  <-- BLOCKER"
        elif 0 < n < args.min_seeds:
            mark = "  <-- thin (add turnaround angles)"
        print(f"  {name:10s} refd in {char_refs[name]:3d} shots · {state}{mark}")

    if args.list:
        print("\nPer-chapter:")
        for rel, want, have, chars in per_chapter:
            tag = "ok " if have >= want and want else "   "
            print(f"  [{tag}] {have}/{want} shots · {rel}")
            print(f"         cast: {', '.join(chars) or '(none)'}")

    if warnings:
        print(f"\nWarnings ({len(warnings)}):")
        for w in warnings:
            print("  -", w)

    if blockers:
        print(f"\nBLOCKERS ({len(blockers)}) — fix before the pod run:")
        for b in blockers:
            print("  -", b)
        print("\nNOT READY.")
        sys.exit(1)

    print("\nREADY — every chapter parses and every referenced seed folder has images.")


if __name__ == "__main__":
    main()
