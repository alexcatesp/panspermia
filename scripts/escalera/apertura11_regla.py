"""Parte 11 (sin tope de nacimientos): T/E, nacimientos, población y comparación con ap10-escaso (padre),
semillas 30-32. Solo observa. Regla prerregistrada en apertura.md (parte 11)."""
import glob, json, numpy as np, pyarrow.parquet as pq
R = '/mnt/d/Development/panspermia/runs/fase1d/'
TOPE_B, TOPE_N = 0.9 * 256 * 1000, 0.95 * 4096
def ser(run, s, col):
    e, v = [], []
    for f in sorted(glob.glob(f'{R}{run}/s{s}/stats/*.parquet')):
        t = pq.read_table(f, columns=['epoch', col]).to_pydict(); e += t['epoch']; v += t[col]
    e = np.array(e); v = np.array(v, float); o = np.argsort(e); return e[o], v[o]
def m(run, s, col, a, z):
    e, v = ser(run, s, col); k = (e > a) & (e <= z); return float(v[k].mean()) if k.any() else float('nan')
res = {}
for run in ('ap11-sin-tope', 'ap10-escaso'):
    for s in (30, 31, 32):
        if not glob.glob(f'{R}{run}/s{s}/result.json'): continue
        r = json.load(open(f'{R}{run}/s{s}/result.json'))
        if r.get('stopped_extinct'):
            res[(run, s)] = dict(T=float('nan'), ext=r.get('extinct_at')); print(run, s, 'extinguido'); continue
        E = m(run, s, 'novelty_added', 100, 300); T = m(run, s, 'novelty_added', 1500, 2000)
        res[(run, s)] = dict(E=E, T=T, TE=T / E, H=m(run, s, 'hidden_mean', 1500, 2000),
                             B=m(run, s, 'births', 1500, 2000), N=m(run, s, 'population', 1500, 2000),
                             paused=r.get('paused'), ext=r.get('extinct_at'))
        print(run, s, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in res[(run, s)].items()})
ok = lambda x: x is not None and np.isfinite(x['T'])
r = [res.get(('ap11-sin-tope', s)) for s in (30, 31, 32)]; b = [res.get(('ap10-escaso', s)) for s in (30, 31, 32)]
print('manipulación (nacimientos < 230.400 y población < 3.891 en 1501-2000) en',
      sum(ok(x) and x['B'] < TOPE_B and x['N'] < TOPE_N for x in r), '/3')
print('abierto (T/E>=0,5 en 3/3):', all(ok(x) and x['TE'] >= 0.5 for x in r))
p = [(x, y) for x, y in zip(r, b) if ok(x) and ok(y)]
if p:
    mr = np.median([x['T'] for x, _ in p]); mb = np.median([y['T'] for _, y in p])
    print('pares válidos', len(p), '· mediana T sin tope', round(mr, 2), 'padre', round(mb, 2), 'cociente', round(mr / mb, 2),
          'sin tope>padre en', sum(x['T'] > y['T'] for x, y in p), '/', len(p))
print('en el tope de la medida de novedad (T >= 31,5):', [s for s, x in zip((30, 31, 32), r) if ok(x) and x['T'] >= 31.5])
