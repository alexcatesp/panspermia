# Apertura parte 9, pensar gratis: ap9-neurona-gratis, semillas 30-32 x 2.000 épocas. Marca: apertura9_hecho.
R=/mnt/d/Development/panspermia/runs/fase1d
E=/mnt/d/Development/panspermia/scripts/escalera
source ~/.venvs/panspermia/bin/activate
export PYTHONPATH=/mnt/d/Development/panspermia-p4/src
cd /mnt/d/Development/panspermia-p4
for seed in 30 31 32; do
  for name in ap9-neurona-gratis; do
    for try in 1 2 3 4 5 6; do
      echo "== $name s$seed intento $try $(date '+%F %H:%M')"
      python -m panspermia.experiment sweep $E/apertura9_$seed.json --out $R --only $name >> $R/apertura9_mundos.log 2>&1
      grep -q '"final_population"\|"paused": true' $R/$name/s$seed/result.json 2>/dev/null && break
      sleep 120
    done
  done
done
touch $R/apertura9_hecho
echo "== termina $(date '+%F %H:%M')"
