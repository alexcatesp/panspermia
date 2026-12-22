"""Diagnóstico de la medida de apertura (panel 11; prerregistro en apertura.md, 09-12-2026). Solo observa; CPU.

Subcomandos:
  equiv  comprueba que el k-NN por árboles k-d da los mismos novelty_added que la lógica de NoveltyArchive (_pairwise)
  calib  elige σ: la `novelty_mean` de las épocas 1-10 del proceso estacionario más cercana a la mediana real
  d1     procesos sintéticos A1, A2 (5 pasos), B, C × 10 semillas × tope 32 y sin tope (512) -> _diag_medida_d1.jsonl
  d2     velocidad del descriptor medio en los mundos (R) y T/E -> _diag_medida_d2.json
  regla  aplica la regla prerregistrada

No importa JAX: copia la lógica de metrics.NoveltyArchive (constantes de config leídas como texto).
Aclaración de B: el paso es 0,02·min(1, 100/t). Con 0,02·100/t literal, en t < 100 el paso pasa de 0,02 (2 en t = 1)
y la reflexión en la caja no está definida para pasos > 1.
"""
import glob, json, math, os, re, sys
import numpy as np
from scipy.spatial import cKDTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')).replace(os.sep, '/') + '/'
R = ROOT + 'runs/fase1d/'
cfg = open(ROOT + 'src/panspermia/config.py', encoding='utf-8').read()
def const(name):
    return float(re.search(rf'^{name}\s*=\s*([0-9.]+)', cfg, re.M).group(1))
K, THR, SAMPLE, MAX_ADD = int(const('NOVELTY_K')), const('NOVELTY_THRESHOLD'), int(const('NOVELTY_SAMPLE')), int(const('NOVELTY_MAX_ADD'))
DIM = 12
EPOCHS = 2000
DESC = ['desc_speed', 'desc_turn', 'desc_intake', 'desc_attacks', 'desc_signal_entropy', 'desc_dispersion',
        'desc_aggregation', 'desc_repro_age', 'desc_emit_nutrient', 'desc_emit_toxin', 'desc_emit_pheromone',
        'desc_toxic_frac']


class ExactArchive:
    """Copia literal de metrics.NoveltyArchive (con _pairwise), para la prueba de equivalencia."""
    def __init__(self, cap):
        self.archive = np.zeros((0, DIM)); self.cap = cap
    def update(self, sample):
        ref = np.concatenate([self.archive, sample]) if len(self.archive) else sample
        k = min(K, ref.shape[0] - 1)
        nov = np.empty(len(sample))
        for i in range(0, len(sample), 8):  # por filas, para no pasar de ~100 MB; mismo resultado que de una vez
            a = sample[i:i + 8]
            d = np.sqrt(np.maximum(((a[:, None, :] - ref[None, :, :]) ** 2).sum(-1), 0.0))
            nov[i:i + 8] = np.sort(d, axis=1)[:, 1:k + 1].mean(1)
        order = np.argsort(-nov, kind='stable')
        add = order[nov[order] >= THR][:self.cap]
        if len(add):
            self.archive = np.concatenate([self.archive, sample[add]])
        return float(nov.mean()), len(add)


class TreeArchive:
    """La misma medida con árboles k-d en trozos de tamaño potencia de 2 (memoria y tiempo acotados)."""
    def __init__(self, cap):
        self.chunks = []  # [(puntos, árbol)]
        self.cap = cap; self.size = 0
    def _add(self, pts):
        self.size += len(pts)
        self.chunks.append((pts, cKDTree(pts)))
        while len(self.chunks) > 1 and len(self.chunks[-1][0]) >= len(self.chunks[-2][0]):
            b = self.chunks.pop(); a = self.chunks.pop()
            p = np.concatenate([a[0], b[0]]); self.chunks.append((p, cKDTree(p)))
    def update(self, sample):
        n = len(sample)
        kk = min(K + 1, n)
        ds = [cKDTree(sample).query(sample, k=kk)[0].reshape(n, -1)]
        for pts, tr in self.chunks:
            ds.append(tr.query(sample, k=min(K + 1, len(pts)))[0].reshape(n, -1))
        d = np.sort(np.concatenate(ds, 1), 1)
        k = min(K, n + self.size - 1)
        nov = d[:, 1:k + 1].mean(1)
        order = np.argsort(-nov, kind='stable')
        add = order[nov[order] >= THR][:self.cap]
        if len(add):
            self._add(sample[add].copy())
        return float(nov.mean()), len(add)


