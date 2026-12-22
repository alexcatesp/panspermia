"""Corrección de la medida de apertura (prerregistro en apertura.md, «Corrección de la medida»). Solo observa; CPU.

La medida original (`novelty_added`) usa un umbral fijo en 12 dimensiones, y cada canal encendido (ataque, señal,
química) activa dimensiones que en el mundo de control son constantes. Aquí no se toca NoveltyArchive.

Subcomandos (los largos son reanudables: cada resultado se añade a un .jsonl y no se repite; WORKERS <= 8):
  dims       procesos sintéticos de D1 con 6, 7, 8 y 11 dimensiones activas (12 solo para la nube quieta)
  geom       nube quieta isótropa en 6, 7 y 8 dimensiones y varias σ (regla G)
  valida     control sintético del test de orden de D3
  nubes      control sintético de las nubes calibradas
  canales    qué columnas desc_* varían en cada mundo (comprueba las dimensiones activas)
  extrae     descriptores completos desde los checkpoints (necesita orbax/JAX: WSL, PYTHONPATH de panspermia-p4)
  efectos    F (6 dimensiones comunes) y, solo si alguna nube calibrada supera su control, Q; necesita `extrae`
  d3         test de orden en ap11-sin-tope; necesita `extrae`
  regla      aplica las reglas prerregistradas a lo que haya
"""
import json, math, os, sys
from multiprocessing import Pool
for _v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_v, '1')                # un hilo por proceso: el equipo se comparte
import numpy as np
from scipy.spatial import cKDTree
from scipy.stats import mannwhitneyu, norm, rankdata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diag_medida as dm

R = dm.R
OUT = R + '_medida_desc/'                         # descriptores extraídos
DESC = [c[len('desc_'):] for c in dm.DESC]
COMMON = [0, 1, 2, 5, 6, 7]                       # speed, turn, intake, dispersion, aggregation, repro_age
ACTIVE = {'ap2-salto': COMMON, 'ap3-ataque': sorted(COMMON + [3]), 'ap4-ataque-senal': sorted(COMMON + [3, 4]),
          'ap6-quimica': sorted(COMMON + [3, 4, 8, 9, 10]), 'ap11-sin-tope': sorted(COMMON + [3, 4, 8, 9, 10])}
SEEDS = {'ap2-salto': range(30, 36), 'ap3-ataque': range(30, 36), 'ap4-ataque-senal': range(30, 36),
         'ap6-quimica': range(30, 33), 'ap11-sin-tope': range(30, 33)}
D3_EPOCHS = list(range(600, 2001, 100))           # sin el transitorio inicial (panel 12)
LATE = 5                                          # últimos checkpoints del test de orden (1.600-2.000)
OFFSETS = (0.02, 0.05, 0.10)                      # desplazamientos del logaritmo de Q (robustez)
NPERM = 999
WORKERS = min(8, int(os.environ.get('WORKERS', '8')))


# --- utilidades --------------------------------------------------------------------------------------------------

def read_jsonl(path):
    return [json.loads(l) for l in open(path, encoding='utf-8')] if os.path.exists(path) else []


def run_jobs(path, fn, jobs, keys):
    """Ejecuta los trabajos que falten y añade cada resultado al .jsonl según termina."""
    done = {tuple(r[k] for k in keys) for r in read_jsonl(path)}
    todo = [j for j in jobs if tuple(j[k] for k in keys) not in done]
    print(f'{len(done)} hechos, {len(todo)} por hacer', flush=True)
    if not todo:
        return
    with Pool(WORKERS) as pool:
        for rec in pool.imap_unordered(fn, todo):
            with open(path, 'a', encoding='utf-8') as f:
                f.write(json.dumps(rec) + '\n')
            print(rec, flush=True)


# --- procesos sintéticos en d dimensiones activas (una dimensión constante no cambia ninguna distancia) ----------

def synth_job(j):
    dm.DIM = j['dim']
    added, _, means = dm.run(j['kind'], j['step'], j['sigma'], 2000 + j['seed'], dm.MAX_ADD)
    E, T, r = dm.te(added)
    return dict(j, E=E, T=T, TE=r, s_late=dm.speed_ratio(means)[1], archive=int(added.sum()))


