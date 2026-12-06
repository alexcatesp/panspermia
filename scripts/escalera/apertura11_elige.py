"""Parte 11: elige el nivel de comida a partir de la calibración y escribe las colas apertura11_<semilla>.json.
Regla prerregistrada (apertura.md, parte 11): se toma el nivel con MÁS comida (el más cercano al padre ap10-escaso)
que sea viable (no extinguido, población mínima >= 64 en las épocas 101-150) y en el que nada externo ate la
reproducción en 101-150: nacimientos medios < 0,9 x 256.000 por época y población media < 0,95 x 4.096.
Si ninguno lo cumple, escribe apertura11_sin_nivel."""
import glob, json, sys, numpy as np, pyarrow.parquet as pq
R = '/mnt/d/Development/panspermia/runs/fase1d/'
E = '/mnt/d/Development/panspermia/scripts/escalera/'
cal = json.load(open(E + 'apertura11cal.json'))
TOPE_B, TOPE_N = 0.9 * 256 * 1000, 0.95 * 4096
elegido = None
for spec in sorted(cal, key=lambda s: -s['env']['k_mean']):
    d = f"{R}{spec['name']}/s30/"
    try:
        res = json.load(open(d + 'result.json'))
    except FileNotFoundError:
        print(spec['name'], 'sin result.json'); continue
    e, b, p, n = [], [], [], []
    for f in sorted(glob.glob(d + 'stats/*.parquet')):
        t = pq.read_table(f, columns=['epoch', 'births', 'population_min', 'population']).to_pydict()
        e += t['epoch']; b += t['births']; p += t['population_min']; n += t['population']
    e, b, p, n = map(np.array, (e, b, p, n)); k = (e > 100) & (e <= 150)
    viable = 'final_population' in res and not res.get('stopped_extinct') and k.any() and p[k].min() >= 64
    nac = float(b[k].mean()) if k.any() else float('nan'); pob = float(n[k].mean()) if k.any() else float('nan')
    libre = nac < TOPE_B and pob < TOPE_N
    print(spec['name'], 'k_mean', spec['env']['k_mean'], 'viable', bool(viable), 'nacimientos 101-150',
          nac if nac != nac else round(nac), 'población 101-150', pob if pob != pob else round(pob),
          'libre' if libre else 'ata', 'pob final', res.get('final_population'))
    if viable and libre and elegido is None:
        elegido = spec
if elegido is None:
    open(R + 'apertura11_sin_nivel', 'w').write('ningún nivel viable sin tope\n'); print('SIN NIVEL'); sys.exit(1)
for s in (30, 31, 32):
    q = dict(elegido, name='ap11-sin-tope', seeds=[s], epochs=2000, block='APERTURA11',
             description=f"Apertura, parte 11: ap10-escaso sin tope de nacimientos (256 por paso), k_mean {elegido['env']['k_mean']}")
    json.dump([q], open(f'{E}apertura11_{s}.json', 'w'), indent=1, ensure_ascii=False)
print('ELEGIDO', elegido['name'], elegido['env']['k_mean'])