def unit(rng):
    u = rng.normal(size=DIM); return u / np.linalg.norm(u)

def reflect(c):
    c = np.abs(c); return 1 - np.abs(1 - c)

def process(kind, step, sigma, seed, epochs=EPOCHS):
    """Genera (épocas, muestra de 512) para un proceso sintético."""
    rng = np.random.default_rng(seed)
    c = np.full(DIM, 0.5)
    modes = rng.uniform(0.2, 0.8, size=(4, DIM))
    for t in range(1, epochs + 1):
        if kind == 'C1':      # estacionario con una sola moda (calibración de σ)
            ctr = np.repeat(c[None], SAMPLE, 0)
        elif kind == 'C':
            w = rng.dirichlet(np.ones(4)); cnt = rng.multinomial(SAMPLE, w)
            ctr = np.repeat(modes, cnt, 0)
        else:
            v = step if kind in ('A1', 'A2') else 0.02 * min(1.0, 100.0 / t)
            c = c + v * unit(rng)
            if kind != 'A1':
                c = reflect(c)
            ctr = np.repeat(c[None], SAMPLE, 0)
        x = ctr + rng.normal(scale=sigma, size=(SAMPLE, DIM))
        if kind != 'A1':
            x = np.clip(x, 0, 1)
        yield t, x


def run(kind, step, sigma, seed, cap, epochs=EPOCHS, archive=TreeArchive):
    a = archive(cap); added, nmean, means = [], [], []
    for t, x in process(kind, step, sigma, seed, epochs):
        m, n = a.update(x); added.append(n); nmean.append(m); means.append(x.mean(0))
    return np.array(added), np.array(nmean), np.array(means)


def te(added):
    e = np.arange(1, len(added) + 1)
    E = added[(e > 100) & (e <= 300)].mean(); T = added[(e > 1500) & (e <= 2000)].mean()
    return float(E), float(T), float(T / E) if E > 0 else float('nan')

def speed_ratio(means):
    """s(t) = ||m(t) - m(t-100)||; R = media en 1.501-2.000 / media en 101-300 (épocas desde 1)."""
    s = np.linalg.norm(means[100:] - means[:-100], axis=1)  # s[i] corresponde a la época i + 101
    e = np.arange(101, len(means) + 1)
    early = np.nanmean(s[(e > 100) & (e <= 300)]); late = np.nanmean(s[(e > 1500) & (e <= 2000)])
    return float(early), float(late), float(late / early) if early > 0 else float('nan')


def real_series(run_dir, cols):
    import pyarrow.parquet as pq
    out = {c: [] for c in ['epoch'] + cols}
    for f in sorted(glob.glob(run_dir + '/stats/*.parquet')):
        t = pq.read_table(f, columns=['epoch'] + cols).to_pydict()
        for c in out: out[c] += t[c]
    o = np.argsort(out['epoch'])
    return {c: np.array(v, float)[o] for c, v in out.items()}


WORLDS = ['ap-C', 'ap-Cbar', 'ap2-salto', 'ap2-salto-fijo', 'ap3-ataque', 'ap4-ataque-senal', 'ap4-largo',
          'ap6-quimica', 'ap9-neurona-gratis', 'ap10-escaso', 'ap11-sin-tope']
NULLS = ['ap-P0', 'ap2-P0']


def cmd_equiv():
    bad = tot = 0
    for kind, step in (('A2', 0.01), ('C', 0.0)):
        for cap, ne in ((MAX_ADD, 300), (SAMPLE, 40)):  # sin tope el archivo exacto crece 512 por época: 40 épocas
            a1, n1, _ = run(kind, step, 0.05, 7, cap, ne, ExactArchive)
            a2, n2, _ = run(kind, step, 0.05, 7, cap, ne, TreeArchive)
            bad += int((a1 != a2).sum()); tot += len(a1)
            print(kind, cap, 'épocas distintas', int((a1 != a2).sum()), 'máx |Δ novelty_mean|', float(np.abs(n1 - n2).max()), flush=True)
    ok = bad <= 0.01 * tot
    print('EQUIVALENCIA', 'OK' if ok else 'FALLA', bad, '/', tot)
    json.dump(dict(ok=ok, bad=bad, total=tot), open(R + '_diag_medida_equiv.json', 'w'))


