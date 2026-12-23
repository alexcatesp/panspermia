"""Muestra de descriptores de cada época (ADR-037): formato, que no cambia nada, que permite rehacer
`novelty_added` y que sobrevive a cortes sin perder ni duplicar épocas.

Los tests `test_format_*` solo necesitan numpy; los demás simulan un mundo diminuto (JAX)."""
import hashlib
import json

import numpy as np
import pytest

from panspermia import config, samples

D = 12
META = {"descriptor_names": [f"d{i}" for i in range(D)]}


# --- formato (numpy) ---------------------------------------------------------------------------

def _fill(log, epochs, sizes=(5, 0, 3)):
    """Añade épocas con muestras reconocibles (también vacías); devuelve lo añadido."""
    out = {}
    for e in epochs:
        desc = np.random.default_rng(e).random((sizes[e % len(sizes)] * 2, D))
        desc[:, 3] = 0.0  # una dimensión apagada
        log.add(e, desc[::2], desc)
        out[e] = desc[::2]
    return out


def _check(tmp_path, expected):
    data = samples.load(tmp_path)
    assert data["epochs"].tolist() == sorted(expected)
    for e, s in zip(data["epochs"].tolist(), data["samples"]):
        assert s.dtype == np.float64 and s.shape == expected[e].shape
        assert s.tobytes() == expected[e].tobytes()
    return data


def test_format_roundtrip_exact(tmp_path):
    log = samples.SampleLog(tmp_path, META)
    assert log.resume(0) is None
    expected = _fill(log, range(1, 4))
    log.flush()
    log.flush()  # sin nada nuevo no escribe
    expected |= _fill(log, range(4, 6))
    log.flush()
    data = _check(tmp_path, expected)
    assert data["n_desc"].tolist() == [2 * len(expected[e]) for e in range(1, 6)]
    assert samples.active_dimensions(data) == [f"d{i}" for i in range(D) if i != 3]
    assert np.isnan(data["lo"][0]).all()  # época vacía


def test_format_all_epochs_empty(tmp_path):
    log = samples.SampleLog(tmp_path, META)
    _fill(log, (1, 4, 7)[:1])
    log.flush()
    data = samples.load(tmp_path)
    assert data["samples"][0].shape == (0, D) and samples.active_dimensions(data) == []


def test_format_resume_discards_only_what_follows_the_checkpoint(tmp_path):
    log = samples.SampleLog(tmp_path, META)
    expected = {}
    for block in (range(1, 5), range(5, 9), range(9, 13)):
        expected |= _fill(log, block)
        log.flush()
    root = tmp_path / samples.DIR
    (root / "part_000009.npz").write_bytes(b"roto")       # posterior: se descarta aunque no se lea
    (root / "part_000013.tmp").write_bytes(b"a medias")   # escritura cortada
    log = samples.SampleLog(tmp_path, META)
    assert log.resume(6) == 1                              # el checkpoint cae dentro de una parte
    assert sorted(p.name for p in root.iterdir()) == ["part_000001.npz", "part_000005.npz"]
    _check(tmp_path, {e: s for e, s in expected.items() if e <= 6})
    redo = _fill(log, range(7, 13))
    log.flush()
    assert all(redo[e].tobytes() == expected[e].tobytes() for e in redo)
    _check(tmp_path, expected)


def test_format_resume_detects_missing_epochs(tmp_path):
    log = samples.SampleLog(tmp_path, META)
    for block in (range(1, 5), range(5, 9), range(9, 13)):
        _fill(log, block)
        log.flush()
    with pytest.raises(ValueError, match="faltan"):
        samples.SampleLog(tmp_path, META).resume(20)
    (tmp_path / samples.DIR / "part_000005.npz").unlink()
    with pytest.raises(ValueError, match="perdidas"):
        samples.load(tmp_path)
    with pytest.raises(ValueError, match="perdidas"):
        samples.SampleLog(tmp_path, META).resume(12)


