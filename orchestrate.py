#!/usr/bin/env python3
"""
orchestrate.py — the ONE local command that runs a whole-book pod batch end to end.

Everything you used to do by hand — bootstrap the pod, push the inputs, kick off the
render, pull the results, pick the right pull flow — is driven from a single TOML
config (config/run.example.toml → run.toml). Run from your laptop; it drives the
rented pod over SSH and tees a timestamped log to ./logs locally.

Pipeline (each step is a "phase"):

  1. estimate   LOCAL, no pod. Count every shot in the book, multiply by the pull
                flow's per-image sizes, and check FREE SPACE on local.dest_root. If
                the pull won't fit it ABORTS here with a clear-space alert — before a
                second of pod time is spent. (estimate_storage.py)
  2. bootstrap  Full provision of a fresh pod: git-clone THIS repo to pod.remote_dir,
                then run [provision].commands (clone ComfyUI + IPAdapter_plus, pip
                install). Optionally start ComfyUI and wait for it to answer.
  3. push       rsync the prepared inputs (image-prompts.*.md + seed images/) from
                local.src_root up to the pod.
  4. run        SSH in and run run_book.py with every argument from [run] — the
                expensive batch. Output streams to your local log live.
  5. pull       Bring results home per [pull].mode: "ab" (chosen A/B + finals +
                ledgers, cheap) or "all" (every candidate, heavy).

Seed upgrade is a separate opt-in phase (rough GPT seeds → cinema-grade seeds):

    python orchestrate.py --config run.toml --only seeds

Usage:
    python orchestrate.py --config run.toml                 # estimate→bootstrap→push→run→pull
    python orchestrate.py --config run.toml --only run,pull # just re-render + re-pull
    python orchestrate.py --config run.toml --skip bootstrap# pod already provisioned
    python orchestrate.py --config run.toml --dry-run       # print every command, do nothing

The render scripts resolve "Generated Images/" as a SIBLING of the repo dir
(generate.py: GENERATED = <repo>/../Generated Images), so inputs/outputs live next to
pod.remote_dir, alongside the cloned ComfyUI. The orchestrator pushes/pulls there.

Requires local Python 3.11+ (stdlib tomllib) or `pip install tomli`, plus ssh + rsync.
"""
from __future__ import annotations

import argparse
import datetime as dt
import posixpath
import shlex
import subprocess
import sys
from pathlib import Path

try:
    import tomllib  # Python 3.11+
except ModuleNotFoundError:  # pragma: no cover
    try:
        import tomli as tomllib  # type: ignore
    except ModuleNotFoundError:
        sys.exit("orchestrate.py needs Python 3.11+ (stdlib tomllib) "
                 "or `pip install tomli` on older Pythons.")

import estimate_storage as ES

SCRIPT_DIR = Path(__file__).resolve().parent
ALL_PHASES = ["estimate", "bootstrap", "push", "run", "pull"]   # default pipeline
DEFAULT_PHASES = ALL_PHASES                                     # 'seeds' is opt-in only


# ---------------------------------------------------------------------------
# config + remote-path context
# ---------------------------------------------------------------------------
class Ctx:
    """Resolved paths, the pod block, and the live log handle — passed to every phase."""
    def __init__(self, cfg: dict, log, dry_run: bool):
        self.cfg = cfg
        self.log = log
        self.dry_run = dry_run
        self.pod = cfg.get("pod", {})
        self.local = cfg.get("local", {})
        self.prov = cfg.get("provision", {})

        self.remote_dir = self.pod.get("remote_dir", "/workspace/image-batch-generator-cloud")
        self.remote_parent = posixpath.dirname(self.remote_dir.rstrip("/"))
        # generate.py resolves Generated Images as a sibling of the repo dir
        self.remote_generated = posixpath.join(self.remote_parent, "Generated Images")
        self.comfy_dir = posixpath.join(self.remote_parent, self.prov.get("comfyui_dir", "ComfyUI"))
        self.comfy_url = self.pod.get("comfy_url", "http://127.0.0.1:8188")

        py = self.prov.get("python", "python")
        self.pip = f"{py} -m pip install" + (
            " --break-system-packages" if self.prov.get("pip_break_system_packages") else "")
        self.python = py

    # ---- low-level runners (everything tees to the log) -------------------
    def log_line(self, s: str) -> None:
        self.log.write(s + "\n")
        self.log.flush()

    def run(self, cmd: list[str], *, check=True) -> int:
        """Run a local command, streaming combined output to console + log."""
        pretty = " ".join(shlex.quote(c) for c in cmd)
        print(f"$ {pretty}")
        self.log_line(f"$ {pretty}")
        if self.dry_run:
            return 0
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                 stderr=subprocess.STDOUT, text=True, bufsize=1)
        assert proc.stdout is not None
        for line in iter(proc.stdout.readline, ""):
            sys.stdout.write(line)
            sys.stdout.flush()
            self.log.write(line)
            self.log.flush()
        rc = proc.wait()
        if rc != 0 and check:
            raise RuntimeError(f"command failed (exit {rc}): {pretty}")
        return rc

    def ssh_prefix(self) -> list[str]:
        cmd = ["ssh"]
        if self.pod.get("port"):
            cmd += ["-p", str(self.pod["port"])]
        if self.pod.get("identity_file"):
            cmd += ["-i", str(self.pod["identity_file"])]
        cmd += [self.pod["ssh"]]
        return cmd

    def ssh(self, remote_cmd: str, *, check=True) -> int:
        return self.run(self.ssh_prefix() + [remote_cmd], check=check)

    def rsync_e(self) -> str:
        e = "ssh"
        if self.pod.get("port"):
            e += f" -p {self.pod['port']}"
        if self.pod.get("identity_file"):
            e += f" -i {self.pod['identity_file']}"
        return e


