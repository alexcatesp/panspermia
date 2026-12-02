# Estado rápido de una cadena: estado.sh <prefijo>  (p. ej. apertura9)
R=/mnt/d/Development/panspermia/runs/fase1d
cd /mnt/d/Development/panspermia
date '+%F %H:%M'
cat $R/$1_cadena.log
tail -3 $R/$1_mundos.log
pgrep -af "panspermia.experiment" | cut -c1-160
nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader
