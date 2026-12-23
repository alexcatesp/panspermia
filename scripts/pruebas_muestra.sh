#!/usr/bin/env bash
# Pruebas de la muestra por época (ADR-037), por trozos. SOLO CPU: no usa ni ve la GPU, no lanza mundos
# y no escribe en runs/ (los mundos diminutos van al temporal de pytest).
#   wsl -d Ubuntu-24.04 --exec bash /mnt/d/Development/panspermia-p4/scripts/pruebas_muestra.sh 1
# Duración medida (23-12-2026): el 1, 9 s; del 2 al 10, de 1,5 a 4,5 min cada uno, con dos a cuatro a la
# vez; el 11, solo, 8,5 min. Casi todo es compilar.
# Sin número, lista los trozos. Admite varios seguidos: «... 1 2 3». Código 0 = todo correcto.
set -uo pipefail
source ~/.venvs/panspermia/bin/activate
cd "$(dirname "${BASH_SOURCE[0]}")/.." || exit 2
export JAX_PLATFORMS=cpu CUDA_VISIBLE_DEVICES="" PYTHONPATH="$PWD/src" PYTHONDONTWRITEBYTECODE=1
S=tests/test_samples.py R=tests/test_phase1.py E=tests/test_phase1d.py
T=(""
  "$S -k format"
  "$S::test_saving_changes_nothing_bitwise"
  "$S::test_novelty_added_can_be_recomputed"
  "$S::test_cut_and_resume_loses_nothing[checkpoint]"
  "$S::test_cut_and_resume_loses_nothing[muestra]"
  "$S::test_cut_and_resume_loses_nothing[epoca]"
  "$R::test_runner_stops_when_extinct"
  "$R::test_battery_deferred_without_enough_adults"
  "$E::test_runner_with_schedule_reports_1d_metrics"
  "$E::test_runner_without_plasticity_skips_probe_and_freezes_weights"
  "$R::test_runner_pause_and_review")
if [ $# -eq 0 ]; then
  for i in $(seq 1 $((${#T[@]} - 1))); do echo "$i: ${T[$i]}"; done
  exit 0
fi
bad=0
for i in "$@"; do
  if ! [[ "$i" =~ ^[0-9]+$ ]] || [ "$i" -lt 1 ] || [ "$i" -ge "${#T[@]}" ]; then
    echo "trozo desconocido: $i"; exit 2
  fi
  t0=$SECONDS
  # shellcheck disable=SC2086  (las palabras se separan a propósito)
  taskset -c 0-7 nice python -m pytest -q -p no:cacheprovider ${T[$i]}
  code=$?
  [ $code -eq 0 ] || bad=1
  echo "== trozo $i: código $code, $((SECONDS - t0)) s"
done
exit $bad