KEYS = ('kind', 'step', 'sigma', 'dim', 'seed')


def cmd_dims():
    confs = [('C1', 0.0), ('C', 0.0), ('B', 0.02), ('A2', 0.002), ('A2', 0.005), ('A2', 0.01), ('A2', 0.02)]
    jobs = [dict(kind=k, step=s, sigma=0.05, dim=d, seed=i) for i in range(5) for d in (6, 7, 8, 11) for k, s in confs]
    jobs += [dict(kind='C1', step=0.0, sigma=0.05, dim=12, seed=i) for i in range(5)]
    run_jobs(R + '_medida_dims.jsonl', synth_job, jobs, KEYS)


def cmd_geom():
    jobs = [dict(kind='C1', step=0.0, sigma=s, dim=d, seed=i) for i in range(5) for s in (0.05, 0.06, 0.07, 0.08)
            for d in (6, 7, 8)]
    run_jobs(R + '_medida_geom.jsonl', synth_job, jobs, KEYS)


# --- nube quieta calibrada: marginales empíricas + correlaciones (cópula gaussiana) -------------------------------

class Cloud:
    """Nube estacionaria con las marginales de una población real y sus correlaciones de rango."""
    def __init__(self, x):
        self.sorted = np.sort(x, axis=0)
        z = np.stack([norm.ppf(rankdata(c, method='average') / (len(c) + 1)) for c in x.T], 1)
        sd = z.std(0); z = np.where(sd > 1e-9, z, 0.0)
        cov = np.eye(x.shape[1])
        on = np.flatnonzero(sd > 1e-9)
        if len(on) > 1:
            cov[np.ix_(on, on)] = np.corrcoef(z[:, on].T)
        w, v = np.linalg.eigh(cov)
        self.root = v * np.sqrt(np.maximum(w, 0.0))

    def sample(self, rng, n):
        u = norm.cdf(rng.normal(size=(n, self.sorted.shape[1])) @ self.root.T)
        # cuantil interpolado entre observaciones contiguas: conserva los valores repetidos (p. ej. ataque = 0)
        pos = u * (len(self.sorted) - 1); lo = np.floor(pos).astype(int); hi = np.minimum(lo + 1, len(self.sorted) - 1)
        a, b = np.take_along_axis(self.sorted, lo, 0), np.take_along_axis(self.sorted, hi, 0)
        return a + (pos - lo) * (b - a)


class Smooth:
    """Nube estacionaria por interpolación: un individuo real movido hacia uno de sus 5 vecinos. Conserva grupos."""
    def __init__(self, x, k=5):
        self.x = x; self.nn = cKDTree(x).query(x, k=k + 1)[1][:, 1:]

    def sample(self, rng, n):
        i = rng.integers(len(self.x), size=n); j = self.nn[i, rng.integers(self.nn.shape[1], size=n)]
        return self.x[i] + rng.random((n, 1)) * (self.x[j] - self.x[i])


NUBES = {'copula': Cloud, 'suave': Smooth}


def still_T(sampler, seed, n=dm.SAMPLE, epochs=dm.EPOCHS):
    """T y E de la medida original con una población que no cambia."""
    rng = np.random.default_rng(seed)
    arch = dm.TreeArchive(dm.MAX_ADD)
    added = np.array([arch.update(sampler(rng, n))[1] for _ in range(epochs)])
    E, T, _ = dm.te(added)
    return E, T


# --- test de orden (D3) ------------------------------------------------------------------------------------------

def knn_blocks(X, k):
    """B[i][j]: las k distancias menores de cada punto de X[i] a X[j] (i != j)."""
    trees = [cKDTree(x) for x in X]
    return [[None if i == j else trees[j].query(X[i], k=k)[0].reshape(len(X[i]), -1).astype(np.float32)
             for j in range(len(X))] for i in range(len(X))]


