#!/bin/bash
# Studio setup (cloud sessions run it at start; local computers: run setup/bootstrap.sh, which calls this).
# Run from the repo root:  bash setup/setup.sh      Safe to re-run.
set -e
cd "$(dirname "$0")/.."
command -v uv >/dev/null || [ -x "$HOME/.local/bin/uv" ] || pip install -q uv
[ -x .venv/bin/python ] || [ -x .venv/Scripts/python.exe ] || { export PATH="$HOME/.local/bin:$PATH"; uv venv -q -p 3.11 .venv; }
source setup/env.sh
command -v ffmpeg >/dev/null || { echo "ffmpeg missing: run bash setup/bootstrap.sh (local) or apt-get install -y ffmpeg"; exit 1; }
command -v node >/dev/null || { echo "node missing: run bash setup/bootstrap.sh"; exit 1; }
# 1) HyperFrames renderer (pinned) + Playwright helpers
[ -f package.json ] || echo '{"name":"atlas-unbelievable-studio","private":true}' > package.json
npm i -D hyperframes@0.7.109 gsap@3.14.2 --onnxruntime-node-install-cuda=skip --no-audit --no-fund
# 2) Python tools: yt-dlp, Earshot (sound effects), Whisper (transcripts), imaging
uv pip install -q "yt-dlp[default]" numpy pillow faster-whisper librosa
# Earshot: via git when available (cloud), else the GitHub zip (computers without git)
{ command -v git >/dev/null && uv pip install -q "earshot @ git+https://github.com/Leonxlnx/earshot"; } \
  || uv pip install -q "earshot @ https://github.com/Leonxlnx/earshot/archive/refs/heads/main.zip" || echo "Earshot skipped"
# Earshot listening model (music mood) + Kokoro need PyTorch: CPU build (Linux/Windows), regular PyPI build as fallback (macOS)
uv pip install -q torch --index-url https://download.pytorch.org/whl/cpu || uv pip install -q torch || echo "PyTorch skipped"
uv pip install -q "transformers>=4.40" || echo "transformers skipped"
# 2b) Client compilations (tools/compilation, skill client-compilation): Kokoro placeholder narrator + spaCy English model, font tools
uv pip install -q kokoro soundfile fonttools brotli \
  && uv pip install -q "en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl" \
  || echo "Kokoro / spaCy model skipped (needs PyTorch and github.com release downloads)"
# warm the model caches (Whisper small.en, Kokoro + the default narrator voice) so the first job doesn't wait
python -I tools/compilation/vo.py warm 2>/dev/null | tail -1 || echo "models not cached yet (huggingface.co blocked?); they download on first use"
# Playwright + Chromium for frame capture (cloud images ship them; local machines need them once)
node -e "require('playwright')" 2>/dev/null || { npm i -D playwright --no-audit --no-fund && npx playwright install chromium; }
# 3) Quality checker (motionmaxxing look.py), downloaded as a zip so git isn't required
mkdir -p ext
[ -d ext/motionmaxxing ] || { command -v git >/dev/null && git clone -q --depth 1 https://github.com/Tejashmakwana/motionmaxxing.git ext/motionmaxxing; } || true
if [ ! -d ext/motionmaxxing ]; then
  curl -sL -o ext/mm.zip https://github.com/Tejashmakwana/motionmaxxing/archive/refs/heads/main.zip
  python -I -c "import zipfile,os;z=zipfile.ZipFile('ext/mm.zip');top=z.namelist()[0].split('/')[0];z.extractall('ext');os.rename('ext/'+top,'ext/motionmaxxing')"
  rm -f ext/mm.zip
fi
echo "Setup done. Before studio commands: source setup/env.sh   (python, node, ffmpeg, yt-dlp from the project)"
