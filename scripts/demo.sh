#!/usr/bin/env bash
# End-to-end TruthVis demo. No API key required.
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps

export SOURCE_DATE_EPOCH=0
export MPLBACKEND=Agg
export PYTHONHASHSEED=0

truthvis generate --seed 42 --n 50 --out outputs
truthvis verify --out outputs
truthvis evaluate --backend mock --out outputs
truthvis report --out outputs

echo
echo "TruthVis demo complete."
echo "Report:     outputs/eval/report.md"
echo "Dashboard:  outputs/eval/dashboard.html"
echo "Evidence:   outputs/evidence/"
