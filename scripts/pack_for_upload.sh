#!/usr/bin/env bash
# RUN ON YOUR LOCAL MACHINE. Ship the whole batch bundle to the rented pod in one shot:
# the scripts (run_book.py / zimage_curate.py / generate.py / preflight.py) AND the image
# inputs ("Generated Images/" = prompts + seed images). This is the "everything needed to
# run" upload; push_prompts_and_seeds.sh is the narrower "just the inputs" push you use to
# top up between runs.
#
# Adapted from the audio repo's pack_for_upload.sh, rewritten for images. Reads
# REMOTE_SSH / REMOTE_DIR from .env (cp config/.env.example .env first):
#
#   REMOTE_SSH=root@1.2.3.4
#   REMOTE_DIR=/workspace/cloud-image-batch-generator
#
# Layout pushed:
#   ./*.py, WHOLE-BOOK-RUN.md        ->  $REMOTE_DIR/            (the batch scripts)
#   "<IMAGE_SRC_ROOT>"               ->  $REMOTE_DIR/Generated Images/   (inputs)
# Never pushes generated output (shot*.png, _candidates/) back up.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo "create .env first:  cp config/.env.example .env" >&2; exit 1; }
set -a; . ./.env; set +a

: "${REMOTE_SSH:?set REMOTE_SSH=user@host in .env}"
: "${REMOTE_DIR:?set REMOTE_DIR=... in .env}"
IMAGE_SRC_ROOT="${IMAGE_SRC_ROOT:-../RoadBeneathDragonsWings/Generated Images}"

echo "== creating remote dir =="
ssh "$REMOTE_SSH" "mkdir -p '$REMOTE_DIR/Generated Images'"

echo "== uploading batch scripts -> $REMOTE_SSH:$REMOTE_DIR =="
rsync -avhP --exclude '__pycache__' --exclude '.DS_Store' \
  ./run_book.py ./zimage_curate.py ./generate.py ./preflight.py ./WHOLE-BOOK-RUN.md \
  "$REMOTE_SSH:$REMOTE_DIR/"

if [ -d "$IMAGE_SRC_ROOT" ]; then
  echo "== uploading image inputs -> $REMOTE_SSH:$REMOTE_DIR/Generated Images =="
  rsync -avhP --prune-empty-dirs --exclude '__pycache__' --exclude '.DS_Store' \
    --include '*/' \
    --include 'image-prompts.zimage.md' --include 'image-prompts.cinema.md' \
    --include 'seed images/***' \
    --exclude 'shot*.png' --exclude '_candidates/***' --exclude '*' \
    "$IMAGE_SRC_ROOT/" "$REMOTE_SSH:$REMOTE_DIR/Generated Images/"
else
  echo "(IMAGE_SRC_ROOT '$IMAGE_SRC_ROOT' not found — skipping inputs; set it in .env)"
fi

echo "done. On the pod: stand up ComfyUI, then  python preflight.py && python run_book.py ..."
