# Seed-Upgrade Prompts — rough GPT seeds → cinema-grade production seeds

`seed_refine.py` reads one of these per character (`<Character>.md`) and uses it to
**img2img-refine the limited seed images you already have** (your earlier GPT / DALL·E
generations in `seed images/<Character>/`) into clean, on-model, **production-grade
cinema seeds** — the identity references the whole-book run leans on.

It is a *controlled repaint*, not a fresh generation: the existing seed is the img2img
input (so pose/framing/identity carry over), the **Prompt** below adds cinema-realism
fidelity, and the **denoise** sets how hard to repaint. The goal is the same person,
rendered as a live-action film still instead of an AI illustration.

## How it's used

```bash
# pod-side worker (or drive it from local via the orchestrator's seeds phase)
python seed_refine.py --character Charlie --comfy-url http://127.0.0.1:8188 \
    --checkpoint juggernautXL_v9.safetensors --denoise 0.45
# → writes seed images/Charlie/_cinema/up_<stem>.png (originals untouched)

# from local, for every character in [seeds].characters:
python orchestrate.py --config run.toml --only seeds
```

Then **curate**: open `_cinema/`, keep the 3–6 best, *on-model* upgrades, and copy them
up into `seed images/<Character>/`. A bad/off-model seed poisons the IP-Adapter average —
delete it, don't keep it "just in case."

## The template format

Each `<Character>.md` has four parts. `seed_refine.py` parses exactly these markers:

- **Identity lock.** The fixed, non-negotiable facts — face, build, skin/hair, signature
  features, and the continuity state to render. This is what must NOT drift.
- **Prompt:** the positive — the identity lock rewritten as a cinema film-still prompt
  (neutral reference portrait, photoreal, ARRI Alexa, soft key, skin pores, natural
  grain…). Keep it identity-first; avoid scene-specific action so the seed stays reusable.
- **Negative:** start with `[base]` (expands to the shared photoreal negative set from
  `generate.py`) then add character-specific exclusions.
- **Refine settings:** optional `denoise · steps · cfg` — overrides the CLI defaults for
  this character. Lower denoise (0.35–0.45) preserves identity; raise it only if the GPT
  seed is rough and the identity lock is strong.

## Denoise guide

| denoise | effect |
|---|---|
| 0.30–0.40 | gentle clean-up; stays very close to the GPT seed (safest for identity) |
| 0.45 | **default** — clear cinema lift, identity held |
| 0.55–0.65 | strong repaint; more filmic, more drift risk — only with a tight identity lock |

## Writing a new character

Copy `Charlie.md`, swap in that character's identity lock + continuity, keep the
cinema-realism tail and `[base]` negative. The six characters of *The Road Beneath
Dragon Wings* — Gilbert, Charlie, Dossi, Oolong, Aaric, Skwerker — each want their own
file; honor the author corrections (Oolong near-black skin, Dossi grayer, Skwerker small
& pale in his Book-1 base form, kept separate from his later growth stages).
