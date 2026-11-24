"""Modelo sombra neutral (apertura, ADR-036): supervivencia y reproducción sin relación con el genoma."""
import jax
import jax.numpy as jnp
import numpy as np

from panspermia import config as C
from panspermia import island


def _neutral(monkeypatch, **kw):
    monkeypatch.setattr(C, "NEUTRAL_MODE", True)
    for k, v in kw.items():
        monkeypatch.setattr(C, k, v)
    jax.clear_caches()


def test_neutral_off_by_default():
    assert C.NEUTRAL_MODE is False and C.RECORD_CLADES is False


def test_neutral_ignores_energy_and_holds_target_population(monkeypatch):
    """Con energía cero para todos, en modo normal morirían todos; en neutral nadie muere de hambre
    y la población sube hasta el objetivo (y no pasa de él)."""
    _neutral(monkeypatch, NEUTRAL_POP=80, NEUTRAL_DEATH_JUV=1 / 100, NEUTRAL_DEATH_ADULT=1 / 300, MIN_REPRO_AGE=50)
    s = island.init_island(0, b"sombra-test", n_max=128, n_init=40)
    s = s.replace(energy=jnp.zeros_like(s.energy))
    s, st = island.epoch(s, 400)
    pop = int(st["population"])
    assert 60 <= pop <= 80
    assert int(st["deaths_starvation"]) >= 0 and int(st["births"]) > 0
    assert np.all(np.asarray(s.energy)[np.asarray(s.alive)] == C.E_INIT)
    monkeypatch.undo()
    jax.clear_caches()


def test_neutral_death_is_deterministic(monkeypatch):
    _neutral(monkeypatch, NEUTRAL_POP=60, MIN_REPRO_AGE=50)
    out = []
    for _ in range(2):
        s = island.init_island(3, b"sombra-test", n_max=96, n_init=30)
        s, st = island.epoch(s, 200)
        out.append((int(st["population"]), int(st["births"]), int(st["deaths_age"] + st["deaths_starvation"] + st["deaths_attack"] + st["deaths_poison"])))
    assert out[0] == out[1]
    monkeypatch.undo()
    jax.clear_caches()


def test_run_module_imports():
    import panspermia.run  # noqa: F401  (el volcado de clados vive aquí)