def load_config(path: Path) -> dict:
    if not path.exists():
        sys.exit(f"config not found: {path}\n  cp config/run.example.toml run.toml  &&  $EDITOR run.toml")
    with path.open("rb") as f:
        cfg = tomllib.load(f)
    if not cfg.get("pod", {}).get("ssh"):
        sys.exit("config error: set pod.ssh = \"user@host\" in your run.toml")
    return cfg


# ---------------------------------------------------------------------------
# phases
# ---------------------------------------------------------------------------
def phase_estimate(ctx: Ctx, force_space: bool) -> None:
    print("\n========== 1/5  ESTIMATE STORAGE (local, no pod) ==========")
    e = ES.estimate(ctx.cfg)
    ES.report(e)
    for k in ("model", "pull_mode", "total_shots", "raw_bytes", "needed_bytes",
              "free_bytes", "ok", "shortfall_bytes"):
        ctx.log_line(f"  estimate.{k} = {e[k]}")
    if not e["ok"]:
        if force_space:
            print("\n  --force-space set: continuing despite the shortfall (you were warned).")
            ctx.log_line("  estimate: OVERRIDDEN via --force-space")
            return
        print("\nAborting before any pod time is spent. Clear space (or change pull.mode / "
              "local.dest_root), then re-run. Override at your own risk with --force-space.")
        sys.exit(1)


def phase_bootstrap(ctx: Ctx) -> None:
    print("\n========== 2/5  BOOTSTRAP POD (full provision) ==========")
    pod, prov = ctx.pod, ctx.prov
    # clone (or update) THIS repo on the pod
    url = pod.get("repo_url", "")
    branch = pod.get("repo_branch", "main")
    rd = shlex.quote(ctx.remote_dir)
    if url:
        ctx.ssh(
            f"if [ -d {rd}/.git ]; then "
            f"  cd {rd} && git fetch origin {shlex.quote(branch)} && "
            f"  git checkout {shlex.quote(branch)} && git pull --ff-only; "
            f"else "
            f"  git clone --branch {shlex.quote(branch)} {shlex.quote(url)} {rd}; "
            f"fi")
    else:
        print("  (pod.repo_url empty — skipping repo clone; assuming the repo is already on the pod)")
        ctx.ssh(f"mkdir -p {rd}")

    # provision commands (clone ComfyUI + IPAdapter, pip installs)
    subs = {"comfy": ctx.comfy_dir, "pip": ctx.pip, "python": ctx.python}
    for raw in prov.get("commands", []):
        cmd = raw.format(**subs)
        # tolerate "already cloned" on re-runs without aborting the whole bootstrap
        ctx.ssh(cmd, check=not cmd.strip().startswith("git clone"))

    if pod.get("start_comfyui"):
        _start_comfyui(ctx)


def _start_comfyui(ctx: Ctx) -> None:
    print("  -- starting ComfyUI on the pod --")
    cd = shlex.quote(ctx.comfy_dir)
    port = ctx.comfy_url.rsplit(":", 1)[-1].split("/")[0] or "8188"
    # only start if /system_stats isn't already answering
    ctx.ssh(
        f"if curl -fsS {shlex.quote(ctx.comfy_url)}/system_stats >/dev/null 2>&1; then "
        f"  echo 'ComfyUI already up'; "
        f"else "
        f"  cd {cd} && nohup {ctx.python} main.py --listen 127.0.0.1 --port {shlex.quote(port)} "
        f"  > comfyui.boot.log 2>&1 & echo started; "
        f"fi")
    print("  -- waiting for ComfyUI to answer --")
    ctx.ssh(
        f"for i in $(seq 1 60); do "
        f"  curl -fsS {shlex.quote(ctx.comfy_url)}/system_stats >/dev/null 2>&1 && "
        f"  {{ echo 'ComfyUI up'; exit 0; }}; sleep 3; done; "
        f"echo 'ComfyUI did not come up — check {ctx.comfy_dir}/comfyui.boot.log'; exit 1")


