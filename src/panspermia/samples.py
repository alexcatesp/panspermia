"""Muestra de descriptores de cada época (ADR-037). Solo observa.

Guarda, tal cual, la muestra que recibe `metrics.NoveltyArchive`, para poder rehacer la medida de
novedad (con otras dimensiones, umbral o tope) sin repetir el mundo. No importa JAX: se puede leer
desde Windows con numpy.

Formato: `<mundo>/novelty_samples/part_<primera época>.npz`, una parte por checkpoint, con
- epochs  int64[E]      épocas de la parte, consecutivas
- counts  int64[E]      individuos en la muestra de cada época (puede ser 0)
- values  float64[Σ counts, D]  muestras seguidas, en el orden en que las vio el archivo
- n_desc  int64[E]      individuos con descriptor en la época, antes de muestrear
- lo, hi  float64[E, D] mínimo y máximo de cada dimensión entre todos ellos (NaN si no hay ninguno)
- meta    JSON: nombres de las dimensiones, parámetros de la medida y del entorno (canales encendidos)

Una dimensión está activa si `hi > lo` en alguna época (`active_dimensions`).

Caídas: cada parte se escribe en un temporal, se sincroniza y se renombra, siempre ANTES que el
checkpoint. Así nunca falta una época anterior al último checkpoint; lo posterior se descarta al
reanudar, porque esas épocas se vuelven a simular.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np

DIR = "novelty_samples"
FORMAT = 1


def _parts(root: Path) -> list[Path]:
    return sorted(root.glob("part_*.npz"), key=lambda p: int(p.stem.split("_")[1]))


def _read(path: Path) -> dict[str, np.ndarray]:
    with np.load(path, allow_pickle=False) as z:
        return {k: z[k] for k in z.files}


def _write(path: Path, data: dict[str, np.ndarray]) -> None:
    tmp = path.with_suffix(".tmp")
    with open(tmp, "wb") as fh:
        np.savez_compressed(fh, **data)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


def _check_consecutive(epochs: np.ndarray, where: Path) -> None:
    if len(epochs) and not np.array_equal(epochs, np.arange(epochs[0], epochs[0] + len(epochs))):
        raise ValueError(f"épocas perdidas o duplicadas en {where}")


class SampleLog:
    """Acumula las muestras en memoria y las vuelca en cada checkpoint."""

    def __init__(self, out: Path, meta: dict):
        self.root = Path(out) / DIR
        self.root.mkdir(parents=True, exist_ok=True)
        self.meta = {"format": FORMAT, **meta}
        self._rows: list[tuple[int, np.ndarray, np.ndarray]] = []

    def resume(self, start: int) -> int | None:
        """Descarta lo posterior a la época `start` (la del checkpoint) y comprueba que lo que queda
        llega hasta ella sin huecos. Devuelve la primera época guardada, o None si no hay ninguna
        (mundo nuevo, o empezado antes de que existiera este registro)."""
        for tmp in self.root.glob("*.tmp"):
            tmp.unlink()
        kept = []
        for path in _parts(self.root):
            # el nombre basta para descartar: una parte posterior no hace falta que se pueda leer
            if int(path.stem.split("_")[1]) > start:
                path.unlink()
                continue
            data = _read(path)
            keep = data["epochs"] <= start
            if not keep.all():
                data["values"] = data["values"][:int(data["counts"][keep].sum())]
                for k in ("epochs", "counts", "n_desc", "lo", "hi"):
                    data[k] = data[k][keep]
                _write(path, data)
            kept.append(data["epochs"])
        if not kept:
            return None
        epochs = np.concatenate(kept)
        _check_consecutive(epochs, self.root)
        if epochs[-1] != start:
            raise ValueError(f"faltan muestras en {self.root}: llegan a la época {epochs[-1]} y el "
                             f"checkpoint es de la {start}")
        return int(epochs[0])

    def add(self, epoch: int, sample: np.ndarray, desc: np.ndarray) -> None:
        """`sample`: lo que recibe el archivo de novedad. `desc`: todos los descriptores de la época."""
        d = desc.shape[1]
        lo, hi = (desc.min(0), desc.max(0)) if len(desc) else (np.full(d, np.nan),) * 2
        self._rows.append((epoch, np.array(sample, copy=True), np.stack([lo, hi]), len(desc)))

    def flush(self) -> None:
        if not self._rows:
            return
        epochs, values, lim, n_desc = zip(*self._rows)
        lim = np.stack(lim)
        _write(self.root / f"part_{epochs[0]:06d}.npz", {
            "epochs": np.asarray(epochs, np.int64),
            "counts": np.asarray([len(v) for v in values], np.int64),
            "values": np.concatenate(values),
            "n_desc": np.asarray(n_desc, np.int64),
            "lo": lim[:, 0], "hi": lim[:, 1],
            "meta": np.asarray(json.dumps(self.meta)),
        })
        self._rows.clear()


def load(out: Path) -> dict:
    """Lee las muestras de un mundo: {"epochs", "samples" (una matriz por época), "n_desc", "lo",
    "hi", "meta"}. Falla si hay épocas perdidas o duplicadas."""
    root = Path(out) / DIR
    parts = [_read(p) for p in _parts(root)]
    if not parts:
        raise FileNotFoundError(f"sin muestras en {root}")
    epochs = np.concatenate([p["epochs"] for p in parts])
    _check_consecutive(epochs, root)
    samples = [s for p in parts for s in np.split(p["values"], np.cumsum(p["counts"])[:-1])]
    return {"epochs": epochs, "samples": samples, "meta": json.loads(str(parts[0]["meta"])),
            **{k: np.concatenate([p[k] for p in parts]) for k in ("n_desc", "lo", "hi")}}


def active_dimensions(data: dict) -> list[str]:
    """Dimensiones que varían entre individuos en alguna época."""
    on = np.any(data["hi"] > data["lo"], axis=0)  # NaN > NaN es falso: las épocas vacías no cuentan
    return [n for n, a in zip(data["meta"]["descriptor_names"], on) if a]