def order_test(X, rng, late=LATE, nperm=NPERM):
    """¿Están los últimos checkpoints más lejos de TODO lo anterior de lo que tocaría si el orden diera igual?

    L = media, en los `late` últimos, de la distancia media a los k vecinos de la unión de los checkpoints previos.
    Nulo: el orden temporal es intercambiable (población quieta o que alterna entre estados ya vistos), sea cual sea
    el número de dimensiones, σ, colas o correlaciones. Devuelve L / media del nulo y p de una cola.
    """
    m = min(len(x) for x in X)
    X = [x[rng.choice(len(x), m, replace=False)] for x in X]
    k = min(dm.K, m)
    B = knn_blocks(X, k)
    n = len(X)
    cache = {}

    def dist(i, prev):
        key = (i, frozenset(prev))
        if key not in cache:
            a = np.concatenate([B[i][j] for j in prev], 1)
            cache[key] = float(np.partition(a, k - 1, 1)[:, :k].mean())
        return cache[key]

    def stat(order):
        return np.mean([dist(order[r], order[:r]) for r in range(n - late, n)])

    obs = stat(list(range(n)))
    null = np.array([stat(rng.permutation(n).tolist()) for _ in range(nperm)])
    return dict(L=float(obs), null=float(null.mean()), ratio=float(obs / null.mean()),
                p=float((1 + (null >= obs - 1e-12).sum()) / (nperm + 1)), m=int(m))


def test_cloud(kind, rng, d):
    """Poblaciones quietas de prueba con σ ~ 0,02-0,1 y un canal con muchos ceros."""
    mix = rng.normal(size=(d, d)); scale = rng.uniform(0.02, 0.1, d); mid = rng.uniform(0.15, 0.6, d)
    centers = mid + rng.uniform(-0.2, 0.2, size=(4, d)); w = rng.dirichlet(np.full(4, 2.0)); bend = rng.uniform(-1, 1, d)

    def sample(r, n):
        z = r.normal(size=(n, d)) @ (0.5 * mix / np.linalg.norm(mix, axis=0) + 0.8 * np.eye(d))
        x = scale * np.sinh(0.7 * z)
        if kind == 'pesada': x = mid + x                                   # colas pesadas, una sola nube
        elif kind == 'grupos': x = centers[r.choice(4, n, p=w)] + 0.5 * x  # 4 clados
        else: x = mid + 0.5 * x + 0.1 * bend * (z[:, :1] ** 2 - 1)         # dependencia no monótona
        x[:, -1] = np.where(z[:, -1] > 0.5, x[:, -1], 0.0)
        return np.clip(x, 0, 1)
    return sample


def order_synth(kind, step, d, seed, n=600, epochs=dm.EPOCHS):
    """Poblaciones de n individuos en las épocas de D3 para un proceso sintético."""
    rng = np.random.default_rng([seed, d, 77])
    c = np.full(d, 0.5); modes = rng.uniform(0.2, 0.8, size=(4, d)); X = []
    unit = lambda: (lambda u: u / np.linalg.norm(u))(rng.normal(size=d))
    for t in range(1, epochs + 1):
        if kind in ('A2', 'B'):
            c = dm.reflect(c + (step if kind == 'A2' else 0.02 * min(1.0, 100.0 / t)) * unit())
        elif kind.startswith('OU'):  # deriva estacionaria que vuelve al centro, con memoria de τ épocas
            c = c + (0.5 - c) / int(kind[2:]) + step * unit()
        if t not in D3_EPOCHS:
            continue
        if kind == 'C':
            ctr = np.repeat(modes, rng.multinomial(n, rng.dirichlet(np.ones(4))), 0)
        elif kind == 'Clento':  # alterna despacio entre las 4 modas, con un ciclo de 800 épocas
            w = np.exp(3 * np.cos(2 * np.pi * (t / 800 - np.arange(4) / 4)))
            ctr = np.repeat(modes, rng.multinomial(n, w / w.sum()), 0)
        else:
            ctr = np.repeat(c[None], n, 0)
        X.append(np.clip(ctr + rng.normal(scale=0.05, size=(n, d)), 0, 1))
    return X


ORDEN = [('C1', 0.0), ('C', 0.0), ('Clento', 0.0), ('B', 0.02), ('OU200', 0.01), ('OU400', 0.01), ('OU800', 0.01),
         ('A2', 0.002), ('A2', 0.005), ('A2', 0.01)]


