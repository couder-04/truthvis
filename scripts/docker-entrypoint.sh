#!/usr/bin/env bash
# Default Docker command: tests + offline (no-key) pipeline.
# Pass GEMINI_API_KEY at runtime to also run the optional Gemini eval.
# This script never prints secret values.
set -euo pipefail
cd "$(dirname "$0")/.."

export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-0}"
export MPLBACKEND="${MPLBACKEND:-Agg}"
export PYTHONHASHSEED="${PYTHONHASHSEED:-0}"

OUT="${TRUTHVIS_OUT:-outputs}"

python -m pytest

truthvis generate --seed 42 --n 50 --out "$OUT"
truthvis verify --out "$OUT"
truthvis evaluate --backend mock --out "$OUT"
truthvis report --out "$OUT"

if [ -n "${GEMINI_API_KEY:-}" ]; then
  echo "GEMINI_API_KEY is set; running optional Gemini evaluation."
  truthvis evaluate --backend gemini --out "$OUT"
  truthvis report --out "$OUT"
fi

echo
echo "TruthVis Docker run complete."
echo "Report:    $OUT/eval/report.md"
echo "Dashboard: $OUT/eval/dashboard.html"
echo "Evidence:  $OUT/evidence/"
