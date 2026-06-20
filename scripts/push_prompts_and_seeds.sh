#!/usr/bin/env bash
# RUN ON YOUR LOCAL MACHINE. Push the prepared IMAGE inputs up to the rented pod
# before a batch run: the per-chapter prompt files (image-prompts.zimage.md /
# image-prompts.cinema.md) and the character "seed images/" reference folders. The
# pod's ComfyUI + run_book.py / zimage_curate.py read these straight from the pushed
# tree -- no Docker, native run (same convention as the cloud_gpu_audit pods).
#
# Modeled on the audio repo's push_audio.sh, rewritten for images. Reads REMOTE_SSH /
# REMOTE_DIR from .env (cp config/.env.example .env first):
#
#   REMOTE_SSH=root@1.2.3.4
#   REMOTE_DIR=/workspace/cloud-image-batch-generator
#
# Where the inputs live LOCALLY (override in .env if your layout differs):
#   IMAGE_SRC_ROOT  the manuscript repo's "Generated Images/" tree, which holds both
#                   <Book>/<Chapter ...>/image-prompts.*.md  AND  seed images/<Char>/
#                   default: ../RoadBeneathDragonsWings/Generated Images
#
# Pushes  local -> pod:$REMOTE_DIR/Generated Images/
#   <Book>/<Chapter ...>/image-prompts.zimage.md   (Z-Image prompts)
#   <Book>/<Chapter ...>/image-prompts.cinema.md   (SDXL prompts)
#   seed images/<Character>/*.png                  (IP-Adapter / LoRA identity refs)
#
# It does NOT push manuscript prose, and it does NOT push generated output (shot*.png,
# _candidates/) -- those flow the OTHER way, via pull_ab.sh / pull_all_images.sh.
# Safe to re-run: no --delete, so re-pushing only adds/updates inputs and never
# clobbers images the pod has generated.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo "create .env first:  cp config/.env.example .env" >&2; exit 1; }
set -a; . ./.env; set +a

: "${REMOTE_SSH:?set REMOTE_SSH=user@host in .env}"
: "${REMOTE_DIR:?set REMOTE_DIR=... in .env}"
IMAGE_SRC_ROOT="${IMAGE_SRC_ROOT:-../RoadBeneathDragonsWings/Generated Images}"

[ -d "$IMAGE_SRC_ROOT" ] || {
  echo "IMAGE_SRC_ROOT not found: $IMAGE_SRC_ROOT" >&2
  echo "point it at the manuscript repo's 'Generated Images/' dir in .env." >&2
  exit 1
}

# Push ONLY the inputs: every image-prompts.*.md, and the whole 'seed images/' tree.
# --prune-empty-dirs keeps the chapter tree but drops chapters that have no prompt.
RSYNC=(rsync -avhP --prune-empty-dirs
  --exclude '__pycache__' --exclude '.DS_Store'
  --include '*/'
  --include 'image-prompts.zimage.md'
  --include 'image-prompts.cinema.md'
  --include 'seed images/***'
  --exclude 'shot*.png'        # never push generated output back up
  --exclude '_candidates/***'  # candidates are pod-side output
  --exclude '*')

echo "== creating remote tree =="
ssh "$REMOTE_SSH" "mkdir -p '$REMOTE_DIR/Generated Images'"

echo "== pushing prompts + seed images -> $REMOTE_SSH:$REMOTE_DIR/Generated Images/ =="
"${RSYNC[@]}" "$IMAGE_SRC_ROOT/" "$REMOTE_SSH:$REMOTE_DIR/Generated Images/"

echo
echo "done. On the pod, validate then batch:"
echo "  python preflight.py --list                     # gate: every seed folder present?"
echo "  python run_book.py      --comfy-url http://127.0.0.1:8188 ...   # SDXL whole-book"
echo "  python zimage_curate.py render --chapter '...' ...             # Z-Image best-of-N"
echo "Pull results back with  ./scripts/pull_ab.sh  (or pull_all_images.sh)."