def valida_job(j):
    if j['test'] == 'orden':
        rng = np.random.default_rng([j['seed'], j['dim'], 5])
        return dict(j, **order_test(order_synth(j['kind'], j['step'], j['dim'], j['seed']), rng, nperm=199))
    true = test_cloud(j['kind'], np.random.default_rng([j['seed'], j['dim'], 6]), j['dim'])
    x = true(np.random.default_rng([j['seed'], 2]), 2000)
    T = still_T(true, [j['seed'], 1])[1]
    Tn = {name: still_T(cls(x).sample, [j['seed'], 3])[1] for name, cls in NUBES.items()}
    return dict(j, T=T, T_null=Tn, ratio={k: (T + 0.05) / (v + 0.05) for k, v in Tn.items()})


VALIDA = R + '_medida_valida2.jsonl'


def cmd_valida():
    jobs = [dict(test='orden', kind=k, step=s, dim=d, seed=i) for i in range(20) for d in (6, 11) for k, s in ORDEN]
    run_jobs(VALIDA, valida_job, jobs, ('test', 'kind', 'step', 'dim', 'seed'))


def cmd_nubes():
    jobs = [dict(test='nube', kind=k, step=0.0, dim=d, seed=i) for i in range(4) for d in (6, 7, 8)
            for k in ('pesada', 'grupos', 'curva')]
    run_jobs(VALIDA, valida_job, jobs, ('test', 'kind', 'step', 'dim', 'seed'))


# --- datos reales ------------------------------------------------------------------------------------------------

def summary(w, s):
    return json.load(open(f'{R}{w}/s{s}/stats/summary.json', encoding='utf-8'))


def observed_T(w, s):
    rows = sorted(summary(w, s), key=lambda r: r['epoch'])[:dm.EPOCHS]
    assert [r['epoch'] for r in rows] == list(range(1, dm.EPOCHS + 1)), (w, s)
    return dm.te(np.array([r['novelty_added'] for r in rows]))[:2]


def cmd_canales():
    out = {}
    for w in SEEDS:
        for s in SEEDS[w]:
            rows = summary(w, s)
            on = [i for i, c in enumerate(dm.DESC) if len({r[c] for r in rows if r.get(c) is not None}) > 1]
            out[f'{w}/s{s}'] = [DESC[i] for i in on]
            print(w, s, len(on), 'activas', 'OK' if on == list(ACTIVE[w]) else 'NO COINCIDE: ' + str(out[f'{w}/s{s}']))
    json.dump(out, open(R + '_medida_canales.json', 'w'), indent=1)


def descriptors(v, C):
    """Copia numpy de metrics.descriptors; `extrae` la comprueba contra las medias desc_* guardadas."""
    m = v['alive'] & (v['age'] >= C.DESCRIPTOR_MIN_AGE)
    age = np.maximum(v['age'][m], 1).astype(np.float64)
    h = v['sig_hist'][m].astype(np.float64); p = h / np.maximum(h.sum(1, keepdims=True), 1e-9)
    ent = -np.sum(np.where(p > 0, p * np.log(np.maximum(p, 1e-12)), 0.0), 1) / math.log(C.SIGNAL_BINS)
    rep = v['first_repro_age'][m].astype(np.float64); rep = np.where(rep < 0, age, rep) / C.SENESCENCE_START
    d = np.stack([v['speed'][m] / age / C.V_OBS_SCALE, v['turn'][m] / age, v['intake'][m] / age / (C.EAT_RATE * C.DT),
                  v['attack'][m] / age, ent, np.linalg.norm(v['disp'][m], axis=1) / C.WORLD_L,
                  v['neighbors'][m] / age / 10.0, rep,
                  *(v['emitted'][m][:, i] / age / (C.EMIT_RATE * C.DT) for i in range(C.N_CHEM)),
                  v['toxic_intake'][m] / np.maximum(v['intake'][m], 1e-9)], 1)
    return np.clip(d, 0.0, 1.0)


