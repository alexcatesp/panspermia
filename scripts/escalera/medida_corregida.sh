#!/usr/bin/env bash
# Corrección de la medida (apertura.md, 23-12-2026): parte que lee checkpoints. Solo CPU; no lanza mundos.
#   wsl -d Ubuntu-24.04 --exec bash /mnt/d/Development/panspermia/scripts/escalera/medida_corregida.sh
# Reanudable: lo ya extraído o calculado no se repite.
set -euo pipefail
source ~/.venvs/panspermia/bin/activate
M=/mnt/d/Development/panspermia/scripts/escalera/medida_corregida.py
export JAX_PLATFORMS=cpu PYTHONPATH=/mnt/d/Development/panspermia-p4/src WORKERS=${WORKERS:-4}
python "$M" extrae
python "$M" efectos
python "$M" d3
python "$M" regla | tee /mnt/d/Development/panspermia/runs/fase1d/_medida_corregida_regla.txt
touch /mnt/d/Development/panspermia/runs/fase1d/medida_corregida_hecho
