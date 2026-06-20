#!/usr/bin/env python3
"""
judge.py — the visual judge that lets the refinement loop run unattended.

`refine_loop.py` renders challengers; this module is the *eye* that decides
whether a render got better. For one image it returns a structured score on a
fixed rubric plus a concrete, actionable critique the loop feeds straight back
into the next img2img pass. Three interchangeable backends:

  claude     (default, autonomous) — Claude vision (claude-opus-4-8) inspects the
             render against the shot's textual intent AND the character seed
             images, and returns per-dimension scores + edit instructions as
             structured JSON. This is what makes the loop autonomous: no human
             in the picking step. Needs ANTHROPIC_API_KEY and the `anthropic`
             package; on a pod that means outbound HTTPS to api.anthropic.com.

  manifest   (human / skill in the loop) — writes a judge-request JSON next to
             the image and reads back a judge-response JSON. Lets the
             zimage-render-curator skill (or a person) score on the pod without
             an API key, at the cost of being non-autonomous.

  heuristic  (offline) — deterministic PIL metrics (sharpness / exposure /
             contrast). It cannot assess identity or prompt adherence, so it
             leaves those neutral. Use it to exercise the loop plumbing in
             --dry-run / tests, never to actually curate.

The rubric (DIMENSIONS / WEIGHTS / LOCKED_DEFAULT) lives here because the judge
owns scoring; refine_loop imports it so the graph builder and the gate agree on
exactly what "better" and "must not regress" mean.

Requirements: pillow always; anthropic only for backend="claude".
"""
from __future__ import annotations

import base64
import io
import json
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# The rubric — the single source of truth for "what good looks like".
# Each dimension is scored 0-10 (10 = ideal). artifacts_text is phrased so that
# HIGHER is always better (10 = no artifacts/text), keeping the weighted total
# monotonic with quality.
# ---------------------------------------------------------------------------
DIMENSIONS: dict[str, str] = {
    "prompt_adherence":
        "Does the image depict what the shot prompt describes — the right "
        "subjects, action, setting, props, camera and lighting? 10 = every "
        "beat present and correct; 0 = unrelated image.",
    "identity_fidelity":
        "Do the named characters match their seed/reference images — face, "
        "build, skin tone, hair, distinguishing features? 10 = unmistakably "
        "the same person/creature; 0 = wrong identity. Judge only characters "
        "that should be in frame.",
    "anatomy_hands_faces":
        "Anatomical correctness, especially hands, fingers, eyes and faces. "
        "10 = flawless; 0 = melted hands, extra limbs, distorted faces.",
    "composition_lighting":
        "Framing, balance, depth, and the believability/quality of the "
        "lighting. 10 = a cinematographer would keep it; 0 = flat, chaotic.",
    "photoreal_quality":
        "Photographic realism and material/texture fidelity (skin pores, "
        "fabric, metal, natural film grain). 10 = live-action still; "
        "0 = plastic, oversmoothed, render-looking.",
    "artifacts_text":
        "Freedom from artifacts. 10 = clean, no spurious text/watermarks/"
        "duplications/banding/JPEG noise; 0 = riddled with them.",
}

# Relative importance in the weighted total (max total = 10 * sum(weights)).
WEIGHTS: dict[str, float] = {
    "prompt_adherence":    2.0,
    "identity_fidelity":   2.0,
    "anatomy_hands_faces": 2.0,
    "composition_lighting": 1.0,
    "photoreal_quality":   1.5,
    "artifacts_text":      1.5,
}

# Dimensions a challenger is NOT allowed to regress on, even if its total is
# higher. These are the "story-breaking" axes: a prettier frame with the wrong
# face or melted hands is a regression, not an improvement.
LOCKED_DEFAULT: list[str] = ["identity_fidelity", "anatomy_hands_faces", "prompt_adherence"]

MAX_PER_DIM = 10
MAX_TOTAL = MAX_PER_DIM * sum(WEIGHTS.values())  # 100.0 with the defaults

JUDGE_MODEL = "claude-opus-4-8"


