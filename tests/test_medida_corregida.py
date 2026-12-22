"""Corrección de la medida de apertura (panel 12): piezas que no necesitan JAX ni datos de runs/."""
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

pytest.importorskip("scipy")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "escalera"))
import medida_corregida as M  # noqa: E402


def _rows(world, T, null, F=0.0, null6=0.5):
    return [dict(world=world, T=T * f, T_null={"1000": null, "2000": null}, T_null6=null6, F={"6": F, "5": F})
            for f in (0.90, 0.95, 1.0, 1.02, 1.05, 1.1)]


def test_effect_rule_uses_calibrated_null():
    lo = _rows("lo", 0.5, 0.5)
    assert M.compara(_rows("hi", 1.5, 0.5) + lo, "hi", "lo")[0] == "CONFIRMADO"
    # el triple de novedad, pero también el triple en su nube quieta: no queda efecto
    assert M.compara(_rows("hi", 1.5, 1.5) + lo, "hi", "lo")[0] == "DESCARTADO"
    assert M.compara(_rows("hi", 1.5, 1.5, null6=1.5) + lo, "hi", "lo")[0].startswith("DESCARTADO COMO RECAMBIO")
    assert M.compara(_rows("hi", 1.5, 0.5, F=-0.1) + lo, "hi", "lo")[0] == "SIN DECIDIR"
    assert M.compara(_rows("hi", 1.5, 0.5)[:5] + lo, "hi", "lo")[0].startswith("SIN DECIDIR")


def test_geometry_rule():
    assert M.geometria(2.6, 1.0, 2.7)[0] == "LA GEOMETRÍA BASTA"
    assert M.geometria(2.6, 1.0, 1.1)[0] == "LA GEOMETRÍA NO BASTA"
    assert M.geometria(1.0, 1.0, 2.0)[0] == "NO APLICA"


@pytest.mark.parametrize("name", list(M.NUBES))
def test_clouds_keep_marginals_and_zeros(name):
    x = M.test_cloud("pesada", np.random.default_rng(0), 6)(np.random.default_rng(1), 2000)
    y = M.NUBES[name](x).sample(np.random.default_rng(2), 4000)
    assert np.allclose(x.mean(0), y.mean(0), atol=0.01)
    assert np.allclose(x.std(0), y.std(0), rtol=0.15)
    assert abs((x[:, -1] == 0).mean() - (y[:, -1] == 0).mean()) < 0.15


def test_order_test_flags_drift_not_alternation():
    rng = np.random.default_rng(0)
    still = [rng.normal(0.5, 0.05, (200, 6)) for _ in range(15)]
    drift = [x + 0.03 * i for i, x in enumerate(still)]
    alternating = [x + 0.3 * (i % 2) for i, x in enumerate(still)]
    p = [M.order_test(X, np.random.default_rng(1), nperm=199)["p"] for X in (still, drift, alternating)]
    assert p[1] <= 0.05 and p[0] > 0.05 and p[2] > 0.05


def test_descriptors_match_metrics():
    pytest.importorskip("jax")
    from panspermia import config as C, metrics
    r = np.random.default_rng(0); n = 300
    v = dict(alive=r.random(n) < 0.8, age=r.integers(0, 6000, n), speed=r.random(n) * 9e3, turn=r.random(n) * 900,
             intake=r.random(n) * 300, attack=r.random(n) * 90, neighbors=r.random(n) * 9e3,
             sig_hist=r.integers(0, 50, (n, C.SIGNAL_BINS)), disp=r.normal(0, 200, (n, 2)),
             first_repro_age=r.integers(-1, 4000, n), emitted=r.random((n, C.N_CHEM)) * 90, toxic_intake=r.random(n) * 90)
    assert np.array_equal(M.descriptors(v, C), metrics.descriptors(v))


def test_descriptors_shape_and_censoring():
    C = SimpleNamespace(DESCRIPTOR_MIN_AGE=100, SIGNAL_BINS=4, SENESCENCE_START=5000, V_OBS_SCALE=10.0, EAT_RATE=5.0,
                        DT=0.1, WORLD_L=1024.0, EMIT_RATE=2.0, N_CHEM=3)
    n = 3; z = np.zeros(n)
    v = dict(alive=np.ones(n, bool), age=np.array([50, 1000, 2000]), speed=z, turn=z, intake=z, attack=z, neighbors=z,
             sig_hist=np.ones((n, 4)), disp=np.zeros((n, 2)), first_repro_age=np.array([-1, -1, 500]),
             emitted=np.zeros((n, 3)), toxic_intake=z)
    d = M.descriptors(v, C)
    assert d.shape == (2, 12)
    assert math.isclose(d[0, 7], 0.2) and math.isclose(d[1, 7], 0.1) and np.allclose(d[:, 4], 1.0)