def test_format_world_started_without_samples(tmp_path):
    log = samples.SampleLog(tmp_path, META)
    assert log.resume(100) is None
    expected = _fill(log, range(101, 105))
    log.flush()
    assert samples.SampleLog(tmp_path, META).resume(104) == 101
    _check(tmp_path, expected)


# --- mundo diminuto (JAX) ----------------------------------------------------------------------

N_MAX, N_INIT, EPOCHS = 96, 48, 6


@pytest.fixture
def tiny(monkeypatch):
    """Solo constantes que se leen en el host: no hay que vaciar la caché de JAX."""
    for name, value in (("EPOCH_STEPS", 60), ("CHECKPOINT_EVERY", 2), ("VIDEO_EVERY", 99),
                        ("FROZEN_PLASTICITY_TEST_EVERY", 99), ("CAPABILITY_TEST_EVERY", 99),
                        ("DESCRIPTOR_MIN_AGE", 20), ("NOVELTY_SAMPLE", 24),
                        ("NOVELTY_THRESHOLD", 0.02), ("NOVELTY_MAX_ADD", 8)):
        monkeypatch.setattr(config, name, value)
    assert config.SAVE_NOVELTY_SAMPLE is True  # activado por defecto


def _run(out, **kw):
    from panspermia import run as runner
    return runner.run(0, EPOCHS, out, b"t", N_MAX, N_INIT, verbose=False, **kw)


def _digest(tree):
    import jax
    h = hashlib.sha256()
    for x in jax.tree.leaves(tree):
        a = np.asarray(x)
        h.update(f"{a.dtype}{a.shape}".encode() + a.tobytes())
    return h.hexdigest()


def _summary(out):
    rows = json.loads((out / "stats" / "summary.json").read_text())
    for r in rows:
        r.pop("seconds")  # lo único que no es determinista
    return rows


def _parquet(out):
    import pyarrow.parquet as pq
    rows = [r for f in sorted((out / "stats").glob("part_*.parquet")) for r in pq.read_table(f).to_pylist()]
    for r in rows:
        r.pop("seconds")
    return rows


def _checkpoint_digest(out):
    import jax
    import orbax.checkpoint as ocp

    from panspermia import island
    from panspermia import run as runner
    abstract = jax.tree.map(ocp.utils.to_shape_dtype_struct,
                            island.init_island(0, b"t", n_max=N_MAX, n_init=N_INIT))
    mngr = runner._checkpoint_manager(out / "checkpoints")
    assert mngr.latest_step() == EPOCHS
    digest = _digest(mngr.restore(EPOCHS, args=ocp.args.StandardRestore(abstract)))
    mngr.close()
    return digest


def _assert_same_world(a, b):
    # json.dumps: los flotantes salen con todas sus cifras y NaN es igual a NaN
    assert json.dumps(_summary(a)) == json.dumps(_summary(b))
    assert json.dumps(_parquet(a)) == json.dumps(_parquet(b))
    assert _checkpoint_digest(a) == _checkpoint_digest(b)
    assert (a / "novelty_archive.npy").read_bytes() == (b / "novelty_archive.npy").read_bytes()
    assert (a / "activity.json").read_text() == (b / "activity.json").read_text()


def test_saving_changes_nothing_bitwise(tmp_path, tiny, monkeypatch):
    """Con y sin guardado: el mismo estado (con su clave de azar) al empezar y acabar cada época, las
    mismas estadísticas, el mismo archivo de novedad y el mismo checkpoint."""
    from panspermia import island
    real, seen = island.epoch, []

    def spy(state, *a, **k):
        before = _digest(state)  # antes: `epoch` dona los buffers; incluye lo reinyectado
        out = real(state, *a, **k)
        seen.append((before, _digest(out)))
        return out

    monkeypatch.setattr(island, "epoch", spy)
    on, off = tmp_path / "guarda", tmp_path / "no_guarda"
    _run(on)
    with_saving = seen.copy()
    seen.clear()
    monkeypatch.setattr(config, "SAVE_NOVELTY_SAMPLE", False)
    _run(off)
    assert len(seen) == EPOCHS and seen == with_saving
    assert (on / samples.DIR).exists() and not (off / samples.DIR).exists()
    _assert_same_world(on, off)


