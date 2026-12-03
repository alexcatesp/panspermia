# Parte 10, tramo b (idempotente, se puede relanzar tras una caída de WSL):
# 1) espera a que no corra apertura10.sh; 2) termina los mundos que falten (apertura10.sh);
# 3) diagnóstico de la pausa de s30 en GPU (ap10_pausa_diag.py); 4) si confirma, revisión firmada solo para s30
# (mancha a 0,4; autorización del responsable del 03-12, opción «Diagnóstico y firma») y reanudación de s30.
# Marcas: ap10_diag_hecho, ap10_diag_no (no confirma: se para), ap10_s30_hecho.
R=/mnt/d/Development/panspermia/runs/fase1d
E=/mnt/d/Development/panspermia/scripts/escalera
D=$R/ap10-escaso/s30
while pgrep -f 'escalera/apertura10.sh' > /dev/null; do sleep 60; done
[ -f $R/apertura10_hecho ] || bash -l $E/apertura10.sh
source ~/.venvs/panspermia/bin/activate
export PYTHONPATH=/mnt/d/Development/panspermia-p4/src
cd /mnt/d/Development/panspermia-p4
if [ ! -f $R/ap10_diag_hecho ]; then
  echo "== diagnóstico $(date '+%F %H:%M')"
  rm -f $R/_ap10_pausa_diag.jsonl
  python -u $E/ap10_pausa_diag.py > $R/ap10_pausa_diag.log 2>&1 && touch $R/ap10_diag_hecho
fi
[ -f $R/ap10_diag_hecho ] || { echo "== el diagnóstico falló $(date '+%F %H:%M')"; exit 1; }
if ! grep -q 'VENTAJA REAL' $R/ap10_pausa_diag.log; then
  touch $R/ap10_diag_no; echo "== no se confirma: s30 queda en pausa $(date '+%F %H:%M')"; exit 0
fi
if [ ! -f $D/CAPABILITY_REVIEW.json ]; then
  cat > $D/CAPABILITY_REVIEW.json <<'EOF'
{
  "reviewed_by": "Claude, con autorización expresa del responsable (Alejandro Catalá Espí)",
  "date": "2026-12-03",
  "notes": "Pausa de ap10-escaso s30 (apertura, parte 10, comida al 70 %) en la época 1.400 por patch_gain 0,219 (umbral 0,2): 42 % de 64 bichos encuentran la mancha lejana frente al 20 % de las políticas fijas. Decisión del responsable (03-12-2026, opción «Diagnóstico y firma»): repetir el examen con 512 bichos y 4 sorteos (scripts/escalera/ap10_pausa_diag.py); si confirma (media >= 0,10 y los 4 > 0), firmar solo para este mundo con la mancha a 0,4, como en el ADR-020, y reanudar. Laberinto y comunicación sin cambios. Diagnóstico en runs/fase1d/ap10_pausa_diag.log.",
  "thresholds": {
    "patch_gain": 0.4
  }
}
EOF
fi
if [ ! -f $R/ap10_s30_hecho ]; then
  [ -f $D/result.json ] && grep -q '"paused": true' $D/result.json && mv $D/result.json $D/result.paused.1400.json
  for try in 1 2 3 4 5 6; do
    echo "== ap10-escaso s30 reanudación intento $try $(date '+%F %H:%M')"
    python -m panspermia.experiment sweep $E/apertura10_30.json --out $R --only ap10-escaso >> $R/apertura10_mundos.log 2>&1
    grep -q '"final_population"\|"paused": true' $D/result.json 2>/dev/null && break
    sleep 120
  done
  touch $R/ap10_s30_hecho
fi
echo "== termina $(date '+%F %H:%M')"