def weighted_total(scores: dict[str, float], weights: dict[str, float] | None = None) -> float:
    """Collapse per-dimension scores into one comparable number."""
    w = weights or WEIGHTS
    return round(sum(float(scores.get(d, 0)) * w[d] for d in DIMENSIONS), 3)


def _blank_result(note: str) -> dict:
    return {
        "scores": {d: 0 for d in DIMENSIONS},
        "critique": note,
        "edit_instructions": "",
        "suggested_denoise": 0.4,
        "suggested_tools": [],
        "verdict": note,
    }


# ---------------------------------------------------------------------------
# backend: claude  (autonomous Claude-vision judge)
# ---------------------------------------------------------------------------
def _img_block(data: bytes, media_type: str = "image/png") -> dict:
    return {
        "type": "image",
        "source": {
            "type": "base64",
            "media_type": media_type,
            "data": base64.standard_b64encode(data).decode("utf-8"),
        },
    }


def _json_schema() -> dict:
    """Build the structured-output schema from the rubric so they never drift."""
    score_props = {d: {"type": "integer", "enum": list(range(0, MAX_PER_DIM + 1))}
                   for d in DIMENSIONS}
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["scores", "critique", "edit_instructions",
                     "suggested_denoise", "suggested_tools", "verdict"],
        "properties": {
            "scores": {
                "type": "object",
                "additionalProperties": False,
                "required": list(DIMENSIONS),
                "properties": score_props,
            },
            "critique": {"type": "string"},
            "edit_instructions": {"type": "string"},
            "suggested_denoise": {"type": "number"},
            "suggested_tools": {"type": "array", "items": {"type": "string"}},
            "verdict": {"type": "string"},
        },
    }


_RUBRIC_TEXT = "\n".join(f"  - {d}: {desc}" for d, desc in DIMENSIONS.items())

_SYSTEM = (
    "You are a meticulous film-still art director scoring AI-generated images for a "
    "photoreal cinematic book-illustration pipeline. You are the autonomous judge in a "
    "refinement loop: your scores decide whether a re-render is kept, and your "
    "edit_instructions are fed verbatim into the next image-to-image pass, so be "
    "specific and actionable. Score strictly and consistently on the 0-10 rubric. "
    "Never inflate scores to be encouraging."
)


def _judge_claude(image: bytes, intent: str, ref_images: list[tuple[str, bytes]],
                  prior: dict | None, model: str) -> dict:
    try:
        import anthropic
    except ImportError:
        sys.exit("backend=claude needs the anthropic package: "
                 "pip install --break-system-packages anthropic")

    client = anthropic.Anthropic()

    content: list[dict] = [{"type": "text", "text": "CANDIDATE IMAGE (the render to score):"},
                           _img_block(image)]
    for label, data in ref_images[:5]:
        content.append({"type": "text", "text": f"IDENTITY REFERENCE — {label}:"})
        content.append(_img_block(data))

    calib = ""
    if prior:
        calib = ("\n\nThe current champion (the image to beat) scored:\n"
                 + json.dumps(prior, indent=2)
                 + "\nScore this candidate on the SAME scale so the two are comparable.")

    content.append({"type": "text", "text":
        f"SHOT INTENT (what the image must depict):\n{intent}\n\n"
        f"Score the CANDIDATE IMAGE on each dimension 0-10:\n{_RUBRIC_TEXT}\n\n"
        "Then write:\n"
        "  - critique: the 1-3 most important concrete problems holding it back.\n"
        "  - edit_instructions: a short comma-separated phrase to APPEND to the positive "
        "prompt on the next image-to-image pass to fix those problems (describe the fix, "
        "not the problem; e.g. 'natural five-fingered hands, sharp in-focus eyes'). Empty "
        "string if the image is already excellent.\n"
        "  - suggested_denoise: 0.2 (tiny touch-up) to 0.6 (substantial change) for the "
        "next img2img pass.\n"
        "  - suggested_tools: zero or more of "
        "['facedetailer','controlnet_tile','inpaint_hands','upscale_refine','ip_adapter_boost'] "
        "for whichever targeted fix this image most needs.\n"
        "  - verdict: one sentence."
        + calib})

    resp = client.messages.create(
        model=model,
        max_tokens=3000,
        thinking={"type": "adaptive"},
        output_config={"format": {"type": "json_schema", "schema": _json_schema()}},
        system=_SYSTEM,
        messages=[{"role": "user", "content": content}],
    )
    if resp.stop_reason == "refusal":
        return _blank_result("judge refused to score this image")
    text = next((b.text for b in resp.content if b.type == "text"), "")
    data = json.loads(text)
    data["scores"] = {d: int(data["scores"].get(d, 0)) for d in DIMENSIONS}
    return data


