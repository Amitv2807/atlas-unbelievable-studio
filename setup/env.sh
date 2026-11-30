# Put the studio's own tools (Python venv, ffmpeg, Node, uv) first on PATH. Use before any studio command:
#   source setup/env.sh
# Works on macOS, Linux and Windows (Git Bash, which Claude Code uses there). Safe to source many times.
_R="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")/.." && pwd)"
for _d in "$HOME/.local/bin" "$HOME/.cargo/bin" "$_R/.venv/Scripts" "$_R/.venv/bin" "$_R/node_modules/.bin"; do
  [ -d "$_d" ] && case ":$PATH:" in *":$_d:"*) ;; *) PATH="$_d:$PATH";; esac
done
export PATH VIRTUAL_ENV="$_R/.venv" STUDIO_ROOT="$_R" PYTHONUTF8=1
unset _R _d
