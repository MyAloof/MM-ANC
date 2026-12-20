#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
source /opt/ros/noetic/setup.bash
source ../devel/setup.bash
source /usr/share/gazebo-11/setup.sh
source "$HOME/miniconda3/etc/profile.d/conda.sh"
conda activate pytorch
export PYTHONDONTWRITEBYTECODE=1
RUNTIME="$HOME/.local/share/mm-anc-live"
if [[ ! -e "$RUNTIME/python/READY" || ! -f "$RUNTIME/tokenizer.json" || ! -f "$RUNTIME/tokenizer_config.json" || ! -f "$RUNTIME/qwen2.5-7b-instruct-q4_0-00001-of-00002.gguf" || ! -f "$RUNTIME/qwen2.5-7b-instruct-q4_0-00002-of-00002.gguf" ]]; then
  python -u prepare.py
  [[ -e "$RUNTIME/python/READY" ]] || exit 1
fi
case "${1:---delivery}" in
  --delivery) exec python -u delivery_ui.py ;;
  --pickup)   exec python -u station.py ;;
  *) printf 'Usage  bash start.sh [--delivery | --pickup]\n' >&2; exit 2 ;;
esac
