#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
source "$HOME/miniconda3/etc/profile.d/conda.sh"
conda activate pytorch
export PYTHONDONTWRITEBYTECODE=1
exec python -u delivery_audit.py "$@"
