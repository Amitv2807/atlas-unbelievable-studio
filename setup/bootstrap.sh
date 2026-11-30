#!/bin/bash
# Zero-manual setup for a LOCAL computer (macOS, Linux, Windows via Git Bash). No admin rights, nothing installed system-wide:
#   uv (to ~/.local/bin), then Python 3.11, ffmpeg/ffprobe and Node inside .venv, then setup/setup.sh (all studio tools,
#   Playwright Chromium, Whisper + Kokoro models). Safe to re-run; it skips what is already there.
# Run from the repo root:  bash setup/bootstrap.sh
set -e
cd "$(dirname "$0")/.."
case "$(uname -s)" in MINGW*|MSYS*|CYGWIN*) WIN=1; VB=.venv/Scripts; EXE=.exe;; *) WIN=0; VB=.venv/bin; EXE=;; esac
export PATH="$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
# 1) uv (Python + package manager, single binary)
if ! command -v uv >/dev/null; then
  echo "== installing uv"
  if [ $WIN = 1 ]; then powershell -NoProfile -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  else curl -LsSf https://astral.sh/uv/install.sh | env UV_NO_MODIFY_PATH=1 sh; fi
fi
# 2) Python 3.11 venv (uv downloads its own Python if the computer has none)
[ -x "$VB/python$EXE" ] || uv venv -q -p 3.11 .venv
source setup/env.sh
# 3) ffmpeg/ffprobe + Node from Python wheels, copied into the venv so they are on PATH
if ! command -v ffmpeg >/dev/null || ! command -v ffprobe >/dev/null; then
  echo "== installing ffmpeg"
  uv pip install -q static-ffmpeg
  python -I -c "
import shutil, os, static_ffmpeg.run as r
ff, fp = r.get_or_fetch_platform_executables_else_raise()
for f in (ff, fp): shutil.copy2(f, os.path.join('$VB', os.path.basename(f)))"
fi
if ! command -v node >/dev/null || [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 20 ]; then
  echo "== installing Node"; uv pip install -q nodejs-wheel
fi
ffmpeg -version | head -1; node --version
# 4) everything else
bash setup/setup.sh
echo "BOOTSTRAP DONE"