def _push_inputs(ctx: Ctx) -> None:
    """rsync prompts + seed images (local.src_root → pod:Generated Images)."""
    src_root = Path(ctx.local.get("src_root", ".")).expanduser()
    if not src_root.is_dir():
        sys.exit(f"local.src_root not found: {src_root}")
    ctx.ssh(f"mkdir -p {shlex.quote(ctx.remote_generated)}")
    dest = f"{ctx.pod['ssh']}:{ctx.remote_generated}/"
    ctx.run([
        "rsync", "-avhP", "-s", "--prune-empty-dirs", "-e", ctx.rsync_e(),
        "--exclude", "__pycache__", "--exclude", ".DS_Store",
        "--include", "*/",
        "--include", "image-prompts.zimage.md",
        "--include", "image-prompts.cinema.md",
        "--include", "seed images/***",
        "--exclude", "shot*.png",
        "--exclude", "_candidates/***",
        "--exclude", "*",
        f"{src_root}/", dest,
    ])


def phase_push(ctx: Ctx) -> None:
    print("\n========== 3/5  PUSH INPUTS (local → pod) ==========")
    _push_inputs(ctx)


def phase_run(ctx: Ctx) -> None:
    print("\n========== 4/5  RUN PIPELINE (on the pod) ==========")
    run = ctx.cfg.get("run", {})
    model = run.get("model", "zimage")
    rd = shlex.quote(ctx.remote_dir)
    args = ["run_book.py", "--model", model, "--comfy-url", ctx.comfy_url]
    if run.get("checkpoint"):
        args += ["--checkpoint", run["checkpoint"]]
    if run.get("only_book"):
        args += ["--only-book", run["only_book"]]
    if run.get("force"):
        args += ["--force"]
    if run.get("dry_run"):
        args += ["--dry-run"]
    if model == "zimage":
        args += ["--candidates", str(run.get("candidates", 10))]
        if run.get("use_loras"):
            args += ["--use-loras"]
    else:  # sdxl
        args += ["--steps", str(run.get("steps", 30)), "--cfg", str(run.get("cfg", 5.0)),
                 "--sampler", run.get("sampler", "dpmpp_2m_sde_gpu"),
                 "--scheduler", run.get("scheduler", "karras"),
                 "--ip-preset", run.get("ip_preset", "PLUS (high strength)"),
                 "--batch", str(run.get("batch", 1))]
    inner = " ".join(shlex.quote(a) for a in args)
    # plan first (cheap, prints the ordered run plan), then the real batch
    ctx.ssh(f"cd {rd} && {ctx.python} {inner} --plan")
    ctx.ssh(f"cd {rd} && {ctx.python} {inner}")


def phase_pull(ctx: Ctx) -> None:
    mode = ctx.cfg.get("pull", {}).get("mode", "ab")
    print(f"\n========== 5/5  PULL RESULTS ({mode}) (pod → local) ==========")
    dest = Path(ctx.local.get("dest_root", "./pulled")).expanduser()
    dest.mkdir(parents=True, exist_ok=True)
    src = f"{ctx.pod['ssh']}:{ctx.remote_generated}/"
    base = ["rsync", "-avhP", "-s", "--prune-empty-dirs", "-e", ctx.rsync_e()]
    if mode == "ab":
        filt = [
            "--include", "*/",
            "--include", "shot[0-9][0-9]_A.png",
            "--include", "shot[0-9][0-9]_B.png",
            "--include", "shot[0-9][0-9].png",
            "--include", "candidates.json",
            "--exclude", "cand_*.png", "--exclude", "_contact.png", "--exclude", "up_c*.png",
            "--exclude", "*",
        ]
    elif mode == "all":
        filt = [
            "--exclude", "__pycache__", "--exclude", ".DS_Store",
            "--include", "*/", "--include", "*.png", "--include", "*.json",
            "--exclude", "*",
        ]
    else:
        sys.exit(f"pull.mode must be 'ab' or 'all', got '{mode}'")
    ctx.run(base + filt + [src, f"{dest}/"])
    print(f"\n  pulled → {dest}")