def cmd_extrae():
    os.environ['JAX_PLATFORMS'] = 'cpu'
    import pathlib
    import orbax.checkpoint as ocp
    from panspermia import config as C
    os.makedirs(OUT, exist_ok=True)
    for w in SEEDS:
        for s in SEEDS[w]:
            rows = {r['epoch']: r for r in summary(w, s)}
            for ep in (D3_EPOCHS if w == 'ap11-sin-tope' else (1000, 2000)):  # un mundo que falle no para el resto
                f = f'{OUT}{w}_s{s}_{ep}.npy'
                if os.path.exists(f):
                    continue
                t = ocp.PyTreeCheckpointer().restore(pathlib.Path(f'{R}{w}/s{s}/checkpoints/{ep}/default').resolve())
                v = {k: np.asarray(x) for k, x in dict(t['behavior'], alive=t['alive'], age=t['age']).items()}
                x = descriptors(v, C)
                err = max(abs(float(a) - rows[ep][c]) for a, c in zip(x.mean(0), dm.DESC))
                if err > 1e-6:  # el checkpoint no reproduce lo que midió la ejecución: no se usa
                    print(f'ERROR {w} s{s} época {ep}: las medias no coinciden con stats ({err:.2e}); no se guarda', flush=True)
                    continue
                np.save(f + '.tmp.npy', x); os.replace(f + '.tmp.npy', f)
                print(w, s, ep, x.shape, f'{err:.1e}', flush=True)


def load(w, s, ep):
    return np.load(f'{OUT}{w}_s{s}_{ep}.npy')


def nube_valida():
    """Nube que supera el control sintético: mediana de T/T_nube en [0,8; 1,25] en cada tipo y dimensión."""
    r = [x for x in read_jsonl(VALIDA) if x['test'] == 'nube']
    for name in NUBES:  # la cópula tiene preferencia si pasan las dos
        g = {}
        for x in r: g.setdefault((x['kind'], x['dim']), []).append(x['ratio'][name])
        if len(g) == 9 and all(len(v) >= 4 and 0.8 <= np.median(v) <= 1.25 for v in g.values()):
            return name
    return None


def efectos_job(j):
    w, s = j['world'], j['seed']
    X1, X2 = load(w, s, 1000), load(w, s, 2000)
    E, T = observed_T(w, s)
    # T de la nube quieta (3 réplicas por checkpoint), en las dimensiones activas y en las 6 comunes
    sim = lambda x, cols, i: [still_T(NUBES[j['nube']](x[:, cols]).sample, [s, i, k], min(len(x), dm.SAMPLE))[1] for k in range(3)]
    Tn = T6 = None
    if j['nube']:
        Tn = {ep: float(np.mean(sim(x, ACTIVE[w], i))) for i, (ep, x) in enumerate((('1000', X1), ('2000', X2)))}
        T6 = float(np.mean(sim(X1, COMMON, 2) + sim(X2, COMMON, 3)))
    rng = np.random.default_rng([s, 9])
    m = 256
    if len(X1) < m or len(X2) < 2 * m:
        F = {'6': None, '5': None}
    else:
        perm = rng.permutation(len(X2)); old = X1[rng.choice(len(X1), m, replace=False)]
        a, b = X2[perm[:m]], X2[perm[m:2 * m]]
        far = lambda ref, c: float((cKDTree(ref[:, c]).query(a[:, c], k=dm.K)[0].mean(1) >= dm.THR).mean())
        F = {n: far(old, c) - far(b, c) for n, c in (('6', COMMON), ('5', COMMON[:-1]))}  # 5: sin repro_age
    return dict(j, E=E, T=T, T_null=Tn, T_null6=T6, F=F, n=[len(X1), len(X2)], sd=X2.std(0).tolist())


def cmd_efectos():
    name = nube_valida()
    if name is None:
        print('ninguna nube supera el control sintético: solo se calcula F (descriptiva)')
    canales = json.load(open(R + '_medida_canales.json', encoding='utf-8'))
    jobs = []
    for w in ('ap2-salto', 'ap3-ataque', 'ap4-ataque-senal', 'ap6-quimica'):
        for s in SEEDS[w]:
            if canales[f'{w}/s{s}'] != [DESC[i] for i in ACTIVE[w]]:
                raise SystemExit(f'{w} s{s}: las dimensiones activas no son las previstas')
            jobs.append(dict(world=w, seed=s, nube=name))
    run_jobs(R + '_medida_efectos.jsonl', efectos_job, jobs, ('world', 'seed', 'nube'))


def d3_job(j):
    X = [load('ap11-sin-tope', j['seed'], ep) for ep in D3_EPOCHS]
    cols = COMMON if j['dims'] == 'comunes' else ACTIVE['ap11-sin-tope']
    return dict(j, **order_test([x[:, cols] for x in X], np.random.default_rng([j['seed'], 11])))


