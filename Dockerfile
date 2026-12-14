# syntax=docker/dockerfile:1
#
# RestrictedContentDL (Telegram bot) in a container.
# The repository is cloned during the build; all user values are read at
# run time from environment variables (never baked into the image).
#
#   docker build -t restricted-content-dl .
#   docker run --env-file config.env restricted-content-dl

FROM python:3.11-slim-bookworm

ARG DEBIAN_FRONTEND=noninteractive
# Pin the source revision for reproducible builds (override with --build-arg RCDL_REF=main).
ARG RCDL_REPO=https://github.com/bisnuray/RestrictedContentDL
ARG RCDL_REF=0dd66e1e2b513994b820b49d4845d383f26f29fa

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=UTC

# System dependencies: git (clone), ffmpeg (thumbnails), headers for TgCrypto, tzdata.
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      ca-certificates git ffmpeg libssl-dev libffi-dev tzdata \
 && rm -rf /var/lib/apt/lists/*

# Clone the requested revision into /app.
# The placeholder config is removed so all values come from the user at run time.
RUN git clone "$RCDL_REPO" /app \
 && git -C /app checkout --detach "$RCDL_REF" \
 && rm -rf /app/.git \
 && rm -f /app/config.env /app/config.env.local

WORKDIR /app

# Delete every downloaded file immediately after its upload (see the script).
COPY cleanup_patch.py /tmp/cleanup_patch.py
RUN python3 /tmp/cleanup_patch.py && rm -f /tmp/cleanup_patch.py

RUN python -m pip install --upgrade pip wheel \
 && python -m pip install -r requirements.txt

# Run as an unprivileged user that owns the writable working directory
# (downloads/ and logs.txt are written there by the bot).
RUN useradd --create-home --uid 10001 --shell /usr/sbin/nologin bot \
 && mkdir -p /app/downloads \
 && chown -R bot:bot /app

# Interactive configuration: with `docker run -it`, missing values are asked
# for before the bot starts; without a terminal it starts directly.
COPY entrypoint.py /usr/local/bin/entrypoint.py
RUN chmod 0755 /usr/local/bin/entrypoint.py

USER bot

# Required values, supplied at run time (-e NAME=value or --env-file):
#   API_ID, API_HASH, BOT_TOKEN, SESSION_STRING
# Optional values (defaults shown) can also be passed at run time:
#   FORWARD_CHAT_ID, MAX_CONCURRENT_DOWNLOADS=1, BATCH_SIZE=1, FLOOD_WAIT_DELAY=10, TZ=UTC
ENV FORWARD_CHAT_ID="" \
    MAX_CONCURRENT_DOWNLOADS="1" \
    BATCH_SIZE="1" \
    FLOOD_WAIT_DELAY="10"

# Fails when the main.py process is no longer running.
HEALTHCHECK --interval=60s --timeout=10s --start-period=40s --retries=3 \
  CMD ["python", "-c", "import os,psutil,sys; me=os.getpid(); sys.exit(0 if any(p.pid!=me and p.info.get('cmdline') and 'main.py' in p.info['cmdline'] for p in psutil.process_iter(attrs=['cmdline'])) else 1)"]

ENTRYPOINT ["/usr/local/bin/entrypoint.py"]
CMD ["python3", "main.py"]
