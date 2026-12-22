# Panel 11: diagnóstico de la medida de apertura (informe común, 09-12-2026, 23:45)

**Decisión del responsable (09-12, 23:41):** tras 11 negativos seguidos en la medida de apertura, **diagnosticar antes de lanzar más mundos**, y esperar a la GPU local (ocupada varios días por otra sesión). El diagnóstico tiene que ir **en CPU, sobre datos ya guardados**. El panel decide **qué diagnóstico** se hace, su regla prerregistrada y qué se hará según salga.

## Pregunta del panel

¿Es la medida (`novelty_added`, el archivo de novedad) el cuello de botella? Dicho de otro modo: ¿los mundos dejan de innovar, o es la regla la que no puede ver una innovación sostenida? ¿Qué diagnóstico, en CPU y con datos existentes, lo distingue?

## Lo que sabemos (números)

- **Medida actual** (`docs/escalera/apertura.md`, cabecera): T/E, donde T = media de `novelty_added` en las épocas 1.501–2.000 y E = media en 101–300; abierto si T/E ≥ 0,5 en 3/3. `novelty_added` = altas por época en un archivo acumulado de descriptores conductuales **medios** (ADR-007). Constantes en `src/panspermia/config.py`: `NOVELTY_K` 15, `NOVELTY_SAMPLE` 512 descriptores por época, `NOVELTY_THRESHOLD` 0,15 (distancia k-NN mínima para entrar), `NOVELTY_MAX_ADD` 32 altas por época como máximo.
- **Resultados:** ningún mundo se abre (partes 1–11). T/E típico de 0,03 a 0,4; los únicos ≥ 0,5 están en el tope de 32 (parte 9 s32, con un pulso; parte 10 s32, con 1,00). La depredación (×2,6) y las señales (×3,2) sostienen más novedad tardía absoluta (replicado con 6 semillas) [nota del 23-12: efectos pendientes de revisión, ver `apertura.md`]. Con 5.000 épocas, T5/E 0,06–0,10 y decae sin meseta.
- **Modelo sombra (parte 6):** al bifurcar en la época 5.000 y quitar la selección, la novedad es 13–22 veces mayor. La medida sí ve novedad cuando la hay, y la selección poda.
- **Parte 8 (`geno_medida.py`, exploratoria):** el cambio genético apenas decae y con selección es mayor que sin ella, pero no separa adaptación de deriva.
- **Partes 9–11:** E está en el tope (32,0) en casi todos los mundos; en esos casos el denominador está censurado.

## Sospechas sobre la medida (para que el panel las evalúe, no conclusiones)

1. **Archivo acumulado:** al llenarse, entrar en él cuesta más. Una conducta que sigue cambiando a velocidad constante podría dar altas decrecientes por construcción.
2. **Tope de 32:** censura E y algunos T, y el cociente T/E queda sesgado.
3. **Descriptores medios:** promedian la conducta; la innovación de un clado pequeño puede no moverlos.
4. **Umbral fijo de 0,15** en un espacio cuya escala puede cambiar.

## Datos disponibles (en CPU, sin simular)

- Por mundo, `runs/fase1d/<mundo>/s<semilla>/`: `stats/*.parquet` (columnas por época; leerlas con pyarrow en el venv de WSL), `novelty_archive.npy` (el archivo final), `activity.json`, `recordings/epoch_*.json` y `.bin.gz` cada 50 épocas (**solo `ap11-sin-tope`**; las de los demás mundos se borraron el 05-12 y el 06-12), `result.json`, `run.json`. Con `RECORD_CLADES`, `clades.jsonl` (población por clado) en los mundos donde estaba activo.
- **Checkpoints:** en casi todos los mundos solo quedan el último y los múltiplos de 1.000 (`runs/_borrado_checkpoints_2026-12-06.tsv`). `ap11-sin-tope` conserva todos (cada 10 épocas). Re-simular un tramo es posible (determinista), pero eso necesita GPU.
- Scripts existentes: `scripts/escalera/apertura*_regla.py`, `apertura_datos.py`, `sombra_regla.py`, `geno_medida.py`. Código de la novedad: `src/panspermia/metrics.py`.
- Bibliografía: `docs/bibliografia/` (medidas de apertura: Bedau-Packard, MODES de Dolson et al., modelos sombra).

## Opciones que veo (el panel puede añadir otras)

- **D1. Control positivo sintético de la medida.** Alimentar el mismo código del archivo (`metrics.py`) con procesos conocidos: un paseo aleatorio en el espacio de descriptores a velocidad constante (abierto por construcción), uno que converge (cerrado) y una deriva entre unas pocas modas. Si el paseo constante también da T/E < 0,5, la medida no puede ver la apertura y los 11 negativos quedan en entredicho. Coste: horas de CPU; no necesita mundos.
- **D2. Medidas alternativas sobre los datos guardados.** Recalcular en las mismas ventanas (101–300 frente a 1.501–2.000) una medida no acumulada: velocidad de cambio de la distribución de descriptores (distancia entre épocas t y t−100), novedad frente a una ventana deslizante en vez de frente a todo el archivo, y MODES (cambio, novedad, complejidad, ecología) con `clades.jsonl`. Si alguna da T/E ≥ 0,5 donde `novelty_added` no, la conclusión cambia.
- **D3. Grabaciones de `ap11-sin-tope`.** Es el único mundo con descriptores completos cada 50 épocas: rehacer la medida con datos sin censurar (sin el tope de 32, sin muestreo de 512) y ver si la decadencia persiste.
- **D4. Combinación**, por ejemplo D1 y D3: primero validar la regla y después aplicarla sin censura donde hay datos.

## Lo que pido a cada experto

Ordenar las opciones, votar una (o una combinación con orden), con razones, riesgos y predicción. Proponer la regla prerregistrada: qué resultado significa «la medida es el cuello», cuál significa «los mundos de verdad se cierran» y qué zona queda sin concluir. Decir también qué se haría en cada caso cuando vuelva la GPU. Solo se lee y se razona; no se toca ningún fichero.
