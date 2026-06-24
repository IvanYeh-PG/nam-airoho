#!/usr/bin/env bash
# Render float golden vectors from the throwaway model using the reference build.
# The reference output IS the contract: the vendor's optimized HiFi5 build must
# match it (compare.py thresholds). Re-run after any reference change.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/.." && pwd)"
BIN="$ROOT/build-cmake/nam_ref"
MODEL="$ROOT/model/a2_throwaway_44k.nam"

[ -x "$BIN" ] || { echo "build first: cmake -S $ROOT -B $ROOT/build-cmake && cmake --build $ROOT/build-cmake -j"; exit 1; }
[ -f "$MODEL" ] || { echo "missing throwaway model: $MODEL (run model/gen_throwaway_nam.py)"; exit 1; }

python3 "$HERE/make_inputs.py"

shopt -s nullglob
for f32 in "$HERE"/golden/*.f32; do
  base="$(basename "${f32%.f32}")"
  "$BIN" render "$MODEL" "$f32" "$HERE/golden/${base}.txt" 32
done
echo "golden rendered into $HERE/golden/"
