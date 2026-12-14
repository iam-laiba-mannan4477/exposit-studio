# Dockerize Exposit Studio (whole studio) for an EC2 FREE-TIER machine (CPU only)

Goal: run the WHOLE studio (FastAPI + web UI, Chatterbox TTS, faster-whisper/aligner, skia renderer,
Blender 5.3, FFmpeg) in Docker on an EC2 **free-tier** instance: **m7i-flex.large (2 vCPU, 8 GB RAM),
no GPU**, Ubuntu 24.04, with an extra EBS volume as big as needed. Laiba has decided this: build it for
this machine, don't argue against it. Make every part work on CPU and inside 8 GB RAM. If something
truly can't, wrap it with a fallback and note it in docs/DOCKER.md.

Branch: create `docker` from pro-visuals. Commit and push after each step as "pending review".
Don't run heavy builds on the laptop (RAM); write the files and do only cheap checks
(`python -m py_compile`, hadolint/shellcheck if installed). The real build happens on EC2.
Don't touch the running narration (docs/plans/wtd-devops-long/audio) while it is recording.

## 1. Audit first (read-only, short report in docs/DOCKER.md)
- Every Windows-only thing: `.venv\Scripts\` paths, PowerShell scripts (start-exposit.ps1), backslash
  paths, `os.startfile`, drive letters, the Windows Blender path, GPU backend flags, the memory guard if it
  uses Windows APIs, `ii`/explorer calls.
- Exact Python versions and requirements of BOTH envs (.venv = studio, .venv-tts = Chatterbox, torch 2.6).
- Every model download (Chatterbox, Kokoro, faster-whisper base.en, the word aligner ~360 MB, rembg) and
  where it caches.
- Every env var / .env key the studio reads (names only, never values).

## 2. Make the code OS-neutral and 8 GB-safe (small, safe changes)
- pathlib everywhere; interpreters and tools via env vars with defaults:
  `EXPOSIT_PY`, `EXPOSIT_TTS_PY`, `EXPOSIT_BLENDER`, `EXPOSIT_DATA`, `EXPOSIT_MODELS`.
  Windows behaviour must stay exactly the same when they are unset. Run the fast test suite.
- Add `start-exposit.sh` (Linux equivalent of start-exposit.ps1).
- **One heavy job at a time**: a simple file lock (`/data/heavy.lock`) so Chatterbox, Blender and the
  final export never run together. Queue, don't fail.
- **CPU threads**: set torch / OMP / MKL / ctranslate2 threads to 2 (`EXPOSIT_THREADS`, default = nproc).
- **Chatterbox on CPU**: CPU torch wheels; load the model once per batch run (already so); free it after.
- **faster-whisper / aligner**: CPU, `compute_type="int8"`.
- **Blender headless without GPU**:
  1. First try EEVEE with software OpenGL: Mesa llvmpipe through EGL surfaceless
     (`EGL_PLATFORM=surfaceless`, `LIBGL_ALWAYS_SOFTWARE=1`, `GALLIUM_DRIVER=llvmpipe`), `--gpu-backend opengl`.
     Test with a tiny 1-frame scene in the image's smoke test.
  2. If EEVEE can't start, fall back automatically to **Cycles CPU** (low samples, denoiser on,
     720p 3D layer as now) and log which one was used.
  Keep the memory watchdog, configurable via `EXPOSIT_BLENDER_MEM_GB` (default 4 in Docker).
- FFmpeg: use the system ffmpeg in the container (`EXPOSIT_FFMPEG`), `-threads 2`, preset `veryfast`
  for previews; final export settings unchanged (CRF 23, maxrate 6M).

## 3. Files to create
### Dockerfile (multi-stage, CPU only, as small as practical)
- Stage `web`: node:22-slim, build web/ into web/dist (skip if dist is committed and current).
- Final base: `python:3.13-slim-bookworm` (or `ubuntu:24.04` + uv if both Python versions are easier
  there). Use **uv** (pinned) to create both envs with their exact Python versions:
  - `/opt/venv` = studio requirements.
  - `/opt/venv-tts` = Chatterbox env, **CPU torch 2.6** from the PyTorch CPU index
    (`--index-url https://download.pytorch.org/whl/cpu`), chatterbox 0.1.7 pinned.
- apt (`--no-install-recommends`, clean lists): ca-certificates curl git ffmpeg tini fontconfig
  fonts-dejavu xz-utils libgl1 libegl1 libegl-mesa0 libgles2 libgbm1 mesa-utils libglib2.0-0 libsm6
  libxext6 libxrender1 libxi6 libxxf86vm1 libxfixes3 libxkbcommon0 libx11-6.
