# Exposit Studio: the WHOLE studio in one CPU-only image (FastAPI + web UI, Chatterbox, faster-whisper, skia, Blender, FFmpeg).
# Target: AWS EC2 m7i-flex.large (2 vCPU, 8 GB, no GPU), Ubuntu 24.04. Built on the laptop (linux/amd64) and pulled on EC2,
# or built on EC2: see docs/DOCKER.md. Status: written, NOT yet built or run.
# Models are NOT baked in: they download once into the /models volume.

# ---- 1. web interface
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

# ---- 2. Blender (download + checksum, kept out of the final layers' build tools)
FROM debian:bookworm-slim AS blender
ARG BLENDER_VERSION=5.3.0
# from https://download.blender.org/release/Blender5.3/blender-5.3.0.sha256
ARG BLENDER_SHA256=dacb8264197a3f7fda6001285a5a506fc97ee943881261c2c3bd63c882f22e05
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl xz-utils && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL -o /tmp/b.tar.xz "https://download.blender.org/release/Blender${BLENDER_VERSION%.*}/blender-${BLENDER_VERSION}-linux-x64.tar.xz" \
    && echo "${BLENDER_SHA256}  /tmp/b.tar.xz" | sha256sum -c - \
    && mkdir -p /opt/blender && tar -xJf /tmp/b.tar.xz -C /opt/blender --strip-components=1 && rm /tmp/b.tar.xz

# ---- 3. application
FROM python:3.13-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl git ffmpeg tini fontconfig fonts-dejavu xz-utils \
      libgl1 libegl1 libegl-mesa0 libgles2 libgbm1 mesa-utils libglib2.0-0 libsm6 libxext6 libxrender1 libxi6 \
      libxxf86vm1 libxfixes3 libxkbcommon0 libx11-6 libsndfile1 time \
    && rm -rf /var/lib/apt/lists/*
# ffmpeg with libvmaf, ahead of the apt ffmpeg on PATH (the apt package stays for its shared libraries) (CAMBI banding + VMAF in qc_final). Debian's ffmpeg is built without it, so take the static build
# (x264, libvmaf, loudnorm ...) and fail the image build if libvmaf is missing.
COPY --from=mwader/static-ffmpeg:7.1 /ffmpeg /ffprobe /usr/local/bin/
RUN ffmpeg -hide_banner -filters | grep -q libvmaf && ffmpeg -hide_banner -encoders | grep -q libx264
# uv creates both envs with their exact Python versions (studio 3.13, Chatterbox 3.11). Pinned by range; pin exactly if you like.
RUN pip install --no-cache-dir "uv>=0.5,<1"
ENV UV_LINK_MODE=copy UV_PYTHON_INSTALL_DIR=/opt/uv-python
WORKDIR /app
COPY requirements.txt requirements-tts.txt ./
RUN uv venv --python 3.13 /opt/venv && VIRTUAL_ENV=/opt/venv uv pip install --no-cache -r requirements.txt \
      "faster-whisper" \
    && uv venv --python 3.11 /opt/venv-tts \
    && VIRTUAL_ENV=/opt/venv-tts uv pip install --no-cache --index-url https://download.pytorch.org/whl/cpu \
         --extra-index-url https://pypi.org/simple --index-strategy unsafe-best-match -r requirements-tts.txt
COPY --from=blender /opt/blender /opt/blender
COPY exposit/ exposit/
COPY examples/ examples/
COPY scripts/ scripts/
COPY start-exposit.sh ./
COPY --from=web /web/dist web/dist
RUN fc-cache -f \
    && useradd --create-home --uid 1000 exposit && mkdir -p /data /models/cache/pip && chown -R exposit:exposit /app /data /models \
    && chmod +x start-exposit.sh scripts/*.sh
USER exposit
# EXPOSIT_HOST=0.0.0.0 is for the container only (the port is published on 127.0.0.1 by compose); the Windows default stays 127.0.0.1.
ENV EXPOSIT_PY=/opt/venv/bin/python EXPOSIT_TTS_PY=/opt/venv-tts/bin/python EXPOSIT_BLENDER=/opt/blender/blender \
    EXPOSIT_FFMPEG=/usr/local/bin/ffmpeg EXPOSIT_DATA=/data EXPOSIT_MODELS=/models HF_HOME=/models/hf XDG_CACHE_HOME=/models/cache \
    EXPOSIT_HOST=0.0.0.0 PIP_CACHE_DIR=/models/cache/pip EXPOSIT_PORT=8600 EXPOSIT_THREADS=2 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 PYTHONUNBUFFERED=1 \
    EXPOSIT_HEAVY_LOCK=1 EXPOSIT_BLENDER_MEM_GB=4 EXPOSIT_BLENDER_CYCLES_FALLBACK=1 EXPOSIT_X264_PRESET=veryfast \
    EGL_PLATFORM=surfaceless LIBGL_ALWAYS_SOFTWARE=1 GALLIUM_DRIVER=llvmpipe PATH=/opt/venv/bin:$PATH
VOLUME ["/data", "/models"]
EXPOSE 8600
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s CMD python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8600/api/health',timeout=4)"
ENTRYPOINT ["tini", "--"]
CMD ["./start-exposit.sh"]
