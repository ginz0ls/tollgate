#!/usr/bin/env bash
# Rilancia le tre sonde dello scan pre-flight di C4a su una copia `git archive <ref>` (predefinito HEAD).
# Non tocca il repo, la rete né lo stato vero: copia, HOME e TOLLGATE_STATE stanno in una cartella
# /tmp/tollgate-preflight-XXXXXX cancellata all'uscita; i nipoti si fermano per PID (detached_probe.py).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WT="$(cd "$HERE/../../../.." && pwd)"
REF="${1:-HEAD}"
T="$(mktemp -d /tmp/tollgate-preflight-XXXXXX)"
trap 'rm -rf "$T"' EXIT
git -C "$WT" archive "$REF" | tar -x -C "$T"
mkdir -p "$T/_w"
cd "$T"
for py in python3 python3.11; do
  echo "#### figlio staccato, driver $py"
  rm -rf "$T/_w/det"; mkdir -p "$T/_w/det"
  "$py" -B "$HERE/detached_probe.py" "$T" "$T/_w/det"
  echo "#### doppio fork sotto unittest, $py"
  PYTHONWARNINGS=error::ResourceWarning "$py" -B "$HERE/spawn_probe_test.py"
done
echo "#### uscita rapida del wrapper"
python3 -B "$HERE/fast_exit_measure.py" "$T" "$T/_w/fast"
