#!/usr/bin/env bash
# RUN ON YOUR LOCAL MACHINE. Pull back ONLY the chosen A/B images after a pod batch
# -- the cheap, normal pull. For each shot the curate flow picks a hero (A) and an
# alternate (B); this fetches just those finals (shotNN_A.png / shotNN_B.png), the
# whole-book SDXL finals (shotNN.png from run_book.py), and the small candidates.json
# provenance ledgers -- and nothing else. The heavy _candidates/ render piles stay on
# the pod. Use pull_all_images.sh when you want every candidate too.
#
# Modeled on the audio repo's pull_audio.sh, rewritten for images. Reads REMOTE_SSH /
# REMOTE_DIR from .env (cp config/.env.example .env first):
#
#   REMOTE_SSH=root@1.2.3.4
#   REMOTE_DIR=/workspace/cloud-image-batch-generator
#
# Pulls  pod -> local, A/B finals + ledgers only, chapter tree preserved:
#   $REMOTE_DIR/Generated Images/  ->  <IMAGE_DEST_ROOT>/
#     <Book>/<Chapter ...>/shotNN_A.png   hero pick     (zimage_curate assign)
#     <Book>/<Chapter ...>/shotNN_B.png   alternate     (zimage_curate assign)
#     <Book>/<Chapter ...>/shotNN.png     SDXL whole-book final (run_book.py)
#     <Book>/<Chapter ...>/_candidates/candidates.json  decision provenance
#
# IMAGE_DEST_ROOT defaults to ./pulled (keeps the pod's tree out of your repo); set it
# to the manuscript repo's "Generated Images" to land finals next to their chapters.
# No --delete: never removes local files; safe to run repeatedly between batches.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo "create .env first:  cp config/.env.example .env" >&2; exit 1; }
set -a; . ./.env; set +a

: "${REMOTE_SSH:?set REMOTE_SSH=user@host in .env}"
: "${REMOTE_DIR:?set REMOTE_DIR=... in .env}"
IMAGE_DEST_ROOT="${IMAGE_DEST_ROOT:-./pulled}"
mkdir -p "$IMAGE_DEST_ROOT"

# A/B finals + plain SDXL finals + the small JSON ledgers. Exclude the candidate piles
# and contact sheets; prune dirs that end up empty so you get a clean finals-only tree.
RSYNC=(rsync -avhP --prune-empty-dirs
  --include '*/'
  --include 'shot[0-9][0-9]_A.png'
  --include 'shot[0-9][0-9]_B.png'
  --include 'shot[0-9][0-9].png'
  --include 'candidates.json'
  --exclude 'cand_*.png'
  --exclude '_contact.png'
  --exclude 'up_c*.png'
  --exclude '*')

echo "== pulling A/B finals + ledgers -> $IMAGE_DEST_ROOT =="
"${RSYNC[@]}" "$REMOTE_SSH:$REMOTE_DIR/Generated Images/" "$IMAGE_DEST_ROOT/"

echo
echo "done."
echo "  hero / alternate :  $IMAGE_DEST_ROOT/<Book>/<Chapter ...>/shotNN_A.png  (+ _B.png)"
echo "  SDXL finals      :  $IMAGE_DEST_ROOT/<Book>/<Chapter ...>/shotNN.png"
echo "  decisions        :  .../_candidates/candidates.json"
echo "(want every candidate, not just A/B? use  ./scripts/pull_all_images.sh )"
