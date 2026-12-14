#!/bin/sh
# Re-run finite controls in a temporary directory to preserve the published records.
set -eu
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
unset PYTHONOPTIMIZE
py=${PYTHON:-python3}
dir=$(mktemp -d)
trap 'rm -rf "$dir"' EXIT
cp ./*.py "$dir"
cp -R pairs clocks "$dir"
(
  cd "$dir"
  "$py" verify_exact.py
  "$py" verify_certified.py
  "$py" grid_check.py
  (cd pairs && "$py" check.py)
  (cd clocks && "$py" check.py && "$py" negative_controls.py)
)
if [ "${1:-}" = "--field" ]; then "$py" replay_field.py; fi
