#!/usr/bin/env bash
# RUN ON YOUR LOCAL MACHINE. Pull back EVERY generated image after a pod batch -- the
# heavy, opt-in pull. This brings down the full _candidates/ render piles (the best-of-N
# for each shot), the contact sheets, the upscales, the A/B finals, the SDXL whole-book
# finals, AND the candidates.json ledgers. Use this when you want to re-judge the picks
# yourself or archive everything; for the normal case (just the chosen A/B) use the much
# lighter pull_ab.sh.
#
# Heavy transfer warning: 10 candidates/shot x hundreds of shots = thousands of PNGs and
# many GB. Opt-in on purpose.
#
# Modeled on the audio repo's fetch_results.sh, rewritten for images. Reads REMOTE_SSH /
# REMOTE_DIR from .env (cp config/.env.example .env first):
#
#   REMOTE_SSH=root@1.2.3.4
#   REMOTE_DIR=/workspace/cloud-image-batch-generator
#
# Pulls  pod -> local, ALL images, chapter tree preserved:
#   $REMOTE_DIR/Generated Images/  ->  <IMAGE_DEST_ROOT>/
#     <Book>/<Chapter ...>/shotNN.png                       SDXL whole-book finals
#     <Book>/<Chapter ...>/shotNN_A.png / shotNN_B.png      curated hero/alternate
#     <Book>/<Chapter ...>/_candidates/shotNN/cand_01..NN.png   the best-of-N renders
#     <Book>/<Chapter ...>/_candidates/shotNN/up_cNN.png        upscales of the picks
#     <Book>/<Chapter ...>/_candidates/shotNN/_contact.png      labelled contact sheet
#     <Book>/<Chapter ...>/_candidates/candidates.json          provenance ledger
#
# IMAGE_DEST_ROOT defaults to ./pulled-all. No --delete: never removes local files.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo "create .env first:  cp config/.env.example .env" >&2; exit 1; }
set -a; . ./.env; set +a

: "${REMOTE_SSH:?set REMOTE_SSH=user@host in .env}"
: "${REMOTE_DIR:?set REMOTE_DIR=... in .env}"
IMAGE_DEST_ROOT="${IMAGE_DEST_ROOT:-./pulled-all}"
mkdir -p "$IMAGE_DEST_ROOT"

# Everything image-shaped: all PNGs (finals + candidates + upscales + contact sheets)
# and the JSON ledgers. Keep the tree; exclude only editor/OS junk.
RSYNC=(rsync -avhP --prune-empty-dirs
  --exclude '__pycache__' --exclude '.DS_Store'
  --include '*/'
  --include '*.png'
  --include '*.json'
  --exclude '*')

echo "== pulling ALL generated images (candidates, upscales, contact sheets, finals, ledgers) =="
echo "   -> $IMAGE_DEST_ROOT   (this can be many GB)"
"${RSYNC[@]}" "$REMOTE_SSH:$REMOTE_DIR/Generated Images/" "$IMAGE_DEST_ROOT/"

echo
echo "done."
echo "  all candidates :  $IMAGE_DEST_ROOT/<Book>/<Chapter ...>/_candidates/shotNN/cand_*.png"
echo "  contact sheets :  .../_candidates/shotNN/_contact.png"
echo "  A/B finals     :  .../shotNN_A.png  (+ _B.png)   ·  SDXL finals: shotNN.png"
echo "(only need the chosen A/B? the lighter  ./scripts/pull_ab.sh  is the normal pull.)"
