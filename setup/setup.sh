#!/bin/bash
# One-time setup for a fresh session. Run from the repo root:  bash setup/setup.sh
set -e
cd "$(dirname "$0")/.."
command -v ffmpeg >/dev/null || { echo "ffmpeg missing (apt-get install -y ffmpeg)"; exit 1; }
# 1) HyperFrames renderer (pinned) + Playwright helpers
[ -f package.json ] || echo '{"name":"atlas-unbelievable-studio","private":true}' > package.json
npm i -D hyperframes@0.7.109 gsap@3.14.2 --onnxruntime-node-install-cuda=skip --no-audit --no-fund
# 2) Python tools: yt-dlp, Earshot (sound effects), Whisper (transcripts), imaging
command -v uv >/dev/null || pip install -q uv
uv venv -q -p 3.11 .venv
VIRTUAL_ENV=.venv uv pip install -q "yt-dlp[default]" numpy pillow faster-whisper "earshot @ git+https://github.com/Leonxlnx/earshot" librosa
# Earshot listening model (music mood): CPU PyTorch + transformers (needs download.pytorch.org)
VIRTUAL_ENV=.venv uv pip install -q torch --index-url https://download.pytorch.org/whl/cpu && VIRTUAL_ENV=.venv uv pip install -q "transformers>=4.40" || echo "listening model skipped (PyTorch host blocked?)"
# 2b) Client compilations (tools/compilation, skill client-compilation): Kokoro placeholder narrator + spaCy English model, font tools
VIRTUAL_ENV=.venv uv pip install -q kokoro soundfile fonttools brotli \
  && VIRTUAL_ENV=.venv uv pip install -q "en_core_web_sm @ https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl" \
  || echo "Kokoro / spaCy model skipped (needs PyTorch and github.com release downloads)"
# warm the model caches (Whisper small.en, Kokoro + the default narrator voice) so the first job doesn't wait
.venv/bin/python -I -c "from faster_whisper import WhisperModel; WhisperModel('small.en', device='cpu', compute_type='int8')" >/dev/null 2>&1 || echo "Whisper model not cached (huggingface.co blocked?)"
.venv/bin/python -I -c "from kokoro import KPipeline; p=KPipeline(lang_code='a', repo_id='hexgrad/Kokoro-82M'); [0 for _ in p('Ready.', voice='am_michael')]" >/dev/null 2>&1 || echo "Kokoro not cached"
# Playwright + Chromium for frame capture (cloud images ship them; local machines need them once)
node -e "require('playwright')" 2>/dev/null || { npm i -D playwright --no-audit --no-fund && npx playwright install chromium; }
# 3) Quality checker (motionmaxxing look.py) and optional skills
mkdir -p ext && cd ext
[ -d motionmaxxing ] || git clone -q --depth 1 https://github.com/Tejashmakwana/motionmaxxing.git
cd ..
echo "Setup done. Python: .venv/bin/python   Earshot: .venv/bin/earshot   Render: npx hyperframes render"
