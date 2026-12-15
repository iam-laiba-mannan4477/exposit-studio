# Exposit Studio in Docker on EC2 (free tier, CPU only)

Target: **m7i-flex.large** (2 vCPU, 8 GB RAM, no GPU), Ubuntu 24.04, plus an extra EBS volume. The whole studio runs in one
image: web UI, Chatterbox (CPU torch 2.6), faster-whisper, skia, Blender 5.3, FFmpeg.

**Status: written, NOT yet built or run.** Expect small fixes on the first build. Nothing was built on the laptop while
writing it. Items that need the real test are listed at the end.

## Two ways to get the image onto EC2
- **A. Build on the laptop, push to a PRIVATE Docker Hub repo, pull on EC2 (recommended: the build is slow on 2 vCPU).**
- B. Build on EC2 (`docker compose up -d --build`).

`docker-compose.yml` supports both: `image: ${EXPOSIT_IMAGE:-exposit-studio:latest}` plus `build: .`.

### A1. Laptop: build and push
1. Docker Desktop running. Create the repo on hub.docker.com: `exposit-studio`, visibility **Private**. (A free account gets 1 private repo.)
2. `docker login` (use an access token from Docker Hub > Account settings > Personal access tokens).
3. In PowerShell, in the repo folder:
   ```powershell
   .\scripts\build-push.ps1 -User yourhubname -Tag 2026-12-14
   ```
   It first checks that `.env`, keys and `.git` are not in the build context (it asks Docker itself), then runs
   `docker build --platform linux/amd64 -t yourhubname/exposit-studio:2026-12-14 .` and `docker push`. Use `-NoPush` to build only.
   The `--platform linux/amd64` matters: EC2 is x86-64, and your laptop may not be.
4. The image holds no secrets and no models. `.env` stays on the machines; models download on first start.

### A2. EC2: pull and run
```bash
export EXPOSIT_IMAGE=yourhubname/exposit-studio:2026-12-14
bash scripts/ec2-run.sh
```
`ec2-run.sh` does `docker login` if there is no Docker Hub login yet (user name = yourhubname, password = an access token),
then `docker compose pull` and `docker compose up -d`. No build. To update: push a new tag from the laptop, change
`EXPOSIT_IMAGE`, run the script again. Put the `export` line in `~/.bashrc` to keep it.

## Step by step
1. **Launch EC2**: m7i-flex.large, Ubuntu 24.04, root 30 GB gp3, plus one extra gp3 volume (60-80 GB) for images, models and renders.
   Security group: **SSH from your IP only**, no rule for 8600. Download the key pair.
2. **ssh in**, clone the repo (private repo: a fine-grained GitHub token with read access to this repo, or a deploy key), then
   `sudo bash scripts/ec2-setup.sh`. It formats and mounts the extra volume at `/mnt/exposit` (asks for the device, refuses to
   format a disk that already has a filesystem), moves Docker's data to it, installs Docker + compose, and adds an 8 GB swapfile.
   Log out and in again.
3. **Laptop**: `.\scripts\sync-to-ec2.ps1 -Ip <ip> -Key C:\keys\exposit.pem` copies `.env` (scp, never git).
   **EC2**: A2 above (or B: `bash scripts/ec2-run.sh` without `EXPOSIT_IMAGE`).
4. **Laptop**: `ssh -i key.pem -L 8600:localhost:8600 ubuntu@<ip>`, then open http://localhost:8600. Port 8600 is bound to localhost on the instance.
5. **Narration and Blender inside the container** (use tmux so a dropped SSH keeps running):
   ```bash
   tmux new -s exposit
   docker compose exec studio /opt/venv/bin/python docs/plans/wtd-devops-long/narrate_long.py --status
   docker compose exec studio /opt/venv/bin/python docs/plans/wtd-devops-long/narrate_long.py
   ```
   (Detach: Ctrl+B then D. Back: `tmux attach -t exposit`.) One heavy job at a time: Chatterbox, Blender and the final export take
   a file lock (`/data/heavy.lock`) and wait for each other instead of failing.
6. **Claude Code**: keep it on the laptop; sync with `git push` / `git pull`. Pull results back with
   `.\scripts\sync-from-ec2.ps1 -Ip <ip> -Key <key> -Plan wtd-devops-long`.
7. **Stop the instance when idle** (free-tier hours). EBS keeps everything.
8. **Speed on 2 vCPU vs the laptop**: not measured yet. Fill in after the first smoke test.

## Smoke test (after the first start)
`docker compose exec studio bash scripts/docker-smoke.sh` runs: health route, Kokoro line, Chatterbox line on CPU (timed),
faster-whisper on that line, Blender 1 frame 320x180 (says EEVEE or Cycles), FFmpeg 2 s export. Prints peak RAM of each step.

## Fixes from the first EC2 smoke test (now permanent)
- `requirements-tts.txt` pins `setuptools<81` (resemble-perth imports `pkg_resources`).
- The image sets `EXPOSIT_HOST=0.0.0.0` (container only; compose publishes the port on 127.0.0.1; Windows default stays 127.0.0.1).
- `/models/cache/pip` is created and owned by the `exposit` user (Dockerfile, `start-exposit.sh`, `ec2-setup.sh`). If it is
  still not writable on an existing box: `sudo mkdir -p /mnt/exposit/models/cache/pip && sudo chown -R 1000:1000 /mnt/exposit/models`.