# ---- seed upgrade (opt-in) ------------------------------------------------
def phase_seeds(ctx: Ctx) -> None:
    print("\n========== SEED UPGRADE (rough GPT seeds → cinema-grade) ==========")
    seeds = ctx.cfg.get("seeds", {})
    chars = seeds.get("characters", [])
    if not chars:
        sys.exit("config error: [seeds].characters is empty")
    # make sure the inputs (+ the prompt templates, which travel with the repo) are on the pod
    _push_inputs(ctx)
    rd = shlex.quote(ctx.remote_dir)
    for ch in chars:
        print(f"\n  -- upgrading seeds: {ch} --")
        args = [
            "seed_refine.py", "--character", ch,
            "--comfy-url", ctx.comfy_url,
            "--prompts-dir", seeds.get("prompts_dir", "samples/seed-prompts"),
            "--checkpoint", seeds.get("checkpoint", "juggernautXL_v9.safetensors"),
            "--denoise", str(seeds.get("denoise", 0.45)),
            "--steps", str(seeds.get("steps", 30)),
            "--cfg", str(seeds.get("cfg", 5.0)),
            "--upscale-model", seeds.get("upscale_model", "4x-UltraSharp.pth"),
        ]
        inner = " ".join(shlex.quote(a) for a in args)
        # one bad character shouldn't kill the rest
        ctx.ssh(f"cd {rd} && {ctx.python} {inner}", check=False)

    # pull just the upgraded _cinema seeds back for curation
    dest = Path(ctx.local.get("seeds_dest", "./seeds-upgraded")).expanduser()
    dest.mkdir(parents=True, exist_ok=True)
    src = f"{ctx.pod['ssh']}:{posixpath.join(ctx.remote_generated, 'seed images')}/"
    ctx.run([
        "rsync", "-avhP", "-s", "--prune-empty-dirs", "-e", ctx.rsync_e(),
        "--include", "*/", "--include", "**/_cinema/**", "--exclude", "*",
        src, f"{dest}/seed images/",
    ])
    print(f"\n  upgraded seeds → {dest}/seed images/<Char>/_cinema/  "
          f"(curate the on-model winners into your real seed images/<Char>/)")


PHASE_FUNCS = {
    "estimate": phase_estimate,   # special-cased (takes force_space)
    "bootstrap": phase_bootstrap,
    "push": phase_push,
    "run": phase_run,
    "pull": phase_pull,
    "seeds": phase_seeds,
}


# ---------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="run.toml", help="path to the TOML config (default run.toml)")
    ap.add_argument("--only", default="", help="comma list: run ONLY these phases "
                    f"(of {', '.join(ALL_PHASES)}, seeds)")
    ap.add_argument("--skip", default="", help="comma list: skip these phases")
    ap.add_argument("--dry-run", action="store_true",
                    help="print every command (local + ssh + rsync) without running it")
    ap.add_argument("--force-space", action="store_true",
                    help="proceed even if the storage estimate says the pull won't fit")
    args = ap.parse_args()

    cfg = load_config(Path(args.config))

    if args.only:
        phases = [p.strip() for p in args.only.split(",") if p.strip()]
        bad = [p for p in phases if p not in PHASE_FUNCS]
        if bad:
            sys.exit(f"unknown phase(s): {', '.join(bad)}  (valid: {', '.join(PHASE_FUNCS)})")
    else:
        phases = [p for p in DEFAULT_PHASES if p not in
                  {s.strip() for s in args.skip.split(",") if s.strip()}]

    # local log
    log_dir = Path(cfg.get("local", {}).get("log_dir", "./logs")).expanduser()
    log_dir.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    log_path = log_dir / f"run-{stamp}.log"
    with log_path.open("w", encoding="utf-8") as log:
        log.write(f"# orchestrate.py run {stamp}\n# config={args.config}\n"
                  f"# phases={phases}\n# dry_run={args.dry_run}\n\n")
        ctx = Ctx(cfg, log, args.dry_run)
        print(f"orchestrate · config={args.config} · phases={', '.join(phases)} "
              f"· log={log_path}")
        try:
            for p in phases:
                if p == "estimate":
                    phase_estimate(ctx, args.force_space)
                else:
                    PHASE_FUNCS[p](ctx)
        except RuntimeError as e:
            ctx.log_line(f"\nFAILED: {e}")
            print(f"\nFAILED: {e}\n  (full log: {log_path})")
            sys.exit(1)

    print(f"\nDone. Log: {log_path}")


if __name__ == "__main__":
    main()
