"""Parte 10: elige el nivel de comida a partir de la calibración y escribe las colas apertura10_<semilla>.json.
Regla prerregistrada (apertura.md, parte 10): se toma el nivel con menos comida que sea viable (no extinguido,
población mínima >= 64 en las épocas 101-150) y en el que el tope de nacimientos no ate
(media de nacimientos por época en 101-150 < 0,9 x 32.000). Si ninguno lo cumple, escribe apertura10_sin_nivel."""
import glob, json, sys, numpy as np, pyarrow.parquet as pq
R = '/mnt/d/Development/panspermia/runs/fase1d/'
E = '/mnt/d/Development/panspermia/scripts/escalera/'
cal = json.load(open(E + 'apertura10cal.json'))
TOPE = 0.9 * 32 * 1000
elegido = None
for spec in sorted(cal, key=lambda s: s['env']['k_mean']):
    d = f"{R}{spec['name']}/s30/"
    try:
        res = json.load(open(d + 'result.json'))
    except FileNotFoundError:
        print(spec['name'], 'sin result.json'); continue
    e, b, p = [], [], []
    for f in sorted(glob.glob(d + 'stats/*.parquet')):
        t = pq.read_table(f, columns=['epoch', 'births', 'population_min']).to_pydict()
        e += t['epoch']; b += t['births']; p += t['population_min']
    e, b, p = map(np.array, (e, b, p)); k = (e > 100) & (e <= 150)
    viable = 'final_population' in res and not res.get('stopped_extinct') and k.any() and p[k].min() >= 64
    nac = float(b[k].mean()) if k.any() else float('nan')
    print(spec['name'], 'k_mean', spec['env']['k_mean'], 'viable', bool(viable), 'nacimientos 101-150', nac if nac != nac else round(nac),
          'ata' if nac >= TOPE else 'no ata', 'pob final', res.get('final_population'))
    if viable and nac < TOPE and elegido is None:
        elegido = spec
if elegido is None:
    open(R + 'apertura10_sin_nivel', 'w').write('ningún nivel viable sin tope\n'); print('SIN NIVEL'); sys.exit(1)
for s in (30, 31, 32):
    q = dict(elegido, name='ap10-escaso', seeds=[s], epochs=2000, block='APERTURA10',
             description=f"Apertura, parte 10: ap9-neurona-gratis con k_mean {elegido['env']['k_mean']} (la reproducción depende de comer)")
    json.dump([q], open(f'{E}apertura10_{s}.json', 'w'), indent=1, ensure_ascii=False)
print('ELEGIDO', elegido['name'], elegido['env']['k_mean'])
