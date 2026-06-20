#!/usr/bin/env bash
# RUN ON THE POD. Prove the box can actually render before you start an unattended batch:
# the GPU is visible, PyTorch sees CUDA, generate.py's deps import, and the ComfyUI HTTP
# API answers. Native run -- no Docker (same convention as the cloud_gpu_audit pods).
#
# Adapted from the audio repo's verify_gpu.sh; rewritten for the native ComfyUI image
# stack (no docker compose, no CTranslate2). Reads COMFY_URL from .env if present.
set -euo pipefail
cd "$(dirname "$0")/.."
COMFY_URL="${COMFY_URL:-http://127.0.0.1:8188}"
[ -f .env ] && { set -a; . ./.env; set +a; }
COMFY_URL="${COMFY_URL:-http://127.0.0.1:8188}"

echo "== nvidia-smi =="
nvidia-smi

echo
echo "== PyTorch CUDA visibility =="
python - <<'PY'
import sys
try:
    import torch
except Exception as e:
    print("torch not importable:", e); sys.exit(1)
ok = torch.cuda.is_available()
print("torch", torch.__version__, "· CUDA available:", ok,
      "·", (torch.cuda.get_device_name(0) if ok else "no device"))
sys.exit(0 if ok else 1)
PY

echo
echo "== generate.py / zimage_curate.py runtime deps (requests, pillow) =="
python -c "import requests, PIL; from PIL import Image; print('requests + pillow OK')"

echo
echo "== ComfyUI API reachable at $COMFY_URL =="
# /system_stats is a cheap, always-present ComfyUI endpoint.
curl -fsS "$COMFY_URL/system_stats" >/dev/null \
  && echo "ComfyUI responding at $COMFY_URL" \
  || { echo "ComfyUI NOT reachable at $COMFY_URL — start it: python main.py --listen 0.0.0.0 --port 8188" >&2; exit 1; }

echo
echo "GPU + ComfyUI OK. Safe to run:  python preflight.py && python run_book.py --comfy-url $COMFY_URL ..."