def test_novelty_added_can_be_recomputed(tmp_path, tiny):
    from panspermia import metrics
    _run(tmp_path, env_overrides={"chem_on": 0.0})
    data, rows = samples.load(tmp_path), _summary(tmp_path)
    assert data["epochs"].tolist() == [r["epoch"] for r in rows] == list(range(1, EPOCHS + 1))
    archive = metrics.NoveltyArchive()
    for s, r in zip(data["samples"], rows):
        assert archive.update(s) == {k: r[k] for k in ("novelty_mean", "novelty_added", "archive_size")}
    assert sum(r["novelty_added"] for r in rows) > 0  # si no, la prueba no diría nada
    assert max(data["n_desc"]) > config.NOVELTY_SAMPLE == max(map(len, data["samples"]))  # hubo sorteo
    assert archive.archive.tobytes() == np.load(tmp_path / "novelty_archive.npy").tobytes()
    # canales: la química está apagada, así que sus dimensiones no están activas
    assert data["meta"]["descriptor_names"] == list(metrics.DESCRIPTOR_NAMES)
    assert data["meta"]["env"]["chem_on"] == 0.0 and data["meta"]["env"]["attack_on"] == 1.0
    active = samples.active_dimensions(data)
    assert "speed" in active and not any(n.startswith("emit_") for n in active)


@pytest.mark.parametrize("where", ["checkpoint", "muestra", "epoca"])
def test_cut_and_resume_loses_nothing(tmp_path, tiny, monkeypatch, where):
    """Corte en el peor momento y reanudación: igual que el mundo que no se cortó.

    - checkpoint: muestras y estadísticas de las épocas 3–4 ya escritas, checkpoint 4 no.
    - muestra: a mitad de escribir la parte de las épocas 3–4 (queda un temporal roto).
    - epoca: durante la época 6, con la 5 solo en memoria."""
    import orbax.checkpoint as ocp

    from panspermia import island

    class Cut(Exception):
        pass

    whole, cut = tmp_path / "entero", tmp_path / "cortado"
    _run(whole)
    with monkeypatch.context() as m:
        if where == "checkpoint":
            real_save = ocp.CheckpointManager.save

            def save(self, step, *a, **k):
                if step == 4:
                    raise Cut
                return real_save(self, step, *a, **k)
            m.setattr(ocp.CheckpointManager, "save", save)
        elif where == "muestra":
            real_write = samples._write

            def write(path, data):
                if path.name == "part_000003.npz":
                    path.with_suffix(".tmp").write_bytes(b"a medias")
                    raise Cut
                real_write(path, data)
            m.setattr(samples, "_write", write)
        else:
            real_epoch, calls = island.epoch, []

            def epoch(*a, **k):
                calls.append(1)
                if len(calls) == 6:
                    raise Cut
                return real_epoch(*a, **k)
            m.setattr(island, "epoch", epoch)
        with pytest.raises(Cut):
            _run(cut)
    names = sorted(p.name for p in (cut / samples.DIR).iterdir())
    assert names == ["part_000001.npz", "part_000003.tmp" if where == "muestra" else "part_000003.npz"]

    _run(cut)
    a, b = samples.load(whole), samples.load(cut)
    assert b["epochs"].tolist() == list(range(1, EPOCHS + 1))
    assert [s.tobytes() for s in a["samples"]] == [s.tobytes() for s in b["samples"]]
    assert all(a[k].tobytes() == b[k].tobytes() for k in ("epochs", "n_desc", "lo", "hi"))
    assert a["meta"] == b["meta"]
    assert not list((cut / samples.DIR).glob("*.tmp"))
    _assert_same_world(whole, cut)