def cmd_calib():
    vals = []
    for w in WORLDS + NULLS:
        for d in sorted(glob.glob(R + w + '/s*')):
            s = real_series(d, ['novelty_mean'])
            m = s['novelty_mean'][(s['epoch'] >= 1) & (s['epoch'] <= 10)]
            if len(m): vals.append(float(np.nanmean(m)))
    target = float(np.median(vals))
    res = {}
    for sg in (0.01, 0.02, 0.03, 0.05, 0.08, 0.12):
        _, nm, _ = run('C1', 0.0, sg, 0, MAX_ADD, 10)
        res[sg] = float(nm.mean()); print('σ', sg, 'novelty_mean 1-10', round(res[sg], 4), flush=True)
    best = min(res, key=lambda s: abs(res[s] - target))
    print('mediana real', round(target, 4), 'de', len(vals), 'mundos · σ elegida', best)
    json.dump(dict(target=target, n=len(vals), sim=res, sigma=best), open(R + '_diag_medida_calib.json', 'w'))


def cmd_d1():
    sigma = json.load(open(R + '_diag_medida_calib.json'))['sigma']
    path = R + '_diag_medida_d1.jsonl'
    done = set()
    if os.path.exists(path):
        for l in open(path): r = json.loads(l); done.add((r['kind'], r['step'], r['cap'], r['seed']))
    confs = [('A1', 0.01), ('B', 0.02), ('C', 0.0)] + [('A2', s) for s in (0.002, 0.005, 0.01, 0.02, 0.05)]
    # Tope 32 (el de los mundos, el que usa la regla): 10 semillas. Sin tope (descriptivo): 3 semillas, porque el
    # archivo crece hasta 512 por época y cada ejecución tarda mucho más (09-12, 23:55).
    jobs = [(kind, step, cap, seed, sigma) for cap, ns in ((MAX_ADD, 10), (SAMPLE, 3)) for kind, step in confs
            for seed in range(ns) if (kind, step, cap, seed) not in done]
    from multiprocessing import Pool
    with Pool(int(os.environ.get('WORKERS', '8'))) as pool:
        for rec in pool.imap_unordered(_job, jobs):
            open(path, 'a').write(json.dumps(rec) + '\n')
            print(rec, flush=True)


def _job(j):
    kind, step, cap, seed, sigma = j
    added, _, means = run(kind, step, sigma, 1000 + seed, cap)
    E, T, r = te(added); se, sl, rs = speed_ratio(means)
    return dict(kind=kind, step=step, cap=cap, seed=seed, sigma=sigma, E=E, T=T, TE=r,
                s_early=se, s_late=sl, R=rs, archive=int(added.sum()))


def cmd_d2():
    out = {}
    for w in WORLDS + NULLS:
        for d in sorted(glob.glob(R + w + '/s*')):
            r = json.load(open(d + '/result.json')) if os.path.exists(d + '/result.json') else {}
            s = real_series(d, ['novelty_added'] + DESC)
            if r.get('stopped_extinct') or s['epoch'].max() < EPOCHS:
                out[f'{w}/{os.path.basename(d)}'] = dict(excluded=True); continue
            k = (s['epoch'] >= 1) & (s['epoch'] <= EPOCHS)
            ep = s['epoch'][k]; assert np.all(ep == np.arange(1, EPOCHS + 1)), d
            E, T, r_te = te(s['novelty_added'][k])
            means = np.stack([s[c][k] for c in DESC], 1)
            se, sl, rs = speed_ratio(means)
            out[f'{w}/{os.path.basename(d)}'] = dict(E=E, T=T, TE=r_te, s_early=se, s_late=sl, R=rs)
            print(w, os.path.basename(d), {a: round(b, 4) for a, b in out[f'{w}/{os.path.basename(d)}'].items()}, flush=True)
    json.dump(out, open(R + '_diag_medida_d2.json', 'w'), indent=1)


