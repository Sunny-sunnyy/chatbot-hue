#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

RUN_UV=(uv run)
if [ -n "${VIRTUAL_ENV:-}" ]; then
  RUN_UV=(uv run --active)
fi

"${RUN_UV[@]}" ruff check backend/
"${RUN_UV[@]}" pytest -q \
  backend/tests/test_nhip1_llm_data.py \
  backend/tests/test_place_comparison.py \
  backend/tests/test_weather_alternatives.py \
  backend/tests/test_slide_designer.py