- Blender 5.3 Linux x64 tarball into /opt/blender, pinned version + **sha256 check**.
- Project fonts (Nunito, OFL) copied from the repo, `fc-cache -f`.
- Non-root user `exposit` (uid 1000). WORKDIR /app. Copy code last (layer caching).
- ENV: EXPOSIT_PY=/opt/venv/bin/python, EXPOSIT_TTS_PY=/opt/venv-tts/bin/python,
  EXPOSIT_BLENDER=/opt/blender/blender, EXPOSIT_DATA=/data, EXPOSIT_MODELS=/models,
  HF_HOME=/models/hf, XDG_CACHE_HOME=/models/cache, EXPOSIT_THREADS=2, OMP_NUM_THREADS=2,
  MKL_NUM_THREADS=2, PYTHONUNBUFFERED=1, plus the Mesa/EGL vars above.
- Models NOT baked in: they download once into the /models volume.
- EXPOSE 8600. ENTRYPOINT tini. CMD start-exposit.sh.
- HEALTHCHECK on the studio's health route.

### .dockerignore
.env, .env.*, .venv/, .venv-tts/, data/, **/__pycache__, *.mp4, *.wav, generated PNGs,
docs/plans/**/audio, docs/plans/**/renders, docs/plans/**/takes, .git, web/node_modules, .claude/.

### docker-compose.yml
- service `studio`: build ., image exposit-studio:latest, `env_file: .env`,
  ports `127.0.0.1:8600:8600` (localhost only — reached through an SSH tunnel, never public),
  volumes: `/mnt/exposit/data:/data`, `/mnt/exposit/models:/models`, `./docs:/app/docs`,
  `shm_size: 1gb`, `mem_limit: 7g`, restart unless-stopped.

### scripts/ec2-setup.sh (Ubuntu 24.04, idempotent, no secrets)
- Formats and mounts the extra EBS volume at /mnt/exposit (asks for the device name, e.g. /dev/nvme1n1;
  refuses to format a disk that already has a filesystem), adds it to /etc/fstab with nofail.
- Moves Docker's data-root to /mnt/exposit/docker (images are big; keeps the root disk free).
- Installs Docker Engine + compose plugin from Docker's official apt repo.
- Adds a **8 GB swapfile** on /mnt/exposit (vm.swappiness=10) — needed for Chatterbox + Blender in 8 GB.
- Prints next steps.

### scripts/ec2-run.sh
- `git pull`, `docker compose up -d --build`, tails logs, prints the SSH tunnel command.

### scripts/sync-to-ec2.ps1 and scripts/sync-from-ec2.ps1 (Windows side)
- Copy .env to the instance with scp (never via git), and pull back finished exports
  (data/productions/*/export, docs/plans/*/audio) with scp. Host and key path as parameters.

### docs/DOCKER.md — step-by-step for Laiba
1. Launch EC2: **m7i-flex.large**, Ubuntu 24.04, root disk 30 GB gp3, plus one extra gp3 volume
   (recommend 60-80 GB) for Docker images, models and renders. Security group: **SSH from MY IP only**,
   no 8600 rule. Key pair download.
2. ssh in, clone the repo (private repo: fine-grained GitHub token or deploy key, explained),
   run `sudo bash scripts/ec2-setup.sh`.
3. From the laptop: `scripts/sync-to-ec2.ps1` to copy .env. On EC2: `bash scripts/ec2-run.sh`.
4. On the laptop: `ssh -i key.pem -L 8600:localhost:8600 ubuntu@<ip>`, open http://localhost:8600.
5. How to run narration and Blender renders inside the container
   (`docker compose exec studio <command>`), using tmux so they survive a dropped SSH session.
6. Claude Code: keep it on the laptop for writing code (git push / pull to sync), or install it on the
   instance (steps) if the bridge must run there.
7. Stop the instance when idle (free-tier hours/credits); EBS volumes keep everything.
8. Expected speed on 2 vCPU vs the laptop, honestly measured once it runs (fill in after the first test).

## 4. Smoke test (runs inside the container: `scripts/docker-smoke.sh`)
- Studio starts and the health route answers.
- Kokoro: 1 short line. Chatterbox: 1 short line on CPU (time it).
- faster-whisper/aligner on that line.
- Blender: 1 frame at 320x180 — reports EEVEE-llvmpipe or Cycles-CPU.
- FFmpeg: a 2-second test export.
- Prints peak RAM of each step.

## 5. Checks before reporting
- Fast test suite passes on Windows (behaviour unchanged).
- py_compile on changed files; shellcheck/hadolint if available.
- Confirm nothing secret or heavy is in the build context.
- Report: files created, code changes, anything still needing the real EC2 test, and the exact
  commands for Laiba. Commit + push the `docker` branch.