def cmd_d3():
    jobs = [dict(seed=s, dims=d) for d in ('activas', 'comunes') for s in SEEDS['ap11-sin-tope']]
    run_jobs(R + '_medida_d3.jsonl', d3_job, jobs, ('seed', 'dims'))


# --- reglas ------------------------------------------------------------------------------------------------------

def compara(rows, hi, lo):
    """Regla de un efecto. Devuelve (veredicto, detalle)."""
    A, B = ([r for r in rows if r['world'] == w] for w in (hi, lo))
    if len(A) < 6 or len(B) < 6:
        return 'SIN DECIDIR (faltan descriptores)', {}

    def q(rr, eps, eps_key):  # logaritmo de T observada / T de la nube
        null = lambda r: np.mean(list(r['T_null'].values())) if eps_key == 'ambas' else r['T_null'][eps_key]
        return np.array([math.log((r['T'] + eps) / (null(r) + eps)) for r in rr])

    cond = [(e, k) for e in OFFSETS for k in ('ambas', '2000')]
    ratio = {c: float(np.exp(np.median(q(A, *c)) - np.median(q(B, *c)))) for c in cond}
    pv = {c: float(mannwhitneyu(q(A, *c), q(B, *c), alternative='greater', method='exact').pvalue) for c in cond}
    main = (0.05, 'ambas'); a, b = q(A, *main), q(B, *main)
    rng = np.random.default_rng(12)
    boot = np.median(a[rng.integers(6, size=(10000, 6))], 1) - np.median(b[rng.integers(6, size=(10000, 6))], 1)
    upper = float(np.exp(np.quantile(boot, 0.95)))
    F = lambda rr: [r['F']['6'] for r in rr if r['F']['6'] is not None]
    dF = float(np.median(F(A)) - np.median(F(B))) if F(A) and F(B) else None
    div = (np.median([r['T_null6'] for r in A]) + 0.05) / (np.median([r['T_null6'] for r in B]) + 0.05)
    d = dict(ratio=ratio[main], p=pv[main], upper95=upper, dF=dF, diversidad6=float(div),
             ratio_min=min(ratio.values()), p_max=max(pv.values()))
    if dF is not None and dF >= -0.02 and d['p_max'] <= 0.025 and d['ratio_min'] >= 1.25:
        return 'CONFIRMADO', d
    if ratio[main] <= 1.1 and upper < 1.25:
        return ('DESCARTADO' if div <= 1.25 else 'DESCARTADO COMO RECAMBIO (hay más diversidad en pie en las 6 comunes)'), d
    return 'SIN DECIDIR', d


def geometria(obs_hi, obs_lo, pred):
    """Regla G: parte (en logaritmos) del cociente observado que da una nube quieta con una dimensión más."""
    real = obs_hi / obs_lo
    if real <= 1.1: return 'NO APLICA', None
    share = math.log(pred) / math.log(real)
    return ('LA GEOMETRÍA BASTA' if share >= 1 else 'LA GEOMETRÍA NO BASTA' if share < 0.5 else 'INTERMEDIO'), share


