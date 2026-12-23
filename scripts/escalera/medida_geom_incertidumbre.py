"""Incertidumbre de la regla G por bootstrap de semillas. Descriptivo y no prerregistrado (añadido el 23-12-2026)."""
import sys
import numpy as np
import medida_corregida as M

if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
g = M.read_jsonl(M.R + '_medida_geom.jsonl')
S = sorted({r['sigma'] for r in g}); DIMS = (6, 7, 8)
SIM = {(d, s): np.array([r['T'] for r in g if r['dim'] == d and r['sigma'] == s]) for d in DIMS for s in S}
OBS = {w: np.array([M.observed_T(w, s)[1] for s in M.SEEDS[w]]) for w in ('ap2-salto', 'ap3-ataque', 'ap4-ataque-senal')}
rng = np.random.default_rng(0)


def share(boot_obs, boot_sim):
    pick = lambda v, on: float(np.median(v[rng.integers(len(v), size=len(v))] if on else v))
    o = {k: pick(v, boot_obs) for k, v in OBS.items()}
    t = {k: pick(v, boot_sim) for k, v in SIM.items()}
    sg = np.interp(np.log(o['ap2-salto']), np.log([t[6, s] for s in S]), S)
    lp = {d: np.interp(sg, S, np.log([t[d, s] for s in S])) for d in DIMS}
    return (sg, (lp[7] - lp[6]) / np.log(o['ap3-ataque'] / o['ap2-salto']),
            (lp[8] - lp[7]) / np.log(o['ap4-ataque-senal'] / o['ap3-ataque']))


print(len(g), 'nubes; puntual (σ, depredación, señales):', np.round(share(False, False), 3))
for name, a in (('solo semillas sintéticas', (False, True)), ('sintéticas y mundos', (True, True))):
    b = np.array([share(*a) for _ in range(4000)])
    print(name, 'percentiles 5·50·95: depredación', np.round(np.quantile(b[:, 1], [.05, .5, .95]), 2),
          'señales', np.round(np.quantile(b[:, 2], [.05, .5, .95]), 2),
          'P(basta)', np.round((b[:, 1:] >= 1).mean(0), 2), 'P(no basta)', np.round((b[:, 1:] < 0.5).mean(0), 2))
