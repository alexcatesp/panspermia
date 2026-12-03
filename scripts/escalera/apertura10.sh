# Apertura parte 10, comida escasa: calibración (k_mean 4,343 y 6,080, s30 x 150 épocas), elección por regla y
# ap10-escaso, semillas 30-32 x 2.000 épocas. Marcas: apertura10cal_hecho, apertura10_hecho (o apertura10_sin_nivel).
R=/mnt/d/Development/panspermia/runs/fase1d
E=/mnt/d/Development/panspermia/scripts/escalera
source ~/.venvs/panspermia/bin/activate
export PYTHONPATH=/mnt/d/Development/panspermia-p4/src
cd /mnt/d/Development/panspermia-p4
for name in ap10cal-k50 ap10cal-k70; do
  for try in 1 2 3; do
    echo "== $name s30 intento $try $(date '+%F %H:%M')"
    python -m panspermia.experiment sweep $E/apertura10cal.json --out $R --only $name >> $R/apertura10_mundos.log 2>&1
    grep -q '"final_population"\|"paused": true' $R/$name/s30/result.json 2>/dev/null && break
    sleep 120
  done
done
touch $R/apertura10cal_hecho
python $E/apertura10_elige.py || { echo "== sin nivel viable $(date '+%F %H:%M')"; exit 0; }
for seed in 30 31 32; do
  for try in 1 2 3 4 5 6; do
    echo "== ap10-escaso s$seed intento $try $(date '+%F %H:%M')"
    python -m panspermia.experiment sweep $E/apertura10_$seed.json --out $R --only ap10-escaso >> $R/apertura10_mundos.log 2>&1
    grep -q '"final_population"\|"paused": true' $R/ap10-escaso/s$seed/result.json 2>/dev/null && break
    sleep 120
  done
done
touch $R/apertura10_hecho
echo "== termina $(date '+%F %H:%M')"