def cmd_regla():
    dims = read_jsonl(R + '_medida_dims.jsonl'); geom = read_jsonl(R + '_medida_geom.jsonl')
    print('== D1 por dimensiones activas (σ 0,05; tope 32): mediana de E, T, T/E y nº con T/E ≥ 0,5')
    for d in (6, 7, 8, 11, 12):
        for k, s in (('C1', 0.0), ('C', 0.0), ('B', 0.02), ('A2', 0.002), ('A2', 0.005), ('A2', 0.01), ('A2', 0.02)):
            r = [x for x in dims if (x['dim'], x['kind'], x['step']) == (d, k, s)]
            if r:
                med = lambda c: float(np.median([x[c] for x in r]))
                print(f'd={d:2d} {k:2s} {s:5.3f} n={len(r)}: E {med("E"):5.2f} T {med("T"):5.2f} T/E {med("TE"):.3f}'
                      f' ({sum(x["TE"] >= 0.5 for x in r)}/{len(r)})')
    print('== G: nube quieta con la σ que iguala T de ap2-salto en 6 dimensiones')
    if geom:
        T = lambda d, s: float(np.median([x['T'] for x in geom if x['dim'] == d and x['sigma'] == s]))
        S = sorted({x['sigma'] for x in geom})
        for s in S: print(f'σ {s}: T = ' + ' · '.join(f'{T(d, s):.2f} (d={d})' for d in (6, 7, 8)))
        obs = {w: float(np.median([observed_T(w, s)[1] for s in SEEDS[w]])) for w in ('ap2-salto', 'ap3-ataque', 'ap4-ataque-senal')}
        lt = np.log([T(6, s) for s in S])
        if lt[0] <= np.log(obs['ap2-salto']) <= lt[-1] and (np.diff(lt) > 0).all():
            sg = float(np.interp(np.log(obs['ap2-salto']), lt, S))
            pr = {d: float(np.exp(np.interp(sg, S, np.log([T(d, s) for s in S])))) for d in (6, 7, 8)}
            for name, a, b, da, db in (('depredación', 'ap3-ataque', 'ap2-salto', 7, 6), ('señales', 'ap4-ataque-senal', 'ap3-ataque', 8, 7)):
                pred = pr[da] / pr[db]; v, share = geometria(obs[a], obs[b], pred)
                print(f'{name}: σ {sg:.4f}; previsto ×{pred:.2f}, observado ×{obs[a] / obs[b]:.2f}, parte explicada {share} → {v}')
        else:
            print('σ fuera de la rejilla o T no creciente: G no se aplica')
    val = read_jsonl(VALIDA)
    print('== Validación sintética')
    hits = {}
    for d in (6, 11):
        for k, s in ORDEN:
            r = [x for x in val if (x['test'], x['dim'], x['kind'], x['step']) == ('orden', d, k, s)]
            hits[d, k, s] = sum(x['p'] <= 0.05 for x in r) if len(r) == 20 else None
            print(f'orden d={d:2d} {k:6s} {s:5.3f}: p ≤ 0,05 en {hits[d, k, s]}/20')
    for d in (6, 7, 8):
        for k in ('pesada', 'grupos', 'curva'):
            r = [x['ratio'] for x in val if (x['test'], x['kind'], x['dim']) == ('nube', k, d)]
            if r: print(f'nube d={d} {k:6s}: mediana T/T_nube ' + ' · '.join(f'{n} {np.median([x[n] for x in r]):.2f}' for n in NUBES))
    name = nube_valida(); print('nube válida:', name)
    print('== Efectos')
    ef = [r for r in read_jsonl(R + '_medida_efectos.jsonl') if r['nube'] == name]
    for label, a, b in (('depredación', 'ap3-ataque', 'ap2-salto'), ('señales', 'ap4-ataque-senal', 'ap3-ataque')):
        print(label, *(compara(ef, a, b) if name else ('SIN DECIDIR (ninguna nube válida: hacen falta las muestras por época)',)))
    print('== D3')
    # puerta: quieta, alternancia y convergente <= 3/20 falsos positivos; paso 0,005 >= 16/20 aciertos
    ok = all(hits[d, k, s] is not None and hits[d, k, s] <= 3 for d in (6, 11) for k, s in ORDEN[:4]) and \
        all((hits[d, 'A2', 0.005] or 0) >= 16 for d in (6, 11))
    d3 = [x for x in read_jsonl(R + '_medida_d3.jsonl') if x['dims'] == 'activas']
    if not ok: print('NO VÁLIDO: el test no supera el control sintético')
    elif len(d3) < 3: print('SIN DECIDIR (faltan descriptores)')
    else:
        pos = sum(x['p'] <= 0.05 for x in d3)
        print([(x['seed'], round(x['ratio'], 3), x['p']) for x in d3],
              'SIGUE DESPLAZÁNDOSE (no equivale a apertura)' if pos == 3 else 'NO SE DETECTA DESPLAZAMIENTO' if pos <= 1 else 'SIN DECIDIR')


if __name__ == '__main__':
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
    dict(dims=cmd_dims, geom=cmd_geom, valida=cmd_valida, nubes=cmd_nubes, canales=cmd_canales, extrae=cmd_extrae, efectos=cmd_efectos,
         d3=cmd_d3, regla=cmd_regla)[sys.argv[1]]()