def cmd_regla():
    d1 = [json.loads(l) for l in open(R + '_diag_medida_d1.jsonl')]
    d2 = json.load(open(R + '_diag_medida_d2.json'))
    g = lambda kind, cap, step=None: [r for r in d1 if r['kind'] == kind and r['cap'] == cap and (step is None or r['step'] == step)]
    a1 = [r['TE'] for r in g('A1', MAX_ADD)]; b = [r['TE'] for r in g('B', MAX_ADD)]; c = [r['TE'] for r in g('C', MAX_ADD)]
    print('A1 tope 32 T/E', np.round(a1, 3), 'mediana', round(float(np.median(a1)), 3))
    print('B  tope 32 T/E', np.round(b, 3)); print('C  tope 32 T/E', np.round(c, 3))
    for cap in (MAX_ADD, SAMPLE):
        for kind, step in [('A1', 0.01), ('B', 0.02), ('C', 0.0)] + [('A2', s) for s in (0.002, 0.005, 0.01, 0.02, 0.05)]:
            rr = g(kind, cap, step)
            if rr:
                print(f'tope {cap:3d} {kind} paso {step:5.3f}: T/E mediana {np.median([r["TE"] for r in rr]):.3f}'
                      f' (≥0,5 en {sum(r["TE"] >= 0.5 for r in rr)}/{len(rr)}) · s tardía {np.median([r["s_late"] for r in rr]):.4f}'
                      f' · R {np.median([r["R"] for r in rr]):.3f}')
    ciega = float(np.median(a1)) < 0.3
    valida = sum(x >= 0.5 for x in a1) >= 9 and sum(x < 0.2 for x in b) >= 9 and sum(x < 0.2 for x in c) >= 9
    if sum(x >= 0.5 for x in c) >= 5: print('AVISO: C (alternancia entre modas) da T/E ≥ 0,5 en ≥ 5/10')
    vs = [s for s in (0.002, 0.005, 0.01, 0.02, 0.05) if sum(r['TE'] >= 0.5 for r in g('A2', MAX_ADD, s)) >= 9]
    print('v* (A2, tope 32):', min(vs) if vs else 'ninguna velocidad probada')
    tipos_mueven, tipos_cierran = [], []
    for w in WORLDS:
        rs = [v for k, v in d2.items() if k.split('/')[0] == w and not v.get('excluded')]
        if not rs: continue
        n = len(rs); mueve = sum(v['R'] >= 0.5 and v['TE'] < 0.3 for v in rs); cierra = sum(v['R'] < 0.3 for v in rs)
        print(f'{w:20s} n={n} R {np.round([v["R"] for v in rs], 2)} T/E {np.round([v["TE"] for v in rs], 2)} s tardía {np.round([v["s_late"] for v in rs], 4)}')
        if mueve >= math.ceil(2 * n / 3): tipos_mueven.append(w)
        if cierra >= math.ceil(2 * n / 3): tipos_cierran.append(w)
    for w in NULLS:
        rs = [v for k, v in d2.items() if k.split('/')[0] == w and not v.get('excluded')]
        print(f'{w:20s} (nulo) R {np.round([v["R"] for v in rs], 2)} T/E {np.round([v["TE"] for v in rs], 2)} s tardía {np.round([v["s_late"] for v in rs], 4)}')
    print('tipos que se mueven con T/E < 0,3:', tipos_mueven); print('tipos con R < 0,3:', tipos_cierran)
    if ciega: v = 'LA MEDIDA ES CIEGA (cuello): los negativos 1-11 pasan a no concluyentes'
    elif valida and len(tipos_mueven) >= 2: v = 'LA MEDIDA ES EL CUELLO: los mundos se mueven y la medida dice que no'
    elif valida and len(tipos_cierran) >= 3 and not tipos_mueven: v = 'LOS MUNDOS SE CIERRAN DE VERDAD'
    else: v = 'NO CONCLUYENTE: toca D3'
    print('medida válida:', valida, '· VEREDICTO:', v)


def cmd_cierra():
    """Aplica la regla, guarda su salida en _diag_medida_regla.txt y deja la marca diag_medida_hecho."""
    import contextlib, io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cmd_regla()
    print(buf.getvalue())
    open(R + '_diag_medida_regla.txt', 'w', encoding='utf-8').write(buf.getvalue())
    open(R + 'diag_medida_hecho', 'w').close()


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    dict(equiv=cmd_equiv, calib=cmd_calib, d1=cmd_d1, d2=cmd_d2, regla=cmd_regla, cierra=cmd_cierra)[sys.argv[1]]()