# ---------------------------------------------------------------------------
# backend: manifest  (human / skill in the loop, no API key)
# ---------------------------------------------------------------------------
def _judge_manifest(image_path: Path, intent: str, tag: str) -> dict:
    req = image_path.parent / f"judge_request_{tag}.json"
    res = image_path.parent / f"judge_response_{tag}.json"
    if res.exists():
        data = json.loads(res.read_text(encoding="utf-8"))
        data["scores"] = {d: int(data["scores"].get(d, 0)) for d in DIMENSIONS}
        return data
    req.write_text(json.dumps({
        "image": image_path.name,
        "intent": intent,
        "rubric": DIMENSIONS,
        "instructions": "Fill judge_response_%s.json with the same shape as a claude "
                        "judge result (scores per dimension 0-10, critique, "
                        "edit_instructions, suggested_denoise, suggested_tools, verdict)."
                        % tag,
        "schema_example": _blank_result("example"),
    }, indent=2), encoding="utf-8")
    sys.exit(f"[manifest judge] wrote {req.name}. Score it into "
             f"judge_response_{tag}.json (the zimage-render-curator skill does this), "
             f"then re-run. Or use --judge claude for autonomous scoring.")


# ---------------------------------------------------------------------------
# backend: heuristic  (deterministic, offline — plumbing only)
# ---------------------------------------------------------------------------
def _judge_heuristic(image: bytes) -> dict:
    from PIL import Image, ImageStat, ImageFilter

    im = Image.open(io.BytesIO(image)).convert("L")
    stat = ImageStat.Stat(im)
    mean = stat.mean[0]
    contrast = stat.stddev[0]
    # edge energy as a cheap sharpness proxy
    edges = im.filter(ImageFilter.FIND_EDGES)
    sharp = ImageStat.Stat(edges).mean[0]

    def clamp(v: float) -> int:
        return max(0, min(MAX_PER_DIM, int(round(v))))

    exposure = clamp(MAX_PER_DIM - abs(mean - 128) / 14)   # best near mid-grey
    contrast_s = clamp(contrast / 6)
    sharp_s = clamp(sharp / 6)
    scores = {
        "prompt_adherence": 6,            # heuristic cannot judge semantics
        "identity_fidelity": 6,           # nor identity
        "anatomy_hands_faces": 6,
        "composition_lighting": (exposure + contrast_s) // 2,
        "photoreal_quality": sharp_s,
        "artifacts_text": contrast_s,
    }
    return {
        "scores": scores,
        "critique": "heuristic backend: only exposure/contrast/sharpness assessed",
        "edit_instructions": "",
        "suggested_denoise": 0.4,
        "suggested_tools": [],
        "verdict": "heuristic score (plumbing only — not a real judgement)",
    }


# ---------------------------------------------------------------------------
# public entry point
# ---------------------------------------------------------------------------
def judge_image(image_path: Path, intent: str, *,
                backend: str = "claude",
                ref_images: list[tuple[str, bytes]] | None = None,
                prior: dict | None = None,
                tag: str = "x",
                model: str = JUDGE_MODEL) -> dict:
    """Score one rendered image. Returns a dict with 'scores', 'critique',
    'edit_instructions', 'suggested_denoise', 'suggested_tools', 'verdict'."""
    data = image_path.read_bytes()
    if backend == "claude":
        result = _judge_claude(data, intent, ref_images or [], prior, model)
    elif backend == "manifest":
        result = _judge_manifest(image_path, intent, tag)
    elif backend == "heuristic":
        result = _judge_heuristic(data)
    else:
        sys.exit(f"unknown judge backend: {backend} (claude | manifest | heuristic)")
    result["total"] = weighted_total(result["scores"])
    return result
