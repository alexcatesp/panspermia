"""Diagnóstico de la pausa de capacidad de ap10-escaso s30 (época 1.400; solo observa, decisión del responsable 03-12).

Repite la batería vigente sobre el checkpoint con PROBE_AGENTS 512 (en vez de 64) y 4 sorteos distintos
(se desplaza `step`, del que sale la clave), y lo mismo en s31 y s32 en la misma época como referencia.
Regla fijada antes de mirar: la ventaja es real si en s30 la media de patch_gain de los 4 sorteos es >= 0,10
y los 4 son > 0. Salida: runs/fase1d/_ap10_pausa_diag.jsonl.
Uso (rama escalera-p4): PYTHONPATH=/mnt/d/Development/panspermia-p4/src python ap10_pausa_diag.py
"""
import json, shutil, tempfile
from pathlib import Path
import jax, numpy as np, orbax.checkpoint as ocp
from panspermia import capability, island
from panspermia import config as C

R = Path('/mnt/d/Development/panspermia/runs/fase1d')
E = Path('/mnt/d/Development/panspermia/scripts/escalera')
spec = json.load(open(E / 'apertura10_30.json'))[0]
for k, v in spec['config'].items():
    setattr(C, k, v)
C.PROBE_AGENTS = 512
island.setup_determinism()
out = R / '_ap10_pausa_diag.jsonl'
for seed in (30, 31, 32):
    run = R / 'ap10-escaso' / f's{seed}'
    if not (run / 'checkpoints' / '1400').exists():
        print('sin checkpoint 1400 en', run); continue
    template = island.init_island(seed, spec['node'].encode(), n_max=spec['n_max'], n_init=spec['n_init'],
                                  env_overrides=spec['env'])
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(run / 'checkpoints' / '1400', Path(tmp) / '1400')
        mngr = ocp.CheckpointManager(Path(tmp))
        abstract = jax.tree.map(ocp.utils.to_shape_dtype_struct, template)
        state = mngr.restore(1400, args=ocp.args.StandardRestore(abstract))
    gains = []
    for i in range(4):
        m = capability.run_battery(state.replace(step=state.step + 7919 * i), 0.0)
        gains.append(m['patch_gain'])
        print(seed, i, {k: round(v, 3) for k, v in m.items()})
        with out.open('a') as f:
            f.write(json.dumps({'seed': seed, 'epoch': 1400, 'sorteo': i, **m}) + '\n')
    print('s%d patch_gain media %.3f · %s' % (seed, np.mean(gains), [round(g, 3) for g in gains]))
    if seed == 30:
        print('VENTAJA REAL' if np.mean(gains) >= 0.10 and min(gains) > 0 else 'NO SE CONFIRMA')