- `docs/plans/voice-samples/*.wav` are not in git. Copy them from the laptop before the smoke test:
  `scp -i key.pem docs/plans/voice-samples/*.wav ubuntu@<ip>:~/exposit-studio/docs/plans/voice-samples/`.
  `narrate_long.py` also needs `docs/plans/wtd-devops-long/voice-tests/ref_byte_am_puck.wav` (Byte's reference) and stops with a clear message if either reference is missing.
  `docker-smoke.sh` says so if they are missing, and skips the faster-whisper step when Chatterbox failed.

## Copying the database (WAL checkpoint first)
The studio's SQLite database runs in WAL mode; copying only the `.db` file can lose recent writes. On the laptop, stop the studio,
then fold the WAL into the main file before copying:
```bash
sqlite3 data/exposit.db "PRAGMA wal_checkpoint(TRUNCATE);"
scp -i key.pem data/exposit.db ubuntu@<ip>:/mnt/exposit/data/
```
(Adjust the file name to the actual database under `data/`.) On EC2 do this while the container is stopped, then
`sudo chown 1000:1000 /mnt/exposit/data/*.db` and start the studio.

## VS Code Remote-SSH (edit and run on EC2, Claude Code included)
1. Install the "Remote - SSH" extension. Add to `~/.ssh/config` on the laptop:
   ```
   Host exposit-ec2
     HostName <ip>
     User ubuntu
     IdentityFile C:\keys\exposit.pem
     LocalForward 8600 localhost:8600
   ```
2. Command palette: "Remote-SSH: Connect to Host..." > `exposit-ec2`, then open `~/exposit-studio`.
3. The `LocalForward` makes http://localhost:8600 work in the laptop browser; run `docker compose` commands in the VS Code terminal.
4. The public IP changes after a stop/start unless you attach an Elastic IP: update `HostName`.

## Audit: what was Windows-only, and what changed
| Found | Change |
|---|---|
| `.venv-tts\Scripts\python.exe` in `voice_takes.py`, `align_ctc.py`, `narrate_long.py` | `config.tts_python()`: `EXPOSIT_TTS_PY`, else `.venv-tts` (Scripts or bin by OS) |
| `C:\Program Files\Blender Foundation\...` | `EXPOSIT_BLENDER` first, then `BLENDER_PATH`, then the Windows path, then PATH (unchanged on Windows) |
| `start-exposit.ps1` | `start-exposit.sh` (Linux) |
| Blender GPU backend `opengl` | unchanged; in Docker Mesa llvmpipe via `EGL_PLATFORM=surfaceless`, `LIBGL_ALWAYS_SOFTWARE=1`, `GALLIUM_DRIVER=llvmpipe` |
| Blender memory watchdog (`BLENDER_MAX_MB`, 2500) | `EXPOSIT_BLENDER_MEM_GB` (Docker: 4); psutil is cross-platform |
| Threads | `EXPOSIT_THREADS` (Docker: 2) for Blender, faster-whisper, Chatterbox, OMP/MKL |
| FFmpeg | `EXPOSIT_FFMPEG` already supported; Docker uses the system ffmpeg |
| Other `docs/plans/*` scripts with `.venv\Scripts\python.exe` in their usage lines | documentation text only; run them with `/opt/venv/bin/python` |
Not changed: `os.startfile` and explorer calls: none found in `exposit/`.

Python: studio `.venv` = 3.13 (`requirements.txt`), Chatterbox `.venv-tts` = 3.11 (`requirements-tts.txt`: torch 2.6.0 CPU,
chatterbox-tts 0.1.7, numpy 1.26.4). Models (cached in the `/models` volume): Kokoro (`exposit.cli models`, ~120 MB, checksummed),
faster-whisper `base.en` (`HF_HOME=/models/hf`), the CTC aligner (`/models/torch`, ~360 MB), Chatterbox (Hugging Face cache, `/models/hf`).
rembg (optional, `requirements-optional.txt`) is not installed in the image. Keys read from `.env` (names only): `EXPOSIT_HOST`,
`EXPOSIT_PORT`, `EXPOSIT_DATA`, `EXPOSIT_MODELS`, `EXPOSIT_WIDTH/HEIGHT/FPS`, `EXPOSIT_X264_PRESET/CRF`, `EXPOSIT_FFMPEG`,
`EXPOSIT_ALIGN*`, `EXPOSIT_WHISPER_MODEL`, `BLENDER_PATH`, `BLENDER_MAX_MB`, `EXPOSIT_BLENDER_GPU`, plus the LLM / GitHub token keys.

## Blender without a GPU
1. EEVEE on software OpenGL (Mesa llvmpipe, `--gpu-backend opengl`).
2. If that render fails, the studio retries the shot with **Cycles on the CPU** (24 samples, denoiser on) and logs which one ran
   (`EXPOSIT_BLENDER_CYCLES_FALLBACK=1`, set in the image). `EXPOSIT_BLENDER_ENGINE=cycles` skips EEVEE.

## Needs the real EC2 test
- The whole image build (nothing was built), uv + CPU torch wheels resolving together, `chatterbox-tts` import on 3.11.
- EEVEE under llvmpipe in Blender 5.3 (the Cycles fallback covers a failure). Blender 5.3.0 pinned with the official sha256.
- Chatterbox speed on 2 vCPU, and whether 8 GB + swap holds Chatterbox and Blender (the lock keeps them apart).
- The Kokoro step of the smoke test calls `tts.synth_sentence`; adjust if its signature differs.
