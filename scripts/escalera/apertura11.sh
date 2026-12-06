# Apertura parte 11, sin tope de nacimientos (256 por paso): calibración (k_mean 6,080 y 5,211, s30 x 150 épocas), elección por regla y
# ap11-sin-tope, semillas 30-32 x 2.000 épocas. Marcas: apertura11cal_hecho, apertura11_hecho (o apertura11_sin_nivel).
R=/mnt/d/Development/panspermia/runs/fase1d
E=/mnt/d/Development/panspermia/scripts/escalera
source ~/.venvs/panspermia/bin/activate
export PYTHONPATH=/mnt/d/Development/panspermia-p4/src
cd /mnt/d/Development/panspermia-p4
for name in ap11cal-k70 ap11cal-k60; do
  for try in 1 2 3; do
    echo "== $name s30 intento $try $(date '+%F %H:%M')"
    python -m panspermia.experiment sweep $E/apertura11cal.json --out $R --only $name >> $R/apertura11_mundos.log 2>&1
    grep -q '"final_population"\|"paused": true' $R/$name/s30/result.json 2>/dev/null && break
    sleep 120
  done
done
touch $R/apertura11cal_hecho
python $E/apertura11_elige.py || { echo "== sin nivel viable $(date '+%F %H:%M')"; exit 0; }
for seed in 30 31 32; do
  for try in 1 2 3 4 5 6; do
    echo "== ap11-sin-tope s$seed intento $try $(date '+%F %H:%M')"
    python -m panspermia.experiment sweep $E/apertura11_$seed.json --out $R --only ap11-sin-tope >> $R/apertura11_mundos.log 2>&1
    grep -q '"final_population"\|"paused": true' $R/ap11-sin-tope/s$seed/result.json 2>/dev/null && break
    sleep 120
  done
done
touch $R/apertura11_hecho
echo "== termina $(date '+%F %H:%M')"
