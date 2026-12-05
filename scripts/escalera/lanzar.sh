#!/bin/bash
# Lanza una cadena de scripts/escalera desacoplada de la sesión (setsid nohup), para el reanimador (05-12-2026).
# Uso (desde Windows): wsl -d Ubuntu-24.04 --exec bash /mnt/d/Development/panspermia/scripts/escalera/lanzar.sh <cadena> [log]
# Se usa --exec con un script porque «wsl -- bash -lc "<orden>"» pasa la orden por el intérprete por defecto
# (doble evaluación) y desde PowerShell la cadena relanzada no llegaba a arrancar (03-12 23:59 y 04-12 13:53).
C=$1
R=/mnt/d/Development/panspermia/runs/fase1d
LOG=${2:-${C}_cadena.log}
cd $R || exit 1
setsid nohup bash -l /mnt/d/Development/panspermia/scripts/escalera/$C.sh >> $R/$LOG 2>&1 < /dev/null &
sleep 3
pgrep -f "escalera/$C.sh" > /dev/null && echo "lanzada $C" || { echo "no arranca $C"; exit 1; }
