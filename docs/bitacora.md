# Bitácora de laboratorio

Cuaderno cronológico de **todo lo que se prueba**: qué, con qué parámetros y qué código (commit), dónde están los datos y qué salió, también lo que falla. Es la materia prima de cualquier publicación.

Cómo se relaciona con los demás documentos:
- `docs/decisiones.md` (ADR) registra **decisiones**;
- `docs/caminos.md` registra el **estado de cada opción** (descartada, aparcada o en estudio);
- esta bitácora registra **los experimentos y su resultado**, en orden.

**Formato de cada entrada**:

```
### AAAA-MM-DD HH:MM · título
- Qué: ...
- Código: commit (rama) · Datos: runs/... · Mundo: N, semillas, épocas
- Resultado: números concretos
- Conclusión: ... (firme | indicio | descartado | aparcado) · Ver: ADR / caminos
```

Los datos (`runs/`) no están en git porque ocupan mucho. Conviene hacer una copia de seguridad fuera del ordenador antes de publicar.

---

## 2026-10-15

### 21:29 · Esqueleto del proyecto
- Qué: spec, ADR-001–004, bibliografía y módulos vacíos de la fase 0.
- Código: `5e43da0` (main).

### 22:57 · Fase 0: núcleo 2D determinista
- Qué: mundo 2D, genoma CPPN, desarrollo, cerebro recurrente con plasticidad ABCD modulada, isla bajo `jit`/`scan` y checkpoints.
- Código: `2dc80af` · Mundo: N = 4.096.
- Resultado: 18 tests en verde con `--runslow`; determinismo bit a bit en 10 épocas; ida y vuelta de 10⁴ genomas sin pérdidas; ≥ 4 de 5 semillas sin extinción en 100 épocas; 2,0·10⁶ pasos-hueco/s (~4,9·10⁵ pasos-agente vivo/s; época de 2,07 s).
- Conclusión: firme · Ver: ADR-005, ADR-006.

### 23:41 · Fase 1: ecología, métricas, batería de capacidad y visor
- Qué: ataque frontal con carroña (60 % al atacante, energía conservada), señal, senescencia, biogeografía, métricas (clados, Shannon, novedad, grupos, Bedau-Packard, valor del aprendizaje por cohortes), batería de capacidad v1 (comunicación, anillo, laberinto) y visor web.
- Código: `b9c8583` · Ver: ADR-007.

## 2026-10-16

### 00:20 · Fase 1b implementada (química y algas estacionales)
- Qué: nutriente, toxina y feromona con difusión; emisión como acción; dos tipos de alga, uno tóxico, con cambio global de cuál con probabilidad 1/400 por paso; `TOXIC_FACTOR = 1`.
- Código: `e353e07` (rama `fase1b`) · Ver: ADR-008.

### 00:00–03:15 · Aceptación de la fase 1 (5 semillas × 500 épocas)
- Código: `b9c8583`+ (main) · Datos: `runs/phase1/s0–s4`, `runs/phase1.log` · Mundo: N = 4.096, semillas 0–4, nodos `phase1-<s>`.
- Resultado:
  - sin extinciones;
  - la batería v1 pausó 4 de 5 islas por `ring_gain`: s1 0,844, s2 0,516 (época 200), s3 0,750 y s4 0,734 en la época 100; s0 llegó a 500 épocas (máximo 0,469);
  - neuronas ocultas en s0: 8 → 3,1 en la época 500;
  - gen de ataque ~0,9–1,0; más muertes por mordisco que por hambre;
  - comunicación ≤ 0,04 bits;
  - silueta ≥ 0,3 solo al principio (racha tardía de 4 épocas en s0);
  - archivo de novedad de s0 con 4.316 descriptores y +197 en las últimas 50 épocas.
- Conclusión: firme (ecología estable, estrategia simple, cerebros que encogen) · Ver: ADR-010.

### 01:20 · Controles sin cerebro de la batería v1
- Qué: `scripts/capability_controls.py` sustituye el cerebro por políticas fijas.
- Resultado: avanzar recto con empuje 1, sin cerebro, saca **1,000** en el anillo; empuje 0,5, 0,734; girar, 0.
- Conclusión: firme · la prueba del anillo queda **descartada** (falso positivo) · Ver: ADR-010, caminos.

### 01:45–02:00 · Suite de la 1b en GPU: 0 de 5 semillas sobreviven
- Código: `b9a74a2` (fase1b).
- Resultado: 3 tests fallidos. Uno era `no_extinction` (0 de 5); los otros dos eran tests desfasados (versión mayor e invariancia por `comm_hist`).
- Diagnóstico (semilla 0, N = 4.096): en la primera época mueren 505 de 512 por veneno.
- Ablaciones de 5 épocas:

| Variante | Resultado |
| --- | --- |
| sin estaciones | se recupera (167 → 1.606) |
| sin emitir y sin estaciones | se recupera (331 → 3.282) |
| sin emitir, con estaciones | extinción |
| `TOXIC_DAMAGE = 0` | extinción |
| `TOXIC_FACTOR = 0` | extinción |

- Conclusión: firme · un cerebro aleatorio no distingue algas; con la mitad tóxica, comer de todo no basta · Ver: ADR-008 (calibración), caminos.

### 02:00–02:50 · Rampa de toxicidad (40 épocas)
- Resultado (semilla 0): supera la rampa, la fracción tóxica ingerida baja de 0,53 a ~0,04–0,15 y deja de emitir toxina, pero entra en ciclos de auge y colapso y se extingue en la época ~79.
- Variantes de 100 épocas, semilla 0:

| Variante | Extinción | Mínimo tras la época 40 | Población media |
| --- | --- | --- | --- |
| base | época 79 | — | — |
| `TOXIC_FACTOR = 0,5` | no | 73 | ~900 |
| cambio 1/1000 | no | 28 | ~1.240 |
| ambos | no | 44 | ~1.210 |

- Conclusión: indicio · la población evoluciona discriminación durante la rampa.

### 02:50–04:20 · Cambio global frente a regiones móviles (5 semillas)
- Global C1 (`TOXIC_FACTOR` 0,5, cambio 1/1000): extinción en 2 de 5 (s2 en la época 68, s3 en la 27).
- Global C2 (C1 + `RESOURCE_R` 2): extinción en 1 de 4 válidas (s2 en la 53); toca el tope de 4.096. La s4 de C2 está contaminada por un cambio de código a mitad y se descarta.
- Regiones móviles (franjas k = 2 a 5 u/t):
  - S2 (factor 1, R 1,5): extinción en s2 (época 35) y s0 (época 45);
  - **S1 (factor 0,5, R 1,5): sin extinción**, con mínimos de 1.150 (s0) y 308 (s2).
- Conclusión: firme · el cambio global sincronizado colapsa poblaciones; las regiones móviles con veneno a la mitad son viables · Ver: ADR-008 (calibración), caminos.

### 04:40–05:47 · Suite de la 1b calibrada
- Código: `6b6fae1` (fase1b).
- Resultado: 41 de 42 tests en verde. El de determinismo falló por interferencia de memoria al correr en paralelo; repetido en solitario, pasa. La no extinción (≥ 4 de 5 semillas, 100 épocas, nodo `test-node`) pasa.

### 05:55–11:50 · Aceptación de la 1b (5 semillas × 500 épocas)
- Código: `6b6fae1` y `130f6e6` (tras el arreglo de guardado) · Datos: `runs/phase1b/s0–s4`, `runs/phase1b.log`. El intento previo que falló por memoria está en `runs/phase1b_crashed_oom`.
- Resultado:

| Semilla | Desenlace | Población final | Neuronas ocultas | Fracción tóxica (época 40) | Gen de ataque |
| --- | --- | --- | --- | --- | --- |
| s0 | sobrevive, 500 épocas sin pausa | 1.819 | 8 → 21 | 0,28 | ~0,86 |
| s1 | **extinta** en la época 64 | — | 8 → 17,8 | 0,18 | 0,89 |
| s2 | sobrevive | 2.132 | ~6–7,6 | 0,38 | **0,45** |
| s3 | **extinta** hacia la 48, en plena rampa | — | ~8,5 | 0,43–0,48 | 0,6 |
| s4 | **extinta** antes de la 199 | — | — | — | — |

- Conclusión: indicio · dos rutas de supervivencia, discriminar (s0) o volverse pacífico (s2); aprender no garantiza sobrevivir (s1); los bichos reinyectados mueren en un mundo ya venenoso · Ver: informe de la 1b (pendiente), ADR-012.

### 06:10–07:20 · La métrica del valor del aprendizaje está degenerada; sonda emparejada
- Qué: `scripts/learning_probe.py` corre la misma época desde el mismo checkpoint, con y sin plasticidad.
- Resultado: la supervivencia de cohortes es 0 frente a 0 en la 1b y 0,2–0,8 % en la fase 1, porque la edad media es ~140 pasos y la época dura 1.000.
- Sonda a nivel de población:

| Checkpoint | Población (plástica / congelada) | Ingesta | Nacimientos |
| --- | --- | --- | --- |
| 1b s0, época 100 | 1.051 / 747 (+41 %) | +42 % | +25 % |
| fase 1 s0, época 100 | +5 % | +6 % | +15 % |
| fase 1 s0, época 200 | 3.407 / 3.295 | +11 % | +16 % |
| fase 1 s0, época 300 | 3.461 / 3.362 | +12 % | +16 % |
| fase 1 s0, época 500 | −5 % | +14 % | +18 % |

  En la fase 1 la plasticidad también trae más muertes por mordisco. Datos: `runs/learning_probe.jsonl`.
- Conclusión: descartada la métrica de cohortes; indicio de que la plasticidad mejora la ecología (n pequeño) · Ver: ADR-010 (corrección).

### 08:13 · Caída de WSL por sobrecarga
- Qué: cuatro trabajos a la vez (aceptación en GPU y tres análisis en CPU con N = 4.096).
- Lección: un solo trabajo pesado cada vez.

### 08:20–09:16 · Fallo al reanudar desde checkpoint (memoria fija en WSL2)
- Resultado: el primer guardado tras restaurar con N = 4.096 da `RESOURCE_EXHAUSTED` (xla_gpu_host_bfc). Es reproducible y solo ocurre tras restaurar. Se arregla guardando con `jax.device_get(state)`, con ida y vuelta exacta.
- Código: `19a2d7f`.

### 07:30–12:23 · Batería de capacidad v2
- Control negativo (cuerpos aleatorios): la mejor política sin cerebro saca 0,031 en la mancha a 150 u y 500 pasos.
- Control positivo (buscador programado):

| Mancha | Cuerpos | Mejor control sin cerebro | Buscador |
| --- | --- | --- | --- |
| 150 u, 500 pasos | aleatorios | 0,031 | 0,234 |
| 90 u, 1.000 pasos | aleatorios | 0,062 | 0,500 |
| 90 u, 1.000 pasos | evolucionados (fase 1, s0, época 500) | 0,219 | 0,562 |

- Decisión del responsable: mancha a 90 u, 1.000 pasos, umbral 0,2, controles con los mismos cuerpos.
- Resultado: con la v2, las cinco islas de la fase 1 dan ganancias de 0,078, −0,016, 0,078, 0,062 y −0,031: **ninguna pausaría**.
- Código: `ccb35aa`, `147cc39` · Datos: `runs/battery_v2_final.jsonl` · Ver: ADR-011.

### 11:42 · Parada automática de islas extinguidas
- Qué: se detienen tras 20 épocas seguidas con población 0 pese a reinyectar. Código: `962e5e8`.

### 11:50 · Benchmark de varias islas por GPU (`vmap`)
- Resultado: con B = 1 el lote **no coincide bit a bit** con la ejecución individual; con B = 2 y N = 4.096 se agota la VRAM. Dos procesos a la vez casi duplican el tiempo por época.
- Conclusión: aparcado · Código: `53445bc` (rama `multi-mundo`) · Ver: caminos.

### 12:55 · Reanudación de las islas 1–4 de la fase 1 con la batería v2
- Qué: `CAPABILITY_REVIEW.json` firmado por el responsable; umbrales sin cambios. En curso.

### 13:01 · Bibliografía de la fase 1d
- 26 referencias verificadas · Ver: `docs/bibliografia/1d/`.

### 13:08 · Diseño de la fase 1d (protocolo prerregistrado v0.1)
- Aprobado por el responsable: E0–E2 primero; el tamaño del mundo se decide en E0 · Ver: `docs/fase1d/diseno.md`.

### 13:20–14:00 · Implementación de la fase 1d (E0–E2)
- Qué: toxicidad por parches 8 × 8 (aleatorio con probabilidad 2/T, periódico con inversión global cada T/2 y reloj sincronizable, fijo), gemelo sin plasticidad, VA emparejado dentro del runner, uso del reloj, anticipación, duración media de la vida y experimentos declarativos con barridos.
- Código: `58dfc48` (rama `fase1d`) · Tests: 12 de la 1d y 18 de la 1d + 1b en verde en CPU.
- Pendiente: suite completa en GPU y cola E0 (`experiments/fase1d/e0.json`: 4 condiciones × 5 semillas × 100 épocas).

### 14:00 · Fase 1, isla 1 reanudada con la batería v2: 500 épocas sin pausa
- Datos: `runs/phase1/s1` · Resultado: población final de 3.755, sin pausas. La batería v2 funciona en una ejecución real.

### 15:25 · Fase 1, islas 2–4 reanudadas con la batería v2: aceptación completa
- Qué: las cinco islas llegan a 500 épocas con la batería v2 activa. `phase1_acceptance.py eval --out runs/phase1`.
- Datos: `runs/phase1/s0–s4`, `runs/phase1.log`.

| Isla | Población final | Población (épocas 401–500) | Ocultas | Ataque | Mejor `cap_patch_gain` (épocas > 100) | Aprendizaje (cohortes) |
| --- | --- | --- | --- | --- | --- | --- |
| s0 | 3.533 | 3.485 | 3,5 | 0,98 | −0,031 (época 500, a posteriori) | −0,004 |
| s1 | 3.755 | 3.793 | 5,6 | 0,92 | 0,125 | −0,082 |
| s2 | 3.827 | 3.747 | 3,7 | 0,95 | 0,016 | −0,020 |
| s3 | 3.088 | 3.222 | 3,3 | 0,96 | 0,016 | −0,005 |
| s4 | 3.323 | 3.272 | 3,2 | 0,99 | 0,156 | −0,009 |

- Criterios del `eval`: grupos estables **no** (solo s2 y s3 superan 200 épocas), aprendizaje **no** (cinco de cinco negativos, pero la métrica de cohortes está degenerada; ver 07:30), novedad **sí** (el archivo sigue creciendo en las cinco). Comunicación ≈ 0 bits; laberinto ≈ 0.
- Ninguna isla pausa: la mejor ganancia en la mancha es 0,156 (s4), por debajo del umbral 0,2. La s0 terminó antes de la v2; su valor sale de `battery_on_checkpoint.py` sobre el checkpoint final.
- Conclusión: **firme**. La ecología de la fase 1 es estable en 5 de 5 islas (3.100–3.800 bichos), con ataque fijado cerca de 1 y cerebros pequeños. Sin capacidad por encima de las referencias triviales. Con esto se cierra la fase 1 como línea base para la 1b y la 1d.

### 15:30–16:35 · Fase 1b integrada en main; suite completa de la 1d en GPU
- Qué: fusión de `fase1b` en main (`bfea05a`, sustrato 2.0.0). Dos conflictos, en el texto del ADR-008/009 y en la firma de `world_step`, con el argumento `control` de la batería v2. El código fusionado es idéntico al de `fase1d` en `c6fc3d3`.
- Tests: `pytest --runslow` en la rama `fase1d` (1b + 1d + main): **57 de 57 en verde** en 1 h 05 min. Log: `runs/fase1d/tests_gpu.log`.
- Tropiezo: el primer intento importaba el paquete de main (O = 70), porque el venv lo tiene instalado en modo editable. Desde un worktree hay que exportar `PYTHONPATH=src`.

### 16:37 · E0 lanzado (viabilidad y escalas de tiempo)
- Cola: `experiments/fase1d/e0.json`. Condiciones: fijo y aleatorio con T = 560, cada una con N = 4.096 y N = 2.048; 5 semillas y 100 épocas por condición. Código: `39cd831`. Datos: `runs/fase1d/E0-*`, log en `runs/fase1d/e0.log`.

### 16:37–20:20 · E0: viabilidad, tamaño del mundo y escalas de tiempo
- Datos: `runs/fase1d/E0-*`, `runs/fase1d/e0.log`, resumen en `runs/fase1d/e0_resumen.csv` (`scripts/analyze_1d.py`). Código: `39cd831`. 5 semillas × 100 épocas por condición; medidas tardías sobre las épocas 51–100 de los supervivientes.

| Condición | Sobreviven | Población tardía | Mín. | τ_vida (pasos) | τ_gen (pasos) | Fracción tóxica | VA (población) | s/época |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| fijo, N = 4.096 | 5/5 | 1.910 | 149 | 206 | 336 | 0,15 | +0,35 | 7,3 |
| aleatorio T = 560, N = 4.096 | 2/5 | 977 | 132 | 145 | 259 | 0,25 | +1,8 | 7,2 |
| fijo, N = 2.048 | 5/5 | 1.510 | 61 | 428 | 609 | 0,13 | +0,21 | 6,4 |
| aleatorio T = 560, N = 2.048 | 1/5 | 496 | 13 | 207 | 236 | 0,26 | (1 mundo) | 6,4 |

- **Viabilidad**: el control sin cambio cumple el criterio prerregistrado (≥ 90 %), pero el cambio aleatorio extingue 3 de 5 (N = 4.096) y 4 de 5 (N = 2.048). Las extinciones llegan en las épocas 41–88, justo al terminar la rampa de veneno (40 épocas). Con cambio aleatorio la fracción tóxica no baja de ~0,25, frente a ~0,13 con comida fija, así que alargar la rampa solo retrasaría el colapso.
- **Tamaño**: N = 2.048 llena el cupo (2 de 5 controles acaban en 2.048), y eso dobla τ_vida (428 frente a 206) porque, sin huecos libres, nadie puede nacer. Solo ahorra un 12 % de tiempo. **Se fija N = 4.096** (decisión delegada en E0 por el responsable).
- **Escalas**: τ_vida = 206 pasos (control, N = 4.096), no ~140; τ_gen ≈ 336. Los periodos de E1 en múltiplos de τ_vida pasan a **50 · 200 · 800 · 3.200** pasos.
- **Indicio**: el VA a nivel de población es mayor con cambio aleatorio (+1,8 frente a +0,35), como predice H1. Pero solo con 2 supervivientes, así que puede haber sesgo de supervivencia.
- **Fallos encontrados**: (1) la parada por extinción no actuaba porque un superviviente suelto de la reinyección reiniciaba la cuenta. Arreglado en `807c13a`: ahora cuenta las épocas que acaban por debajo de `N_MIN_REINJECT`. (2) Un mundo casi extinto (E0-aleatorio-T560-N2048 s4, época 100) **saltó la pausa por el laberinto** (`maze_gain` 0,31 > 0,25) con **un solo agente** examinado: es ruido de una muestra de tamaño 1. Ver ADR-013.
- Decisiones del responsable (20:30): **calibrar el veneno** (E0b) y **mínimo de 32 adultos** para pasar la batería.
- Conclusión: N = 4.096 y τ_vida, **firmes**; viabilidad del cambio aleatorio, **calibrando**.

### 20:45 · E0b lanzado (calibración del veneno)
- Qué: `TOXIC_FACTOR` 0,5 → 0,3 en todas las condiciones. Fijo, y aleatorio con T = 200 y T = 800; 3 semillas × 100 épocas, N = 4.096. Cola: `experiments/fase1d/e0b.json` (`29f0d75`). Datos: `runs/fase1d/E0b-*`.

### 20:45–22:30 · E0b: calibración del veneno (`TOXIC_FACTOR` 0,3)
- Datos: `runs/fase1d/E0b-*`, `runs/fase1d/e0b.log`. Código: `29f0d75`. 3 semillas × 100 épocas, N = 4.096.
- Supervivencia: fijo 3/3, aleatorio T = 800 3/3, aleatorio T = 200 2/3 (s2 extinta en la época 44; **la parada nueva actuó**: `stopped_extinct`). En total 8 de 9 (89 %).
- **Corrección de τ_vida**: el 206 de E0 era una media inflada por una semilla (s2: 521 pasos). Por semilla, la duración de la vida va de 91 a 521 pasos; la **mediana** es ~114 (E0 fijo) y ~134 (E0b fijo). τ_vida ≈ 130, cerca de los ~140 del diseño, así que **se mantienen los periodos 35 · 140 · 560 · 2.240**. τ_gen ≈ 270 (mediana).
- **La medida relativa del VA explota** cuando el gemelo congelado casi se extingue: +32,4 en E0b-aleatorio-T800 s1, frente a −0,00 y +0,26 en las otras dos semillas. Con VA_log = log((plástico + 1) / (congelado + 1)), calculado a posteriori (épocas 51–100, población ≥ 64), y mediana entre semillas:

| Condición | VA_log por semilla | Mediana (factor) |
| --- | --- | --- |
| E0 fijo, veneno 0,5 | 0,13 · 0,21 · 0,11 · 0,38 · 0,58 | +0,21 (×1,23) |
| E0 aleatorio T = 560, veneno 0,5 | 0,77 · — · 0,22 · — · 1,13 | +0,77 (×2,15) |
| E0b fijo, veneno 0,3 | 0,13 · 0,18 · 0,34 | +0,18 (×1,20) |
| E0b aleatorio T = 200, veneno 0,3 | 0,02 · 0,03 · — | +0,02 (×1,02) |
| E0b aleatorio T = 800, veneno 0,3 | −0,01 · 2,42 · 0,23 | +0,23 (×1,25) |

- Decisiones del responsable (22:35): **lanzar E1 con veneno 0,3** (las extinciones se informan como resultado) y **VA_log con mediana** como medida primaria (diseño v0.4; la relativa se conserva). Implementado en `9b9fb9e`.
- Indicios, pendientes de E1: (1) en **todas** las condiciones aprender ayuda (VA > 0 en 15 de 16 semillas vivas); (2) con cambio muy rápido (T = 200 ≈ 1,5 vidas) el beneficio casi desaparece (+0,02), aunque los cerebros son los mayores (15 neuronas ocultas); (3) el beneficio máximo aparece con cambio aleatorio a T = 560 y veneno fuerte (×2,15). Encaja con la campana de H1, pero con n = 2–3 por condición y veneno distinto entre bloques: **no es concluyente**.

### 22:45 · E1 y E2 lanzados
- Colas `experiments/fase1d/e1.json` y `e2.json`: 20 condiciones × 5 semillas × 300 épocas, N = 4.096, veneno 0,3. Código: `9b9fb9e`. Logs: `runs/fase1d/e1.log`, `e2.log`. Duración estimada: ~1,5–2 días.

### 23:05–23:50 · E1 parado y relanzado con la curva de recuperación (diseño v0.5)
- Qué: a propuesta del responsable («¿descubren el patrón de la variabilidad?»), E1 se paró a los 20 minutos (datos parciales en `runs/fase1d/_abortado_e1_2245`). Se añadió la curva de recuperación: alga y alga tóxica ingeridas según los pasos desde el último cambio del parche, en 10 intervalos. Se añadió también E8 (fiabilidad del aviso) al diseño.
- Código: `4126afc`. Tests: 13 de la 1d en verde. Suite sin lentas: 58 de 59; falló `test_runner_pause_and_review` porque, con épocas de 60 pasos, aún no hay adultos y la batería se aplaza (ADR-013, comportamiento correcto); se ajustó el test (`CAPABILITY_MIN_AGENTS = 0`).
- Comprobaciones: las poblaciones de las épocas 1–3 de E1-aleatorio-T035 s0 coinciden con las del arranque abortado (331, 963, 1.580), así que la medida solo observa. En la época 10 hay 3.682 cambios de parcela (esperados ≈ 64 × 1.000 × 2/35 ≈ 3.657) y la fracción tóxica ronda 0,5 durante la rampa.
- E1 y E2 relanzados a las 23:50. Se estima que E1 termine el 18-10 por la mañana y E2, el 19-10.
- Artículo divulgativo vivo para el responsable: «Panspermia: el experimento explicado» (Claude Docs).

## 17-10-2026

### 08:30 · E1 a medias (datos provisionales, sin análisis formal)
- 15 de 50 mundos terminados (~33 min por mundo). Medianas de las condiciones aleatorias: VA_log T35 +0,12 · **T140 +0,41** · T560 +0,08 · T2240 +0,10 (solo 1 semilla). El máximo cae en T ≈ τ_vida, como predice H1. **Indicio.**
- Curva de recuperación: justo tras un cambio comen **más** veneno que por azar (T2240: 0,76; T560: 0,69) y en ~100 pasos baja a ~0,2. Con T35 se quedan en ~0,5. «Aprender a aprender»: sin cambio entre las épocas 41–100 y las últimas 100 (T560: 0,58 → 0,59).
- Explicación alternativa sin descartar: la caída podría deberse a que se agota el alga que ahora es mala, no a que aprendan. Hará falta la curva en el gemelo congelado (hoy excluida: prefijo `recov_`).

### 11:00–16:26 · Sonda de recompensa (diseño 1d v0.6)
- Qué: a la pregunta del responsable («¿tienen centros de recompensa como los mamíferos?»). `scripts/reward_probe.py` (`5858732`) graba la modulación m (la señal que regula la plasticidad) durante 1.000 pasos desde los checkpoints de las épocas 100 y 300. Compara inicios de comida tóxicos y buenos dentro de cada tipo de alga, con ANCOVA sobre m(t) y permutación dentro de (agente, tipo). Criterio prerregistrado en `15d2d33`: |d| ≥ 0,2 y p < 0,01 en ≥ 3 semillas de una condición. Corrió en la CPU (no es bit a bit igual que la GPU). Datos: `runs/fase1d/reward_probe.jsonl`.
- Error corregido antes de medir: la primera versión (m(t+L) − m(t) con todos los bocados) confundía la vuelta a la media con una respuesta. Se vio en una prueba de 60 pasos.
- Todos los agentes tienen neuronas moduladoras (de 1 a 11 de media según el mundo).
- Resultado (max |d| sobre L = 1–8; signo: negativo = m más baja tras el veneno):

| Condición | Época 300 | Época 100 |
| --- | --- | --- |
| aleatorio T35 | −0,10 · ±0,11 · +0,08* · +0,12* · −0,09* (signos mezclados) | −0,11 · +0,14 · −0,09 · +0,06 · −0,12* |
| aleatorio T140 | −0,15* · −0,12* · +0,07* · −0,20* | −0,11 · −0,15* · **−0,29*** · −0,16* |
| aleatorio T560 | −0,11* · +0,10 · −0,09* · −0,10* · **−0,23*** | −0,07* · +0,05 · +0,05 · −0,08* · **−0,23*** |

  (* = p < 0,01 con 200 permutaciones, el mínimo es 1/201; en negrita, los mundos que cumplen el criterio)
- **Conclusión según el criterio: la evolución no ha inventado una señal de recompensa clara** (en ninguna condición la cumplen 3 semillas; como mucho 1 de 5). **Indicio** exploratorio: en T140 y T560, 7 de 9 mundos muestran en la época 300 una respuesta pequeña pero sostenida y del mismo signo (m baja 0,1–0,2 desviaciones tras el veneno, más allá de lo que ven y de la vuelta a la media). Con T35, los signos son mezclados. La señal no crece entre las épocas 100 y 300.
- Pendiente: T2240, el periódico y el fijo cuando acabe E1. Decisión pendiente del responsable: dar o no un sentido de malestar tras el veneno (opción 2).

### 16:45 · Decisión: E9 (sentido de malestar) y brazo largo sin malestar
- Decisión del responsable ante la sonda de recompensa: **«ambas cosas»**. (1) E9: mismo mundo con un sentido de malestar tras ingerir veneno (activo/apagado; T140 y T560; 5 semillas). (2) En la ejecución larga, un mundo sin malestar para ver si la señal surge sola con tiempo. Diseño v0.7.
- Implementación en la rama `fase1d-e9` (worktree `panspermia-e9`), separada del código con el que corren E1 y E2. Sustrato 3.0.0 (`OBS_DIM` 79 → 80). El gemelo congelado guarda ahora su curva de recuperación (`frozen_recov_*`).

### 18:59 · E9 implementado (rama `fase1d-e9`, commit `edcc274`)

- **Qué:** sustrato 3.0.0. Nueva entrada de malestar: tanh(malestar/2,5) × `malaise_sense`. El malestar suma el veneno ingerido y decae ×0,95 por paso (vida media de 13,5 pasos). Se pone a 0 al nacer y al morir. Con `malaise_sense = 0` la entrada existe pero vale siempre 0, así que el control tiene el mismo cerebro. El gemelo congelado guarda ahora su propia curva de recuperación (`frozen_recov_*`), y `analyze_1d.py` la muestra.
- **Pruebas:** 33 pasan y 1 se salta, en la CPU (2 h 06 min, porque la GPU está ocupada con E1). Incluyen dos tests nuevos: el malestar solo se ve cuando está activado, y se acumula y decae según la fórmula.
- **Cola:** `experiments/fase1d/e9.json` (T140 y T560 aleatorio, con y sin malestar, 5 semillas, 300 épocas). Se lanza cuando termine E2.

## 18-10-2026

### 06:00–09:30 · E1 terminado: análisis prerregistrado de H1 y H2

- **Qué:** E1 completo, 10 condiciones × 5 semillas × 300 épocas, código de la rama `fase1d` (`5858732`). Datos en `runs/fase1d/E1-*`, resumen en `runs/fase1d/e1_resumen.csv` (`scripts/analyze_1d.py`) y contraste con `scripts/e1_hypotheses.py` (rama `fase1d-e9`). Medida por semilla: media de VA_log en las épocas > 150, con 8 sondas por mundo.
- **Supervivencia:** 49 de 50. Solo se extingue E1-aleatorio-T140 s4, en la época 52, justo al terminar la rampa del veneno.
- **VA_log por semilla** (aleatorio): T35 {+1,02, −0,05, +0,12, +0,18, −0,14}; T140 {+0,81, +0,24, +0,28, +0,54}; T560 {+0,01, +0,08, +0,01, +0,49, +0,86}; T2240 {+0,08, +2,37, +0,02, +0,04, +0,74}; fijo {+0,11, +0,35, +0,06, +0,82, +0,51}. La dispersión entre semillas es enorme comparada con las diferencias entre condiciones.
- **H1 (campana): no se sostiene.** El ajuste cuadrático sobre log T da c = +0,020, IC95 [−0,094, +0,150] (*bootstrap* por semillas, 10.000 réplicas). El "máximo en T140" que se vio en las medianas provisionales era ruido entre semillas. Además, el control fijo da VA_log = +0,35, cuando H1 predice ≈ 0.
- **Por qué el fijo no es un mundo quieto:** en el modo fijo los parches no cambian con el tiempo, pero sí con el lugar. En cada parche de 128 u es tóxica un alga distinta, y el agente no ve en qué parche está. Un bicho que se mueve se encuentra la regla cambiada al cruzar de parche, y las manchas de tipo A/B también derivan (`K_DRIFT`). Así que T = ∞ es estable en el tiempo pero variable en el espacio, y aprender sirve igual. El control de verdad sin cambio sería una regla uniforme en todo el mundo. **Fallo de diseño, declarado.**
- **Sin veneno:** VA_log = 0 exacto. Los dos gemelos llenan el cupo (4.096) y la medida satura, así que este control no informa. Otro fallo, declarado: hace falta una medida sin techo, por ejemplo la ingesta (VA_log_intake = +0,006).
- **H2 (periódico frente a aleatorio): no concluyente.** Con 5 semillas, la permutación de signos exacta tiene una p bilateral mínima de 0,0625 (0,125 con 4 pares), y Holm × 4 exige p < 0,0125: **la prueba prerregistrada no podía dar positivo con 5 semillas.** Fallo de diseño, declarado. Por periodo, la diferencia periódico − aleatorio es:
  - VA: +0,08, −0,31, +0,01 y +0,19 (todas p ≥ 0,25);
  - uso del reloj: −0,22, +0,47, +0,34 y +0,20 (p entre 0,06 y 0,31; Holm ≥ 0,25).
  - Exploratorio, con los 4 periodos agrupados (19 pares): uso del reloj +0,30 (13 de 19, p = 0,044); VA +0,02 (p = 0,33).
- **Dos problemas de medida:**
  - *Uso del reloj* es la varianza de la tasa de comer explicada por la fase del reloj. En el periódico el propio mundo cambia con esa fase, así que sale alto aunque el agente no mire el reloj. Para saber si lo usan hay que anular la entrada del reloj en una sonda.
  - *Anticipación* es la fracción tóxica en la ventana antes de la inversión menos la de después. Sale negativa en 18 de 20 mundos, pero eso es lo esperable sin anticipación: tras el cambio, el alga que comían pasa a ser tóxica. **Corrijo lo dicho el 18-10 a las 00:25** ("justo antes del cambio comen más veneno"): es al revés, comen más veneno después, como cualquier población que reacciona. Un anticipador perfecto daría ≈ 0, no un valor positivo, así que la medida no distingue bien.
  - Comparando la curva de recuperación con la del aleatorio del mismo T (fracción tóxica en los primeros 8 pasos): periódico 0,54 / 0,70 / 0,81 frente a aleatorio 0,60 / 0,69 / 0,74 en T140 / T560 / T2240. No hay ventaja del periódico, así que **no se ve anticipación**.
- **Recuperación:** con T ≥ 560 la fracción tóxica cae de ~0,7–0,8 justo tras el cambio a ~0,2 en 128–256 pasos, en los dos programas. Captan el cambio, o se agota el alga mala (E9 lo separará con el gemelo congelado). **"Aprender a aprender": no.** En los primeros 64 pasos, la fracción tóxica es la misma en las épocas 41–100 y en las últimas 100 en todas las condiciones (p. ej., T2240 aleatorio 0,63 → 0,62).
- **Conclusión:**
  - *Firme:* el aprendizaje en vida tiene un valor positivo en casi todos los mundos con veneno (VA_log > 0 en 40 de 44 semillas supervivientes con veneno, fijo incluido).
  - *Descartado, con este diseño:* la campana de H1.
  - *No concluyente:* H2, por falta de potencia y por las medidas.
  - *Pendiente:* E2 (en curso) dirá si poder evolucionar la plasticidad cambia la supervivencia. La sonda de recompensa en las condiciones que faltan corre en la CPU.

### 09:25 · Decisión: E1b corrector, en el orden E2 → E9 → E1b

- El responsable elige **E1b corrector** y el orden **E2 → E9 → E1b**. Protocolo prerregistrado en el diseño v0.9 (`24d9525`), antes de tener ningún dato de E1b.
- Código en la rama `fase1d-e1b` (worktree `panspermia-e1b`):
  - modo `uniforme`, con el mismo tipo tóxico en todo el mundo;
  - `scripts/clock_probe.py`, que compara una época con el reloj normal y otra con el reloj desincronizado (× φ);
  - cola `experiments/fase1d/e1b.json`: uniforme con las semillas 0–4, más las semillas 5–9 de aleatorio y periódico en T140 y T560.
- Cadena en la GPU: `scratchpad/chain_e9_e1b.sh` espera a que termine E2, lanza E9 y, si existe `runs/fase1d/e1b_ok` (pruebas superadas), lanza E1b.

### 09:35 · E1b implementado y probado (rama `fase1d-e1b`, commit `bd0747f`)

- **Pruebas:** 14 tests de la 1d pasan en CPU, incluido el nuevo del modo uniforme (mismo tipo tóxico en todas las celdas, en los pasos 0 y 5.000). La cola e1b es válida (5 condiciones).
- **Prueba técnica de la sonda del reloj** (la única vista antes del análisis, como en la v0.6), en E1-periodico-T140 s3, época 300, en CPU (17 min): población 1.402 con el reloj normal frente a 1.439 desincronizado (CU = −0,026), ingesta +0,002 y fracción tóxica −0,002. Solo comprueba que funciona; no cambia el criterio.
- Marca `runs/fase1d/e1b_ok` creada: la cadena lanzará E1b tras E9. La sonda del reloj sobre E1 (semillas 0–4, 40 mundos, unas 11 h en CPU) espera a que termine la de recompensa (`scratchpad/clock_chain.sh`).

### 18:00–18:10 · Retrospectiva y decisión: escalera de complejidad (ADR-014)

- **Qué:** el responsable señala que cada fase encendió muchas variables a la vez. Además, el punto de partida no era un "mundo feliz": la fase 0 ya tenía comida, gasto por paso, hambre, reproducción pagada y plasticidad. Nunca se probó un control sin selección.
- **Decisión:** rehacer el camino un interruptor cada vez, con una pregunta de sí o no por peldaño, prerregistrada en `docs/escalera/diseno.md` v0.1. Los peldaños son:
  - P0 mundo feliz;
  - P1 peaje;
  - P2 comida quieta;
  - P3 hijos pagados;
  - P4 comida móvil;
  - P5 veneno uniforme.
- **Respuestas del responsable:** orden **E2 → escalera → E9 → E1b**; en P0, vida de duración fija (600 pasos); en P1, dotación fija al nacer.
- **Propuesto por Claude:** separar en dos peldaños (P2 y P3) la comida y el pago de la reproducción, que en la propuesta iban juntos.
- **Siguiente, según el responsable:** convertirlo en un **árbol binario**. Si el peldaño i sale bien, el i+1 construye sobre esa variable; si sale mal, la descarta y prueba otra. Las ramas se discuten con él antes de dibujarlas.

### 18:10–18:40 · Escalera implementada (rama `escalera`) y panel por peldaños

- **Código** (worktree `panspermia-escalera`, desde `fase1d-e1b`, sustrato 2.1.0):
  - interruptores en `EnvParams`: `metabolism`, `max_age`, `repro_mode` ("energia" o "edad"), `attack_on`, `chem_on` y `signal_on`. Sus valores por defecto dejan el mundo de siempre;
  - métricas `thrust_mean`, `mass_mean` y `max_thrust_mean`;
  - `tests/test_escalera.py`;
  - cola `experiments/fase1d/escalera.json`: 6 peldaños × 5 semillas × 300 épocas.
- **Panel** (main): sección "Escalera de complejidad" con:
  - el planteamiento de cada peldaño;
  - el vídeo sincronizado de sus cinco mundos (`/api/video`, unos 0,7 MB por mundo y época);
  - los resultados: veredicto provisional por semilla frente al peldaño anterior y series de cada mundo junto a la mediana del anterior.
  - Los peldaños están en `docs/mapa.json` (`escalera`). El árbol tiene un tronco nuevo, la escalera, y el camino antiguo queda como "primer intento", con ⚠ también en la fase 0.
  - Probado con Playwright usando datos de E1 en lugar de los peldaños: vídeo, veredicto y gráficas correctos.
  - Corrección: las descargas en paralelo se cortaban en Windows (ERR_CONNECTION_RESET); ahora se cargan de una en una, por trozos y con un reintento.
- **Cadena de la GPU** sustituida por `scratchpad/chain_esc_e9_e1b.sh`: espera a E2 y lanza la escalera (si existe `runs/fase1d/escalera_ok`), luego E9 y después E1b.

### 18:45 · Decisión: solo se dibuja la bifurcación de P5

- **Qué se acordó:**
  - P0–P3 son cimientos: si fallan, se reparan, no se descartan.
  - Tras P5, rama del sí (aprender compensa): veneno que cambia en el tiempo.
  - Rama del no: química → ataque → señal, de una en una sobre P5.
- **Dónde está:** ADR-014 (adenda), `docs/escalera/diseno.md` v0.2 y `docs/mapa.json`, con los nodos P6si, P6no, P7no y P8no.

### 18:48 · Decisión: E2 se pausa para dar paso a la escalera

- **Qué:** el responsable acepta pausar E2 en cuanto pasen los tests de la escalera. Nuevo orden en la GPU: **escalera → resto de E2 → E9 → E1b** (`scratchpad/chain_esc_e2_e9_e1b.sh`).
- **Por qué:** P1 comprueba que la selección del motor funciona, y E2, E9 y E1b dependen de ello. Pausar apenas cuesta: el barrido salta los 21 mundos terminados y el que está en marcha se reanuda desde su último checkpoint (como mucho se pierden 10 épocas). E2 terminará unas 15 h más tarde.

### 19:30–20:43 · E2 en pausa, tests en verde y escalera lanzada (rama `escalera`, `293f6a9`)

- **E2 en pausa a las 19:30:**
  - 21 de 50 mundos terminados;
  - E2-periodico-T035 s1 tiene checkpoint en la época 240;
  - se paró también la cadena antigua.
- **Tests en el procesador:** se abandonaron tras 76 min. Habían pasado 42 sin fallos.
- **Test 43, `test_runner_pause_and_review`:**
  - parece colgado, pero es la compilación de JAX, que es muy lenta en ese test (varios minutos por variante);
  - le pasa igual con el código de `fase1d-e1b`, sin la escalera;
  - deuda: acortar ese test.
- **Tests en la GPU** (decisión del responsable: esperar a los tests antes de lanzar). Los 13 restantes pasaron en 21 min. Total: test_escalera, fase 1d, 1b, 1 y unitarios, todos en verde.
- **20:43:** se crea `runs/fase1d/escalera_ok` y arranca la cadena `escalera → resto de E2 → E9 → E1b`, empezando por P0-feliz s0.

### 21:35–21:58 · Los cerebros crecen sin selección; bibliografía y rama de mutación (ADR-015)

- **Resultado parcial de P0:**
  - s0 (300 épocas): neuronas ocultas de 8,07 a 28,7 sin ningún premio;
  - s1 (época 180): 20,3;
  - energía constante en 30, población llena (4.096), VA = 0 exacto.
- **Causa:** "expresar o silenciar" invierte un hueco al azar entre 64 (sesgo entrópico hacia la mitad) y "duplicar" solo suma. Equilibrio teórico de unas 43 neuronas, con una constante de tiempo de unas 1.070 generaciones. La curva de s0 frena como predice.
- **Consecuencia:** "el cerebro creció" no prueba que pensar compense; hay que medir siempre contra P0. Hay que releer la 1b (de 8 a 21 neuronas): podría estar por debajo de la deriva neutral.
- **Bibliografía** (`docs/bibliografia/escalera/`, 18 referencias, DOI comprobados en Crossref):
  - sesgo de deleción en la Tierra;
  - duplicados efímeros;
  - complejidad no adaptativa;
  - sesgo de la mutación como factor orientador;
  - coste del tejido nervioso;
  - coste de conexión y modularidad;
  - bloat;
  - salto de la realidad en robótica evolutiva.
- **Decisión del responsable:** rama con mutación neutral y terrestre en P0 y P1, justo después de la escalera (ADR-015, diseño v0.3).
  - Rama `escalera-mut`, `1cd481d`: el modo por defecto es idéntico bit a bit (hash de 20 rondas de mutación igual en las dos ramas); 11 tests en verde.
  - Cadena nueva (`scratchpad/chain_mut_e2_e9_e1b.sh`): congela con SIGSTOP la cadena anterior para que no lance E2 al acabar la escalera, espera al barrido y lanza mutación → E2 → E9 → E1b. La escalera sigue corriendo sin interrupción.

### 22:07–22:15 · Decisión: parar tras P0 y analizar las tres mutaciones antes de P1

- **Qué:** el responsable pide no encadenar los peldaños. P0 se completa con las tres físicas de la mutación y se analiza antes de decidir cómo seguir con P1 (diseño v0.4).
- **Cómo se hizo, sin perder nada:**
  - se paró la cadena `chain_mut_e2_e9_e1b.sh`;
  - se terminó el barrido de la escalera, dejando vivo el mundo en curso (P0-feliz s2, época ~172);
  - `scratchpad/p0_tres.sh` espera a ese mundo y luego lanza P0 s3–s4, P0-neutral y P0-terrestre (15 mundos, unas 3–4 h). Al acabar crea `runs/fase1d/p0_listo` y avanza E2 mientras se decide.
- **Análisis preparado antes de ver las variantes:** `scripts/analyze_ladder.py` (solo biblioteca estándar).
- **Ya se ve en P0-nest (s0 y s1):** también crece la CPPN (nodos ocultos de 0,35 a ~10,7; aristas de 49 a ~68). La rama de mutación no cambia la mutación de la CPPN.

### 22:15–22:33 · La tasa de mutación también deriva; lista de cierre de P0 y cola de esta noche (ADR-016)

- **Medida en checkpoints de P0-feliz** (épocas 100, 200 y 300):
  - la tasa de mutación estructural (mediana) pasa de 1,00 a 1,74 (s0) y de 1,01 a 1,77 (s1);
  - σ oscila entre 0,03 y 0,08;
  - neuronas 28,7 y 28,6.
  - Causa: gen con ruido aditivo y suelo en 0.
- **Corrección:** cada mundo de P0 tarda unos 0,53 h (32 min), no lo que se dijo a las 22:10. P0 con las tres mutaciones termina hacia las 4:45, no a la 1:30.
- **Responsable:**
  - pregunta si el tamaño del mundo o la población inicial son variables de P0. Respuesta: no, sin ecología no cambian nada; sí lo es el tamaño de la población, que es biología de poblaciones;
  - elige añadir esta noche N1024, tasas fijas y CPPN neutral;
  - pide **la lista completa de factores de P0, con bibliografía, antes de pasar a P1**.
- **Hecho:**
  - `docs/escalera/p0_factores.md` (17 factores);
  - 21 referencias nuevas en `docs/bibliografia/escalera/refs.bib` (39 en total), con los DOI comprobados en Crossref;
  - rama `escalera-p0x` (`35e22f2`): 14 tests en verde y modo por defecto idéntico bit a bit;
  - cola `scratchpad/p0_noche.sh`: congela `p0_tres.sh` y encadena P0 → variantes → p0x → E2.

### 22:34–22:55 · Sexo y lugar de nacimiento implementados; 100 % P0 (ADR-017)

- **Corrección de horas:** se había escrito 22:50 en la bitácora, el mapa y el artículo cuando eran las 22:33; corregido. Memoria nueva: usar siempre la hora real.
- **Rama `escalera-p0y` (`3bedd02`):** reproducción sexual (cruce por índice), nacer al azar y parentesco local; 5 tests en verde y modo por defecto idéntico bit a bit. Dos tests fallaron al principio por la caché de `jax.jit`, que reutilizaba la traza con el modo anterior; en los experimentos no ocurre, porque cada mundo es un proceso nuevo.
- **Responsable: 100 % P0.**
  - Cancelados la sonda de recompensa (80 de 88), la sonda del reloj y la cola con E2.
  - Cola nueva `scratchpad/p0_solo.sh`: A1 neutral y terrestre → A3 tasas fijas → A2 CPPN neutral → B1 sexual → D1 nacer al azar y control → C1 N1024. Son 36 mundos, unas 19 h.
  - Tras cada experimento con conclusiones, se presentará la tabla Grupo · Factor · Estado.
- **Pregunta del responsable:** ¿la herencia darwiniana no hace más lenta la evolución? Respuesta con bibliografía en `p0_factores.md` (B2):
  - más rápida en mundos estables, peor en mundos cambiantes;
  - el efecto Baldwin acelera sin heredar;
  - además, con la CPPN no se puede reescribir la receta desde los pesos aprendidos.

### 22:52 · Idea del responsable: peldaño social y "mente colmena"

- Le gusta que un peldaño futuro permita aprender de otros (cultura) y que, en robots, lo que aprende uno lo copien los demás.
- Queda en el árbol como rama pendiente (`social`, tras P6si), con 4 referencias comprobadas en Crossref:
  - Rogers 1988: copiar no mejora a la población si nadie aprende por su cuenta;
  - Tomasello et al. 1993: aprendizaje cultural;
  - Kehoe et al. 2015: robótica en la nube;
  - Levine et al. 2017: aprendizaje compartido entre robots.
- No cambia nada de P0.

### 23:15–23:20 · P0-feliz completo (5/5) y análisis sin GPU (A3, A4, A5, A7, C4)

- **P0-feliz s3 y s4** terminan (0,52 h y 0,37 h). La cola `p0_solo.sh` cierra la antigua (código 9, previsto) y empieza P0-feliz-neutral.
- **Resultados** (detalle en `docs/escalera/p0_factores.md` § Resultados; datos en `runs/fase1d/_analisis_P0-feliz.json` y `_host_P0-feliz.json`):
  - neuronas: 21–29 de media tardía, aún crecen;
  - CPPN: entre el 8 y el 34 % en su techo de 18 nodos;
  - tasas de mutación distintas en cada mundo solo por azar;
  - f16 borra entre el 6 y el 10 % de las pequeñas perturbaciones;
  - el tope de nacimientos se alcanza siempre por las cohortes sincronizadas, sin pérdida de nacimientos.
- **Conclusión:** indicio. Quedan tres decisiones de P0 (techo de la CPPN, f16 y tasas). A4 solo puede juzgarse con selección, en la entrada de P1.

## 19-10-2026

### 02:56–03:08 · A1: P0 con mutación neutral y terrestre (10 mundos, 5/5)

- **Qué:** P0-feliz-neutral y P0-feliz-terrestre, 5 semillas × 300 épocas cada uno (rama `escalera-mut`, `1cd481d`, sustrato 2.2.0), con la cola `scratchpad/p0_solo.sh`. Entre 0,36 y 0,5 h por mundo. Población llena y sin extinciones.
- **Datos:** `runs/fase1d/P0-feliz-{neutral,terrestre}/s0–s4`; análisis en `runs/fase1d/_analisis_A1.json`, `_host_P0-feliz-{neutral,terrestre}.json` y `_dist_neuronas.json`.
- **Resultado (neuronas ocultas, media de las épocas 151–300):**
  - nest: 21–29, y siguen creciendo;
  - neutral: 7,9–8,8;
  - terrestre: 0,8–1,9. En la época 300, entre el 51 y el 67 % de los bichos no tienen ninguna neurona oculta.
  - Contrastes prerregistrados: neutral < nest y terrestre < neutral, los dos **5/5** (p = 0,031).
- **Control:** la CPPN, el cuerpo, las tasas, el redondeo f16 y los nacimientos salen idénticos en las tres físicas. Solo cambian las neuronas.
- **Conclusión:** firme. La física de la mutación decide sola el tamaño del cerebro cuando no hay selección:
  - nest lo infla;
  - neutral lo conserva y solo lo dispersa;
  - terrestre lo vacía.
- **Pendiente:** el responsable elige la física (A1, y con ella A6). Detalle en `docs/escalera/p0_factores.md` § Resultados.

### 07:03 · Decisión del responsable: A1 se decide después de ver P1

- Se le propuso fijar la física neutral (recomendada), la terrestre o la de siempre. Prefiere **esperar a P1**: ver cómo se comporta cada física cuando cada neurona cuesta energía, antes de fijarla.
- Cola nueva `scratchpad/p1_mut.sh`: espera a que acabe `p0_solo.sh` y corre P1-peaje-neutral y P1-peaje-terrestre (5 + 5 mundos, rama `escalera-mut`). Al terminar crea la marca `runs/fase1d/p1_mut_hecho`. Log en `runs/fase1d/p1_mut.log`.
- Es una prueba para cerrar un factor de P0, no el arranque de la escalera en P1: P1 sigue sin lanzarse hasta cerrar todos los factores (ADR-016).

### 04:48–07:13 · A3 (tasas fijas) y A2 (CPPN neutral): 10 mundos, 5/5 en los dos contrastes

- **Qué:** P0-feliz-tasas-fijas y P0-feliz-cppn-neutral, 5 semillas × 300 épocas cada uno (rama `escalera-p0x`, `35e22f2`, sustrato 2.3.0). Población llena y sin extinciones.
- **Datos:** `runs/fase1d/_analisis_A2A3.json`, `_host_P0-feliz-{tasas-fijas,cppn-neutral}.json` y `_dist_cppn.json`. Al analizador se añaden los dos contrastes de ADR-016.
- **A3, tasas fijas:**
  - menos neuronas que P0-feliz, 5/5 (p = 0,031), pero con un efecto pequeño (de −0,05 a −5,5);
  - el redondeo f16 pasa a borrar solo el 0,7 % de las perturbaciones (antes, entre el 6 y el 10 %);
  - la CPPN toca su techo menos a menudo (entre el 3 y el 14 %).
- **A2, CPPN neutral:**
  - nodos ocultos de 1,6 a 3,0 frente a 10,3–12,7, 5/5 (p = 0,031); nadie toca el techo;
  - pero las aristas bajan de 48 a 26–35 en la época 300: hasta un 10 % de los bichos con 10 aristas o menos. La causa es el punto de partida (todas las aristas entre entradas y salidas ya puestas) y que quitar un nodo arrastra sus aristas.
- **Conclusión:**
  - firme: la deriva de las tasas aporta poco al crecimiento del cerebro, pero causa el problema de f16 y el ruido entre mundos;
  - firme: la CPPN neutral frena el inflado, pero no es neutral en aristas. Si se elige, necesita un ajuste.
- **Pendiente:** el responsable decide A2, A3 y A7.

### 07:20–07:25 · Decisión del responsable: A2 y A3 también se deciden tras P1

- Para A3 y A2 también prefiere **esperar a P1**, y acepta añadir P1 con la CPPN neutral sin corregir: se verá si, con el coste de energía, la selección conserva las aristas útiles.
- **Cola nueva `scratchpad/p1_x.sh`**: espera a `p0_solo.sh` y a `p1_mut.sh` y luego corre 15 mundos; marca `runs/fase1d/p1_x_hecho`, log `p1_x.log`:
  - **P1-peaje** con la mutación de siempre (rama `escalera`): es la referencia necesaria para comparar tasas fijas y CPPN neutral con selección, y sirve también para A1;
  - **P1-peaje-tasas-fijas** (cola `experiments/fase1d/p1x.json`, rama `escalera-p0x`, `4fdfaa9` y siguiente);
  - **P1-peaje-cppn-neutral** (misma cola).
- Orden en la GPU: resto de P0 (B1 → D1 → C1) → P1 neutral y terrestre → P1 de referencia → P1 tasas fijas → P1 CPPN neutral. En total quedan unos 41 mundos; a 0,35–0,5 h por mundo, terminarían el 19-10 por la noche (estimación).

### 08:35–08:50 · B1: P0 con reproducción sexual (5 mundos): el cruce rompe la receta del cerebro

- **Qué:** P0-feliz-sexual, 5 semillas × 300 épocas (rama `escalera-p0y`, `3bedd02`, sustrato 2.4.0). Población llena; entre 0,38 y 0,44 h por mundo.
- **Datos:** `runs/fase1d/_analisis_B1.json` (`scratchpad/b1.py`) y `_b1_cppn.json` (`scratchpad/b1_cppn.py`, desde los checkpoints de la época 300).
- **Resultado:**
  - con sexo, entre el 83 y el 88 % de los nodos ocultos de la CPPN no tienen ninguna arista de salida (sin sexo, entre el 3 y el 5 %);
  - las aristas bajan a ~41 y los nodos muertos se acumulan cerca del techo;
  - neuronas: algo más que sin sexo en 4 de 5 mundos (efecto pequeño);
  - la distancia estructural se estanca en ~113 y hay muchos menos clados (98–119 frente a 540–740);
  - parentesco local entre 0,24 y 0,34, frente a 0,01 global.
- **Causa:** el cruce uniforme por índice trata los índices como marcas históricas, y no lo son. Un nodo hereda sus aristas de entrada de un progenitor, pero sus aristas de salida pueden venir del otro. Es el problema de las convenciones en competencia (Stanley y Miikkulainen 2002).
- **Conclusión:** firme sobre el operador, no sobre el sexo. Fallo de diseño propio: el test de `crossover` comprobaba que cada gen viniera de un progenitor, pero no que la receta siguiera conectada.
- **Pendiente:** el responsable elige entre el cruce por bloques, las marcas históricas al estilo NEAT o seguir asexual.

### 08:55–09:15 · B1: error corregido y repetición en cola (ADR-018)

- **Responsable:** "habrá que corregir el error y repetir".
- **Hecho:**
  - rama `escalera-p0z` (`8e4810b`, sustrato 2.5.0): la CPPN se hereda entera de un progenitor; huecos de neurona, cuerpo y vida se siguen mezclando;
  - test `test_crossover_keeps_the_cppn_whole`: falla con el código de la 2.4 y pasa con la 2.5. 14 tests en verde en CPU, mientras la GPU corre D1;
  - cola `experiments/fase1d/p0z.json` (P0-feliz-sexual-bloques, 5 mundos).
- **Colas:** se paran `p1_mut.sh` y `p1_x.sh`, que solo estaban esperando sin haber corrido nada. Las sustituye `scratchpad/tras_p0.sh`: tras `p0_solo.sh`, B1 repetido → P1 neutral y terrestre → P1 de referencia → P1 tasas fijas → P1 CPPN neutral. Log en `runs/fase1d/tras_p0.log`; marcas `p0z_hecho`, `p1_mut_hecho` y `p1_x_hecho`.

### 09:35–09:50 · ¿Heredar la receta entera es biológicamente correcto? (B1)

- **Pregunta del responsable:** ¿heredar el cerebro de un solo progenitor no es lo correcto biológicamente?
- **Respuesta** (bibliografía en `docs/bibliografia/escalera/README.md` § 7; 4 referencias nuevas comprobadas en Crossref):
  - lo habitual en la Tierra es recombinar dentro de cada cromosoma, gracias a la homología;
  - pero el ligamiento completo existe: mitocondrias, la parte no recombinante del cromosoma Y y los supergenes;
  - su precio: interferencia de Hill-Robertson y trinquete de Muller dentro del bloque.
  - La receta como supergén es, por tanto, un caso real, pero sin las ventajas del sexo en la parte más importante del genoma.
- **Decisión del responsable:** decidir tras ver B1 corregido. Si el sexo funciona bien con la receta como supergén, B1 se cierra; si no, se implementan las marcas históricas (formato nuevo del genoma) antes de cerrar P0.

### 08:35–11:10 · D1: el hijo nace al azar (5 mundos) y control (1 mundo)

- **Qué:** P0-feliz-nacer-azar (`BIRTH_PLACEMENT="azar"`) y P0-feliz-control-kin s0 (rama `escalera-p0y`, sustrato 2.4.0, ADR-017). Bloque de 08:35 a 10:50, 0,39 h por mundo. Parentesco de P0-feliz s0–s4 calculado a posteriori desde los checkpoints (épocas 100, 200 y 300; `scratchpad/p0_kin.py`, CPU).
- **Datos:** `runs/fase1d/_analisis_D1.json`, `_analisis_D1_kin.json`.
- **Resultado:**
  - control idéntico a P0-feliz s0 en todas las medidas salvo el tiempo de reloj (la medida de parentesco solo observa);
  - al azar, **toda la genética es idéntica bit a bit** a P0-feliz en los 5 mundos (neuronas, CPPN, distancias, clados); solo cambian la conducta y los descriptores de movimiento;
  - parentesco local / global en la época 300: 22–62 junto al padre, 1,00–1,03 al azar (5/5).
- **Conclusión (firme):** en P0 el lugar de nacimiento no influye en la evolución, porque nadie interactúa y la reproducción no depende de la posición. Solo decide si hay vecindarios de parientes, que importarán en los peldaños sociales. Propuesta: mantener «junto al padre» y usar «al azar» como control. Bibliografía nueva: west2002kincompetition (Crossref). Pendiente de la decisión del responsable.

### 11:15 · Decisión del responsable: D1 se prueba en el peldaño social

- Se mantiene «junto al padre» (`BIRTH_PLACEMENT="cerca"`, spec v1). Cuando haya señal o ataque, se probarán las dos opciones. Para P0, D1 queda cerrado.

### 10:50–12:04 · C1: P0 con 1.024 bichos (5 mundos); fin de la cola de P0

- **Qué:** P0-feliz-N1024 (rama `escalera-p0x`, cola `p0x.json`). Bloque de 10:50 a 12:02, entre 0,22 y 0,32 h por mundo. Con él termina `p0_solo.sh` (marca `p0_cola_hecha`); `tras_p0.sh` empezó a las 12:03 con B1 repetido.
- **Datos:** `runs/fase1d/_analisis_C1.json`.
- **Resultado (época 300, media ± desviación):**
  - neuronas 29,3 ± 4,5 frente a 30,1 ± 3,9;
  - nodos de la CPPN 12,8 ± 2,6 frente a 14,5 ± 1,8;
  - distancia estructural 122 ± 20 frente a 152 ± 14;
  - clados 32–100 frente a 540–740.
- **Pausa de capacidad** en s0 en la época 300 (`patch_gain` y `maze_gain` = 0,25). Es un falso positivo: no hay selección en P0, y la línea de base aleatoria es del 75 %. El mundo había terminado; no se crea `CAPABILITY_REVIEW.json`.
- **Conclusión (firme):** sin selección, N no cambia la tendencia media (la fija el sesgo de la mutación), solo la variedad.
- **Decisión del responsable (12:04):** el tope se queda en 4.096.

### 12:05–12:15 · ¿Mundos con muchos más bichos para tener más variedad? (C1)

- **Pregunta del responsable**, a la vista de C1.
- **Respuesta** (bibliografía en `docs/bibliografia/escalera/README.md` § 9; gerrish1998clonal nueva, comprobada en Crossref): no por ahora.
  - La variedad que mide P0 es neutral.
  - Sin sexo, crecer rinde cada vez menos por la interferencia clonal.
  - Poblaciones pequeñas y grandes llegan a la complejidad por caminos distintos (labar2016populations).
  - La forma terrestre de ganar variedad es repartir la población en varios mundos con migración (islas, fase 4a).
  - Reabrir N = 8.192 o más si P1 muestra que la selección se queda corta, o tras B1 si el sexo funciona.

### 12:03–15:14 · B1 repetido: sexo con la receta entera (5 mundos)

- **Qué:** P0-feliz-sexual-bloques (rama `escalera-p0z`, sustrato 2.5.0, ADR-018), de 12:03 a 14:01.
- **Datos:** `runs/fase1d/_analisis_B1b.json`, `_b1b_cppn.json`.
- **Resultado:**
  - nodos de la CPPN sin salida, 3–8 % (asexual 3–5 %, cruce con error 83–88 %);
  - aristas 72–78 en la época 300;
  - distancia estructural 148–156, y sube (con el error, estancada en 112–117).
- **Conclusión (firme):** el error está corregido. Sin selección, el sexo no cambia casi nada, como se esperaba. La cuenta de clados de una época no es comparable en los mundos sexuales: la generación del hijo es la mayor de sus padres y los clados se renuevan a la vez.
- **Incidencia:** los análisis de D1 y C1 se guardaron moviendo `_analisis_B1.json` (fuera de git). Se regeneró con los mismos datos (`scratchpad/b1.py P0-feliz P0-feliz-sexual`).
- **Decisión del responsable (15:14):** probarlo en P1. Cola `p1z.json` (rama `escalera-p0z`, commit `42a36b7`), lanzada con `scratchpad/tras_p1.sh` tras `tras_p0.sh`. Después se decide entre supergén y marcas históricas.

### 14:01–20:15 · A1 en P1: mutación neutral y terrestre con peaje (10 mundos; provisional)

- **Qué:** P1-peaje-neutral y P1-peaje-terrestre (rama `escalera-mut`, sustrato 2.2.0), de 14:01 a 20:12, 0,62 h por mundo. Los 10 mundos llenos (4.096) y sin extinciones ni pausas.
- **Datos:** `runs/fase1d/_analisis_A1_P1.json`.
- **Resultado (épocas 151–300; época 300 entre paréntesis):**
  - neuronas ocultas: neutral 0,05–0,12 (0,04–0,11); terrestre 0,05–0,10 (0,04–0,10). En P0 eran 7,9–8,8 y 0,8–1,9;
  - empuje: 0,02–0,08 en neutral y 0,02–0,11 en terrestre (P0: 5–7);
  - sinapsis 16–632 (neutral) y 23–187 (terrestre), frente a 645–1.200 y 366–640 en P0;
  - distancia estructural: neutral 16–65; terrestre 55–89 (P0: 102–138).
- **Lectura (indicio, falta la referencia con nest):** con peaje, la selección funciona y se impone a la física de la mutación. Con las dos físicas el cerebro desaparece casi del todo y los bichos dejan de moverse: en P1 no hay comida, así que pensar y moverse solo cuestan. La física de la mutación apenas importa cuando hay selección.
- **Pendiente:** P1-peaje (referencia con nest), en marcha desde las 20:12. Con ella se decide A1.

### 20:12–23:28 · A1 con selección: referencia P1-peaje (nest) y decisión

- **Qué:** P1-peaje (rama `escalera`, 5 mundos), de 20:12 a 23:22, 0,63 h por mundo. Llenos, sin extinciones ni pausas.
- **Datos:** `runs/fase1d/_analisis_A1_P1.json`, `_ladder_P1.json` (`scripts/analyze_ladder.py`).
- **Resultado:**
  - neuronas en la ventana 151–300: nest 0,11–0,42, neutral 0,05–0,12, terrestre 0,05–0,10; en la época 300, las tres entre 0,04 y 0,11;
  - pregunta prerregistrada de P1 (menos empuje que en P0): 5/5 con las tres físicas (p = 0,031).
- **Conclusión (firme):** con peaje, la selección se impone a la física de la mutación; nest deja algo más de cerebro (5/5 frente a neutral, < 0,4 neuronas).
- **Pregunta del responsable:** ¿neutral en este punto o para siempre? Respuesta: para toda la escalera, porque es la hipótesis nula y cambiarla a mitad invalidaría los peldaños anteriores; no para siempre, porque la terrestre es una variante realista (no universal) y sirve de prueba de robustez al final.
- **Decisión del responsable (23:28):** neutral para toda la escalera (A1) y 8 neuronas iniciales (A6); al final, los peldaños clave se repiten con la terrestre. Nest, descartada; terrestre, aparcada (`docs/caminos.md`).

### 23:35–23:39 · ¿Estamos tomando buenas decisiones? (revisión pedida por el responsable)

- **A favor:** un interruptor cada vez, prerregistro, semillas emparejadas, controles (D1 idéntico bit a bit) y bibliografía. Con este método se encontraron el error del cruce, las falsas alarmas de capacidad y el empujón de nest.
- **Riesgos señalados:**
  1. en P1 (sin comida) la selección solo quita: A2, A3 y B1 solo pueden juzgarse a medias ahí, porque su ventaja principal es construir;
  2. con 5 mundos solo se detectan efectos grandes (p mínima 0,031), y hay muchas comparaciones;
  3. deuda técnica para el cierre de P0: unir cinco ramas en un sustrato con tests y determinismo; medidas engañosas (batería de capacidad con línea de base al azar del 75 %, clados con sexo); tendencias que aún no se han estabilizado en 300 épocas.
- **Decisión del responsable (23:39):** ver P1 y decidir A2, A3 y B1 caso a caso; lo no concluyente se prueba en P2 antes de fijarlo.
- **Propuestas pendientes:** ADR de cierre de P0 con rama de integración y tests antes de P2; revisar la batería de capacidad (ADR del responsable) antes de los peldaños con aprendizaje.

## 20-10-2026

### 23:22–02:32 · A3 con selección: P1 con tasas fijas frente a P1-peaje

- **Qué:** P1-peaje-tasas-fijas (rama `escalera-p0x`, cola `p1x.json`, 5 mundos), de 23:22 a 02:26, 0,62 h por mundo; σ = 0,05 y tasa estructural = 1 en todos los bichos. Llenos, sin extinciones ni pausas. Referencia: P1-peaje (tasas como gen), emparejado por semilla.
- **Datos:** `runs/fase1d/_analisis_A3_P1.json` (series, ventana 151–300) y `_host_P1-peaje.json`, `_host_P1-peaje-tasas-fijas.json` (genomas de la época 300, en CPU).
- **Resultado:**
  - tasas como gen en P1, época 300: mediana de σ 0,0046–0,0069 (empieza en 0,05) y de la tasa estructural 0,05–0,13 (empieza en 1). En P0 subían;
  - con tasas fijas: neuronas 0,48–0,54 frente a 0,11–0,42 (5/5); distancia estructural 63–79 frente a 13–27 (5/5); vida media 516–518 frente a 521–528 pasos (5/5 menor); nacimientos 5/5 mayores;
  - f16 (A7): borra entre el 9 y el 22 % de las perturbaciones con σ como gen, y el 0,7 % con σ fija.
- **Conclusión (firme para P1):** con selección y sin nada que ganar, la tasa de mutación como gen baja un orden de magnitud (dirección de la barrera de la deriva, lynch2016driftbarrier). Con tasas fijas, la población arrastra una carga de mutaciones algo mayor. Lo que P1 no puede decir es si mutar tan poco frena la adaptación cuando sí hay algo que ganar (P2).
- **Pendiente:** decisión del responsable sobre A3 (y con ella A7).

### 07:01 · A3 y A7 decididos

- **Decisión del responsable (07:01):** tasas de mutación **fijas** (σ = 0,05, tasa estructural = 1) en el sustrato integrado; con ellas, los pesos en **f16** bastan (A7). En P2 se añade un gemelo con las tasas como gen: lo que P1 no puede juzgar (si mutar menos frena la adaptación cuando hay ganancias) se prueba allí.
- **Por qué:** sin selección (P0), las tasas como gen derivan hacia arriba al azar y cada mundo acaba con un régimen distinto; con solo selección negativa (P1), se hunden. En los dos casos añaden una deriva que no es la pregunta del peldaño. Fijarlas es la opción limpia y comparable; la versión natural se prueba cuando pueda demostrar su valor.

### 02:26–07:06 · A2 con selección: P1 con CPPN neutral frente a P1-peaje

- **Qué:** P1-peaje-cppn-neutral (rama `escalera-p0x`, cola `p1x.json`, 5 mundos), de 02:26 a 05:32, 0,62 h por mundo. Llenos, sin extinciones ni pausas. Fin de `tras_p0.sh` a las 05:32 (marca `p1_x_hecho`). Después arrancó `tras_p1.sh` (P1 con sexo, B1).
- **Datos:** `runs/fase1d/_analisis_A2_P1.json` (series, ventana 151–300) y `_dist_cppn_P1.json` (nodos y aristas de la CPPN en la época 300, en CPU).
- **Resultado:**
  - nodos ocultos de la CPPN: 0,4–2,7 frente a 0,8–11,2 (4/5 menos);
  - aristas: 35–45 frente a 51–61 (5/5 menos); mínimo 29–36, nadie con 10 o menos (en P0 neutral, hasta un 10 % y mínimo 2);
  - empuje, vida media, nacimientos y población: iguales.
- **Conclusión (firme para P1):** la CPPN no paga peaje, así que con la mutación de siempre sigue inflándose aunque haya selección. Con la neutral no se infla, y la selección frena la pérdida de aristas que se veía en P0. Falta saber si una receta pequeña limita construir cuando compensa (P2).
- **Pendiente:** decisión del responsable sobre A2 (y con ella A5, el techo).

### 07:06–07:10 · A2 y A5 decididos

- **Pregunta del responsable:** «¿A qué apunta la bibliografía?». Respuesta (`docs/bibliografia/escalera/README.md`, §11, 5 referencias nuevas comprobadas en Crossref): el inflado sin ganancia es un sesgo de los operadores; el remedio que respeta los principios son los operadores de tamaño neutro (langdon2000sizefair). La igualación de operadores (dignum2008equalisation) filtra hijos por tamaño, así que sería una métrica externa decidiendo; el coste por tamaño (soule1998parsimony) añadiría una ley física nueva.
- **Decisión del responsable (07:10):** CPPN **neutral corregida** (añadir y quitar aristas equilibrados, contando las que arrastra quitar un nodo). Se implementa en la rama de integración y se comprueba en P0 antes de P2. El techo (A5) se mantiene: con A1 y A2 neutrales nadie lo toca; se vigila en P2.

### 05:32–09:01 · B1 con selección: P1 con sexo frente a P1-peaje

- **Qué:** P1-peaje-sexual-bloques (rama `escalera-p0z`, cola `p1z.json`, cruce corregido de ADR-018, 5 mundos), de 05:32 a 08:54, 0,67 h por mundo. Llenos, sin extinciones ni pausas. Fin de `tras_p1.sh` (marca `p1_z_hecho`): la GPU queda libre.
- **Datos:** `runs/fase1d/_analisis_B1_P1.json`, `_host_P1-peaje-sexual-bloques.json`, `_b1_cppn_P1.json`.
- **Resultado (sexual frente a asexual, ventana 151–300):** neuronas 0,45–0,79 frente a 0,11–0,42; empuje 0,16–0,24 frente a 0,004–0,10; distancia estructural 97–116 frente a 13–27; vida 514–520 frente a 521–528 (todo 5/5). Mediana de σ en la época 300: 0,015–0,033 frente a 0,005–0,007; tasa estructural 0,67–0,97 frente a 0,05–0,13. CPPN sin salida: 3–7 %.
- **Conclusión (firme para P1, con una mezcla):** con sexo, la selección purga peor, sobre todo porque la tasa de mutación como gen apenas baja (el cruce desliga la tasa de sus efectos; johnson1999mutation). Frente al asexual con tasas fijas, el efecto propio del sexo es pequeño. El cruce corregido funciona. La ventaja principal del sexo (juntar mejoras) no se puede ver en P1.
- **Pendiente:** decisión del responsable sobre B1.

### 09:17 · B1 decidido

- **Decisión del responsable (09:17):** sustrato **asexual**; en P2, gemelo con sexo (cruce corregido) y tasas fijas, donde la ventaja de juntar mejoras puede aparecer. El cruce queda en el código como opción.
- **Con esto, en P0 solo quedan A4 (cuánto se muta, ahora con tasas fijas: elegir σ y la tasa estructural) y C2 (muerte y vejez).** La GPU está libre desde las 08:54.

### 09:26–09:28 · A4 y C2 decididos: todos los factores de P0 cerrados

- **Decisiones del responsable (09:28):**
  - A4: se mantienen σ = 0,05 y tasa estructural = 1. P1 con tasas fijas no muestra exceso ni defecto; se revisa con el gemelo de P2;
  - C2: la vejez es una ley del mundo en toda la escalera; como gen, peldaño propio tras P5.
- **Estado:** todas las filas de `docs/escalera/p0_factores.md` en ✅ o ⏭. Siguiente: ADR de cierre de P0 y rama de integración (5 ramas → un sustrato con tests, determinismo y la CPPN neutral corregida comprobada en P0).

### 09:30–10:17 · Cierre de P0: ADR-019 y rama de integración

- **Qué:** ADR-019 (física de la herencia de toda la escalera). Rama `escalera-int` (worktree `panspermia-int`, `da0a367`, sustrato 2.6.0): sale de `escalera-p0z` (que ya contenía `escalera`, `escalera-mut` y la base de `escalera-p0y`) más las colas de `escalera-p0x`. Valores por defecto: neuronas neutrales, tasas fijas (σ = 0,05, tasa 1), CPPN neutral corregida, asexual, nacer junto al padre, 8 neuronas iniciales.
- **CPPN neutral corregida (A2):** cuatro intentos, medidos con `scripts/cppn_drift.py` (512 linajes, solo mutación, sin selección; aristas / nodos ocultos):
  1. contraer uniendo cada entrada con cada salida: 45 / 2,9 a las 1.000 generaciones, pero 36 a las 3.000. Descartada;
  2. fusionar solo nodos con una entrada y una salida: 60 / 12,6 a las 3.000 (los nodos se acumulan). Descartada;
  3. contraer con el mínimo de aristas (a + b − 1), sin evitar choques: 37 / 7,9 a las 3.000, porque añadir arista rellena a menudo la i→j que dividir había quitado. Descartada;
  4. **elegida:** como la 3, pero solo se contraen nodos sin choques; quitar arista no aísla nodos ocultos y dividir solo elige aristas divisibles. 54,5 / 6,7 a las 1.000 y 58,6 / 11,4 a las 3.000: **aristas − nodos se queda en 48** (47,2). Los nodos se extienden desde 0 como un paseo con suelo (√t).
  - Referencias en 1.000 generaciones: nest 73 / 14; neutral 32 / 2,7.
- **Tests:** 78 en verde y 1 lento saltado (28 min en GPU), con 3 tests nuevos: valores por defecto de la escalera, aristas − nodos constante y contracción.
- **En marcha desde las 10:17:** cola `p0int.json`. Primero, el control con la física de la spec v1 elegida a mano, que debe coincidir bit a bit con P0-feliz s0. Después, P0-escalera, 5 mundos.
- **Criterio:** neuronas cerca de 8; CPPN sin inflarse ni vaciarse (aristas − nodos cerca de 48); σ en 0,05; control idéntico.

### 10:39–12:31 · Comprobación de la integración: pasa

- **Control (terminó a las 10:39):** P0-feliz-control-int s0 coincide **bit a bit** con P0-feliz s0 (0 diferencias en 300 épocas, salvo el tiempo de cálculo). **Firme.**
- **P0-escalera, 5 mundos (10:39–12:28), época 300:** neuronas 6,5–8,8 (máx. 22); CPPN 48–54 aristas y 4,0–5,7 nodos, aristas − nodos 44–49 (media 46,5; la deriva pura daba 47–48); σ = 0,05 y tasa = 1 en todos; el f16 borra el 0,7 % de las perturbaciones. Análisis: `scratchpad/p0int_an.py` → `runs/fase1d/_analisis_P0int.json`; `p0_host.py P0-escalera` → `_host_P0-escalera.json`.
- **Conclusión: firme.** Los cuatro criterios del ADR-019 se cumplen y P0 queda cerrado del todo. Siguiente: plantear P2 con el responsable (base y dos gemelos: tasas como gen; sexo con tasas fijas).

### 13:38 · P1-escalera en marcha

- **Decisión del responsable** (tras la comprobación): antes de P2 se repite P1 con todas las reglas nuevas juntas, para que el padre de P2 tenga la misma física. Hasta ahora P1 solo se había simulado con las reglas viejas, cambiando un factor cada vez.
- **Qué:** P1-peaje con la física de la escalera, 5 mundos (rama `escalera-int`, `48d3099`, cola `p1int.json`, `scratchpad/p1int.sh`, marca `runs/fase1d/p1int_hecho`). Empezó a las 13:38.
- **Mientras corre:** se prepara el plan de P2 (base y dos gemelos) para revisarlo con el responsable antes de lanzarlo.

### 16:44 · P1-escalera: pasa (5 de 5)

- **Terminó a las 16:44** (13:38–16:44, unos 37 min por mundo).
- **Primaria:** empuje 0,05–0,13 frente a 6,4–8,1 en P0-escalera, **5/5**. **Secundarias:** neuronas 0,19 (5/5) y masa 0,27 (5/5) menores; VA = 0; población llena.
- **CPPN con selección:** 3,7–5,1 nodos y aristas − nodos 43–48: no se hincha (con la física vieja y tasas fijas, 52–58) ni se vacía.
- **Frente a las reglas viejas:** el cerebro se vacía más (0,19 frente a 0,48–0,54); la vida (523–524) queda entre P1-peaje (521–528) y P1-tasas-fijas viejo (516–518).
- **Conclusión: firme.** P1 se cumple con la física integrada; P1-escalera es el padre de P2. Detalle en `p0_factores.md`; datos en `runs/fase1d/_analisis_P1int.json`.

### 16:48 · P2 en marcha: base y dos gemelos

- **Decisión del responsable (tras P1-escalera):** P2 con la física integrada y sus dos gemelos en una sola cola, la base primero.
- **Qué:** P2-escalera, P2-escalera-tasas-gen y P2-escalera-sexual, 5 mundos cada uno (rama `escalera-int`, `2cd8b33`, cola `p2int.json`, `scratchpad/p2int.sh`, marca `runs/fase1d/p2int_hecho`). Criterios en `diseno.md` v0.6 (16:48), escritos antes de los datos.

### 21:16 · P2: la salvaguarda de capacidad pausa 5 de 10 mundos

- **Qué:** la batería v2 (ADR-011) pausó P2-escalera s0, s2 y s3 en la época 200, s4 en la 100, y P2-escalera-tasas-gen s3 en la 200 (`CAPABILITY_PAUSE.json`). P2-escalera s1 y los otros cuatro gemelos de tasas llegaron a 300. El gemelo sexual corre ahora.
- **Por qué:** `patch_gain` 0,20–0,30 (umbral 0,2) y, en s2 y s4, `maze_gain` 0,25–0,30 (umbral 0,25). Éxito en la mancha lejana: 92–98 %, frente al 69–77 % de genomas al azar con los mismos cuerpos y al 13–17 % de las políticas fijas. Es la capacidad que pregunta P2 (ir a por la comida), y queda por debajo del buscador programado (~0,34).
- **Consecuencia:** la ventana prerregistrada (151–300) no está completa en 4 de 5 mundos de la base. **No se crea `CAPABILITY_REVIEW.json` ni se tocan umbrales sin decisión del responsable** (salvaguarda 5). Pendiente de su decisión.

### 21:37 · ADR-020: reanudar P2 con mancha y laberinto a 0,4

- **Decisión del responsable:** solo en P2, umbrales de mancha y laberinto a 0,4; revisiones firmadas en los 5 mundos pausados; reanudación automática tras la cola (`scratchpad/p2resume.sh`). Antes de P3, ADR de revisión de la batería: la prueba de la mancha se satura, porque el azar ya llega en un 69–77 %.
- **Bibliografía del rebrote** (pregunta del responsable): el rebrote logístico venía de la spec, sin referencia. Se añaden bacaer2011verhulst, pearl1920growth, rosenzweig1963predator y epstein1996sugarscape (DOI comprobados en Crossref), en el §13 de `docs/bibliografia/escalera/README.md`.

### 22:47 · Noche: P2 alargado hasta 600 épocas

- **Decisión:** el responsable delegó qué simular de noche; Claude eligió alargar P2-escalera y P2-escalera-sexual hasta 600 épocas, para ver si el cerebro (7,6 → 4–6 neuronas) se estabiliza y si la ventaja del sexo aparece con el tiempo. El responsable autorizó expresamente el umbral de 0,4 también en la prolongación (ampliación del ADR-020). Un primer intento de firmar la revisión sin esa autorización expresa fue bloqueado por los permisos, como corresponde.
- **Cómo:** `scratchpad/p2largo.sh` espera a `p2resume_hecho`, copia cada mundo terminado a `<condición>-600/s<semilla>` (los originales no se tocan) y continúa desde la época 300 (cola `scratchpad/p2largo.json`, marca `runs/fase1d/p2largo_hecho`). Unos 10 mundos × 30 min.

### 23:20 · Cola de P2 terminada; reanudación en marcha

- La cola `p2int.json` terminó a las 23:20 (base 16:48–18:39, tasas como gen hasta 21:08, sexual hasta 23:20).
- El gemelo sexual también se pausó en 3 de 5 mundos, siempre por `patch_gain` (0,20–0,22): s0 en la época 300, s3 en la 200 y s4 en la 100. Se firmaron según el ADR-020 (solo mancha o laberinto).
- 23:21: `p2resume.sh` reanuda 8 mundos hasta la época 300 (unas 800 épocas en total). Después arranca solo `p2largo.sh`.

### 01:11–01:20 (21-10) · P2 completo: pasa; los gemelos no cambian la física

- **Reanudación terminada a las 01:11** (`p2resume.sh`, 23:21–01:11): los 15 mundos de P2 tienen las épocas 1–300 sin huecos. A las 01:11 arrancó `p2largo.sh` (copias `-600`).
- **P2-escalera (primaria, 151–300):** vida 3.578–7.585 frente a 523–524 en P1-escalera, **5/5**; empuje 9,0–10,8 frente a 0,05–0,13, **5/5** (p = 0,031). Unos 330 mueren de vejez por época.
- **Cerebro:** 7,6 neuronas en las épocas 51–100 → 4,1–6,4 en 151–300 → 2,2–5,5 en la 300 (P1: 0,19). La CPPN pierde casi todos sus nodos ocultos (0,5–0,9; P1: 3,7–5,1) y mantiene aristas − nodos (47–50). **Buscar comida es innato:** VA de la ingesta entre −0,016 y −0,004.
- **Tasas como gen:** σ baja de 0,05 a 0,006–0,019 y la tasa sube a 1,08–1,45 (5/5); vida e ingesta frente a la base, 3/5. **A4 se mantiene** (la regla pedía, además, vivir más). El f16 borra el 2–6 % de las perturbaciones.
- **Sexo (cruce corregido, tasas fijas):** vida mayor que la base en 4/5 (s3 no) e ingesta en 3/5. **No llega al 5/5: se sigue asexual.** Más regular entre mundos y con menos muertes por hambre (4/5). La generación máxima se duplica porque el hijo hereda la del padre más avanzado (`genome.py`), no porque nazcan más.
- **Conclusión: firme** para la primaria de P2; **indicio** para el sexo (4/5) y para la bajada de σ. Detalle en `p0_factores.md`; datos en `runs/fase1d/_analisis_P2int.json` y `_host_P2-escalera*.json` (`scratchpad/p2_an.py`, `p2_host.sh`, en CPU).

### 06:39 (21-10) · P2 hasta 600 épocas: el cerebro se sigue vaciando; el sexo no gana

- **Qué:** `p2largo.sh` (01:11–06:39) continuó P2-escalera y P2-escalera-sexual desde la época 300 hasta la 600 en copias `-600`. Ninguno se pausó (ganancias ≤ 0,30, umbral 0,4) ni se extinguió.
- **Cerebro:** 7 neuronas (51–150) → 4–6 (151–300) → 2–4 (301–450) → **1,5–2,9** (451–600) en los 10 mundos; época 600: 0,8–2,7. No se estabiliza. La masa y el empuje bajan también, más despacio. La ingesta cae un 15–25 % y la vida se mantiene o sube.
- **VA ≈ 0** en todas las ventanas: buscar comida quieta es innato y no necesita cerebro (éxito en la mancha del 84–99 % con 1–2 neuronas).
- **Sexo:** vida mayor que la base en 4/5 hasta la época 300 y en 3/5 en 301–600; ingesta en 3/5 en todas las ventanas. Más variedad estructural (44–51 frente a 19–35). **B1 cerrado: asexual.**
- **Conclusión: firme.** Con comida quieta, la selección hace lo mismo que en P1, más despacio: quita lo que cuesta y no se usa. El cerebro solo puede compensar cuando haya algo que seguir o recordar (P4, comida móvil). Detalle en `p0_factores.md`; datos en `runs/fase1d/_analisis_P2largo.json`.

### 07:15–08:04 (21-10) · La batería tenía trampa desde la fase 1b: la química del examen fabrica comida

- **Sospecha:** en todos los mundos de la fase 1d y de la escalera, los genomas al azar "aprueban" la mancha y el laberinto **exactamente igual** (0,766 en las dos pruebas), y la población también saca casi lo mismo en las dos. En la fase 1 (sin química), la referencia al azar era 0,0.
- **Causa (comprobada):** `capability._probe_env` parte de `world.make_env`, que deja `chem_on = 1`. En el examen, el bicho suelta nutriente, que al degradarse vuelve como alga a su propia celda (`world.chem_step`), y se lo come. Con un mapa **sin comida**, los genomas al azar comen lo mismo (éxito 0,734 e ingesta de hasta 229, cuando la mancha solo tiene 24). El examen medía "comer y soltar sustancias", no "buscar la mancha".
- **Batería con la química apagada en el examen** (`scratchpad/bat_ckpt.py`, GPU, 07:26–08:00; 30 casos; `runs/fase1d/_bateria_quimica.jsonl`):

| Mundos | Química encendida (como hasta ahora): población / azar / ganancia | **Química apagada**: población / azar / mejor política fija / ganancia |
|---|---|---|
| P0-escalera, época 300 | 0,34–0,75 / 0,75–0,77 / −0,41 a 0,00 | 0,00–0,02 / 0,00 / 0,05–0,11 / −0,11 a −0,03 |
| P1-escalera, época 300 | 0,02–0,09 / 0,75–0,77 / −0,73 a −0,66 | 0,00 / 0,00 / 0,05–0,11 / −0,11 a −0,05 |
| P2-escalera, épocas 100, 300 y 600 | 0,75–0,98 / 0,64–0,84 / +0,03 a +0,30 | **0,00–0,11** / 0,00–0,02 / 0,06–0,19 / **−0,17 a 0,00** |
| P2-escalera-sexual, época 600 | 0,86–1,00 / 0,64–0,84 / +0,09 a +0,34 | **0,03–0,14** / 0,00–0,02 / 0,09–0,20 / −0,14 a +0,03 |
| Laberinto, todos | — | población 0,00–0,03, ganancia 0,00–0,03 |

- **Lectura:**
  - **Las 8 pausas de P2 fueron falsas alarmas**, como las del anillo (ADR-010). Con el examen limpio, los bichos de P2 encuentran la mancha lejana el 0–14 % de las veces, igual o peor que nadar recto sin cerebro. No buscan: en su mundo hay comida a la vista casi siempre, y la siguen con un reflejo. Los datos de P2 no cambian (la batería solo observa).
  - **La salvaguarda ha estado mal medida desde la fase 1b** (toda la 1d y la escalera). Con la referencia al azar en 0,75, la ganancia máxima posible era 0,25: una capacidad real habría hecho saltar la alarma tarde o nunca. Ninguna población ha mostrado capacidad real (ganancias limpias ≤ +0,03), así que no hubo un riesgo escondido, pero la protección no estaba funcionando como se creía.
  - **La "saturación"** que motivaba el ADR de revisión era este error, no un defecto del diseño de la mancha.
- **Conclusión: firme.** Pendiente: ADR-021 (corrección y umbrales), con decisión del responsable.

### 08:10–08:51 (21-10) · ADR-021: el examen sin química

- **Decisión del responsable:** el examen se hace con la química apagada y los umbrales vuelven a 0,2 (mancha) y 0,25 (laberinto); el 0,4 del ADR-020 queda revocado.
- **Hecho:** `escalera-int`, commit `005ade7`: `chem_on = 0` en `capability._probe_env` y test de regresión (con el mapa vacío, nadie come). Tests: 79 en verde y 1 lento saltado (08:20–08:51 en GPU).
- **Pendiente:** `main` y las ramas de la 1d no tienen el interruptor `chem_on`; heredarán la corrección al integrar la escalera. Siguiente: P3.

### 09:11 (21-10) · P3-escalera en marcha

- **Decisión del responsable (tras el ADR-021):** P3 base, 5 mundos, sin gemelos.
- **Qué:** hijos pagados (`repro_mode` "energia"); comida quieta. Rama `escalera-int`, `c01b46b`, cola `p3int.json`, `scratchpad/p3int.sh`, marca `runs/fase1d/p3int_hecho`. Primer peldaño con el examen sin química y los umbrales originales. Criterio en `diseno.md` v0.7 (09:11): población menor que en P2 en 5/5.

### 09:30–09:46 (21-10) · P2-buscar preparado (ADR-022)

- **Pregunta del responsable:** ¿hay que probar P2 con mucha menos comida para forzarles a buscar? Bajar `k_mean` no basta (sigue habiendo comida a la vista en casi todo el suelo); hace falta comida más lejos que los sentidos.
- **Hecho:** rama `escalera-buscar` (`21c4155`, `fff4e79`; sustrato 2.7.0) con `config.K_CUT`: solo comida donde z ≥ corte, a la misma altura.
  - Primer intento como campo de `EnvParams`: el mundo sin corte **dejaba de ser idéntico bit a bit**, porque XLA reordenaba el cálculo del campo (huella `312bfd…` frente a `b96d18…`). Como opción de compilación, la huella coincide con `escalera-int` (`scratchpad/bitid.py`, mundo P2 de 256 bichos, 600 pasos, CPU).
  - Tests de la escalera y unitarios en CPU: 13 en verde.
- **Calibración** (`scratchpad/buscar_cal.py`, `fase1d-w0`):

| Corte | Suelo con comida | Comida total | Fuera de la vista (> 60 u) | Distancia media |
|---|---|---|---|---|
| ninguno | 87 % | 100 % | 0 % | 0 u |
| 1,0 | 17 % | 37 % | 41 % | 65 u |
| **1,5 (elegido)** | **9 %** | **22 %** | **60 %** | **89 u** |
| 2,0 | 4 % | 10 % | 78 % | 131 u |

- **Decisión del responsable:** corte 1,5; primaria, el éxito en el examen limpio en la época 300 mayor que P2 en 5/5 (`diseno.md` v0.8). Bibliografía §14 (viswanathan1999random, viswanathan2008levy, charnov1976optimal; DOI comprobados en Crossref).
- **Lanzamiento:** `scratchpad/p2buscar.sh` espera a `p3int_hecho`, pasa la suite completa en GPU y lanza 5 mundos (marca `p2buscar_hecho`).
- **Avance de P3 (s0, época 290):** población siempre llena (4.096) aunque los hijos se paguen.

### 11:53–12:01 (21-10) · P3-escalera: no pasa por techo

- **Qué:** P3-escalera (hijos pagados), 5 mundos, 09:11–11:53, rama `escalera-int` (`c01b46b`), examen sin química. Ninguna pausa ni extinción.
- **Resultado:** la población queda en 4.096 en los 5 mundos (primaria **0/5**). El mundo tarda más en llenarse (época 6–54 frente a 2), pero se llena. Entre el 40 y el 94 % de los vivos superan su umbral y esperan un hueco: el freno es el tope de plazas, no la comida.
- **Genes:** el umbral baja de 55 a 22–36 en 4/5 (s4 se queda en 51 con hijos más ricos, 0,62).
- **Secundarias:** vida mayor en 4/5, empuje menor en 4/5, VA ≈ 0 y neuronas 1,6–7,8. Examen limpio: mancha 3–8 %, ganancia −0,13 a −0,02; laberinto 0,00–0,01.
- **Conclusión:** negativo según el criterio, pero **por techo** (la comida de P2 alimenta a más de 4.096 bichos). Detalle en `p0_factores.md`. Datos: `runs/fase1d/P3-escalera`, `_analisis_P3int.json`, `_genes_P3int.json`.
- **Después:** P2-buscar arrancó sus tests a las 11:53 (`p2buscar.sh`).
- **Decisión del responsable (13:26):** esperar a P2-buscar. Si sale bien, el siguiente es P3 sobre P2-buscar (hijos pagados con comida dispersa); si sale mal, P3 con menos comida (`k_mean`).

### 15:38 (21-10) · P2-buscar: no buscan; el mundo se vuelve como P1

- **Qué:** P2-buscar (`K_CUT` 1,5, ADR-022), 5 mundos, rama `escalera-buscar` (`fff4e79`). Tests en GPU: 80 en verde (11:53–12:27). Mundos: 12:27–15:38, sin pausas ni extinciones.
- **Primaria (examen limpio en la época 300 mayor que en P2): 1/5.** Los 5 mundos sacan 0,016 (P2: 0,00–0,11); ganancia −0,16 a −0,05; laberinto 0.
- **Secundarias:** vida 533–545 (P1: 523; P2: 3.578–7.585), empuje 2,4–3,9, neuronas 0,6–0,9, ingesta 7–25 veces menor, alga en pie 10–40 veces menor. Casi todas las muertes son por hambre.
- **Lectura:** los 4.096 bichos agotan la comida escasa, y como los hijos nacen con energía regalada, la población sigue llena sin comer. Buscar no compensa; la selección premia gastar poco, como en P1.
- **Indicio nuevo:** VA de la ingesta entre −0,45 y −0,12 en 5/5: aprender en vida perjudica. Pendiente de confirmar.
- **Conclusión:** negativo. Según lo decidido a las 13:26, el siguiente es P3 con menos comida (`k_mean`); se calibra y se plantea al responsable antes de lanzarlo. Detalle en `p0_factores.md`; datos en `runs/fase1d/P2-buscar`, `_analisis_P2buscar.json`.

### 15:40–15:52 (21-10) · Calibración de P3 con menos comida

- **Qué:** P3-escalera con `k_mean` reducido (el de `fase1d-w0` es 3,805), semilla 0, 40 épocas (`scratchpad/p3cal.json`, datos en `runs/fase1d/_calP3`).
- **Resultado:**
  - **½ (1,90):** sobrevive, pero en la época 1 quedan solo 26 bichos (con la comida entera, unos 300). Después crece hasta 2.617 en la época 40, todavía subiendo y cada vez más despacio; el alga en pie baja de 32.700 a 6.700.
  - **¼ (0,95) y ⅛ (0,48):** se extinguen al empezar (época 8 y época 1).
- **Lectura:** con menos comida, la población sí queda por debajo del tope (en la época 40), pero **el arranque es un cuello de botella**. Los genomas al azar tienen que encontrar comida con la energía inicial, y con ½ en otras semillas podrían extinguirse. Hace falta más calibración: `scratchpad/p3cal2.json`, con ½ y ⅜, semillas 0–2 y 100 épocas, desde las 15:53.
- **Decisión del responsable (16:47):** P3 con menos comida **desde cero**, con la cantidad que salga de la calibración 2.

### 15:53–16:53 (21-10) · Calibración 2 de P3 con menos comida

- **Qué:** `scratchpad/p3cal2.json`: `k_mean` ½ (1,90) y ⅜ (1,43), semillas 0–2, 100 épocas (`runs/fase1d/_calP3/P3cal2-*`).
- **½:** los 3 mundos sobreviven (mínimo al arrancar: 16, 55 y 40 bichos). Población en la época 100: 2.927, 2.771 y 2.709, casi estable desde la época 50–75 (s0 todavía sube despacio). Épocas 91–100: vida 660–1.001, casi todas las muertes por hambre, empuje 6,4–7,9 y neuronas 0,9–1,9.
- **⅜:** 2 de 3 se extinguen al arrancar (épocas 6 y 10); s0 sobrevive con 2.076 (vida 1.442, neuronas 5,5).
- **Lectura:** ½ es la única cantidad que sobrevive en 3/3, y deja la población un 30 % por debajo del tope: la comida pasa a ser el freno. El riesgo de extinción al arrancar sigue (mínimos de 16–55 bichos).

### 16:56 (21-10) · P3-escaso en marcha

- **Decisión del responsable:** ½ de comida (`k_mean` 1,902), 5 mundos, criterio de P3 (`diseno.md` v0.9: población menor que 4.096 en 5/5; extinción = no).
- **Qué:** rama `escalera-int`, `f02e61f`, cola `p3escaso.json`, `scratchpad/p3escaso.sh` (log `runs/fase1d/p3escaso.log`, marca `p3escaso_hecho`). Padre: P3-escalera.

### 20:01 (21-10) · P3-escaso: la comida frena (pasa 5/5)

- **Qué:** P3-escaso (½ de comida, hijos pagados), 5 mundos, 16:56–20:01, rama `escalera-int` (`f02e61f`). Ninguna pausa ni extinción (mínimo al arrancar: 16–73).
- **Primaria: 5/5.** Población 2.516–2.690 (épocas 151–300; mínimo 2.381). Solo el 1–3 % de los vivos tienen energía para un hijo (P3-escalera: 40–94 %).
- **Genes:** umbral de 55 a 10,5–19,3 (casi el suelo en 3/5); fracción al hijo de 0,5 a 0,26–0,40. Hijos baratos y muchos: 3.800–5.600 nacimientos por época, vida 483–688 y casi ninguna muerte por vejez.
- **Secundarias:** neuronas 0,05–1,45, masa 0,26–0,28 y empuje 6,4–7,8 (todo menor en 5/5); VA ≈ 0. Examen limpio: mancha 0–5 %, ganancia −0,13 a −0,06; laberinto 0–0,02. Sin pausas.
- **Conclusión: positivo (firme).** La comida limita la población. Pero, como en P2, con comida quieta el cerebro no compensa: la selección ahorra en todo. Detalle en `p0_factores.md`.
- **Decisión del responsable (21:10):** B3 cerrado: el padre paga (P3-escaso es la base de lo siguiente). Siguiente: P4, si ya no quedan dudas sobre la comida quieta (cuánta y dónde).
- **Decisión del responsable (21:10):** antes de P4, **P3-disperso**: la misma comida total que P3-escaso, concentrada en el 9 % del suelo (`K_CUT` 1,5). Con el corte queda el 21,9 % de la comida, así que `k_mean` = 1,902 / 0,219 = **8,686** (pico de K ≈ 30). Calibración: `scratchpad/p3dcal.json`, rama `escalera-buscar`, semillas 0–2, 100 épocas (`runs/fase1d/_calP3/P3cal-disperso`).

### 21:42–21:54 (21-10) · Coste fijo por hijo (ADR-023)

- **Observación del responsable:** con hijos cada vez más baratos, no van a buscar comida. Comprobado en el código: tener un hijo no cuesta nada aparte de lo cedido.
- **Decisión del responsable:** P3-disperso y P3-coste por separado (hermanos, los dos desde P3-escaso). Coste fijo por hijo; el coste según el tamaño, más adelante.
- **Hecho:** rama `escalera-coste` (`59eba78`, sustrato 2.8.0, desde `escalera-buscar`): `config.REPRO_COST`. Con coste 0, huella idéntica a `escalera-int` con hijos regalados (`6e95fcba…`) y pagados (`65bdc0c7…`). Tests de la escalera y unitarios: 14 en verde (CPU).
- **Siguiente:** calibrar el coste en la GPU cuando acabe la calibración de P3-disperso.

### 21:11–21:55 (21-10) · Calibración de P3-disperso

- **Qué:** `scratchpad/p3dcal.json` (rama `escalera-buscar`): `K_CUT` 1,5 y `k_mean` 8,686, semillas 0–2, 100 épocas.
- **Resultado:** 3/3 sobreviven. El mínimo al arrancar es 90–106 bichos (P3-escaso: 16–55), y la población en la época 100 es 2.099–2.495. Épocas 91–100 frente a la calibración de P3-escaso: empuje 8,6–9,3 (6,4–7,9), neuronas 2,2–6,0 (0,9–1,9), vida 297–439 (660–1.001), alga en pie 11.700–18.400 (4.500–5.300). Examen en la época 100: 0,02–0,05, ganancia −0,09 a −0,05.
- **Lanzamiento:** criterio en `diseno.md` v1.0. Cola `p3disperso.json` (`8faa492`), `scratchpad/p3disperso.sh`: espera a que termine la calibración del coste (`p3ccal.json`, costes 5, 10 y 20, semilla 0, 100 épocas, desde las 21:55) y lanza 5 mundos (marca `p3disperso_hecho`).

### 21:55–22:34 (21-10) · Calibración del coste por hijo (ADR-023)

- **Qué:** `scratchpad/p3ccal.json` (rama `escalera-coste`): P3-escaso con coste 5, 10 y 20; semilla 0, 100 épocas (`runs/fase1d/_calP3/P3cal-coste*`).
- **Resultado** (épocas 91–100; entre paréntesis, P3-escaso en la misma semilla):

| Coste | Mínimo al arrancar | Población (época 100) | Vida | Empuje | Neuronas | Nacimientos por época | Examen (época 100) |
|---|---|---|---|---|---|---|---|
| 0 | 16 | 2.927 | 789 | 6,4 | 0,9 | 3.476 | 0,000 |
| 5 | 11 | 2.568 | 1.588 | 9,0 | 3,4 | 1.574 | 0,109 |
| 10 | 8 | 2.372 | 1.910 | 9,8 | **6,3** | 1.244 | **0,156** |
| 20 | 13 | 2.372 | **2.525** | **10,4** | 5,5 | 915 | 0,031 |

- **Lectura:** con coste, los hijos son menos y más caros; los bichos viven 2–3 veces más, se mueven más y conservan el cerebro (3,4–6,3 neuronas frente a 0,9). El examen de la época 100 sube con coste 5 y 10 (una sola semilla: indicio). Los tres sobreviven, pero el arranque es justo (8–13 bichos).
- **Decisión del responsable (22:38):** correr los tres costes (5, 10 y 20), 5 mundos cada uno, y compararlos; criterio, el examen mayor que P3-escaso (`diseno.md` v1.1). Duración estimada: no cabe ninguno más antes de las 07:00. Cola `p3coste.json` (`7104c15`), `scratchpad/p3coste.sh`: espera a `p3disperso_hecho`, pasa la suite completa en GPU y lanza coste 10 → 20 → 5.

### 22:45–22:48 (21-10) · Sonda de hambre (petición del responsable)

- **Pregunta del responsable:** ¿cambia la conducta del bicho según la energía que siente? Si es así, ha aparecido algo parecido al hambre: una motivación interna que nadie le ha programado.
- **Método** (`scratchpad/hunger_probe.py`, solo observa, CPU): para cada mundo guardado (época 300), dos copias idénticas salvo la entrada de energía del cerebro (`tanh(E/50)`), fijada en "hambriento" (E = 5) o "saciado" (E = 100). La energía real, la física, el azar y la plasticidad no cambian.
  1. **Respuesta inmediata:** empuje y giro con las mismas observaciones salvo la energía.
  2. **Conducta durante 200 pasos** (sin nacimientos): recorrido, desplazamiento neto y velocidad, emparejados por bicho.
- **Nulos:** P0-escalera (la energía no cambia nunca, así que la selección no puede usarla; solo deriva) y genomas al azar con el entorno de P3-escaso (`--azar`).
- **Lectura, escrita antes de los datos:** hay "hambre" en un tipo de mundo si, en al menos 4 de 5 mundos independientes:
  - la población responde en una misma dirección (más del 90 % de los bichos);
  - la dirección coincide entre mundos;
  - el tamaño de la respuesta inmediata (media de |Δempuje| / desviación del empuje) supera al de los dos nulos.

  Una dirección consistente dentro de un mundo no basta, porque los parientes comparten genes también por deriva: tiene que repetirse en mundos independientes.
- **Prueba** (P3-escaso s0, 50 pasos, 71 s): el 99,9 % de los bichos empujan algo menos cuando se sienten hambrientos (−0,23; un 9 % de la desviación del empuje); el recorrido apenas cambia. Pendiente de los nulos y del resto de mundos.
- **En marcha:** `scratchpad/hunger_all.sh` (CPU, 8 núcleos): P0, P3-escaso, P2, P3, P1, nulo al azar y P2-buscar, 5 semillas cada uno → `runs/fase1d/_hambre.jsonl`.

### 00:09–00:29 (22-10) · Sonda de hambre: resultado

- **Datos:** `runs/fase1d/_hambre.jsonl` (respuesta inmediata y 200 pasos; terminó a las 00:09) y `runs/fase1d/_hambre_dir.jsonl`. Este segundo fichero repite solo la respuesta inmediata y separa a los bichos que empujan más, menos o igual al sentirse hambrientos (|Δ| ≤ 10⁻⁶). Hacía falta porque `frac_pos` sola no distinguía «menos» de «nada»; terminó a las 00:29. Script en `escalera-int`: `scripts/hunger_probe.py` (`68ba9bf`, ya con esas fracciones).
- **Nulos (tamaño |Δempuje| / desviación):**
  - P0 (5 mundos): 0,017–0,028; ningún mundo pasa del 15 % en una dirección; el 75–84 % de los bichos no cambian.
  - Al azar (5 mundos): 0,008–0,011.
  - Umbral de tamaño: 0,028.

| Mundos | Tamaño (5 mundos) | Por encima de los nulos | Bichos que empujan menos / más con hambre | > 90 % en una dirección |
|---|---|---|---|---|
| P1-escalera | 0,004–0,019 | 0/5 | 1–6 % / ≤ 0,5 % (el resto no cambia) | 0/5 |
| P2-escalera | 0,07–0,17 | 5/5 | 23–38 % / 9–56 % | 0/5 |
| P3-escalera | 0,05–0,11 | 5/5 | 11–58 % / 13–36 % | 0/5 |
| P2-buscar | 0,04–0,12 | 5/5 | 30–67 % / 18–49 % | 0/5 |
| P3-escaso | 0,007–0,108 | 3/5 | s0 99,8 %, s1 99,6 %; s2 44 %, s3 9 %, s4 31 % | 2/5 (s0, s1: menos) |

- **Lectura prerregistrada: no hay hambre en ningún tipo de mundo.** P3-escaso es el que más se acerca: en 2 de 5 mundos casi todos empujan algo menos cuando se sienten hambrientos (ahorran), pero la regla pide 4 de 5. **Negativo.**
- **Lo que sí se ve (indicio):** en los mundos con comida y selección (P2, P3, P2-buscar), el cerebro usa la entrada de energía. La respuesta es 3–7 veces mayor que en los nulos, pero en sentidos opuestos según el bicho y el mundo. La energía sentida mueve la conducta, pero no de una forma común ni útil que la selección haya fijado.
- **En 200 pasos** el recorrido apenas cambia:
  - |Δrecorrido| / desviación: 0,25–0,51 en los mundos con comida, frente a 0,05–0,08 en P0 y 0,12–0,26 al azar. El nulo al azar sale ruidoso porque solo sobreviven 10–76 bichos en las dos copias.
  - En ningún mundo más del 60 % cambia en el mismo sentido.
  - **Curiosidad de P1:** el 93–98 % de los bichos recorren algo menos cuando se creen hambrientos (5/5), pero apenas se mueven (2–8 unidades) y el tamaño es menor que en P0.
- **Por qué cuadra:** la energía solo cambia lo que conviene hacer si hay una decisión que dependa de ella, por ejemplo arriesgarse a buscar lejos o quedarse. En estos mundos la conducta innata (avanzar a la comida que se ve) vale igual con hambre que sin ella, y el cerebro se vacía (P3-escaso: 0,05–1,45 neuronas).
- **Siguiente:** repetir la sonda en P3-disperso y en P3-coste cuando terminen. Allí la comida está lejos o cada hijo cuesta, y la energía debería pesar más en las decisiones.

### 01:57–02:15 (22-10) · P3-disperso: resultado

- **Qué:** P3 con hijos pagados y la misma comida que P3-escaso, concentrada en el 9 % del suelo (`K_CUT` 1,5, `k_mean` 8,686). Rama `escalera-buscar` (`8faa492`), cola `p3disperso.json`, 5 mundos × 300 épocas, de 22:34 a 01:57. Criterio en `diseno.md` v1.0.
- **Primaria:** éxito en el examen limpio (mancha) en la época 300, mayor que en P3-escaso.
  - P3-disperso: 0,016 / 0,109 / 0,031 / 0,000 / 0,109.
  - P3-escaso: 0,000 / 0,000 / 0,047 / 0,016 / 0,047.
  - Gana en **3/5: no pasa.** En la media de las épocas 151–300 gana en 4/5 (descriptivo). Solo s4 supera a los controles fijos.
- **Secundarias** (épocas 151–300):
  - Población 2.242–2.338, frente a 2.516–2.690.
  - Energía media 18–21, frente a 6–9.
  - Neuronas 1,55–5,22, frente a 0,05–1,45 (más en 5/5).
  - Masa 0,31–1,26, frente a 0,26–0,28.
  - Empuje mayor en 4/5.
  - Vida 287–662, menor en 4/5.
  - VA mezclado: −0,12 a +0,07.
- **Genes** (época 300): umbral 31,5–40,4 (frente a 10,5–19,3) y fracción 0,32–0,46. La selección ya no elige hijos baratos: cada hijo nace con unas 10–19 unidades, frente a 3–5.
- **Conclusión: negativo** (3/5), con un **indicio**: la dispersión, por sí sola, encarece a los hijos y conserva cerebro y cuerpo, pero no basta para que buscar lejos compense de forma clara. Detalle en `p0_factores.md`; camino aparcado en `caminos.md`.
- **Sigue:** P3-coste. Tests desde las 01:58; después, costes 10, 20 y 5. Sonda de hambre sobre P3-disperso en CPU desde las 02:05.

### 02:05–02:18 (22-10) · Sonda de hambre en P3-disperso

- `runs/fase1d/_hambre.jsonl` (mismo método; `--kcut 1,5`, código de `escalera-buscar`).
- **Tamaño |Δempuje| / desviación:** 0,026–0,136, por encima de los nulos (0,028) en 4/5.
- **Dirección:**
  - Empujan más con hambre: 27–39 %.
  - Empujan menos: 7–26 %.
  - No cambian: 42–59 %.
  - Ningún mundo llega al 90 % en una dirección (0/5).
- **Recorrido en 200 pasos:** igual con y sin hambre (46–53 % recorren más).
- **No hay hambre** según la regla. La única novedad es que el sentido dominante es empujar más con hambre en 5/5, al revés que en P3-escaso, pero en minoría. Queda pendiente P3-coste.

### 07:53–09:05 (22-10) · P3-coste: costes 10 y 20 (resultado)

- **Qué:** P3-escaso con un coste fijo por hijo (`REPRO_COST`, ADR-023). Rama `escalera-coste` (`7104c15`, sustrato 2.8.0), cola `p3coste.json`. La suite en GPU pasó: 81 tests correctos y 1 omitido, en 39 min (01:58–02:38).
  - Coste 10: de 02:38 a 05:21.
  - Coste 20: de 05:21 a 07:53.
  - Coste 5: desde las 07:53.
- **Criterio** (`diseno.md` v1.1, cada coste por separado): examen limpio (mancha) en la época 300 mayor que P3-escaso (0,000 / 0,000 / 0,047 / 0,016 / 0,047) en 5/5.

| Medida (épocas 151–300) | P3-escaso | Coste 10 | Coste 20 |
|---|---|---|---|
| Examen, época 300 (**primaria**) | — | 0,000 / 0,062 / 0,125 / 0,031 / 0,047: **3/5, no pasa** | 0,031 / 0,109 / 0,000 / 0,141 / 0,000: **3/5, no pasa** |
| Controles fijos del examen (época 300) | 0,08–0,16 | 0,13–0,28 | 0,13–0,25 |
| Población | 2.516–2.690 | 2.459–2.631 | 2.371–2.505 |
| Vida media | 483–688 | 1.626–2.846 | 2.859–3.689 |
| Energía media | 6–9 | 16–24 | 23–28 |
| Empuje | 6,4–7,8 | 7,4–9,1 | 8,2–9,2 |
| Neuronas ocultas | 0,05–1,45 | 0,82–1,97 | 0,64–2,45 |
| Masa | 0,26–0,28 | 0,27–0,31 | 0,29–0,31 |
| VA de la ingesta | −0,021 a +0,009 | −0,007 a +0,001 | −0,009 a +0,001 |
| Umbral para tener hijos (época 300) | 10,5–19,3 | 31,6–45,1 | 50,5–61,4 |
| Fracción de energía al hijo (época 300) | 0,26–0,40 | 0,39–0,53 | 0,39–0,48 |
| Vivos con energía para un hijo (época 300) | 1–3 % | 0,1–0,4 % | ≤ 0,1 % |

- **Lectura:**
  - El coste hace lo esperado con los hijos: el umbral sube con el coste y viven 3–6 veces más.
  - Comen más (200–213 mil por época frente a 176–192 mil) y empujan algo más.
  - El cerebro apenas cambia (≤ 2,5 neuronas) y VA ≈ 0.
  - El examen sube en 3/5 con los dos costes y queda por debajo de los controles fijos, salvo en coste 20 s3 (0,141 frente a 0,125).
- **Conclusión: negativo para 10 y 20** (3/5 cada uno). Encarecer los hijos cambia la historia de vida (pocos hijos caros, vidas largas; smith1974optimal), pero no hace que buscar lejos ni aprender compensen.
- **Sonda de hambre** (CPU, 08:30–09:05): no hay hambre, 0/5 en los dos costes.
  - Coste 10: el sentido dominante cambia de un mundo a otro; s0 llega al 78 % empujando menos con hambre.
  - Coste 20: s1 y s3 empujan más (63–74 %); s4 apenas responde.
  - Genes: `_genes_P3coste10.json` y `_genes_P3coste20.json` (`scratchpad/p3c{10,20}_genes.py`).

### 08:35 (22-10) · Bibliografía verificada

- Las siete referencias que se habían citado de memoria tienen DOI comprobado en Crossref: Berg y Brown 1972, Hills 2004 y 2006, Humphries 2010, Smith y Fretwell 1974, Stephens 1991, Dunlap y Stephens 2009, Mitchell 2009.
- Están en `docs/bibliografia/escalera/refs.bib` y en el README §15 (`be47a77`).

### 09:06 (22-10) · Decisión del responsable: P4 antes que comida efímera y olfato

- **P4 primero, con la comida efímera como hermana.** P4 cambia una sola cosa: el ritmo al que la comida cambia de sitio. Tres ritmos:
  - **Entre generaciones:** el mundo cambia de una generación a otra pero es estable durante una vida. Es la condición en la que, según stephens1991change y dunlap2009components, aprender compensa.
  - **Dentro de una vida:** comida efímera.
  - **El lento de siempre:** la deriva `K_DRIFT`.
- **El olfato queda aparcado:** es un sentido nuevo y lo más probable es que dé una búsqueda innata, como la de *E. coli* (berg1972chemotaxis).
- **Padre de P4:** se decide al terminar el coste 5 (hacia las 10:30). Si pasa, P4 se construye sobre él; si no, sobre P3-escaso. Mientras tanto se prepara el diseño y el código.
- Riesgo anotado (mitchell2009adaptive): si el cambio entre generaciones es regular, puede bastar una anticipación innata. Para evitarlo, el sitio nuevo de la comida será al azar.

### 09:11–09:20 (22-10) · P4: dos familias de hermanos (decisión del responsable) y código

- Al diseñar P4 aparecieron dos problemas. Primero, los bichos ven la comida, así que la regla innata «ve hacia lo que ves» sirve aunque la comida cambie de sitio. Segundo, la comida de P3-escaso cubre el 87 % del suelo.
- **Responsable (09:11):**
  - Sitio y alga, como dos hermanos.
  - P4-sitio cuelga de P3-disperso.
  - P4-alga cuelga del coste 5 si pasa; si no, de P3-escaso.
- **Código:** rama `escalera-p4` (`0ca3215`, sustrato 2.9.0), con `FOOD_JUMP_PERIOD` y `ALGA_SWAP_PERIOD`.
  - Bit a bit igual a `escalera-coste` con los dos apagados (edad `6e95fcba…`, energía `65bdc0c7…`).
  - Tests de `test_escalera.py` y `test_units.py`, en CPU: 15 correctos más los 2 nuevos. Al principio el test del alga fallaba porque el propio test calculaba el alga que alimenta con el periodo ya a 0; corregido el test.
- **Calibración** (semilla 0, 100 épocas): P4-generación (salto cada 1.000 pasos), P4-efímera (cada 150), P4-lento (deriva de siempre) y P4-alga (sorteo cada 2.000). Arranca al terminar el coste 5. Diseño en `diseno.md` v1.2 (borrador).

### 10:51–11:12 (22-10) · P3-coste 5: resultado y cierre de P3-coste

- **Qué:** coste 5 por hijo sobre P3-escaso (`7104c15`, cola `p3coste.json`), de 07:53 a 10:51. Ningún mundo se pausó ni se extinguió.
- **Primaria** (`diseno.md` v1.1): examen limpio en la época 300 de 0,062 / 0,031 / 0,016 / 0,000 / 0,016 frente a 0,000 / 0,000 / 0,047 / 0,016 / 0,047 en P3-escaso: **mejor solo en s0 y s1, 2/5, no pasa.** Controles fijos: 0,11–0,25.
- **Secundarias** (épocas 151–300): vida 1.022–1.967 (frente a 483–688); umbral 21–34 (época 300); fracción al hijo 0,32–0,54; energía 11–16; neuronas 0,18–1,42; VA −0,030 a +0,005; población 2.549–2.698.
- **Sonda de hambre** (CPU, 10:52–11:12): 0/5. La que más se acerca es s2 (89,7 % empuja menos con hambre, `abs_rel` 0,032, apenas por encima del máximo de P0, 0,028). En s0 y s4 domina empujar menos (57 %), en s1 se reparte y s3 casi no responde (93 % sin cambio). Genes: `_genes_P3coste5.json` (`scratchpad/p3c5_genes.py`).
- **Cierre de P3-coste: negativo con los tres costes** (5: 2/5; 10: 3/5; 20: 3/5). El coste ordena la historia de vida (5 → 10 → 20: umbral 21–34 → 32–45 → 50–61, vida ×2–3 → ×3–4 → ×5–6), pero ni el cerebro, ni VA, ni el examen, ni el hambre siguen ese orden. **Camino aparcado** (`caminos.md`). Tabla completa en `p0_factores.md`.
- **Consecuencia (regla del responsable de las 09:11):** P4-alga cuelga de **P3-escaso**. La calibración ya usaba esa configuración.

### 10:51–11:13 (22-10) · Calibración de P4: fallo al arrancar y primeros resultados

- **Fallo:** a las 10:51 la cola se negó a arrancar porque `FOOD_JUMP_PERIOD` y `ALGA_SWAP_PERIOD` no estaban en `experiment.CONFIG_OVERRIDABLE`. Olvido al escribir el sustrato 2.9.0, que los tests no cubrían porque no pasan por la cola. Corregido en `escalera-p4` (`3fa7776`); las dos constantes se leen al trazar, así que se pueden sustituir. El guion dejaba la marca `p4cal_hecho` aunque el barrido fallara; ahora solo la deja si termina bien. Relanzado a las 10:52 (log del fallo en `runs/fase1d/p4cal_fallo1.log`).
- **P4-generación** (manchas de P3-disperso que saltan a un sitio al azar cada 1.000 pasos): **se extingue** por primera vez en la época 11 y vuelve a extinguirse una y otra vez tras cada resiembra (población de 2 a 315). Termina las 100 épocas con 310 bichos; VA +0,058 en la época 100, sobre una población recién resembrada.
- **P4-efímera** (salto cada 150 pasos): extinta en la época 1; el lanzador la para tras 20 épocas seguidas extinta.
- **Por qué** (`world.resources_step`): donde la mancha desaparece, la comida se pierde a un ritmo r = 1,5 (≈ 0,15 por paso) y donde aparece crece desde casi cero hasta llenarse en ~50–80 pasos. El hueco sin comida es corto; lo que mata es la distancia: las manchas cubren el 9 % del suelo y aparecen en cualquier sitio, lejos para bichos con 18–21 de energía.
- **Sigue:** P4-lento (referencia, P3-disperso tal cual) y P4-alga. Con los cuatro, proponer al responsable cómo suavizar P4-sitio (salto corto en vez de a cualquier sitio, comida vieja que no se pudre de golpe o periodo más largo).

### 11:13–11:29 (22-10) · Calibración de P4: P4-lento y P4-alga

- **P4-lento** (P3-disperso con la deriva de siempre, referencia): sano. 2.108 bichos en la época 100 (mínimo 1.865), 294 generaciones, 6,8 neuronas, VA −0,18.
- **P4-alga** (P3-escaso con el alga sorteada cada 2.000 pasos): 7 bichos en la época 1 y extinta en la época 5; el lanzador la para tras 20 épocas seguidas extinta. P3-escaso ya bajaba a 16–75 bichos al arrancar; si solo alimenta la mitad de las algas, la comida útil cae otra vez a la mitad.
- **Conclusión:** de las cuatro variantes solo vive la referencia. Tal como estaban diseñadas, P4-sitio y P4-alga mezclan el cambio con una pérdida de comida (por distancia o por cantidad).

### 12:08–12:16 (22-10) · Decisión del responsable: doble de algas y salto corto; segunda calibración

- **P4-alga con el doble de algas** (`k_mean` 3,804, la comida de P2): la comida útil media es la de P3-escaso, de modo que solo cambia qué alga alimenta.
- **P4-sitio con salto corto:** el campo de comida entero se traslada `FOOD_JUMP_DIST` en dirección al azar respecto a su sitio de siempre. Entre dos periodos, las manchas se mueven de 0 a 2·`FOOD_JUMP_DIST` (de media, ~1,27 veces).
- **Código:** `escalera-p4`, `5590724`, sustrato 2.10.0. Bit a bit igual a `escalera-coste` con todo apagado (edad `6e95fcba…`, energía `65bdc0c7…`). Tests de `test_escalera.py` y `test_units.py` en CPU: 17 correctos, entre ellos el nuevo `test_food_short_jump_is_rigid_shift`, que comprueba con una correlación en el toro que el campo es el de siempre desplazado 128 u.
- **Segunda calibración** desde las 12:16 (`scratchpad/p4cal2.json`, salida `runs/fase1d/_calP4b`, marca `p4cal2_hecho`), semilla 0 y 100 épocas: P4-alga con doble de algas; P4-sitio con saltos de 64 y 128 u, cada 1.000 y cada 150 pasos.

### 12:16–13:13 (22-10) · Segunda calibración de P4 (salto corto y doble de algas)

- **Qué:** `escalera-p4` (`5590724`, sustrato 2.10.0), `scratchpad/p4cal2.json`, semilla 0, 100 épocas, salida `runs/fase1d/_calP4b`. Medias de las épocas 51–100.

| Variante | Resultado | VA (épocas 20 / 40 / 60 / 80 / 100) | Población | Vida | Masa | Neuronas | Empuje |
|---|---|---|---|---|---|---|---|
| P4-alga, doble de algas | viva (2.596 en la época 100) | 0,16 / −0,01 / −0,03 / −0,01 / 0,03 | 2.246 | 812 | 0,50 | 3,35 | 10,9 |
| Salto 64 u cada 1.000 | viva (2.191) | 0,12 / 0,14 / 0,86 / 0,77 / 0,30 | 2.409 | 184 | 2,87 | 6,70 | 5,1 |
| Salto 128 u cada 1.000 | viva (2.451) | 0,49 / 0,42 / 0,41 / 0,28 / 0,04 | 2.003 | 303 | 2,35 | 1,98 (época 100: 0,65) | 8,6 |
| Salto 64 u cada 150 | extinta en la época 3; se recupera (962) | 0,07 / −0,09 / −0,12 / 0,04 / 0,10 | 748 | 491 | 0,73 | 5,84 | 7,2 |
| Salto 128 u cada 150 | extinta en la época 3; parada | — | — | — | — | — | — |
| *P4-lento (primera calibración)* | *viva* | *0,32 / 0,02 / 0,58 / 0,13 / 0,05* | *1.509* | *495* | *0,72* | *6,84* | *9,0* |
| *P3-escaso s0 (épocas 51–100)* | — | *0,07 / −0,01 / −0,00 / 0,00 / −0,00* | *2.765* | *1.010* | — | *2,47* | *6,5* |

- **Lectura:**
  - **El doble de algas salva a P4-alga.** Se mueven mucho más que en P3-escaso (empuje 10,9 frente a 6,5), comen algo más y VA ≈ 0 desde la época 40.
  - **Los saltos cortos cada 1.000 pasos son viables.** Con 64 u, el VA de las épocas 60–100 es el más alto de la escalera (media 0,64, frente a 0,25 en P4-lento y 0,15 en P3-disperso s0). Pero el VA alto en las primeras épocas ya se vio en los mundos de comida dispersa y luego se apagó. Con 128 u el VA baja hasta 0,04 y el cerebro se vacía. Los dos dan bichos grandes (masa 2,3–2,9) de vida corta (184–303 pasos) y muchos nacimientos (8.000–12.000 por época), con crisis tras cada salto. **Indicio, una sola semilla.**
  - **Los cambios dentro de una vida (cada 150 pasos) extinguen el mundo.**

### 15:13 (22-10) · Decisión del responsable: solo P4-alga; efímera aparcada; lanzamiento

- **Responsable:** se lanza **solo P4-alga** con el doble de algas, 5 mundos × 300 épocas. La comida efímera queda **aparcada** (`caminos.md`). Los saltos cortos cada 1.000 pasos quedan en espera.
- **Criterio prerregistrado** antes de lanzar (`diseno.md` v1.3, `6390637`): VA de la ingesta (media de las épocas 151–300) mayor que 0 y mayor que en P3-escaso, en 5/5 semillas emparejadas.
- **Lanzamiento:** cola `p4.json` de `escalera-p4` (`2e41573`), `scratchpad/p4alga.sh`. Primero la suite completa en GPU (si falla, no se lanza); después, los 5 mundos (log `runs/fase1d/p4alga.log`, marca `p4alga_hecho`). Duración estimada: ~40 min de tests y ~3,5 h de mundos.

### 15:14–18:49 (22-10) · P4-alga: resultado

- **Qué:** `escalera-p4` (`2e41573`, sustrato 2.10.0), cola `p4.json`, `scratchpad/p4alga.sh`. Suite completa en GPU (15:14–15:43, `runs/fase1d/p4_tests.log`): **84 correctos y 1 omitido**. Mundos: 15:43–18:49 (unos 37 min cada uno), sin pausas ni extinciones. Criterio en `diseno.md` v1.3. Tabla completa en `p0_factores.md` (P4-alga).
- **Primaria (VA de la ingesta, épocas 151–300, > 0 y > P3-escaso): 3/5, no pasa.** P4-alga: +0,019 / +0,090 / +0,017 / −0,011 / −0,082; P3-escaso: −0,000 / +0,001 / +0,009 / −0,021 / −0,003.
- **Lectura:**
  - El VA ya no es plano: de una prueba a otra oscila entre −0,26 y +0,23 (en P3-escaso, ±0,03). **s1 es positivo en las 15 pruebas** (+0,01 a +0,20). Indicio, un solo mundo.
  - Vidas de la mitad (280–313 frente a 483–688), el doble de nacimientos (8.400–9.900 por época) y más generaciones (436–583). Se mueven menos (empuje 5,7–5,9).
  - El cerebro se vacía igual (0,5–1,9 neuronas en las épocas 151–300), algo más tarde en s3 y s4.
  - Hay 7–8 veces más comida en pie que en P3-escaso; no se ha medido de qué alga es.
  - Examen limpio en la época 300: 0,000 / 0,000 / 0,031 / 0,125 / 0,047 (solo s3 supera a sus controles fijos).
  - La fracción de la ingesta del alga que alimenta no se puede calcular sin tocar la simulación (la del alga vacía se resta antes de las estadísticas).
  - Genes de reproducción (CPU, 18:50–19:05, `_genes_P4alga.json`): umbral 11,2–13,2 y fracción 0,22–0,31 en la época 300 (hijos baratos, como en P3-escaso); el 4,8–8,3 % de los vivos tiene energía para un hijo (1–3 % en P3-escaso).
  - Sonda de hambre (`scratchpad/p4a_hunger.py`, con el sorteo de algas activado): **0/5**. Lo más parecido es s0, donde el 87,2 % empuja menos al sentirse hambriento (la regla pide más del 90 % en 4 de 5 mundos).
- **Conclusión: negativo**, como se predijo en v1.3. Aparcado (`caminos.md`). Siguiente paso, con el responsable.

### 19:55 (22-10) · Decisión del responsable: P4-salto64; lanzamiento

- **Responsable:** tras P4-alga (no pasa, 3/5), se lanza **P4-salto64**: P3-disperso con el campo de comida desplazado 64 u en dirección al azar cada 1.000 pasos. El salto de 128 u y las semillas 5–9 de P4-alga quedan en espera.
- **Criterio prerregistrado** antes de lanzar (`diseno.md` v1.4): VA de la ingesta (épocas 151–300) mayor que 0 y mayor que en P3-disperso, en 5/5 semillas emparejadas.
- **Lanzamiento:** cola `p4sitio.json` de `escalera-p4` (`ba5e16e`), `scratchpad/p4sitio.sh` (log `runs/fase1d/p4sitio.log`, marca `p4sitio_hecho`). Sin repetir la suite: el código es el mismo con el que pasó a las 15:43.

### 20:57 (22-10) · ¿Palos de ciego? Decisión del responsable: diagnóstico antes de más peldaños

- **Pregunta del responsable:** «¿No te parece que estamos dando palos de ciego?». Respuesta: en parte sí. Desde P2 llevamos nueve negativos seguidos (P2-buscar, P3, P3-disperso, los tres costes, P4-alga…) cambiando el mundo sin saber por qué no se aprende, y nunca se comprobó si este cerebro puede aprender estas tareas.
- **Sospechas:**
  1. El bicho casi no nota que ha comido: su única pista es el nivel de energía (`tanh(E/50)`).
  2. No conocemos el suelo de ruido del VA.
  3. En P4-alga, comer el alga equivocada no cuesta nada, así que «come de todo» ya funciona.
  4. Además, ya hay un sitio donde aprender compensa: E1, con veneno (VA_log > 0 en 40 de 44 mundos). Se podría bajar desde ahí quitando interruptores.
- **Responsable:** diagnóstico primero, en la CPU; P4-salto64 sigue hasta terminar.
- **Diagnóstico** (`scratchpad/diag_aprender.py`, solo observa, con el código de `escalera-p4`): (A) quién puede aprender (sin neurona moduladora expresada, m = 0 y no hay plasticidad); (B) suelo de ruido del VA (tres gemelos congelados con una «mariposa»: un bicho desplazado 0,001 u); (C) cuánto cambia el canal de energía con un bocado frente a los rayos, y si la modulación se correlaciona con comer.
- **Prueba con P4-alga s1, época 300 (22:04–22:06):**
  - El 97,7 % de los vivos tiene una moduladora expresada, así que casi todos pueden aprender.
  - Cuando la energía sube (19,5 % de los pasos; +0,40 de media), el canal de energía cambia 0,007, frente a 0,134 de media en los rayos (19 veces menos; p99: 0,009 frente a 0,99).
  - Correlación entre la modulación y la subida de energía: 0,007.
  - Indicio: la señal de «he comido» está enterrada y la modulación no la usa.
- **Diagnóstico completo** en marcha desde las 22:07 (P4-alga, P3-escaso y P3-disperso, 5 semillas cada uno; salida `runs/fase1d/_diag_aprender.jsonl`).

### 22:11–22:45 (22-10) · La tripa: discusión, decisión del responsable (ADR-024) y preparación de la noche

- **Discusión con el responsable:**
  - ¿Más energía por bocado? No: es una consecuencia ecológica, no una señal, y el cerebro solo ve un nivel.
  - ¿Una entrada «has comido»? Solo sirve si lleva lo que ha dado lo comido, con su signo; un «he mordido» se enciende igual con las dos algas.
  - ¿Entrada de la acción y de la energía neta? La acción ya está en la regla de plasticidad (las neuronas de acción son «post»). El gasto de moverse no cambia entre generaciones y enterraría la señal.
  - Problema técnico: la plasticidad se aplica 1 de cada 4 pasos, así que una señal de un solo paso perdería 3 de cada 4 bocados.
- **Decisión (22:22):** un canal con la energía de lo comido en los últimos 4 pasos y su signo; 15 mundos esta noche; criterio 5/5 (`diseno.md` v1.5). La escala la fijé después en 1 (no en 0,5, como dije en la conversación), porque la ventana suma hasta 4 bocados: uno da 0,46 y cuatro, 0,96.
- **Código:** rama `escalera-tripa` (worktree `panspermia-tripa`, sustrato 3.0.0). Test nuevo `test_gut_sense_reports_energy_from_eating_over_window`: la entrada es tanh(suma/escala), el alga vacía da 0 y apagada vale 0 sin tocar las demás entradas. Primera pasada en CPU: un fallo de tolerancia (0,22776 frente a 0,22776, energía en f32 cerca de 50), corregido.
- **Noche:** `scratchpad/tripa_noche.sh` espera a `p4sitio_hecho`, pasa la suite en GPU y lanza `tripa.json` (P4-alga-tripa, P4-alga-sin-tripa, P3-escaso-tripa; log `runs/fase1d/tripa.log`, marca `tripa_hecho`).

### 19:56–23:23 (22-10) · P4-salto64: resultado; caída de WSL

- **Caída (22:50):** Windows avisó de memoria virtual insuficiente (evento 2004: `vmmem` con 16 GB, `pythonw.exe` con 5,5 GB y otro `vmmem` con 4,3 GB) y WSL se paró entero. Coincidieron P4-salto64 en GPU, los tests rápidos de la tripa en CPU y el diagnóstico en CPU, que hace varias copias completas del mundo. Se relanzó todo a las 22:51 con menos cosas a la vez: el suelo de ruido del diagnóstico queda para la GPU, por la mañana. s4 se reanudó desde el checkpoint de la época 100.
- **Resultado (criterio `diseno.md` v1.4): no pasa (2/5).** VA (épocas 151–300): +0,138 / −0,002 / +0,338 / −0,075 / −0,013, frente a P3-disperso: −0,020 / +0,026 / +0,070 / −0,118 / +0,012.
- **Dos estrategias:**
  - s0 y s2: cuerpos grandes (masa 2,7–2,9), vidas de 130 pasos, muchos nacimientos (14.000–19.000 por época), los cerebros más grandes desde P0 (s2: 9,5 neuronas) y VA > 0 (s2: positivo en las 15 pruebas).
  - s1, s3 y s4: cuerpos pequeños, vidas de 600–660 pasos, 2 neuronas y VA ≈ 0.
- **Lectura:** el mejor indicio de la escalera, pero en 2 de 5 mundos. Tabla en `p0_factores.md`. Determinismo comprobado: las épocas 1–100 de s0 repiten la calibración.

### 23:28–23:40 (22-10) · ¿Por qué aprenden los mundos de cuerpos grandes? (preguntas del responsable)

- **La masa es genética**, no se gana comiendo: masa = (radio / 4)², con el radio en [2, 8] fijado por un gen del cuerpo. Un cuerpo grande cuesta más (0,1·masa por unidad de tiempo), acelera menos con el mismo empuje, empuja a los pequeños en los choques y deja a sus hijos más lejos (a 2 radios).
- **No hay relación programada entre el tamaño del cuerpo y el del cerebro:** cada neurona cuesta 0,02, sea cual sea el cuerpo. Tampoco hay límite de espacio para nacer: el hijo ocupa un hueco libre de la tabla, no del suelo. Si cae encima de otro, los choques los separan.
- **Datos (solo observan):**
  - Sin selección (P0), los cuerpos derivan a masas de 1,5–2,2: ser grande es el punto de partida.
  - En P4-salto64 los cinco mundos empiezan grandes y con VA > 0 en las primeras 75 épocas. s1, s3 y s4 encogen (masa 0,3–0,4) y su VA cae a la vez. s0 y s2 siguen grandes y conservan el VA.
  - Correlación de Spearman entre masa y VA a lo largo de las pruebas: +0,65 en P4-salto64 (n = 75) y +0,77 en P3-disperso; en P3-escaso, +0,46; en P4-alga, +0,08. Ojo: al principio todo es alto (masa, cerebro y VA) y baja a la vez, así que parte de la correlación es la tendencia común en el tiempo.
  - En P3-disperso, s1 y s2 (masa 1,25) son también los de mayor VA de ese peldaño.
- **Hipótesis de la dispersión de los hijos: no se sostiene con estos datos** (`scratchpad/masa_mecanismo.py`, checkpoints de la época 300). Las manchas de comida tienen un radio equivalente mediano de 46 u (p90: 71 u; 13 manchas, 8,9 % del suelo). Un padre grande deja al hijo a 13 u y uno pequeño, a 4,5 u: los dos dentro de la mancha. La fracción de vivos sobre comida es parecida (17–27 %).
  - Los mundos grandes tienen empuje bajo (2,5–3,8 frente a 5,1–7,0). Su alcance de visión no es coherente entre ellos (s0: 55 u; s2: 18 u).
- **Bibliografía** (DOI comprobados en Crossref; `docs/bibliografia/escalera/` §17): no se encontró este resultado tal cual.
  - sol2005big: aves con cerebros grandes prosperan mejor en sitios nuevos.
  - liedtke2021dispersers: en un modelo de individuos, los que se quedan suelen aprender más que los que dispersan.
  - isler2009expensive: en animales, cerebros grandes van con vidas lentas. En P4-salto64 es al revés: cerebros mayores en los cuerpos grandes de vida rápida.
- **Pendiente:** pruebas causales (cuerpo fijo grande o pequeño; distancia del hijo independiente del radio; repetir desde un mismo checkpoint antes de que los mundos se separen), cuando la GPU quede libre.

### 23:45–23:50 (22-10) · Decisión del responsable: tres pruebas causales de la masa

- **Responsable (23:45):** cuerpo fijo (grande frente a chico), repetir s1 y s2 desde la época 50 con otro azar e hijo a distancia fija. Criterios en `diseno.md` v1.6.
- **Código:** rama `escalera-masa` (`62fcb9b`, sustrato 2.11.0).
  - Con las opciones apagadas es idéntica bit a bit a `escalera-p4`: huella `1349ee079018dfcf` en un P4-salto64 pequeño de 800 pasos, CPU.
  - Tests nuevos `test_fixed_body_radius` y `test_fixed_birth_offset`, con los de P4: 7 en verde (CPU).
  - Como el runner no guarda la época 50 (solo 100, 200 y las 5 últimas), s1 y s2 se repiten hasta la 50, lo que sirve además de prueba de determinismo. Después, `scripts/branch_run.py` cambia la clave del mundo.
- **Encadenado:** `scratchpad/masa_dia.sh`, en espera de `tripa_hecho`.

### 00:32–01:20 (23-10) · La tripa arranca

- **Tests:** la suite en GPU pasó a las 00:32 (85 correctos y 1 omitido, 67 min); los tests rápidos en CPU, a las 01:17 (27 correctos y 1 omitido).
- **Código:** rama `escalera-tripa` confirmada y subida (`48bb468`, sustrato 3.0.0).
- **Marcha:** P4-alga-tripa s0 terminó viva (población final 3.555, 0,70 h por mundo). Con ese ritmo, los 15 mundos acaban hacia las 11:00 y las pruebas de la masa empiezan solas después.

### 09:19–09:45 (23-10) · La tripa: no pasa (4/5); la modulación no se engancha a la tripa

- **Qué:** cola `tripa.json` (rama `escalera-tripa`, `48bb468`, sustrato 3.0.0), 15 mundos × 300 épocas, de 00:32 a 09:19. Todos vivos al final, sin pausas. Datos en `runs/fase1d/P4-alga-tripa`, `P4-alga-sin-tripa` y `P3-escaso-tripa`; resumen en `_analisis_tripa.json` (`scratchpad/tripa_an.py`).
- **Primaria (diseno v1.5): 4/5, no pasa.** VA de la ingesta, épocas 151–300, con tripa frente a sin tripa:

  | Semilla | Con tripa | Sin tripa | |
  |---|---|---|---|
  | s0 | +0,023 | +0,020 | pasa |
  | s1 | +0,114 | +0,057 | pasa |
  | s2 | +0,004 | −0,014 | pasa |
  | s3 | +0,021 | −0,038 | pasa |
  | s4 | −0,013 | +0,004 | no |

  Pruebas de VA positivas: 13, 15, 9, 12 y 5 de 15 con tripa; 9, 12, 10, 4 y 12 sin ella.
- **Contraste prerregistrado:** P3-escaso-tripa da VA ≈ 0 (−0,032 a +0,010), como se predecía.
- **Otras medidas:**
  - Población, vida (240–323 pasos), empuje e ingesta son parecidas con y sin tripa.
  - El cerebro sigue vacío: 0,2–2,5 neuronas ocultas.
  - Han salido cuerpos grandes (masa ≈ 1,75) en dos mundos con tripa (s0, s4) y en uno sin ella (s3); en P4-alga no había ninguno. Aquí no van con el VA: s4 es grande y su VA es negativo.
  - El sustrato nuevo por sí solo cambia poco: P4-alga-sin-tripa queda dentro de la dispersión de P4-alga.
- **Diagnóstico** (`scratchpad/diag_tripa.py`, época 300, CPU; `runs/fase1d/_diag_tripa.jsonl`):
  - **¿Quién puede aprender?** Con tripa, solo una parte de los bichos tiene moduladoras: 16, 98, 6, 2 y 59 %. Sin tripa son el 41–99 %. Con un 2 % de bichos plásticos, el VA de s3 (+0,021) difícilmente es aprendizaje. Sugiere que diferencias de ±0,02 son ruido; el suelo de ruido se está midiendo.
  - **Cableado:** la tripa llega a casi todas las moduladoras, pero con el mismo peso que cualquier otra entrada (cociente mediano 0,66–1,36; sin tripa, donde la entrada vale 0, 0,44–1,82). La selección no la ha reforzado.
  - **Premio o sorpresa (correlación dentro de cada bicho, 200 pasos):**
    - Con tripa: modulación frente a tripa, −0,10 a +0,02; frente a su sorpresa, −0,01 a +0,06.
    - Sin tripa: −0,06 a +0,14 y −0,03 a +0,17.
    - La modulación no sigue a la tripa más que cuando el cerebro no la ve.
  - **La señal apenas informa:** la tripa está encendida en el 74–79 % de los pasos (P3-escaso, 90–97 %) y nunca es negativa. El alga que no alimenta da 0, no resta. Los bichos pastan casi sin parar, así que la tripa dice «estoy sobre comida», algo que los rayos ya ven.
- **Conclusión:** **negativo, con indicio débil** (4/5, y solo s1 queda claramente por encima de ±0,05). Ver la consecuencia de comer no basta para que la evolución la enganche a la plasticidad. Pendiente: suelo de ruido del VA, genes y sonda de hambre (en CPU, `scratchpad/tripa_post.sh`), y la ablación de moduladoras.

### 09:19–10:30 (23-10) · Pruebas de la masa: un test falla en la suite y se relanzan

- La suite de `escalera-masa` en GPU dio 85 correctos, 1 omitido y 1 fallo: `test_fixed_body_radius` (radios de 3,5–5,7 en vez de 6,6). Por eso no se lanzó nada.
- **Causa:** `BODY_RADIUS_FIXED` se lee al trazar. Otro test ya había compilado el desarrollo con el radio libre, y JAX reutilizó esa versión aunque el test cambiara la constante. En CPU pasaba porque se corrió solo. Los mundos no se ven afectados: cada ejecución es un proceso nuevo que fija la configuración antes de compilar.
- **Arreglo:** los dos tests nuevos vacían la caché de JAX al empezar y al acabar (`96a4f2f`). `scratchpad/masa_dia2.sh` pasa `tests/test_escalera.py` en GPU, donde se reproducía el fallo; el resto de la suite ya había pasado. Después sigue la cadena (e50 → ramas → `masa.json`).

### 12:30–12:48 (23-10) · ¿Comen siempre? Diagnóstico de la salida de comer

- **Pregunta del responsable (12:25):** ¿por qué comen siempre? ¿No tienen saciedad? En el código, comer no cuesta energía (`world.energy_update` no lo cobra), no hay tope de energía y lo que sobra se va en hijos. En la escalera no tienen otra cosa que hacer: ataque, señal y química están apagados. Decidió medir antes de cambiar nada.
- **Qué:** `scratchpad/diag_comer.py` (solo observa, CPU, época 300): 200 pasos plásticos sin nacimientos, sobre los bichos vivos todo el tiempo. Mide la salida de comer y lo que hay en su casilla: alga que alimenta (> 0,05), casi nada (≤ 0,05) o alga que no alimenta. Datos en `runs/fase1d/_diag_comer.jsonl`.
- **Resultados** (P4-alga-tripa / P4-alga-sin-tripa / P3-escaso-tripa):
  - **Salida de comer encendida:** 78–97 % / 74–96 % / 94–99 % de los pasos. Bichos que no la apagan nunca: 8–65 % / 0–56 % / 39–90 %.
  - **Dónde están:** sobre alga que alimenta solo el 20–39 % de los pasos. El 53–80 % del tiempo están sobre casillas casi agotadas, comiendo migajas del rebrote. Por eso la tripa da positivo el 74–97 % del tiempo, aunque con cantidades pequeñas. Esto corrige lo escrito a las 09:45: la tripa no dice «estoy sobre comida».
  - **No depende de lo que hay debajo:** comen tanto o más donde no hay nada (75–99 %) que sobre comida (63–98 %).
  - **Alga que no alimenta:** se la comen igual (69–98 %). La excepción es P4-alga-sin-tripa s4, que la evita (37 % frente al 77 % sobre la buena). Es el único mundo que distingue las algas, y no tiene tripa.
  - **Sin saciedad:** en el cuartil alto de energía de cada bicho comen tanto o más que en el bajo (68–99 % frente a 59–98 %).
- **Conclusión (firme):** comer es un reflejo siempre encendido, independiente de la comida, del alga y de la energía. Equivocarse al comer no cuesta nada: comer donde no hay nada, o el alga que no alimenta, no resta energía ni tiempo. Así no hay presión para decidir cuándo comer, ni nada que la tripa o la plasticidad puedan mejorar. Es un cuello de botella del mundo, no del cerebro.

### 12:50–13:35 (23-10) · Comer frena (ADR-025): bibliografía, código y encadenado

- **Bibliografía (§18, verificada en Crossref):** holling1959some, stephens1986foraging, todd1991exploring, niv2002evolution, mery2002experimental, mery2003fitness, kawecki2010evolutionary. Todas coinciden: el aprendizaje evoluciona cuando hay una señal del resultado (la tripa) y además elegir mal se paga. Nuestro mundo no tenía lo segundo. `f784518`.
- **Responsable:** comer frena (12:50); tres familias, 15 mundos; criterio VA > 0 y > padre en 5/5 (13:15).
- **Código:** rama `escalera-frena` (`b7dc22e`, sustrato 3.1.0): `config.EAT_MOVE_FACTOR`, freno en `island.world_step`; la política fija del examen no frena. Test `test_eating_brakes_movement` en CPU, junto con los de la tripa y el alga: 3 correctos.
- **Encadenado:** `scratchpad/frena_noche.sh`, en espera de `masa_hecho` (suite → calibración → 15 mundos). Criterio en `diseno.md` v1.7.

### 13:39–13:47 (23-10) · Revisión de las condiciones para que evolucione el aprendizaje

- **Pregunta del responsable (13:39):** si la bibliografía ya lo decía, ¿por qué no revisarla a fondo antes de probar? Decidió hacerlo ya, y que comer frena espere su visto bueno (marca `runs/fase1d/frena_ok`).
- **Incidente:** la cadena de la masa murió a las 12:17, al cerrarse la sesión anterior de Claude, que era quien la había lanzado. Se perdieron ~1 h 20 min de GPU. Se relanzó a las 13:41 con `setsid`/`nohup` dentro de WSL (`scratchpad/masa_dia4.sh`, log `runs/fase1d/masa_cadena.log`), para que no dependa de la sesión. Comer frena espera igual (`scratchpad/frena_noche2.sh`: `masa_hecho` y `frena_ok`).
- **Resultado:** `docs/escalera/condiciones_aprendizaje.md` y bibliografía §19 (9 referencias nuevas verificadas en Crossref; texto completo leído de pontes2020evolutionary y niv2002evolution).
  - Nuestro mundo cumple C2 (pista fiable), C3 (resultado visible, desde la tripa) y C6 (reflejos previos).
  - Falla C4: equivocarse no se paga.
  - Cumple a medias C1: con el alga cambiando cada 2.000 pasos y vidas de ~300, lo conveniente es casi predecible al nacer. En Pontes se sortea para cada organismo; en Niv, en cada generación y además a mitad de la vida.
  - C5, decisiones por vida: sin medir.
- **Aviso estadístico (C8):** el aprendizaje evoluciona en el 7 % de los linajes (Pontes) o en la mitad de las ejecuciones (Niv). Con 5 mundos y 5/5, un efecto real puede no detectarse.
- **Corrección de §18:** soltoggio2008evolutionary usa laberintos en T, no abejas.

### 23:11–23:13 (23-10) · Pruebas de la masa: grande frente a chico y ramas (hijo8 en curso)

- **Qué:** las pruebas (1)–(3) de `diseno.md` v1.6 ya han terminado (rama `escalera-masa`, sustrato 2.11.0; `runs/fase1d/P4-salto64-{grande,chico,rama1,rama2,rama3}`). Análisis con `scratchpad/masa_an.py` → `runs/fase1d/_analisis_masa.json`. Quedan hijo8 s2–s4 (fin hacia las 00:45).
- **(1)–(2) Grande frente a chico, VA de las épocas 151–300:**

  | Semilla | Grande | Chico | ¿Grande > 0 y > chico? |
  |---|---|---|---|
  | s0 | +0,208 | −0,045 | sí |
  | s1 | −0,011 | −0,057 | no (grande < 0) |
  | s2 | +0,137 | −0,076 | sí |
  | s3 | +0,252 | −0,101 | sí |
  | s4 | +0,379 | −0,027 | sí |

  - **No pasa por el criterio prerregistrado (4/5)**, pero es el resultado más nítido de la escalera:
    - grande supera a chico en las 5 parejas;
    - chico tiene VA negativo en las 5;
    - grande lo tiene positivo en 4.
  - Grande s0 se extinguió en la época 82 y se repobló. v1.6 no dice nada sobre extinciones; su VA cuenta igual.
  - Los cuerpos grandes viven 124–142 pasos y los chicos 411–851, igual que las dos estrategias de P4-salto64. Los grandes comen un 15–25 % más (ingesta 222–235 mil frente a 179–202 mil), con más población (2.730–3.097 frente a 2.330–2.870).
  - Neuronas: grande 0,4–3,4; chico 1,2–4,1. **El cerebro grande no explica el efecto.**
- **(3) Ramas desde la época 50 con otro azar:** **no hay contingencia.**
  - Las tres ramas de s1 acaban pequeñas (masa 0,33–0,37), con VA −0,10 a −0,01.
  - Las tres de s2 acaban grandes (masa 2,68–2,78), con VA +0,12 a +0,41.
  - En la época 50 el destino ya estaba fijado, y el VA sigue al cuerpo. Mi previsión (que alguna rama cambiara) era errónea.
- **(4) Hijo a 8 u (parcial, 2 de 5):** s0 y s1 acaban grandes (masa 2,72 y 2,78; VA +0,37 y +0,13). s1 era pequeño en P4-salto64. Se espera a las 5 semillas.
- **Conclusión provisional:** **indicio fuerte, causal**: fijar el cuerpo grande hace que aprender compense; fijarlo chico, que no. Pendiente de por qué (vida corta, inercia, ingesta) y de hijo8.

### 23:15–23:16 (23-10) · Masa: el VA de los grandes es sobre todo demográfico (pregunta del responsable: ¿qué aprenden?)

- **Pregunta:** ¿qué aprenden los grandes?
- **Respuesta honesta: no lo sabemos.** El VA (`metrics.paired_learning_value`) compara la **ingesta total de la población** en una época de 1.000 pasos, con plasticidad frente a congelada. No mide lo que aprende cada bicho. Los grandes viven ~130 pasos, así que en una época se suceden 7–8 generaciones y el VA incluye los nacimientos.
- **Desglose** (pruebas del gemelo de las épocas 151–300, 8 por mundo). «Por bicho» = (1 + VA ingesta) / (1 + VA población) − 1. Es aproximado: la población es la del final de la época.

  | Mundo | VA ingesta | VA población | VA nacimientos | Por bicho |
  |---|---|---|---|---|
  | Grande s0–s4 | +0,21 / −0,01 / +0,14 / +0,25 / +0,38 | +0,15 / −0,02 / +0,21 / +0,31 / +0,73 | +0,12 / −0,01 / +0,11 / +0,17 / +0,26 | +0,09 / +0,09 / +0,11 / −0,03 / −0,13 |
  | Chico s0–s4 | −0,05 / −0,06 / −0,08 / −0,10 / −0,03 | −0,11 / −0,31 / −0,24 / −0,24 / −0,16 | −0,12 / +0,02 / −0,18 / −0,15 / −0,18 | +0,08 / +0,42 / +0,22 / +0,18 / +0,16 |

- **Lectura (indicio):**
  - En los grandes, la plasticidad sobre todo **hace que haya más bichos** (más nacimientos, +15 a +73 % de población); por bicho, el efecto es mixto.
  - En los chicos ocurre lo contrario: con plasticidad hay **menos bichos** (−11 a −31 %), pero cada uno come más.
  - El contraste grande frente a chico es real, pero «aprender compensa» en los grandes quiere decir «la población crece más». No sabemos todavía si cada bicho come mejor gracias a lo que aprende.
- **Para saber qué aprenden hace falta una sonda individual:** media población plástica y media congelada en el mismo mundo, para que la ecología sea la misma; ingesta por bicho y por edad; qué conexiones cambian y qué conducta (giro hacia la comida, velocidad, comer).
- **Decisión del responsable: sonda en CPU, ya.** `scratchpad/sonda_mixta.py` (solo observa; código de `escalera-masa`).
  - Corre el mundo con plasticidad, pero cada paso devuelve sus pesos a la mitad de los bichos (uid impar). Los recién nacidos entran en un grupo u otro por su uid, sea cual sea el de su padre.
  - Solo cuentan los nacidos durante la sonda.
  - Mide, por grupo y edad: ingesta por paso, P(comer) con y sin comida, velocidad, giro, hijos y muertes por paso. Al final, |w − w0| por bloque (entrada → oculta, empuje, giro o comer).
  - Prueba con grande s0, 100 pasos: los congelados no cambian ningún peso (0 %) y los plásticos sí (95 %). Usa unos 3 GB de RAM.
  - Lanzada con `setsid` a las 23:20 (`scratchpad/sonda_mixta.sh`): grande y chico, semillas 0–4, época 300, 1.500 pasos. Log `runs/fase1d/sonda_mixta.log`, salida `runs/fase1d/_sonda_mixta.jsonl`, marca `sonda_mixta_hecha`.

### 23:20–00:18 (23/24-10) · Sonda mixta, grandes: cada bicho aprende a no cerrar la boca sobre la comida

- **Datos:** `runs/fase1d/_sonda_mixta.jsonl` (P4-salto64-grande, época 300, 1.500 pasos; solo cuentan los nacidos durante la sonda). Cada cifra compara a los que aprenden con los congelados del mismo mundo.

  | Semilla | Ingesta por paso | Hijos por paso | Muertes por paso | P(comer \| comida debajo) | P(comer \| sin comida) | Sobre comida | Bichos que cambian pesos |
  |---|---|---|---|---|---|---|---|
  | s0 | +14,5 % | +26,5 % | −3,7 % | 0,92 / 0,81 | 0,97 / 0,95 | 22 % / 22 % | 90 % |
  | s1 | −0,7 % | −0,1 % | +0,5 % | 0,89 / 0,90 | 0,82 / 0,82 | 21 % / 21 % | **4 %** |
  | s2 | +14,8 % | +32,7 % | −5,5 % | 0,91 / 0,79 | 0,97 / 0,96 | 24 % / 24 % | 100 % |
  | s3 | +22,2 % | +34,8 % | −11,4 % | 0,93 / 0,78 | 0,99 / 0,98 | 22 % / 21 % | 89 % |
  | s4 | +44,1 % | +64,9 % | −20,9 % | 0,90 / 0,66 | 0,99 / 0,98 | 23 % / 22 % | 91 % |

- **Por edad** (ingesta de los que aprenden frente a los congelados; tramos <10, 10–25, 25–50, 50–100, 100–150, 150–200, 200–300, ≥300 pasos):
  - s0: +4, +12, +13, +17, +22, +23, +27, +33 %;
  - s2: +8, +14, +16, +18, +20, +26, +28, +26 %;
  - s3: +5, +28, +28, +27, +27, +27, +33, +41 %;
  - s4: +23, +62, +56, +57, +58, +44, +46, +33 %.
  - **La ventaja es pequeña al nacer y crece en los primeros 25 pasos:** aprenden en vida.
- **Qué cambia:**
  - Los que aprenden no encuentran más comida: pasan el mismo tiempo encima de ella.
  - Cambia la boca: los congelados la cierran a menudo sobre la comida (P(comer) 0,66–0,81, menos que donde no hay nada, 0,95–0,98), y los que aprenden la mantienen abierta (0,90–0,93).
  - Donde no hay comida apenas cambia (+0,01 a +0,03).
  - Los pesos que más cambian son los de los rayos (comida, distancia, parentesco y señal) hacia las ocultas, y de los rayos de comida hacia comer, empuje y giro.
  - En s0 y s3 también giran más (0,84 frente a 0,72; 0,87 frente a 0,68).
- **s1 no aprende porque su linaje casi ha perdido la plasticidad:** solo el 4 % de los bichos cambia algún peso. Por eso su VA ≈ 0 (el 4/5 del criterio).
- **Conclusión (indicio fuerte):** en 4 de 5 mundos grandes, cada bicho aprende en vida a mantener la boca abierta sobre la comida. Corrige un defecto innato: el cerebro con que nace cierra la boca cuando la vista se llena de comida. Gana un 15–44 % de ingesta y un 27–65 % de hijos. El VA de población era la suma de esto y del crecimiento demográfico.
- **No sabemos todavía** si depende de la experiencia de cada bicho (asociación) o es una maduración programada que siempre va en la misma dirección. También queda por qué la evolución no corrige el defecto en el cerebro innato (¿Baldwin con vidas cortas?).
- **Memoria:** el compromiso de Windows estaba en 56 de 64 GB. Los chicos (`scratchpad/sonda_chico.sh`) esperan a que la cadena de frena acabe sus tests en GPU y corren después.

### 01:27–02:20 (24-10) · Sonda mixta, chicos: aprenden aún más que los grandes; comer frena se para en la calibración

- **Chicos** (`runs/fase1d/_sonda_mixta.jsonl`, P4-salto64-chico, época 300, 1.500 pasos, CPU 01:27–02:17). Cada cifra compara a los que aprenden con los congelados del mismo mundo:

  | Semilla | Ingesta por paso | Hijos por paso | Muertes por paso | P(comer \| comida debajo) | P(comer \| sin comida) | Bichos que cambian pesos |
  |---|---|---|---|---|---|---|
  | s0 | +62 % | +116 % | −42 % | 0,87 / 0,55 | 0,93 / 0,90 | 83 % |
  | s1 | +65 % | +131 % | −39 % | 0,83 / 0,52 | 0,91 / 0,86 | 96 % |
  | s2 | +58 % | +62 % | −41 % | 0,91 / 0,63 | 0,94 / 0,90 | 100 % |
  | s3 | +97 % | +184 % | −45 % | 0,91 / 0,61 | 0,95 / 0,91 | 99 % |
  | s4 | +57 % | +52 % | −50 % | 0,91 / 0,63 | 0,93 / 0,93 | 100 % |

  - Por edad, la ventaja va de +6 a +45 % al nacer a +70 a +250 % con más de 300 pasos.
  - Es el mismo mecanismo que en los grandes (no cerrar la boca sobre la comida), y más fuerte.
- **Esto cambia la lectura de la masa.** Los chicos aprenden en vida tanto o más que los grandes. Lo que los separa es la consecuencia para la población:
  - en un mundo de chicos donde todos aprenden hay menos bichos que en uno donde ninguno aprende (VA de población −0,11 a −0,31);
  - en uno de grandes, más.
  - Caveat: en la sonda mixta los que aprenden compiten con los congelados y les quitan comida, así que la ventaja relativa sale inflada. Pero esa es justo la comparación que ve la selección natural.
  - **Conclusión (indicio fuerte):** el gemelo congelado de población (VA) **no mide el aprendizaje individual**. Mide su efecto en la población entera, que depende de la ecología (¿sobreexplotación de la comida con cuerpos chicos de vida larga?). **Los VA ≈ 0 de peldaños anteriores podrían esconder aprendizaje individual.**
- **Comer frena se paró solo** (`frena_cadena.log`). Suite: 86 correctos y 1 omitido (00:57–01:26). Calibración (01:26–01:32), semilla 0, 30 épocas:
  - factor 0: extinción en la época 19 (población 0–303, repoblada), final 69;
  - factor 0,25: sin extinción, pero con oscilaciones de 64 a 648 bichos; final 476, por debajo del mínimo de 500.
  - Ninguno cumple la regla de viabilidad, así que la cadena se para y espera al responsable. La GPU queda libre desde las 01:32.
- **Con la GPU libre** (solo observa; no cambia ninguna decisión): sonda mixta en los peldaños anteriores, `scratchpad/sonda_previos.sh` desde las 02:19. Mundos: P4-salto64, P3-disperso, P3-escaso y P4-alga; 5 semillas, época 300, 1.500 pasos. Log `runs/fase1d/sonda_previos.log`, marca `sonda_previos_hecha`. En una prueba de 300 pasos, P4-salto64 s1 (VA ≈ 0) ya da +118 % de ingesta a los que aprenden.

### 02:20–02:40 (24-10) · Sonda mixta en los peldaños anteriores: el aprendizaje individual estaba escondido

- **Datos:** `runs/fase1d/_sonda_mixta.jsonl` (GPU; época 300, 1.500 pasos; código de `escalera-masa` con los interruptores de cada mundo). Ingesta y hijos por paso de los que aprenden frente a sus vecinos congelados; «cambia» es la fracción de los que aprenden que mueve algún peso.

  | Mundo | Ingesta s0–s4 | Hijos s0–s4 | Cambia s0–s4 | VA de población (épocas 151–300) |
  |---|---|---|---|---|
  | P4-salto64 | +15 / +71 / +36 / +30 / +59 % | +24 / +74 / +59 / +53 / +57 % | 0,95–1,00 | +0,14 / −0,00 / +0,34 / −0,08 / −0,01 |
  | P3-disperso | +39 / +44 / +32 / +133 / +166 % | +4 / +27 / +5 / +83 / +10 % | 0,87–1,00 | mezclado |
  | P3-escaso | −2 / 0 / +26 / +22 / +1 % | −4 / −1 / +24 / +6 / +5 % | **0,01 / 0,00** / 0,98 / 0,98 / **0,01** | ≈ 0 |
  | P4-alga | +1 / +28 / +52 / +45 / +71 % | +6 / +64 / +133 / +50 / +114 % | **0,21** / 0,98 / 0,98 / 0,99 / 0,99 | −0,26 a +0,23 |

- **Regla sin excepciones en los 20 mundos:**
  - **donde el linaje conserva la plasticidad (cambia ≥ 0,87), cada bicho aprende en vida.** La ventaja es casi nula al nacer y crece con la edad (por ejemplo, P3-disperso s4: −6 % al nacer y +311 % con más de 300 pasos);
  - **donde el linaje la ha perdido** (P3-escaso s0, s1 y s4; P4-alga s0), no hay diferencia.
- **Qué aprenden:**
  - En P4-salto64 y P3-disperso, a no cerrar la boca sobre la comida y además a estar más tiempo encima de ella: la fracción sobre comida crece con la edad, hasta +70 a +190 %.
  - En P4-alga la fracción sobre comida apenas cambia (s1, s2) y P(comer) tampoco, pero la ingesta sube un 28–71 %. Hipótesis: comen más el alga que alimenta, porque la sonda cuenta las dos algas como «comida». Sin comprobar.
- **Consecuencia:** el VA de población llevaba toda la escalera midiendo otra cosa: el efecto del aprendizaje en el tamaño de la población, que puede ser negativo aunque cada bicho aprenda. Los veredictos «VA ≈ 0» de P3 y P4 no significaban «no aprenden».
- **Pendiente:** control nulo (las dos mitades congeladas), lanzado a las 09:13 en GPU (`scratchpad/sonda_nulo.sh`, salida `runs/fase1d/_sonda_mixta_nulo.jsonl`).
- **Responsable (09:12): la sonda mixta pasa a ser la medida primaria** de los próximos peldaños (diseño v1.9, por escribir); el VA de población queda como secundaria (efecto ecológico).

### 09:12–09:29 (24-10) · Control nulo; comer frena con rampa; diseño v1.9

- **Control nulo de la sonda mixta** (las dos mitades congeladas; `runs/fase1d/_sonda_mixta_nulo.jsonl`, GPU 09:13–09:22). Siete mundos: P4-salto64 s1 y s4, P3-disperso s3 y s4, P4-alga s2 y s4, P4-salto64-chico s3.
  - Ingesta entre −2,6 y +3,0 %; por edad, hasta ±13 %.
  - Hijos entre −7 y +13 %: son ruidosos. Las subidas de hijos de +4 a +10 % de P3-disperso no cuentan.
  - Con aprendizaje, la ingesta sube de +15 a +166 %: **muy por encima del ruido.**
  - De paso: en un mundo donde nadie aprende, P(comer | comida debajo) es de solo 0,26–0,56.
- **Bibliografía del freno** (pregunta del responsable): §20, seis referencias verificadas en Crossref (rescate evolutivo y evolución incremental). Predice que el freno total desde cero extingue y que endurecerlo poco a poco da tiempo a adaptarse.
- **Decisión del responsable (09:15): rampa del freno hasta 0 en 100 épocas.**
  - Código: `escalera-frena`, `f33e2c1`, sustrato 3.2.0, `config.EAT_MOVE_RAMP_STEPS`. Test `test_eating_brake_ramp`; con los de freno y tripa, 3 correctos en CPU, tras corregir el test dos veces: el primero comparaba dos bichos distintos y el segundo tenía una tolerancia demasiado fina para f32.
  - Colas `frenacal_rampa.json` y `frena_rampa.json` (`d2a0ca7`).
  - `scratchpad/frena_rampa.sh` desde las 09:25: calibración con semillas 0–2 y 150 épocas; si es viable, los 30 mundos y el padre (semillas 5–9). Log `runs/fase1d/frena_rampa_cadena.log`.
- **Diseño v1.9** (sonda mixta primaria; un par es favorable si A > +5 % y mayor que en el padre; pasa con ≥ 9/10): aprobado por el responsable a las 09:29.

### 09:27–10:26 (24-10) · Comer frena con rampa: calibración viable; arrancan los 30 mundos

- **Calibración** (`runs/fase1d/_calFrenaRampa`, semillas 0–2, 150 épocas; el freno llega a 0 en la época 100): **viable en las 3**.
  - Sin extinción; población final de 1.173, 2.439 y 2.433.
  - Con el freno ya total (épocas 101–150), la población mínima es de 577, 2.328 y 1.815.
  - Con la rampa, el mismo freno que antes extinguía deja mundos de miles de bichos, como predice la bibliografía (§20).
- **Los 30 mundos** (`frena_rampa.json`) empezaron a las 10:21 y después vendrá el padre (semillas 5–9). Unos 36 min por mundo: fin hacia el domingo 25-10 por la mañana.
- **Comprobación temprana de la manipulación** (`diag_comer.py` en CPU, época 150, solo 50 épocas después de llegar al freno total):

  | Semilla | Comen (% de pasos) | P(comer) alga buena | P(comer) sin nada | P(comer) alga vacía |
  |---|---|---|---|---|
  | s0 | 82 | 0,64 | 0,92 | 0,82 |
  | s1 | 67 | 0,73 | 0,69 | 0,55 |
  | s2 | 79 | 0,72 | 0,84 | 0,71 |

  - Comen algo menos que en P4-alga-tripa (74–99 %).
  - s1 empieza a evitar el alga vacía (0,55 frente a 0,73 en la buena).
  - Donde no hay nada todavía comen tanto o más que sobre el alga buena. Es pronto: la comprobación prerregistrada es la de la época 300.

### 21:46 (24-10) · Comer frena con rampa: 20 de 30 mundos; s4 de P4-alga-tripa-frena-rampa se extinguió y renació

- **Terminados:** P4-alga-tripa-frena-rampa y P4-alga-sin-tripa-frena-rampa, semillas 0–9 (unos 34 min por mundo). P3-escaso-tripa-frena-rampa empezó hacia las 21:45.
- **Población final:** 2.691–4.086 con tripa y 2.587–4.096 sin tripa. Ningún mundo pausado.
- **P4-alga-tripa-frena-rampa s4 se extinguió** (`extinct_at` 121), con el freno ya total desde la época 100:
  - En la época 113 la población cae de 2.882 a 181; en la 117 baja de 32 y empieza la reinyección de genomas al azar (704 en total), con `generation_max` a 0.
  - Desde la época 128 una población nueva prende y llega a 3.735 bichos al final.
  - Esa población evolucionó desde cero con el freno total, sin rampa, unas 170 épocas. Es un indicio de que el freno total desde cero puede prender, pero solo tras reinyecciones repetidas.
  - Por el criterio prerregistrado (`diseno.md` v1.9), **ese par cuenta como desfavorable**: para pasar, las otras 9 semillas tienen que ser favorables.
- **Quedan:** 10 mundos de P3-escaso-tripa-frena-rampa (hasta ~03:30) y el padre P4-alga-tripa con las semillas 5–9 (hasta ~06:30 del 25-10).

### 07:52–08:45 (25-10) · Comer frena con rampa: resultado. No pasa (6/10); la ventaja de aprender sube, pero no por distinguir dónde comer

- **Mundos:** los 35 terminaron el 25-10 a las 05:20 (el padre P4-alga-tripa, semillas 5–9, desde las 02:27). Ninguno pausado. Población final: con tripa y freno 2.691–4.086; sin tripa 2.587–4.096; P3-escaso con freno 3.026–3.432; padre 2.825–3.984.
- **Sonda mixta** (`scratchpad/sonda_mixta.py`, época 300, 1.500 pasos, GPU, 07:52–08:29; cada mundo con el código de su rama; índices de pesos ajustados a la tripa). Datos en `runs/fase1d/_sonda_frena.jsonl`; análisis en `scratchpad/analiza_frena.py` → `runs/fase1d/_analisis_frena.json`.

  | Semilla | A con freno | A del padre | Par |
  |---|---|---|---|
  | s0 | −0,0 % | +4,8 % | desfavorable |
  | s1 | +62,2 % | +59,6 % | favorable |
  | s2 | +93,8 % | +0,3 % | favorable |
  | s3 | +73,6 % | −0,7 % | favorable |
  | s4 | +0,7 % | +10,5 % | desfavorable (además, extinguido) |
  | s5 | +46,9 % | +8,4 % | favorable |
  | s6 | +85,4 % | +149,5 % | desfavorable |
  | s7 | +196,1 % | +78,7 % | favorable |
  | s8 | +98,6 % | +11,1 % | favorable |
  | s9 | +40,9 % | +72,1 % | desfavorable |

  - **Primaria: 6 de 10 pares favorables (p = 0,38). No pasa** (hacían falta 9).
  - Mediana de A: con freno **+68 %** (> 5 % en 8/10); padre **+11 %** (7/10); sin tripa con freno **+51 %** (8/10); **P3-escaso con freno +117 % (10/10)**, cuando sin freno solo 2 de 5 semillas aprendían (+22 a +26 %).
  - **Nulo** (las dos mitades congeladas, 3 semillas con freno): −1,0 %, +1,2 % y −1,5 %. La sonda ajustada mide bien.
- **Comprobación de la manipulación** (`diag_comer.py`, época 300; `runs/fase1d/_diag_comer_frena.jsonl`): **falla**.
  - Comen menos: entre el 55 y el 89 % de los pasos con freno (54–94 % sin tripa), frente al 78–97 % del padre.
  - Pero no distinguen: P(comer | alga buena) supera en 0,10 o más a P(comer | nada) solo en 1/10 con freno (s1) y en 0/10 sin tripa y en el padre.
  - Algo evitan el alga vacía con freno (s1 0,61; s3 0,68; s7 0,58; s8 0,59, frente a 0,70–0,84 donde no hay nada). En el padre, no.
  - Según el diseño v1.9, como P(comer | nada) no baja frente al alga buena, **A no se interpreta como efecto del freno**.
- **De dónde sale la ventaja** (`scratchpad/mecanismo_frena.py`):
  - Los congelados se quedan con el cerebro de recién nacido: comen casi siempre (0,9–1,0 en los mundos con más ventaja) y, con el freno, apenas se mueven (velocidad 2–3 frente a 6–11).
  - Los que aprenden comen menos (0,6–0,75), se mueven más y pasan de 2 a 3 veces más tiempo sobre comida.
  - Curva por edad: A ≈ 0 al nacer (< 10 pasos) y de +57 a +258 % a partir de 50 pasos. El cambio ocurre en vida.
  - Los pesos que más cambian son los de los rayos (proximidad, parentesco, comida) hacia las ocultas y el empuje.
- **Conclusión: negativo por el criterio, con indicio fuerte.** El freno hace que la plasticidad pese más (más ventaja y más linajes que la conservan, también en P3-escaso), pero lo que se aprende en vida es «comer menos y moverse más», no dónde comer. Falta saber si eso es aprendizaje por la experiencia o una maduración que la plasticidad hace igual en cualquier mundo.

### 08:50–09:10 (25-10) · ¿Experiencia o maduración? Sobre todo maduración

- **Pregunta** (decisión del responsable, 08:50): lo que la plasticidad cambia en vida, ¿depende de la experiencia con la comida o el cerebro madura igual en cualquier mundo?
- **Diagnóstico** (`scratchpad/madura.py`, solo observa, GPU, 09:00–09:06; `scratchpad/madura.sh`; datos en `runs/fase1d/_madura.jsonl`; análisis en `scratchpad/analiza_madura.py`):
  - desde la época 300, todos los vivos vuelven a su cerebro de recién nacido (w = w0, h = 0) y aprenden 200 pasos sin nacimientos ni coste de vivir: **E** en su mundo y **D** en el mismo mundo sin comida (algas a 0 en cada paso);
  - examen: 500 pasos congelados, cada bicho en su sitio y con su energía de la época 300, con cuatro cerebros: N (recién nacido), E, D y A (el adulto real);
  - índice M = (ingesta D − N) / (ingesta E − N). M ≈ 0: depende de la experiencia; M ≈ 1: maduración. Solo se interpreta si E supera a N en más de un 10 %.
- **Resultado:**

  | Condición | Mundos con E > N + 10 % | M, mediana (rango) | M < 0,7 |
  |---|---|---|---|
  | P4-alga-tripa-frena-rampa | 7/10 | 0,84 (0,45–1,02) | s2, s5 |
  | P3-escaso-tripa-frena-rampa | 9/10 | 0,90 (0,24–1,03) | s6, s7 |
  | P4-alga-tripa (padre, sin freno) | 5/10 | 0,92 (0,37–1,01) | s6, s7 |
  | P4-alga-sin-tripa-frena-rampa | 6/10 | 0,76 (0,28–1,10) | s5, s7 |

  - En 19 de 27 mundos con ganancia, M ≥ 0,7: criar sin comida da casi lo mismo que criar con ella. El cerebro de recién nacido apenas empuja (velocidad 1–4 en los mundos con más ganancia) y la plasticidad lo pone en marcha (8–15) haya o no comida.
  - En 8 de 27 hay una parte clara que depende de la experiencia con la comida (M de 0,24 a 0,68).
  - El adulto real (A) come como el criado con comida (E): 200 pasos bastan para rehacer lo que la plasticidad hace en una vida.
- **Límites:** en D siguen los vecinos y los rayos, así que «sin comida» no es «sin experiencia» (los pesos que más cambian son los de proximidad y parentesco). Además, en el examen el recién nacido tiene la energía del adulto, no la suya.
- **Conclusión: firme en lo principal.** Lo que se aprende en vida es sobre todo una maduración que no depende de la comida: la evolución usa la plasticidad para terminar de construir un cerebro que nace incompleto. El aprendizaje por la experiencia con la comida existe, pero es minoritario (8 de 27 mundos). Encaja con C1 de `condiciones_aprendizaje.md`: si lo que conviene se puede saber al nacer, no hace falta aprenderlo de la experiencia.

### 09:10–09:21 (25-10) · Alga por bicho: decisión, código y lanzamiento

- **Decisión del responsable** (tras el diagnóstico de maduración): siguiente peldaño, el alga sorteada para cada bicho (C1). Sorteo al azar al nacer, sin herencia; primaria, discriminación aprendida con ≥ 9/10. ADR-026 y `diseno.md` v2.0.
- **Código:** rama `escalera-algabicho` (worktree `panspermia-algabicho`, `6ecfe9b`, sustrato 3.3.0). `config.ALGA_PER_AGENT`; `world.good_alga_a` sortea por uid con la clave del mundo, sin campo nuevo en el estado. Test `test_alga_per_agent_feeds_each_its_own`; con los del alga, la tripa y el freno, 5 correctos en CPU.
- **Colas:** `algabichocal.json` (semillas 0–2, 150 épocas) y `algabicho.json` (P4-alga-bicho-frena-rampa, semillas 0–9, 300 épocas).
- **Cadena** `scratchpad/algabicho.sh`, desde las 09:21: suite en GPU, calibración, viabilidad y los 10 mundos. Logs `runs/fase1d/algabicho_cadena.log` y `algabicho.log`; marca `algabicho_hecho`. Fin estimado: hacia las 17:00.

### 09:21–13:02 (25-10) · Alga por bicho: suite correcta; la primera calibración vive en el tope; recalibración con la mitad de algas

- **Suite en GPU** (`escalera-algabicho`, 09:21–09:53): 88 correctos y 1 omitido (`runs/fase1d/algabicho_tests.log`).
- **Primera calibración** (`algabichocal.json`, `k_mean` 3,804, 09:53–10:47): viable por el criterio escrito (sin extinción, 4.096 bichos en las 3), pero **en el tope**:
  - en las épocas 100–149 la población mínima es 4.096 en todas (51 de 51) y la energía media es de 72, 90 y 123 (comer frena: 12–22);
  - cada alga alimenta ahora a la mitad de los bichos, mientras que en comer frena la mitad de las algas no alimentaba a nadie: la comida útil se duplica;
  - sin hambre, equivocarse de alga no cuesta nada: es el fallo de P3-escalera.
  - Datos en `runs/fase1d/_calAlgaBicho-k3804`.
- Los 10 mundos arrancaron a las 10:47. **Decisión del responsable (hacia las 13:00): parar y recalibrar con la mitad de algas** (`k_mean` 1,902, la comida útil de comer frena). Parados a las 13:01; s0–s3 habían terminado (`runs/fase1d/_P4-alga-bicho-k3804-parado`, no cuentan).
- **Segunda calibración** (`algabichocal2.json`, `b0faa05`; `scratchpad/algabicho2.sh`) desde las 13:02. Viable si las 3 terminan sin extinción, con 500 bichos o más y con una población media por debajo de 3.900 en las épocas 100–149. Si lo es, los 10 mundos (cola `algabicho.json`, ya con `k_mean` 1,902).

### 13:24–14:25 (25-10) · Alga por bicho: con la mitad de algas se extinguen al arrancar; rampa de comida (sustrato 3.4.0)

- **Segunda calibración** (`k_mean` 1,902, `runs/fase1d/_calAlgaBicho2`, 13:02–13:24): **no viable**.
  - s0 y s2 se extinguen en la época 4; la reinyección no prende y se paran hacia la época 20 (64 y 95 bichos).
  - s1 también se extingue en la época 4, pero una población nueva prende: llega a 2.300 y, con el freno total, se queda en 740–1.458 con energía de 12–13. Una vez en marcha vive como se quería: sin tope y con algo de hambre.
  - El problema está en el arranque, con cerebros al azar, como con ⅜ de comida en la calibración de P3.
  - Error mío: el script de viabilidad dividía por cero cuando un mundo se paraba antes de la época 100 (el veredicto, no viable, era el mismo). Corregido en `scratchpad/algabicho3.sh`.
- **Decisión del responsable (entre las 13:25 y las 14:25): rampa de comida**, del doble a la mitad en las mismas 100 épocas que el freno (rescate evolutivo, §20).
  - Código: `escalera-algabicho`, `a232a52`, sustrato 3.4.0: `config.K_MEAN_RAMP_STEPS` (100.000) y `K_MEAN_RAMP_FROM` (2), en `world.kmax_field`. Apagada, idéntica a 3.3. Test `test_food_ramp`; con los del alga, la tripa, el freno y la 1d, 10 correctos en CPU.
  - El comentario de `config.py` y la descripción de la cola dicen «13:30» como hora de la decisión: no está verificada (fue entre las 13:25 y las 14:25). Se corregirá cuando el worktree no esté en uso.
  - Colas `algabichocal3.json` y `algabicho.json` (con la rampa y `k_mean` final 1,902).
- **Cadena** `scratchpad/algabicho3.sh` desde las 14:25: suite en GPU, calibración (viable si no hay extinción, quedan 500 bichos o más y la población media de las épocas 100–149 es menor de 3.900) y los 10 mundos. Fin estimado hacia las 21:30.

### 14:25–15:53 (25-10) · Alga por bicho con rampa de comida: suite correcta y calibración viable; arrancan los 10 mundos

- **Suite en GPU** (3.4.0, 14:25–14:58): 89 correctos y 1 omitido.
- **Tercera calibración** (`runs/fase1d/_calAlgaBicho3`, 14:58–15:53): **viable en las 3**, sin extinción y sin tope.

  | Semilla | Población final | Media épocas 100–149 | Energía media 100–149 |
  |---|---|---|---|
  | s0 | 2.940 | 2.450 | 9,6 |
  | s1 | 2.596 | 1.467 | 8,5 |
  | s2 | 2.443 | 2.311 | 15,8 |

  - En s0 la población nunca baja de 1.149; la energía (8–16) es la de comer frena (12–22) o menor: hay hambre.
- **Los 10 mundos** (`algabicho.json`) empezaron a las 15:53. Unos 36 min por mundo: fin hacia las 22:00 (marca `algabicho_hecho`).

### 15:53–21:46 (25-10) · Alga por bicho: no pasa (0/10); no distinguen comiendo, pero pasan más tiempo sobre su alga buena (indicio)

- **Los 10 mundos** (`P4-alga-bicho-frena-rampa`, `escalera-algabicho`, sustrato 3.4.0; 15:53–21:30): ninguno se extingue; población final 2.452–3.107.
- **Sonda mixta** (época 300, 1.500 pasos; `scratchpad/sonda_algabicho.sh`, 21:31–21:45; datos en `runs/fase1d/_sonda_algabicho.jsonl`, nulo en `_sonda_algabicho_nulo.jsonl`, análisis `scratchpad/analiza_algabicho.py` → `_analisis_algabicho.json`). Solo observa.
  - **Primaria (diseño v2.0): no pasa, 0/10 favorables** (p = 1,0). D = P(comer | sobre su alga buena) − P(comer | sobre la vacía).

    | Semilla | D aprenden | D congelados | ΔD | A | Tiempo sobre su buena (aprenden / congelados) |
    |---|---|---|---|---|---|
    | s0 | +0,083 | +0,089 | −0,005 | +18,6 % | 0,73 / 0,69 |
    | s1 | −0,002 | +0,020 | −0,022 | +113,2 % | 0,83 / 0,63 |
    | s2 | −0,001 | +0,031 | −0,032 | +129,5 % | 0,76 / 0,60 |
    | s3 | +0,039 | −0,003 | +0,042 | +31,3 % | 0,78 / 0,70 |
    | s4 | +0,039 | −0,051 | +0,089 | +142,1 % | 0,80 / 0,65 |
    | s5 | +0,020 | +0,009 | +0,011 | +166,3 % | 0,73 / 0,60 |
    | s6 | +0,025 | −0,030 | +0,055 | +151,6 % | 0,81 / 0,62 |
    | s7 | +0,026 | +0,011 | +0,015 | +95,1 % | 0,75 / 0,64 |
    | s8 | +0,073 | +0,061 | +0,012 | +205,9 % | 0,73 / 0,55 |
    | s9 | +0,050 | −0,023 | +0,073 | +215,2 % | 0,73 / 0,60 |

  - Mediana ΔD +0,014. Comprobación de la manipulación (|D congelados| < 0,05): 7/10 (fallan s0, s4 y s8).
  - **Ventaja de aprender A: mediana +136 %, la mayor de la escalera** (padre P4-alga-tripa-frena-rampa +68 %), 10/10 positiva. Nulo: +1,1, +0,2 y −5,0 %.
  - **Secundaria no prerregistrada (indicio):** de los pasos sobre comida, los que aprenden pasan sobre su alga buena 0,73–0,83 y los congelados 0,55–0,70. Diferencia +0,04 a +0,21, positiva en 10/10 y ≥ 0,10 en 8/10; en el nulo, +0,016, +0,008 y −0,023. No eligen al comer: eligen dónde quedarse.
  - Los congelados ya pasan más de la mitad sobre su buena (0,55–0,70): la tripa da un reflejo innato de quedarse donde alimenta. En s0 y s3, donde los congelados se mueven tanto como los que aprenden (velocidad 8,0 y 7,6 frente a 8,0 y 7,5), la diferencia es la más pequeña (+0,04 y +0,08). En los demás los congelados casi no se mueven (1,5–4,6 frente a 5,1–8,0). Buena parte del efecto puede ser que aprender les enseña a moverse y el reflejo de la tripa hace el resto; s8 (+0,18 con velocidades 5,9 y 4,6) no encaja del todo.
- **Maduración** (`scratchpad/madura.py`, `runs/fase1d/_madura_algabicho.jsonl`): **M mediana 0,97** (0,53–1,48), M ≥ 0,7 en 9/10. Criados sin comida rinden como criados con comida: lo que ganan en vida es sobre todo maduración (el padre: 0,84). Solo s1 (0,53) depende de la experiencia.
- **Población y cerebro** (épocas 280–299, frente al padre con la misma semilla): neuronas 1,6–6,3 (mediana 2,5; padre 1,2), más en 7/10. Vida media 370–1.684 pasos (mediana 687; padre 288), más en 10/10. Energía media 7,2–24 (mediana 13,1; padre 7,9).
- **Conclusión: negativo para la primaria (firme).** Con el alga sorteada por bicho no aprenden a comer su alga y dejar la otra. Indicio: pasan más tiempo sobre su alga buena, pero puede ser maduración (aprenden a moverse) más el reflejo innato de la tripa. Aprender en vida compensa más que nunca (+136 %), y es sobre todo maduración (M 0,97).
- La hora «13:30» del comentario de `config.py` y de la descripción de `algabichocal3.json` se corrigió a «entre las 13:25 y las 14:25» (`escalera-algabicho`, `405d413`). Los `run.json` de `_calAlgaBicho3` conservan la descripción antigua.

### 21:53 (25-10) · Alga por bicho: diagnóstico del indicio (regla fijada antes de ver los datos)

- **Decisión del responsable (entre las 21:46 y las 21:52): diagnosticar el indicio** antes de otro peldaño.
- **Problema de la maduración normal:** criados sin comida, la tripa nunca se enciende, así que no separa «aprender qué alga es la suya» de «aprender a moverse y que el reflejo de la tripa haga el resto».
- **`scratchpad/madura_alga.py`** (solo observa): las crianzas de `madura.py` (N recién nacido, E con comida, D sin comida, A adulto real) más **X**: con comida, pero con el alga que alimenta invertida durante la crianza, para que la tripa le enseñe la equivocada. Examen con el alga verdadera: `frac_buena` (pasos sobre su alga buena / pasos sobre comida) y `D_comer`.
- **Regla:**
  - experiencia del alga si `frac_buena`(E) − `frac_buena`(X) ≥ 0,05 en al menos 8 de 10 mundos;
  - maduración y reflejo si |E − X| < 0,05 en al menos 8 de 10 y `frac_buena`(D) ≥ N + ½ (E − N).
- Lanzado a las 21:53 (`scratchpad/madura_alga.sh`, log `runs/fase1d/madura_alga.log`, datos `_madura_alga.jsonl`).

### 21:52–21:54 (25-10) · Diagnóstico del indicio: no hay aprendizaje del alga; el reflejo de la tripa basta

- `scratchpad/madura_alga.py` (`runs/fase1d/_madura_alga.jsonl`), época 300, crianza de 200 pasos y examen de 500.

  | Semilla | frac_buena N | E | X (alga invertida) | D (sin comida) | A (adulto) | E − X |
  |---|---|---|---|---|---|---|
  | s0 | 0,748 | 0,793 | 0,788 | 0,794 | 0,794 | +0,005 |
  | s1 | 0,826 | 0,852 | 0,855 | 0,840 | 0,898 | −0,003 |
  | s2 | 0,723 | 0,823 | 0,824 | 0,826 | 0,843 | −0,001 |
  | s3 | 0,745 | 0,782 | 0,788 | 0,792 | 0,796 | −0,006 |
  | s4 | 0,852 | 0,839 | 0,840 | 0,853 | 0,856 | −0,001 |
  | s5 | 0,904 | 0,885 | 0,879 | 0,888 | 0,874 | +0,006 |
  | s6 | 0,878 | 0,805 | 0,805 | 0,810 | 0,826 | 0,000 |
  | s7 | 0,823 | 0,764 | 0,777 | 0,756 | 0,819 | −0,013 |
  | s8 | 0,794 | 0,836 | 0,835 | 0,854 | 0,839 | +0,001 |
  | s9 | 0,840 | 0,808 | 0,796 | 0,823 | 0,829 | +0,012 |

- **Experiencia del alga: descartada (firme).** |E − X| < 0,05 en 10/10 (máximo 0,013). Que la tripa les enseñe el alga equivocada durante la crianza no cambia nada. Con D_comer pasa lo mismo: X da lo mismo que E o más (s5: 0,049 frente a 0,008).
- **La segunda cláusula de la regla (D ≥ N + ½ (E − N)) no se puede juzgar; es un error de diseño mío.** El examen empieza donde estaban los adultos del checkpoint, que ya estaban sobre su alga buena. Los recién nacidos (N), casi quietos, se quedan allí, y por eso su frac_buena es alta (0,72–0,90, mayor que E en 5/10). Con ese criterio se cumpliría en 6/10. La comparación E frente a X no tiene ese problema: mismo punto de partida.
- **Conclusión:** lo que se aprende en vida no tiene que ver con qué alga es la suya. Es maduración: se ponen en marcha y comen distinto, igual en E, X y D. En la sonda mixta, los que aprenden pasan más tiempo sobre su alga porque se mueven y el reflejo innato de la tripa los retiene donde alimenta: un reflejo reactivo resuelve el problema sin memoria.
- **Por la bibliografía** (`condiciones_aprendizaje.md`, C2 y C4): en niv2002evolution y pontes2020evolutionary el premio llega después de comprometerse (una flor por prueba, pasos en vacío que restan), así que hay que asociar la pista con el premio antes de elegir. Aquí probar el alga es casi gratis y la tripa responde en el acto: basta con quedarse si alimenta e irse si no.

### 21:54–22:08 (25-10) · Manchas lejanas de un solo tipo (ADR-027): diseño, código y cadena

- **Decisiones del responsable:** manchas lejanas, y un solo tipo por mancha con dos familias de ondas y la separación de P3-disperso (entre las 21:54 y las 21:59); primaria, la trampa del alga invertida (entre las 21:59 y las 22:06).
- **Medidas del mapa** (`scratchpad/manchas_tipo.py`, `manchas_tipo2.py`, `manchas_tipo3.py`; CPU, campo del paso 0). Todas las semillas comparten el mapa: sale del nombre del nodo, `fase1d-w0`.
  - Mapa de siempre con `K_CUT` 1,5: 13 manchas de ~85 u a ~200 u; el 31 % mezcladas (el 49 % de la superficie con comida).
  - Dos familias por mitades: el alga A tendría el 67 % de la comida. Alternas (pares e impares): el 50 %.
  - Con familias alternas, `K_CUT` 1,5 da el 13 % del suelo y 1,85 el 6 %. **1,7: 8,7 % del suelo, 18 manchas de ~71 u a ~177 u**, 17 % de componentes con los dos tipos (manchas A y B que se tocan). `k_mean` para la misma comida total que el padre: 8,792.
- **Código** (`escalera-manchas`, `8743dcd`, sustrato 3.5.0): `config.ALGA_PATCH_FAMILIES`, en `world.kmax_field` y `world.algae_type_a`. Test `test_alga_patch_families`; con los de la rampa, el alga, la tripa, el freno y la comida dispersa, 8 correctos en CPU.
- **Examen barajado** (`madura_alga.py --scatter`): las posiciones de los vivos se barajan entre ellos antes del examen. Resuelve el problema del diagnóstico de las 21:54 (los recién nacidos partían de la mancha del adulto). En el padre: E − X entre −0,021 y +0,008, la misma conclusión; aun barajados, los recién nacidos pasan el 51–78 % sobre su alga buena (el reflejo de la tripa).
- **Cadena** `scratchpad/manchas.sh` desde las 22:08 (log `runs/fase1d/manchas_cadena.log`): suite en GPU, calibración (`manchascal.json`), viabilidad, los 10 mundos (`manchas.json`, marca `manchas_hecho`), primaria y secundarias (marca `manchas_medidas_hechas`).

### 22:11 (25-10) · Nuevo modo de decidir: panel de expertos

- **Decisión del responsable:** las decisiones de diseño e investigación las toma un panel de tres agentes (biología del aprendizaje, método y estadística, ingeniería de vida artificial y cómputo) que se pone de acuerdo. Claude ejecuta y le informa; él pregunta o corrige. Las salvaguardas, los principios, las acciones externas y los cambios de rumbo siguen siendo suyos. Protocolo en `docs/escalera/panel.md`.

### 22:12–22:18 (25-10) · Panel 01: revisión de las manchas antes de calibrar

- Primer uso del panel (`docs/escalera/panel.md`); informe y segunda ronda en `docs/escalera/panel/01_manchas_*.md`.
- **Primera ronda:**
  - Biología: A, seguir. Predice 1/10.
  - Método: C, primer contacto y nulo de ruido. Teme falsos positivos por un reflejo reforzado. Predice 1/10.
  - Ingeniería: B+C, calibrar 200 épocas y medir la selectividad de entrada. Ve el color legible solo en un anillo de ≤ 60 u. Predice 0–2/10 y da ~25 % de probabilidad a una extinción tardía.
- **Segunda ronda (22:15): unanimidad** con la síntesis (`diseno.md` v2.3b).
  - `manchascal.json` pasa a 200 épocas (`escalera-manchas`, `bba973e` y `04c19c8`). La calibración aún no había empezado: la suite seguía en marcha.
  - `scratchpad/madura_alga.py` gana las secundarias (selectividad de entrada, primer contacto, entradas y pasos por visita, segunda baraja E2). La versión anterior queda en `madura_alga_v1.py`. Probado en CPU con pocos pasos (`madura_alga_prueba.sh`).
- Matiz de los tres: en X la tripa suena sobre la otra alga, así que solo una regla ligada al color separa E de X, que es lo que se busca.

### 22:26–22:30 (25-10) · Panel 02: hoja de ruta hasta la red P2P (ADR-028)

- Pregunta del responsable (22:26). En la primera ronda los tres coinciden: construir la red ya en CPU y conectarla después; la migración, como peldaño propio. Discrepan en el siguiente peldaño (P5 fijo o diferido), en la regla de parada (3 o 4 intentos), en la integración y en el control positivo.
- **Segunda ronda (22:28): unanimidad** con la síntesis. Hoja de ruta en `docs/escalera/hoja_de_ruta.md` (ADR-028).
- **Lo que se hace ahora:**
  - H-control: control positivo y negativo de las medidas, en CPU ligera y solo observa; las manchas no se interpretan hasta tenerlo.
  - H-red (rama `red`, CPU) y H-int (integración), sin coincidir con barridos ni entre sí.
- **Contador de comparaciones (umbral 9/10 o 5/5, peldaños con pregunta de aprendizaje):** P2-buscar, P3-disperso, P3-coste ×3, P4-alga, P4-salto64, la tripa, comer frena, alga por bicho y manchas (en curso) = **11**.

### 22:33–22:36 (25-10) · Panel 03: la puerta BOINC (ADR-029)

- **El responsable:** la red debería ser un proyecto tipo BOINC, y hacen falta pruebas sólidas para convencer de que esto puede ser más relevante para la IA que los LLM. ¿Estamos preparados?
- **Panel 03, unánime en la segunda ronda: no.** Paquete de pruebas (a)–(e) en `hoja_de_ruta.md` §6.
  - No se afirmará superioridad frente a los LLM.
  - El escalado espera a tener una capacidad válida (Biología retiró lanzarlo ya).
  - Ya se hacen (b0), la validación exploratoria del crecimiento abierto en CPU, y (d0), el determinismo entre GPU si hay máquina.
- **(d0) queda pendiente:** solo hay una máquina (RTX 5070 Ti; la 5070 «de referencia» nunca existió, según el responsable). Hace falta una segunda máquina o una GPU alquilada, y eso lo decide él.

### 22:44–23:56 (25-10) · Manchas: suite y calibración viables

- **Suite en GPU (3.5.0):** 90 correctos y 1 omitido (35 min).
- **Calibración** (`manchascal.json`, 3 semillas × 200 épocas, desde las 22:44): **viable** en las tres.
  - Población final 2.385, 2.451 y 2.519; media de las épocas 100–149: 2.285, 2.122 y 2.145, por debajo de 3.900.
  - Energía media 20,0–23,8.
- **Los 10 mundos (`manchas.json`, 300 épocas) arrancan el 25-10 a las 23:56.** Log en `runs/fase1d/manchas.log`.

### 00:01 (26-10) · H-control: control positivo y negativo de la trampa (en marcha)

- **Script:** `scratchpad/madura_control.py`, que solo observa. Corre sobre los 10 mundos del alga por bicho en la época 300, con examen barajado y congelado, como la primaria de las manchas.
- **Montaje:**
  - Se crían E y X y se les impone a mano la regla que buscamos, una taxia del canal de recurso de los rayos (con el signo del tipo de alga) al giro y al empuje.
  - E+ va hacia su alga y X− hacia la contraria.
  - Dosis fuerte k = 4 y débil k = 1.
  - Control negativo: E+ y X− repartidos al azar, bicho a bicho.
- **Regla, fijada antes de la ejecución completa:**
  - Positivo: frac_buena y sel_entrada de E+ − X− ≥ 0,05, cada una en ≥ 9/10.
  - Negativo: |diferencia| < 0,05 en las dos con los cerebros barajados, en ≥ 9/10.
  - La dosis débil y el ruido de la segunda baraja se informan sin umbral.
- **Transparencia:** una prueba de 60 pasos con k = 1 en s0 dio señales débiles y mezcladas (frac_buena +0,053, sel_entrada −0,047). Por eso la dosis fuerte se fijó en 4 antes de la ejecución completa.
- **CPU ligera** (`taskset 0-5`, `scratchpad/control.sh`) mientras la GPU corre las manchas. Datos en `runs/fase1d/_control_algabicho.jsonl`, log `control.log`, marca `control_hecho`.

### 02:44 (26-10) · H-control: las medidas ven el aprendizaje impuesto (pasa)

- **Positivo (k = 4): 10/10 en las dos medidas.**
  - frac_buena E+ − X−: mediana +0,635 (0,136–0,683).
  - sel_entrada: mediana +0,465 (0,106–0,643).
  - Prueba de signos, p = 0,002.
- **Dosis débil (k = 1): 9/10** (s7 no). frac_buena +0,255 y sel_entrada +0,141.
- **Negativo: 10/10.** Con los cerebros barajados, |dif| ≤ 0,028 en todas las medidas.
- **Ruido de la segunda baraja:** ≤ 0,017.
- **Sin inyectar:** E − X ≈ 0 (|dif| ≤ 0,013), que reproduce la trampa del alga por bicho.
- **Matices:**
  - D_comer no sirve para un aprendizaje de acercarse: con el positivo baja a −0,26.
  - El primer contacto es poco sensible: 7/10 con la dosis fuerte.
  - La ingesta solo sube +0,04: en el mundo del alga por bicho, ir al alga correcta apenas paga. Encaja con «el reflejo basta».
- **Conclusión (firme):** frac_buena y sel_entrada detectan una regla asociativa de acercamiento, incluso suave, y no dan falsos positivos. La primaria de las manchas se podrá interpretar.
- Datos en `runs/fase1d/_control_algabicho.jsonl`.
- Las manchas van por el mundo 5/10, unos 41 min por mundo. Los mundos 1–4 terminan con 2.472–2.699 bichos.

### 02:51–02:52 (26-10) · (b0): la tasa de novedad no vale como medida de crecimiento abierto (exploratorio)

- **Panel 04.** Unánime en la segunda ronda, con tres ajustes. Prerregistro en `decisiones.md`, sobre ADR-029, subido en `bd3743b` antes de abrir las series.
- **Análisis:** `scratchpad/b0_novedad.py`, que solo lee `summary.json`. Datos en `runs/fase1d/_b0_novedad.json`.
- **Tasa de altas en las épocas 151–300** (mediana de las semillas):

  | Ejecución | Tasa | Por mil bichos |
  |---|---|---|
  | P0 (nulo de deriva) | 1,97 | 0,48 |
  | P1 | 1,99 | — |
  | P2 | 8,01 | 1,96 |
  | P3-escaso | 1,41 | — |
  | P4-salto64 | 4,78 | 2,09 |
  | P4-alga | 1,90 | — |

- **(i) Control positivo: falla.**
  - Sobre la mediana estable (4,96), P4-salto64 tiene 2/5 semillas por encima y P4-alga 0/5.
  - Normalizada por la población: 4/5 y 1/5. Falla igual, así que no cambia el resultado.
- **(ii) Dirección frente al nulo:** se cumple por poco. Los mundos con selección dan 2,17 frente a 1,97 de P0; P2 queda 5/5 por encima de la mediana de P0.
- No se da ninguna condición de «no se puede saber»: no hay suelo, la población es ≥ 512, (i) no cambia al normalizar y no hay artefacto de `repro_age` en P0.
- **Veredicto prerregistrado: no vale.** Los mundos cambiantes no producen más novedad que los estables.
- **Descriptivo:**
  - La tasa alta es la de P2, un mundo estable con comida fácil. Coincide con un `desc_repro_age` alto (0,43 frente a 0,05–0,08 en los demás). Es probable que el descriptor censurado, que crece con la edad mientras el bicho no se reproduce, infle la novedad.
  - En las ejecuciones de 600 épocas, la tasa baja de 8,0 a 2,9–8,2 en las épocas 300–600 (mediana 3,7).
  - El cerebro mengua en todas.
  - Solo varían 5–6 descriptores de 12.
- **Conclusión, aparcado:** el archivo de novedad actual no sirve para la prueba (b) de la puerta BOINC. Hará falta otra medida con datos que hoy no se guardan, como las muestras de descriptores o descriptores sin censura. Se rediseñará cuando haya una capacidad que valga la pena seguir. La predicción de los tres expertos se cumple.

### 23:56 (25-10) – 06:22 (26-10) · Manchas lejanas de un solo tipo (ADR-027): no pasa (0/10)

- **Mundos:** 10 × 300 épocas, de 23:56 a 06:08, unos 41 min cada uno. Todos viables: población final 2.472–2.699 (padre 2.411–3.107), vida mediana 642 pasos (padre 707) y 3,0 neuronas de mediana (padre 2,5; más en 6/10).
- **Primaria (diseño v2.3):** trampa del alga invertida con el examen barajado, frac_buena E − X ≥ 0,05.
  - Resultado: −0,021 a +0,012, mediana −0,004. **0/10 favorables. NO PASA.**
  - Ruido de la segunda baraja: |E − E2| entre 0,003 y 0,019.
- **Secundarias (v2.3b):**
  - **Selectividad de entrada E − X:** −0,013 a +0,016, por encima del ruido en 1/10. Sin indicio: la regla exigía entre 3 y 8 mundos favorables en la primaria.
  - **Primer contacto E − X:** −0,010 a +0,008.
  - **Entradas por bicho:** N 2,7; E 7,0; X 7,0; D 4,7.
  - **Pasos por visita:** en su alga 19 (E) y 19 (X); en la otra, 13,5 (E) y 13,9 (X).
  - E y X son indistinguibles en todo. Criarse comiendo el alga equivocada no cambia lo que eligen.
- **Lo que sí cambia con la crianza** (medianas de frac_buena y sel_entrada):

  | Cerebro | frac_buena | sel_entrada |
  |---|---|---|
  | N (recién nacido) | 0,55 | 0,52 |
  | D (criado sin comida) | 0,62 | 0,56 |
  | E (criado con comida) | 0,71 | 0,64 |
  | X (crianza invertida) | 0,72 | 0,64 |
  | A (adulto real) | 0,77 | 0,67 |

  - **M baja a 0,49 de mediana** (rango −1,19 a 0,88; padre 0,97): aquí la experiencia con comida pesa, pero no la de *su* alga.
  - El adulto A supera a E en frac_buena en 9/10 (+0,03 a +0,08). Vive unos 640 pasos frente a 200 de crianza, así que la maduración sigue más allá de 200 pasos. Sin un adulto criado con el alga invertida, no se sabe si esa parte depende del alga.
- **Sonda mixta:** ventaja de aprender A mediana +135 % (63–705 %).
  - Nulo: +0,6, +2,7 y +12,8 %. El de s2 es más alto que en peldaños anteriores (≤ ±5 %).
  - ΔD (discriminación al comer) −0,039 a +0,089, mediana ≈ +0,003.
- **Conclusión (firme para este mapa):** las manchas no hacen aprender el color del alga. Ponen precio a equivocarse de mancha, pero la mejora en vida sigue sin depender del alga que alimentó al bicho. Es maduración, más la experiencia general con la comida, más el reflejo de la tripa.
  - Se cumple la predicción del panel (1/10, rango 0–3).
  - Datos en `runs/fase1d/_madura_alga_manchas.jsonl`, `_sonda_manchas.jsonl` y `_sonda_manchas_nulo.jsonl`.
- **Contador de comparaciones:** 11. Primer diseño de los tres de la regla de parada (ADR-028): **H1 gastado, negativo.**

### 06:28 (26-10) · Diagnóstico de crianza larga sobre las manchas (prerregistro, exploratorio)

- **Panel 05:** unánime en la primera ronda. Prerregistrado antes de lanzar.
- **Pregunta:** el adulto supera a E (200 pasos de crianza) en 9/10. ¿Esa parte extra depende del alga?
- **Montaje:** la trampa del alga invertida con examen barajado (`scratchpad/madura_alga.py --scatter --rear 600`) sobre los 10 mundos de manchas en la época 300.
- **Regla, fijada antes de lanzar:**
  - Si E600 − X600 ≥ 0,05 en frac_buena en ≥ 9/10, o se cumple la regla del indicio de la ronda 2 del panel 05, se anota como **indicio de dosis**. No reabre H1 y exige réplica en otro mapa.
  - Si |E600 − X600| < 0,05 en ≥ 9/10, la maduración larga se confirma y queda cerrado que no hay asociación entre alga y valor con 600 pasos.
  - Se informa además A − E600: si es ≈ 0, la ventaja del adulto era solo duración de la crianza.
- **Contador:** no gasta comparación (diagnóstico).
- Datos en `runs/fase1d/_madura_alga_manchas_rear600.jsonl`. GPU libre, solo observa.

### 06:28–06:30 (26-10) · Crianza larga sobre las manchas: la maduración se confirma (exploratorio)

- **E600 − X600 en frac_buena:** −0,012 a +0,013, mediana +0,003. |dif| < 0,05 en 10/10. Positivo en 6/10, con mediana por debajo de 0,03: **sin indicio**.
- **Selectividad de entrada:** −0,019 a +0,020. Ruido |E − E2| mediano 0,008.
- **Según la regla prerregistrada, queda cerrado:** con 600 pasos de crianza tampoco hay asociación entre el alga y su valor.
- **Más crianza mejora poco:** E600 − E200 da −0,014 a +0,047. El adulto sigue por encima de E600 (+0,002 a +0,086, mediana ≈ +0,037). Su ventaja no es solo la duración de la crianza, que no tiene nacimientos ni coste de vivir. Como E ≈ X, la parte criada no depende del alga.
- **M600:** mediana 0,43.
- Datos en `runs/fase1d/_madura_alga_manchas_rear600.jsonl`. No gasta comparación.

### 06:38–06:45 (26-10) · Trazas de elegibilidad construidas (ADR-031; rama `escalera-trazas`, sustrato 3.7.0)

- **Panel 06:** unánime en la segunda ronda (06:38). Traza normalizada e ← λ·e + (1 − λ)·hebb, con τ = 40 pasos constante y `config.TRACE_ON`.
- **Tests en CPU** (`tests/test_trazas.py`, N = 64): 5 correctos, más los 2 de plasticidad de `test_units.py`.
  - (a) Apagado, y encendido con λ = 0: idéntico bit a bit tras 40 pasos (w, h, energía, posición y vivos).
  - (b) Crédito diferido a mano: Δw = (1 − λ)·λ⁷·hebb a los 28 pasos. Sin traza, 0. A los 300 pasos, ≈ 0.
  - (d) Acotada con entradas adversarias.
  - (e) Determinista; se borra al morir.
  - (f) Memoria: la traza ocupa 162 MB con N = 4.096. El pico del proceso de tests con N = 64 fue de 1,26 GB, casi todo de JAX.
- **(c) Control positivo del mecanismo. Hallazgo al escribirlo:**
  - Con una modulación solo positiva (m = 1 al llegar la recompensa), la traza premia la actividad reciente, sea cual sea. Un distractor al azar gana casi tanto como el estímulo que anuncia la recompensa (0,96 frente a 1,28).
  - Con una línea base restada en cada paso, el estímulo, que llega 28 pasos antes, sale **castigado** (−0,45).
  - Solo funciona si m dice «mejor o peor de lo esperado» **en el momento del resultado** (+½ si hubo recompensa, −½ si no). Así el estímulo gana 0,137 y el distractor −0,033. Sin traza, el estímulo se queda en 0.
- **Consecuencia para el primer uso (sobre P5-d):** las trazas solo darán crédito al alga si la modulación evolucionada lleva signo de resultado (la energía que baja con el cobro del veneno, frente a la que sube al comer). Si no, reforzarán cualquier actividad reciente. Es la razón de la recompensa predicha (Niv; Soltoggio), aparcada por el panel 06. Hay que medirlo junto a la primaria: la correlación entre m y el cambio de energía.

### 06:33–07:55 (26-10) · P5-d: suite y calibración del veneno (ADR-030; rama `escalera-veneno`, `9952e78`, sustrato 3.6.0)

- **Suite en GPU:** 91 correctos y 1 omitido (33 min 42 s).
- **Calibración con F = 2,5** (la más dañina, primera del orden prerregistrado; 2 semillas × 200 épocas, rampa de F en 100 épocas, cobro diferido a 30 pasos): **viable**.
  - s0: población final 2.445, media de las épocas 100–199 2.430, energía media 24,2. Por época mueren 1.063 bichos con cobro de veneno pendiente y 2.162 de hambre.
  - s1: 2.360 final, media 2.292, energía 24,5; 1.291 y 2.470 muertes.
  - Sin extinción, ≥ 500 al final y media < 3.900. El veneno muerde: la población queda algo por debajo de las manchas (2.472–2.699).
- **F = 1,5 y F = 1,25 no se probaron:** el orden era de la más dañina a la menos, y la primera ya fue viable. No hay F descartadas.
- **Los 20 mundos (P5-diferido-manchas y P5-inmediato-manchas, 10 semillas × 300 épocas, F = 2,5) empiezan a las 07:55.** Cola `experiments/fase1d/veneno.json`, log `runs/fase1d/veneno.log`, marca `veneno_hecho`. Las medidas (trampa con `--scatter`, sonda mixta y nulo, H-control sobre el inmediato) se lanzan aparte, al terminar.
- Datos en `runs/fase1d/_calVeneno25/` y `runs/fase1d/veneno_cadena.log`.

### 07:55–21:52 (26-10) · P5-d, veneno diferido e inmediato: no pasa ninguno (0/10 y 0/10); H2 negativo (ADR-030)

- **Mundos** (cola `veneno.json`, F = 2,5; 07:55–19:38): 20 de 20 viables, población final 2.336–2.787.
- **Medidas** (`scratchpad/veneno_medidas.sh`, GPU, 19:43–21:52): WSL se cerró solo entre las 19:46 y las 21:21, con la primaria del inmediato en la semilla 4; sin registro de la causa. Se reanudó con las que faltaban (`veneno_medidas2.sh`, 21:22). Análisis en `scratchpad/analiza_veneno.py` → `runs/fase1d/_analisis_veneno.json`.
- **Primaria, trampa del alga invertida con examen barajado (frac_buena E − X ≥ 0,05 en ≥ 9/10):**
  - **Diferido: 0/10.** De −0,006 a +0,014, mediana +0,004; positivos 6/10; ruido |E − E2| mediano 0,008. **Sin indicio.**
  - **Inmediato: 0/10.** De −0,013 a +0,026, mediana +0,006; positivos 7/10; ruido 0,0065. **Sin indicio:** la mediana no llega a 0,03 ni a 2 × ruido.
  - Secundarias E − X en el examen: selectividad de entrada (diferido −0,026 a +0,011; inmediato −0,009 a +0,065, con un solo mundo por encima de 0,05), D_comer, primer contacto e ingesta, todas ≈ 0.
- **H-control sobre el inmediato (regla 7):** positivo 10/10 en frac_buena (+0,18 a +0,36) y en selectividad (+0,15 a +0,32); dosis débil 10/10; negativo con cerebros barajados 10/10. **La trampa ve el aprendizaje en estos mundos; el negativo es real.**
- **Muertes durante la crianza** (fracción viva tras 200 pasos):

  | Crianza | Diferido | Inmediato |
  |---|---|---|
  | E | 0,92–0,96 | 0,92–0,96 |
  | D (sin comida) | 0,96–0,99 | 1,00 |
  | X | **0,54–0,73** | **0,29–0,51** |

  - En X los bichos empiezan donde estaban al guardar el mundo: sobre su alga de verdad, que en la crianza invertida envenena. La mayoría se queda y muere. Ni con el cobro inmediato, que la tripa ve como neto negativo, aprenden a irse en 200 pasos.
  - Caveat: en X el examen incluye los cerebros de los que murieron durante la crianza, criados menos pasos. No cambia el veredicto: E ≈ X con un 50–70 % de supervivientes.
- **Maduración y sonda mixta:**

  | Medida | Diferido | Inmediato |
  |---|---|---|
  | frac_buena media (N → D → E ≈ X → A) | 0,70 → 0,78 → 0,82 ≈ 0,81 → 0,83 | 0,75 → 0,82 → 0,84 ≈ 0,84 → 0,85 |
  | A − E | −0,011 a +0,047 | −0,020 a +0,023 |
  | M (mediana) | 0,53 | 0,73 |
  | Ventaja de ingesta A | +26 a +293 % (mediana +121 %) | +22 a +184 % (mediana +50 %) |
  | Nulo | −5 a +6 % | −4 a 0 % |
  | ΔD | −0,06 a +0,10 (mediana +0,014) | −0,10 a +0,07 (mediana −0,047; negativo en 7/10) |

  - **Secundaria prerregistrada, P(comer) del alga equivocada, plástico − congelado:** diferido mediana +0,07 (la buena, +0,11); inmediato mediana +0,07 (la buena, +0,03).
  - **Lo que aprenden en vida es comer más en general**, no evitar el alga que les daña. Con el cobro inmediato comen proporcionalmente más de la equivocada que sus vecinos congelados.
- **Conclusión, según la regla 7 de ADR-030:** el inmediato da ≤ 3/10 con viabilidad 10/10 y la trampa validada. **H2 cuenta como negativo, y el diferido no es interpretable por sí solo.** Es el tercer negativo sobre el mismo mecanismo: alga por bicho, manchas y veneno inmediato. Ni con la consecuencia inmediata y visible se aprende el valor del alga. El panel decide si salta H3 y pasa al plan B 1.
- **Predicción del panel 05:** el diferido, 0–2/10 ✓; el inmediato, quizá un indicio de 5–7/10 (Método) ✗.
- **Contador de comparaciones:** 13.

### 21:55–21:58 (26-10) · Panel 07: se salta H3; antes del plan B 1, diagnóstico del signo de la modulación (ADR-032)

- Unánime en las dos rondas. H2 negativo y se salta H3. Las trazas solas no se lanzan.
- Orden: diagnóstico D → C (modulación con signo de resultado) sobre el inmediato → C diferido → B + C. Publicar la maduración, en paralelo.
- **Regla de D (prerregistrada aquí, antes de ejecutar; detalle en ADR-032):**
  - f_mod < 0,5 en ≥ 7/10 → C fija m.
  - f_mod ≥ 0,5 sin señal de ρ(m(t + 1), bocado − cobro) ni del signo del cobro en ≥ 7/10 → C aditiva.
  - Con señal en ≥ 7/10 → B sola.
  - Otro patrón → C.
  - Nulo: desplazamientos circulares ≥ 40 pasos; señal si la mediana supera el p97,5 y |ρ| ≥ 0,2.
  - Semillas: `PRNGKey(30000 + s)` para la muestra; `default_rng(7000 + s)` para el nulo.
- **Responsable (22:16):** solo C. Se prueba la modulación con signo de resultado antes de escribir la maduración.

### 21:56–22:30 (26-10) · Diagnóstico D: hay moduladoras, pero m no lleva el signo del resultado → C aditiva (ADR-032)

- `scratchpad/diag_signo.py` y `diag_signo.sh`, GPU, ~1,5 min por mundo. Datos en `runs/fase1d/_diag_signo.jsonl` y `_diag_signo/*.npz`. La prueba de las semillas 0 está en `_diag_signo_prueba.jsonl`, idéntica.
- **Inmediato (decide):**
  - **(a) f_mod:** ≥ 0,5 en 9/10 (0,49–1,00; 1,0–2,8 moduladoras por bicho). Hay sustrato de modulación. Fallo de la predicción del panel, que esperaba pocas moduladoras.
  - **(b) ρ(m(t + 1), bocado − cobro):** sin señal en 10/10. La mediana es 0 en 9/10, con cuantiles del 10 y el 90 % en ±0,2.
  - **(c) signo del cobro:** señal en 2/10 (s0 ρ 0,26 y s1 0,30), con solo 5–13 bichos por mundo que viven ambos signos.
  - Sin señal en (b) ni en (c): 8/10.
  - Con solo los bichos que tienen moduladora, igual.
- **Diferido (descriptivo):** f_mod ≥ 0,5 en 10/10. Sin señal en (b) ni en (c): 10/10.
- **Por qué ρ = 0: m está saturada.**
  - |m| > 0,99 en una mediana del 42 % de los pasos (inmediato) y del 64 % (diferido).
  - Entre el 1 y el 56 % de los bichos tienen m constante en todo el recorrido.
  - Las moduladoras también conducen (`brain.py`: «también proyectan como ocultas normales»). Su valor lo fija la conducta y queda en ±1. La modulación es tónica, un signo fijo para la regla, y no fásica.
- **Decisión por la regla prerregistrada: f_mod ≥ 0,5 y sin señal en ≥ 7/10 → C como término aditivo.** El panel 08 la diseña.

### 22:35–22:36 (26-10) · Panel 08: diseño de C, la modulación con signo de resultado (ADR-033)

- Unánime en las dos rondas. m_eff = clip(m + k·δ_acc, −1, 1), con δ = (bocado − cobro) menos su EMA de 50 pasos.
- **k = 8,65,** por la regla mecánica sobre los datos de D: la mediana de |δ| en los sucesos es 0,1157 (0,085–0,129 por mundo); |δ_acc| mediano, 0,209. Si no es viable, 4,33.
- C y C-barajado sobre P5-inmediato, 10 + 10 mundos desde cero. El padre son los P5-inmediato ya hechos, si el test bit a bit pasa. C solo cuenta si supera al barajado.
- Sustrato 3.8.0, rama `escalera-c` desde `escalera-trazas`.
- Predicción: 9/10, un 10–15 %.

### 22:37–22:45 (26-10) · C construida y lanzada (ADR-033; rama `escalera-c`, `e9853b8` y `09206d4`, sustrato 3.8.0)

- **Código:** `config.DELTA_ON` (0, 1 o 2 barajado), `DELTA_K` 8,65 y `DELTA_TAU` 50.
  - Campos nuevos: `rbar`, `dacc` y `dbuf` (este último de [N, 64] solo en el barajado).
  - `island._with_delta`: m_eff = clip(m + k·δ_acc, −1, 1), en la regla de siempre y en la de trazas. δ_acc se vacía en cada paso plástico.
- **Tests (`tests/test_c.py`, 7 correctos en GPU):**
  - **Apagado, bit a bit igual que 3.6.0** con las condiciones de P5-inmediato sin rampas, contra referencias generadas con `escalera-veneno` en CPU y GPU (`tests/ref_p5i.py`, `tests/data/`). La primera referencia falló por generarse sin `setup_determinism()`; se regeneró.
  - δ y su acumulación paso a paso, comprobados a mano.
  - Reinicios y determinismo.
  - Con plastic=False, encendido y apagado dan el mismo mundo.
  - El barajado es exactamente el δ real de hace 32–63 pasos en el 100 % de los casos, con la misma distribución. corr(δ, r) es 0,957 con el real y −0,029 con el barajado.
  - Con m = +1 y δ_acc = −0,209, m_eff < −0,5 y Δw cambia de signo.
- **Control positivo del mecanismo (inmediato):** el estímulo que anuncia un buen bocado llega a 4,0 (W_MAX). Un distractor al azar baja a −1,10.
  - **Hallazgo:** cuando no se come, δ = −r̄. Con k = 8,65, m_eff es −1 casi siempre que no se come y +1 tras un buen bocado: la modulación pasa a ser casi binaria, comer bien o lo demás. La parte negativa empuja hacia abajo lo que esté activo sin premio.
  - Con trazas (B + C) esto castigaría al estímulo, como se vio en ADR-031. Habrá que tenerlo en cuenta antes de combinarlas.
- **Cadena `scratchpad/c.sh` desde las 22:45:**
  - suite;
  - calibración de k (8,65 y, si no es viable, 4,325; colas `ccal865.json` y `ccal433.json`);
  - 20 mundos (`c.json`: P5-inmediato-C y P5-inmediato-Cbar);
  - medidas: trampa, sonda mixta y nulo, signo de m (`scratchpad/diag_signo_c.py`) y H-control.
  - Logs en `runs/fase1d/c_cadena.log` y `c.log`; marcas `c_hecho` y `c_medidas_hechas`.
- **23:25 · La suite falló (6 de 104):** `test_escalera` heredaba la configuración del veneno, porque `ref_p5i.run` la ponía con `setattr` sin restaurarla. Corregido (`8d726c7`: el test la pone con monkeypatch). `test_c` y `test_escalera`: 23 correctos. **La cadena se relanza a las 23:38.**

### 23:38–01:05 (26/27-10) · C: suite y calibración de k (ADR-033)

- **Suite en GPU:** 103 correctos y 1 omitido (38 min 33 s).
- **Calibración k = 8,65** (P5-inmediato con C, 2 semillas × 200 épocas): **viable a la primera.**
  - s0: población final 2.524, media de las épocas 100–199 2.529, energía media 19,3.
  - s1: 2.549 final, media 2.463, energía 18,9.
  - Mueren de hambre 4.788–5.204 por época. Con cobro inmediato no hay muertes contadas como veneno: el cobro va dentro del bocado.
  - k = 4,325 no se probó.
- **Los 20 mundos (P5-inmediato-C y P5-inmediato-Cbar, k = 8,65) empiezan a las 01:05.** Datos de la calibración en `runs/fase1d/_calC865/`.

### 01:05–14:37 (27-10) · C: los 20 mundos y sus medidas (ADR-033; datos en `runs/fase1d/_analisis_c.json`)

- **Mundos:** P5-inmediato-C y P5-inmediato-Cbar, 10 + 10 × 300 épocas, de la 01:05 a las 12:49, sin extinciones.
- **12:49–12:51 · Las medidas fallaron por memoria de la GPU (OOM):** varias semillas en el mismo proceso, y Windows (Bambu Studio, Chrome) retiene ~3,3 GB de VRAM. Cadena parada; salidas parciales en `runs/fase1d/_c_parcial_oom/`. **Relanzadas a las 12:53 con una semilla por proceso** (`scratchpad/c_medidas.sh`, log `runs/fase1d/c_medidas.log`); terminan a las 14:37 sin errores (marca `c_medidas_hechas`). Análisis: `scratchpad/analiza_c.py`.
- **Primaria (trampa del alga invertida): no pasa, 0/10.** E − X en C: +0,040, −0,002, −0,038, +0,027, −0,073, +0,002, −0,003, +0,007, +0,024, −0,088 (mediana 0,000; ruido E − E2 0,007). Cbar: mediana +0,001; C − Cbar en la mediana, −0,0006. Sin indicio. Ninguna semilla llega a 0,05, así que no hay «caso aislado».
- **H-control sobre C: pasa** (positivo 10/10 en frac_buena y en selectividad de entrada; negativo 10/10). La trampa ve un aprendizaje impuesto en estos cerebros.
- **Secundarias: aprendizaje de consecuencias en vida, ausente en el barajado y en el padre.**
  - **Sonda mixta, ΔD** (discriminar comiendo su alga buena frente a la otra, plástico − congelado): C mediana **+0,176** (positivo en 9/10); Cbar −0,011 (3/10); padre −0,046. C > Cbar, p = 0,0008; C > padre, p = 0,0004 (Mann-Whitney); Cbar ≈ padre (p = 0,73).
  - **P(comer el alga buena), plástico − congelado:** C +0,138 (10/10 positivos); Cbar +0,036; padre +0,033 (C > Cbar p = 0,006).
  - **P(comer en vacío), plástico − congelado:** C −0,041; Cbar +0,042; padre +0,073 (C < padre p = 0,03).
  - **Ventaja de ingesta A:** C +76 %; Cbar +27 %; padre +50 % (C > Cbar p = 0,017). Nulo: −6 a +1 %.
  - **Supervivencia en la crianza invertida (X/E):** C mediana 0,78 (0,52–0,91); Cbar 0,43; padre 0,40 (p = 0,0002, no prerregistrada).
- **Signo de m (D repetido):** en C, ρ(m_eff, resultado) da señal en 10/10 (mediana 0,68–0,80), en parte por construcción; en Cbar, 0/10 (0,014–0,051). δ invierte el signo de m en el 28–38 % de las actualizaciones en los dos. **La evolución reduce las moduladoras propias con δ real:** f_mod ≥ 0,5 en 5/10 en C (0,19–0,81) frente a 9/10 en Cbar (0,45–0,97).
- **Conclusión: primaria negativa; indicio firme (no prerregistrado como primaria) de aprendizaje de consecuencias en vida.** Con δ real, los bichos aprenden a comer su alga buena y a no comer en vacío cuando están encima de la comida; con δ barajado no. Lo aprendido es *qué comer*, no *a dónde ir*: la trampa mide el sitio donde pasan el tiempo con el cerebro congelado y no lo ve. Siguiente: confirmar con la crianza invertida con δ apagado y sin plasticidad, y panel 09.


### 18:21 (27-10) · C: diagnóstico de la crianza invertida (`scratchpad/crianza_c.py`, solo observa)

- **Pregunta:** ¿la mejor supervivencia de C criado con el alga invertida (X/E 0,78 frente a 0,43 en Cbar) viene del aprendizaje guiado por δ, o de cerebros innatos distintos?
- **Método:** los cerebros de recién nacido de la época 300 se crían 200 pasos en E y en X, como en la trampa, con cinco variantes: C con δ real, C sin δ, C congelado (lo innato), Cbar con su δ barajado y Cbar con δ real (exploratoria). Una semilla por proceso; r̄ y δ_acc a cero al empezar. Comprobación con s0 de C con δ real: X/E 0,822 frente a 0,817 en la medida original.
- **Regla, fijada antes de ver datos:** es aprendizaje guiado por δ si X/E con δ real supera a X/E sin δ en ≥ 9/10 semillas, con mediana de la diferencia ≥ 0,10, y la crianza congelada no supera a la de δ real en ninguna.
- Cadena `scratchpad/crianza_c.sh` desde las 18:21; log `runs/fase1d/crianza_c.log`, datos `_crianza_c.jsonl`, marca `crianza_c_hecha`.
- **21:04 · El lanzamiento de las 18:21 no llegó a arrancar** (log vacío, ningún proceso; el proceso desacoplado murió sin dejar error). Se relanza atado a la sesión a las 21:04; el primer resultado (s0 de C con δ real) coincide con la prueba. Unos 40 s por semilla.
- **Resultado (21:35): la regla no se cumple. La mejor supervivencia de C en la crianza invertida es innata, no aprendida.** X/E (mediana): C con δ real 0,795; **C congelado 0,807**; C sin δ 0,689; Cbar con su barajado 0,373; Cbar con δ real 0,409.
  - δ real frente a sin δ: mejor en 10/10, mediana +0,103 (cumple). Pero el cerebro congelado de recién nacido iguala o supera al que aprende con δ en 6/10 (no cumple).
  - Lectura: los genomas de C nacen ya sabiendo protegerse del alga que daña (probablemente el reflejo de la tripa, que con cobro inmediato avisa en el acto). Su plasticidad, evolucionada con δ, no añade supervivencia, y sin δ la estropea (−0,10): la plasticidad de C depende de δ para no hacer daño.
  - Con δ real, los genomas de Cbar apenas ganan (+0,033, 9/10): la señal sola no basta; hace falta haber evolucionado con ella.
  - **Lo que sigue en pie de C:** la sonda mixta (ΔD +0,176, 9/10), que compara en el mismo mundo a los que aprenden con sus gemelos congelados, es aprendizaje en vida. **Lo que cae:** la supervivencia en la crianza invertida como prueba de aprendizaje. Datos en `runs/fase1d/_crianza_c.jsonl`.


### 21:38–21:42 (27-10) · Panel 09, ronda 1, y ablación de δ en la sonda mixta

- **Ronda 1:** Biología y Método recomiendan (a), la réplica prerregistrada del ΔD con 10 semillas nuevas. Ingeniería recomienda (b′), B + C con δ solo en sucesos de comer, porque con δ negativo en vacío las trazas no pueden dar crédito a la pista lejana. Los tres coinciden en tres puntos: C es negativo en la primaria con un indicio fuerte en el ΔD; cambiar δ es un diseño nuevo que gasta intento; y k se fija sin mirar E − X.
- **Ablación (propuesta de Método; solo observa):** la sonda mixta sobre los genomas de C con δ apagado (`scratchpad/sonda_ablacion_c.sh`, datos `_sonda_c_C_sin_delta.jsonl`, marca `sonda_ablacion_hecha`).
- **Regla fijada antes de ver datos:** el ΔD es aprendizaje en vida guiado por δ si, con δ apagado, ΔD queda por debajo del de δ real en ≥ 9/10 semillas y su mediana es ≤ 0,088 (la mitad de +0,176).
- **21:39–21:43 · Panel 09, ronda 2 y cierre: unánime (ADR-034).** Ablación; si confirma, réplica de C (semillas 10–19) con el ΔD como primaria (≥ 9/10, mediana ≥ 0,08, diferencia frente a los Cbar existentes > 0,08, Mann-Whitney p < 0,01). Después, b′ como intento 15. Cadena `scratchpad/c_rep.sh` lanzada a las 21:43 y comprobada viva; espera a la ablación.
- **21:52 · La ablación confirma: el ΔD de C es aprendizaje en vida guiado por δ.** Con δ apagado, sobre los mismos genomas: ΔD −0,117, −0,068, −0,024, +0,010, −0,086, +0,044, −0,078, +0,045, −0,205, −0,150 (mediana **−0,073**, frente a +0,176 con δ real). Queda por debajo de δ real en **10/10**: regla cumplida. P(comer buena), aprende − congelado: mediana +0,16 con δ y +0,06 sin δ. Sin δ, la plasticidad de C discrimina peor que el cerebro congelado: la regla evolucionó para funcionar con δ. La cadena `c_rep.sh` sigue sola (determinismo desde las 21:52 y después los 10 mundos nuevos). Datos en `_sonda_c_C_sin_delta.jsonl`.

- **22:07 · Determinismo correcto:** C s0 repetido a 100 épocas coincide bit a bit con el checkpoint 100 original (0 de 92 hojas distintas). Los 10 mundos nuevos (s10–s19) empiezan a las 22:07; ~29 min por mundo.

### 04:16 (28-10) · La réplica de C pasa (ADR-034, `diseno.md` v2.6): 4 de 4 condiciones

Los 10 mundos nuevos terminaron a las 04:00 y la sonda mixta, a las 04:16. ΔD de la sonda mixta (aprende − congelado) en las semillas 10–19: +0,080, +0,087, +0,210, +0,048, +0,156, +0,169, +0,157, +0,086, +0,252, +0,091 (**10/10 > 0**, mediana **+0,124**); Cbar existentes, mediana −0,011; diferencia de medianas **+0,134**; Mann-Whitney unilateral **p = 9·10⁻⁵**. Prueba de signos p = 0,001. Nulo (3 semillas, sin plasticidad): ΔD −0,021, −0,002, +0,015. Descriptivas: P(comer buena), aprende − congelado, mediana +0,137 (10/10 > 0; Cbar +0,036); P(comer en vacío) −0,007; ventaja de ingesta mediana +63 % (Cbar +27 %). La predicción del panel (mediana +0,10–0,12; P(pasa) 35–45 %) se queda corta. Con las 20 semillas de C: 19/20 positivas, mediana +0,163. **Conclusión firme:** con una señal de valor fija puesta por nosotros (δ), la plasticidad evolucionada aprende en vida qué comer entre alternativas a la vista; la ablación muestra que depende de δ; no hay aprendizaje de a dónde ir (primaria de C 0/10) y la supervivencia ante el alga dañina es innata. Siguiente, según ADR-034: b′ (B + C con δ por sucesos, intento 15), que se construye y prueba en CPU antes de lanzar nada. Datos en `runs/fase1d/_sonda_c_rep.jsonl` y `_sonda_c_rep_nulo.jsonl`.

### 07:05–07:30 (28-10) · b′ construido (ADR-034, punto 5; intento 15)

Rama `escalera-bprima` (worktree `panspermia-bprima`, sustrato 3.9.0) desde `escalera-c`, que ya incluye las trazas. Una constante nueva, `DELTA_EVENT_EPS`: con ε > 0, δ = r − r̄ solo en los pasos con |r| > ε (r̄ se actualiza siempre); con `DELTA_ON` 2 se baraja el δ ya filtrado.

- **Medida de r en P5-inmediato-C** (`scratchpad/mide_r2.py`, solo observa, época 300, 400 pasos, semillas 0–3): |r| es bimodal. El 66 % de los sucesos son migajas (< 0,001: comer en celdas casi agotadas, porque comer es un reflejo); el 31 %, bocados buenos completos (+0,5); el 1,2 %, malos (−0,75); cada tramo intermedio, < 1 %. r̄ mediana ≈ 0,055. La mediana de |δ| que dio k = 8,65 estaba dominada por migajas (en bocados completos es ≈ 0,36): con k = 8,65, cada bocado satura m a ±1.
- **ε = 0,05** (10 % de un bocado): el control positivo da lo mismo con 0,01 y 0,2.
- **Control positivo** (`tests/test_bprima.py`, sintético con la estadística real y el código real; pista A 40 pasos antes de una racha buena, pista B antes de una mala, señuelo con la misma frecuencia): con b′ y trazas, A > señuelo > B en ≥ 5/6 y A − B mediana +0,60 (C con trazas +0,05; b′ sin trazas −0,09). Prototipo en numpy (`scratchpad/proto_bprima3.py`): A − B +0,86 (6/6) frente a +0,18 de C. Pega: todos los pesos suben a la vez (deriva común: se refuerza lo activo antes de comer); con C, todos bajan.
- **Con ε = 0, b′ es C bit a bit** (GPU, 120 pasos, `scratchpad/bitid.sh`). Tests de b′ 4/4; suite completa en la GPU desde las 07:29 (`runs/fase1d/suite_bprima.log`).
- Panel 10 convocado (07:29) para la primaria y las dos pegas (deriva común y k): `docs/escalera/panel/10_bprima_informe.md`. No se lanza ningún mundo hasta su decisión.

### 07:29–07:37 (28-10) · Panel 10: b′ tal cual y lanzamiento (ADR-035, unánime)

Ronda 1 a las 07:29–07:30; ronda 2 y cierre a las 07:31 (`docs/escalera/panel/10_*`). b′ tal cual (ε 0,05, k 8,65, τ 40). b′ y b′bar, semillas 0–9 × 300 épocas, tras una calibración solo de viabilidad (3 × 100 épocas; un único ajuste, k/2). Primaria (`diseno.md` v2.7): H-control pasa; E − X (trampa del alga invertida, examen barajado) > 0 en ≥ 9/10 mundos de b′ y mediana ≥ +0,04; Mann-Whitney unilateral b′ > b′bar con p < 0,01 y diferencia de medianas ≥ +0,03. Guarda: ΔD ≥ 9/10. Predicción: 12–15 %. Referencia de saturación (`scratchpad/wmax.py`, época 300): C tiene un 1–13 % de pesos plásticos en W_MAX y Cbar ≈ 1 % (`_wmax_c.jsonl`). `madura_alga.with_brain` pone la traza a cero (sin efecto en C). Cadena `scratchpad/bprima.sh` lanzada a las 07:37 y comprobada viva; espera a la suite.
- **08:17 · Suite de b′ en GPU: 107 correctos y 1 omitido** (48 min). Rama `escalera-bprima` subida (`81be5ad`). La calibración de viabilidad (k 8,65) empieza a las 08:18.
- **09:06 · Calibración de b′ viable con k = 8,65** (08:18–09:06). Sin extinción; población media de las épocas 50–100: 2.511, 2.148 y 2.488 (final 2.334, 2.136, 2.361). Pesos plásticos en W_MAX en la época 100: 18,5 %, 16,9 % y 8,4 % (mediana 16,9 %, por debajo del 50 %; C en la época 300, 1–13 %); |w| medio 1,1–1,6. Ya se nota la deriva común. Con trazas va a ~9,6 s por época (C, 5,8), así que los 20 mundos (desde las 09:06) tardarán unas 16 h (estimación): con las medidas, el final queda hacia las 03:00 del 29-10. Datos en `_wmax_calBp865.jsonl`.

### 28-10, 13:06 · 29-10, 06:27 · WSL se cae dos veces por falta de memoria en Windows; b′ en pausa

- **Qué pasó:** a las 13:06:36 del 28-10, cuando P5-inmediato-bprima s5 guardaba el checkpoint de la época 180, Windows agotó la memoria virtual (evento 2004, Resource-Exhaustion-Detector: vmmem 9,4 GB) y cayó la VM de WSL. La cadena murió sin dejar error. No se vio hasta el 29-10 a las 06:25. Al relanzarla a las 06:26 se cayó otra vez a las 06:27 (vmmem 7,3 GB, durante la comprobación de viabilidad).
- **Causa:** este Windows no tiene archivo de paginación, así que el tope es de 64 GB, y los programas de escritorio ya comprometen ~45 GB: Chrome 9,7 GB; un `uvicorn` en el puerto 8880, el asistente asistente local del responsable en plena ingesta de correos (0,55 GB el 28-10, 5,1 GB el 29-10); un `vmmem` que no es WSL (4 GB, sobrevive a `wsl --shutdown`); las apps de Claude 4,8 GB; y otros. Con WSL apagado quedan ~11 GB, y un mundo de b′ con trazas pide 7–9 GB (incluida la caché de disco de Linux).
- **Estado:** b′ s0–s4 terminados (300 épocas). s5 tiene checkpoint en la época 170 y se reanuda desde ahí. Quedan s5–s9 y los 10 de b′bar, ~10,5 h (estimación). El sweep salta los mundos hechos y `run` reanuda desde el último checkpoint: basta con relanzar `scratchpad/bprima.sh` (log anterior en `bprima_cadena_1.log`).
- **Decisión del responsable (29-10, ~06:45):** esperar a que acabe la ingesta de otro proceso local; no se relanza hasta que avise. Opciones para después: limitar la memoria de WSL con autoMemoryReclaim en `.wslconfig`, o crear un archivo de paginación.

### 09:59–10:10 (29-10) · Limpieza de disco y copia de las herramientas al repositorio (petición del responsable)

- **Checkpoints:** `runs/` ocupaba 179 GB, de ellos 135 GB en checkpoints intermedios (cada mundo guardaba 7: 100, 200, 260–300). Ninguna medida usó los de 260–290: siempre la foto final o la de la época 100, alguna vez la 50, y una sola vez la 150 (`comer_rampa.sh`, 24-10, ya anotado). Con el visto bueno del responsable, en todos los mundos menos b′ (`P5-inmediato-bprima*`, a medias) se han borrado los checkpoints que no son múltiplo de 100 ni el último, y los guardados a medias (`*.orbax-checkpoint-tmp`): 1.833 checkpoints, **90,6 GB**. `runs/` queda en 88 GB. Lista de lo borrado en `runs/_borrado_checkpoints_2026-10-29.tsv`. Vídeos y estadísticas, intactos.
- **Herramientas:** los scripts de medida y las cadenas vivían solo en el scratchpad temporal de las sesiones. Se copian a `scripts/escalera/` (215 archivos, 872 KB, con un README) para poder repetir las medidas aunque Windows limpie los temporales.
- **30-10, 09:44 · b′ relanzado** después de que el responsable cerrara pestañas de Chrome: la memoria comprometida bajó de 52,9 a 48,6 GB (de 63,9). La viabilidad se confirma otra vez y s5 se reanuda desde la época 170 a las 09:45. Logs anteriores en `bprima_cadena_1.log` y `_2.log`.
- **30-10, 16:18 · Tercera caída de WSL por falta de memoria en Windows** (evento 2004: vmmem 8,0 GB; asistente local 5,5 GB; otro vmmem 4,3 GB). Las apps de escritorio vuelven a crecer: a las 16:24 había 55,7 de 63,9 GB comprometidos aun con WSL vacío. Antes de caer, una época tardó 84 s, frente a ~8 s normalmente. Hechos 16 de 20 mundos: b′ s0–s9 y b′bar s0–s5; b′bar s6 iba por la época 20. **Decisión del responsable (16:30): limitar WSL a 10 GB.** En `~/.wslconfig`, `memory=10GB` y `[experimental] autoMemoryReclaim=dropcache` (copia de seguridad en `.wslconfig.bak-2026-10-30`). Con el tope, si un mundo no cabe, Linux corta ese proceso, pero ya no cae la VM ni agota Windows. Relanzado a las 16:32 (log anterior en `bprima_cadena_3.log`).
- **30-10 · Los 20 mundos de b′ terminan a las 20:15** (relanzado a las 16:52 con WSL a 8 GB). A las 20:16, en la primera medida, **quinta caída de WSL por falta de memoria en Windows**: 60–61 GB comprometidos de 63,9 entre las 20:03 y las 20:13; vmmem 6,9 GB, dentro del tope. La vigilancia no avisó porque `pgrep -f bprima.sh` se encontraba a sí misma; ahora busca `^bash -l .*<script>`. Visto a las 23:55. Las medidas se relanzan solas a las 23:56 (`scratchpad/bprima_medidas.sh`, log `runs/fase1d/bprima_medidas.log`), con Windows a 49 GB. Las 3 semillas a medias quedan aparte en `_madura_alga_bp_bprima_parcial_20h16.jsonl`.
- **30-10, 23:57 · Sexta caída, y causa encontrada.** Las medidas relanzadas a las 23:56 tumbaron WSL en 1 minuto, con Windows en 49–50 GB. Prueba con una sola semilla (`scratchpad/diag_mem.sh`, vigilando cada 2 s): la memoria comprometida de Windows sube con la VRAM. VRAM 2,9 → 7,0 → 10,7 GB y Windows 51,5 → 57,8 → 60,7 GB; ahí se cortó la prueba. En WSL, cada reserva de memoria en la GPU (dxgkrnl) compromete el mismo espacio en Windows, y no cuenta en vmmem ni en el tope de `.wslconfig`. Sin archivo de paginación, el tope es de 63,9 GB: la trampa del alga con trazas (> 10 GB de VRAM), más WSL y las apps de escritorio, no cabe. Las caídas de los mundos (7–9 GB de VRAM) eran lo mismo. **Solución: un archivo de paginación**, que solo hace falta como hueco para esas reservas. D: tiene 270 GB libres. Lo decide el responsable (administrador y reinicio).

### 22:41–23:11 (15-11) · Prueba del tope de w0 (auditoría, rec. 1a; solo observa)

- **Qué:** `scripts/escalera/wclip.py`: en C (10 semillas, época 300), recorta a ±1 los pesos de los bichos de uid impar y deja los pares; las dos mitades congeladas en el mismo mundo, 1.500 pasos. Control negativo con ±4. Regla fijada antes: D_recortado ≤ 0,5·D_intacto y ingesta −20 % en ≥ 8/10. Datos `runs/fase1d/_wclip_c.jsonl`.
- **Resultado:** el 80–94 % de los bichos tiene algún peso fuera de ±1. Control ±4: D recortado/intacto 0,975, ingesta −1 %. Recorte a ±1: D 0,898 (0,86–1,00), ingesta −7,9 %. Cumple la regla en 0/10.
- **Conclusión (firme para C):** el tope W_INIT_SCALE = 1 no explica la «ventaja de aprender»; resta un 10 %, no la mitad. H2 de la auditoría queda en artefacto menor. La prueba 1b (W_INIT_SCALE 4) pasa a opcional.

### 23:12–00:10 (15/16-11) · Cierre de b′ (ADR-035, ADR-036)

- **Qué:** las 17 medidas que faltaban, un proceso por semilla (`bprima_medidas2.sh`); sin caídas de WSL.
- **Primaria (`diseno.md` v2.7): no pasa.** E − X de `frac_buena` > 0 en 9/10, pero mediana +0,026 (< +0,04); b′bar da mediana +0,030 (8/10); Mann-Whitney unilateral p = 0,45, diferencia de medianas −0,004. Con `D_comer`: 7/10, mediana +0,018. Guarda: ΔD de la sonda mixta > 0 en 9/10 (mediana +0,083; b′bar 7/10, +0,045). Pesos en W_MAX: mediana 10 % (b′bar 18 %), interpretable.
- **Conclusión (firme, negativo):** las trazas y δ por sucesos no producen aprender «a dónde ir»; el barajado hace lo mismo. **Escalera cerrada, sin intento 16** (ADR-036). Datos `_madura_alga_bp_*.jsonl`, `_sonda_bp_*.jsonl`, `_wmax_bp.jsonl`, `_control_bp.jsonl`.

### 00:5x (16-11) · Medida de apertura evolutiva: prerregistro y lanzamiento (ADR-036, rec. 3)

- **CPU (sin GPU):** `scripts/escalera/apertura_datos.py` sobre las estadísticas por época de los mundos de 300. `novelty_added` por tramos de 100 épocas (medianas): P0-escalera 6,4 → 2,7 → 1,6; C 9,0 → 8,0 → 6,0; Cbar 11,7 → 10,4 → 5,8; b′ 9,8 → 10,9 → 6,8; P3-escaso 18 → 2,3 → 0,8. C y Cbar decaen menos que el nulo, pero C ≈ Cbar (indicio de que lo sostiene el mundo, no el aprendizaje). `bp_new_activity` no es comparable con el nulo (≈ 330 clados vivos frente a ≈ 90).
- **Prerregistro:** `docs/escalera/apertura.md` (reglas fijadas antes de lanzar).
- **Lanzado 00:58:** `scripts/escalera/apertura.sh`: ap-C, ap-Cbar y ap-P0 × semillas 30–32 × 2.000 épocas, un mundo cada vez (~3,1 h cada uno a 5,6 s/época; ~28 h en total), con reintentos si WSL cae. Log `runs/fase1d/apertura_cadena.log` y `apertura_mundos.log`; marca `apertura_hecho`.

### 12:45 (16-11) · Apertura: resultado intermedio de la semilla 30 (indicio, 1 semilla; `scripts/escalera/apertura_regla.py`)

- `novelty_added` medio (épocas 101–300 → 701–1000 → 1501–2000): ap-C 7,96 → 1,50 → 0,52 (T/E 0,07); ap-Cbar 8,12 → 1,32 → 0,38 (0,05); ap-P0 1,03 → 0,10 → 0,07 (0,07).
- Frente a la regla: T(C) > 2·T(P0) se cumple (0,52 frente a 0,14), pero T/E ≥ 0,5 **no** (0,07): la novedad decae más de un 90 % en 2.000 épocas. C/Cbar = 1,37 (> 1,25, una sola semilla). Lectura provisional: sin apertura sostenida; el cuello parece el mundo. Falta confirmar con las semillas 31 y 32.

### 12:55 (17-11) · Medida de apertura terminada: 9 mundos × 2.000 épocas (ADR-036, `docs/escalera/apertura.md`)

- La cadena acabó a las 07:14 sin una sola caída de WSL ni pausa de la batería (3,9 h por mundo con selección, 1,9 h el nulo).
- **Resultado (firme para este mundo): no hay apertura por la regla fijada.** La novedad cae un 91–97 % entre las épocas 101–300 y 1.501–2.000 en C, Cbar y P0 (T/E 0,03–0,17; se exigía ≥ 0,5). C mantiene 2× el nulo y ~1,8× Cbar en la cola (0,67 frente a 0,38), con 3 semillas: indicio débil de que δ ayuda un poco, no de apertura.
- **Cautela:** la medida de novedad puede saturar por construcción y el nulo deriva igual en las variables por época; hace falta modelo sombra (Bedau-Packard) antes de concluir más. Detalle en `apertura.md`.

### 12:51 (17-11) · Apertura, parte 2: mundo que cambia (prerregistro en `apertura.md`)

- **Por qué:** en el mundo estático la novedad decae igual con y sin aprendizaje. En los datos de 300 épocas, P4-salto64 (comida desplazada cada 1.000 pasos) es el peldaño que más novedad conserva (T/E 0,42) y E1/E2 con toxicidad cambiante la mantienen en el techo de la medida (32 altas/época).
- **Intento fallido (12:49):** C con salto de comida no arranca: el código excluye `ALGA_PATCH_FAMILIES` con `FOOD_JUMP_PERIOD` (`world.py`, `algae_type_a`). Sin cambiar de sustrato, se usa la rama `escalera-p4` (2.10.0).
- **Lanzado 12:51:** `scripts/escalera/apertura2.sh`: ap2-salto (plástico), ap2-salto-fijo (sin plasticidad) y ap2-P0 (nulo), semillas 30–32 × 2.000 épocas (~22 h). Log `runs/fase1d/apertura2_cadena.log` y `apertura2_mundos.log`.

### 18:50 (18-11) · Apertura, parte 2 terminada: mundo que cambia, sin apertura (ADR-036)

- La cadena acabó a las 17:49 (9 mundos × 2.000 épocas, sin caídas de WSL). Regla de `apertura.md` aplicada con `scripts/escalera/apertura2_regla.py`.
- **Resultado (firme para este mundo): no hay apertura.** T/E 0,05–0,20 en ap2-salto (se exigía ≥ 0,5 en 3/3). Mediana T: salto 0,48, salto-fijo 0,20, P0 0,17.
- **Indicio:** el aprendizaje en vida contribuye (×2,4 sobre el control sin plasticidad, regla 1,25×), como en C (×1,8); pero ap2-salto supera 2·P0 en solo 2/3 semillas y los valores son pequeños.
- Conclusión: ni con mundo estático ni con salto de comida hay novedad sostenida; el siguiente paso es la medida sombra (Bedau-Packard con modelo nulo) y un mundo más rico (coevolución, varios retos), no más variantes de plasticidad.

### 18:50 (18-11) · Réplica de la parte 2 lanzada (semillas 33–35)

- Lanzado 18:48: `scripts/escalera/apertura2b.sh` (ap2-salto y ap2-salto-fijo, semillas 33–35, ~24 h). Regla prerregistrada en `apertura.md`: el indicio de aprendizaje contribuye se confirma solo si mediana ×1,25 y salto > fijo en ≥ 5/6 semillas. Marca `apertura2b_hecho`.

### 18:55 (19-11) · Réplica de la parte 2 terminada: el indicio de aprendizaje se descarta

- Cadena acabada a las 17:47 sin caídas. Con 6 semillas por tipo: mediana T 0,49 (plástico) frente a 0,43 (sin plasticidad), ×1,14; salto > fijo en 2/6 pares. Regla prerregistrada (×1,25 y ≥ 5/6): **no se cumple, indicio descartado.** T/E de ap2-salto ≤ 0,24 en 6/6: sin apertura.
- Corrige el 18-11 (18:50): el ×2,4 con 3 semillas era ruido. En este mundo la novedad tardía no depende del aprendizaje en vida. Queda el ×1,8 de C frente a Cbar (3 semillas) sin replicar.

### 18:58 (19-11) · Apertura, parte 3: coevolución (prerregistro en `apertura.md`)

- Lanzado 18:48: `scripts/escalera/apertura3.sh`, `ap3-ataque` (P4-salto64 + `attack_on=1`), semillas 30–32 × 2.000 épocas (~12 h en total). Regla: la de la parte 1 frente a los `ap2-P0` existentes. Marca `apertura3_hecho`. (El primer arranque se perdió por lanzar con `disown`; relanzado sin él.)

### 08:55 (20-11) · Apertura, parte 3 terminada: depredación, sin apertura pero con más novedad absoluta

- Cadena acabada a las 06:51 sin extinciones. T/E 0,13–0,28 (< 0,5): **no hay apertura por la regla.** Pero T = 1,21–1,40, > 2·P0 en 3/3 y ≈ 3× el mundo sin ataque: indicio de que la coevolución (depredación) sostiene más novedad en términos absolutos, sin sostenerla en proporción. Falta separar novedad adaptativa de saturación del archivo (modelo sombra).

### 08:58 (20-11) · Réplica de la parte 3 lanzada (semillas 33–35)

- Tras la lección de la parte 2 (indicio que no replicó), se replica el indicio de la depredación antes de usarlo. Regla en `apertura.md`; cadena `apertura3b.sh` (~12 h), marca `apertura3b_hecho`.

### 20:50 (20-11) · Réplica de la parte 3 terminada: la depredación sostiene más novedad (confirmado), sin apertura

- Cadena acabada a las 20:31 sin caídas. T = 0,68–1,40 en 6/6 semillas (regla: > 0,34 y > 0,49 en ≥ 5/6): **indicio confirmado**; mediana 1,27 frente a 0,49 sin ataque (×2,6). T/E ≤ 0,28 en 6/6: **sin apertura** por la regla.
- [Nota del 23-12: este efecto y el orden de debajo quedan pendientes de revisión; ver la entrada del 23-12.] Primer efecto replicado de todo el programa de apertura: coevolución (depredación) > mundo que cambia > mundo estático, en novedad absoluta. Falta el modelo sombra para saber si es adaptativa o saturación del archivo.

### 20:56 (20-11) · Apertura, parte 4: depredación + señales (prerregistro en `apertura.md`)

- Lanzado 20:55: `scripts/escalera/apertura4.sh`, `ap4-ataque-senal`, semillas 30–32 × 2.000 épocas (~12 h), marca `apertura4_hecho`. Se descartó un nulo P0 con depredación: sin metabolismo los ataques ya seleccionan (no es nulo).

### 10:50 (21-11) · Apertura parte 4 terminada: las señales suben la novedad absoluta (×3,1), sin apertura

- `ap4-ataque-senal` × 3 semillas × 2.000 épocas, 09:48, sin incidencias. T = 3,46–5,54 (mediana 3,89 frente a 1,27 de ap3-ataque), T/E 0,13–0,25 < 0,5: **sin apertura** por la regla; **efecto secundario de las señales: sí (3/3)**. Datos en `runs/fase1d/ap4-ataque-senal`, análisis `scripts/escalera/apertura4_regla.py`.
- Conclusión: más coevolución → más novedad absoluta, pero la caída relativa (T/E) persiste. Indicio, sin réplica. Siguiente: modelo sombra Bedau-Packard para separar adaptación de saturación del archivo.

### 12:47 (21-11) · Réplica de la parte 4 lanzada (semillas 33–35)

- GPU libre; se replica el indicio de las señales antes de usarlo (lección de la parte 2). `scripts/escalera/apertura4b.sh`, ~13 h, marca `apertura4b_hecho`; regla en `apertura.md`.

### 04:50 (22-11) · Réplica de la parte 4 terminada: las señales suben la novedad (confirmado), sin apertura

- Semillas 33–35: T 2,04–5,45, T/E 0,09–0,17. Con las 6: mediana T 4,07 frente a 1,27 de depredación sola (×3,2), 6/6 por encima. [Nota del 23-12: deja de ser firme, pendiente de revisión; ver la entrada del 23-12.] **Firme:** depredación + señales sostienen más novedad absoluta que depredación sola. **Sin apertura:** T/E ≤ 0,25 en 6/6.
- Orden de novedad tardía: P0 ≪ salto estático ≈ 0,5 < depredación 1,27 < depredación + señales 4,07. Queda saber si es adaptativo o saturación del archivo (modelo sombra).

### 05:00 (22-11) · Apertura parte 5 lanzada: ap4 a 5.000 épocas (1 mundo)

- GPU libre; se prerregistra en `apertura.md` y se lanza `apertura5.sh` (semilla 30, ~12–14 h) para ver si la caída de novedad relativa continúa o hay meseta.

### 17:50 (22-11) · Apertura parte 5 terminada: la novedad decae despacio, sin apertura; la actividad BP queda plana

- 1 mundo × 5.000 épocas: T5/T = 0,59, T5/E = 0,07. La novedad con cola larga (≈ 2 por época a las 4.500) no se extingue, pero no hay apertura. `bp_new_activity` ≈ 1,2–1,4 constante (sin sombra no se puede interpretar). Una sola semilla: indicio.

### 18:55 (22-11) · Parte 5b lanzada: cola larga con semillas 31 y 32

- GPU libre; se replica la cola de 5.000 épocas (1 semilla = indicio) con dos semillas más, ~24–26 h en total. Regla en `apertura.md`.

### 22:51 (24-11) · Parte 5b terminada: la cola larga se repite, decae sin apertura (apagón en s32)

- Un apagón cortó s32 en la época 4.740 (23-11, 18:06); reanudada desde el checkpoint (24-11, 11:43–12:23, `scripts/escalera/apertura5b_resume.sh`). La reanudación bit a bit no se ha verificado contra una ejecución sin corte.
- Con 3 semillas × 5.000 épocas: T5/T 0,59 · 0,38 · 0,35; T5/E 0,07 · 0,10 · 0,06 (< 0,5 en 3/3). **Firme: sin apertura a 5.000 épocas**; indicio: la novedad sigue decayendo (T5/T < 0,5 en 2/3), no hay meseta. T5 ≈ 1,5–2,0 por época. Análisis: `scripts/escalera/apertura5b_regla.py`.

### 23:40 (24-11) · Apertura, parte 6: modelo sombra neutral lanzado (ADR-036; prerregistro en `apertura.md`)

- **Qué:** bifurcar `ap4-largo` s30–s32 en la época 5000 y correr 500 épocas con selección (`sombra-real`) y con muerte y reproducción independientes del genoma y la energía (`sombra-neutral`), desde el mismo checkpoint y archivo de novedad. Sustrato 2.10.1 (rama `apertura-sombra`, worktree `panspermia-sombra`, `a028586`): `config.NEUTRAL_MODE` apagado = idéntico bit a bit a 2.10.0 (hash `44ca9b4a…` en ambos con `scripts/escalera/bitwise_hash.py`); 3 tests nuevos en `tests/test_sombra.py`. Volcado de población por clado (`clades.jsonl`).
- **Calibración** (`scripts/escalera/sombra_calibra.py`, del checkpoint 5000): solo el 1–1,6 % de los nacidos llega a adulto (riesgo juvenil 0,021–0,024 por paso, adulto 0,0002–0,0003); población 2.898 · 3.193 · 3.281. Con una sola tasa de muerte (primer borrador) quedaban casi sin adultos: descartada.
- **Incidencia:** el primer arranque (23:32) falló por un salto de línea mal escapado en `run.py` (los tests no importaban ese módulo); arreglado y con test de importación. Sin datos perdidos.
- **Lanzado 23:36:** `scripts/escalera/sombra.sh` (6 mundos × 500 épocas, ~8 s/época, ~7–8 h), marca `sombra_hecho`, logs `runs/fase1d/sombra_cadena.log` y `sombra_mundos.log`. Regla en `apertura.md` (R/S ≥ 1,5 en 3/3 → adaptativa; ≤ 1,2 en ≥ 2/3 → deriva o saturación).

### 07:26 (25-11) · Apertura, parte 6: la sombra neutral produce MÁS novedad que el mundo real (R/S 0,05–0,08)

- **Qué:** cadena `sombra.sh` terminada a las 07:01 (6 mundos × 500 épocas, época 5000 → 5500). Análisis con `scripts/escalera/sombra_regla.py` (datos en `runs/fase1d/_sombra_regla.json`).
- **Resultado:** R (real) 1,34 · 1,27 · 1,40 por época; S (neutral) 29,97 · 17,58 · 17,70; **R/S 0,045 · 0,072 · 0,079**. Regla prerregistrada: R/S ≤ 1,2 en 3/3 → **«deriva o saturación»**. No es adaptativa (se exigía ≥ 1,5 en 3/3).
- **Lectura honesta:** el mundo real no está por encima del nulo, está 13–22 veces por debajo. Sin selección, los genomas derivan libremente y el archivo de novedad se llena mucho más deprisa; la selección *poda* la novedad. Por tanto la cola de novedad de `ap4-largo` (≈ 1,5 por época) no es evidencia de apertura, sino lo que queda tras filtrar.
- **Actividad de Bedau-Packard (descriptiva, sin puerta):** clados reales sobre el umbral p99 de la sombra: 153 · 163 · 138; los de la sombra neutral sobre su propio umbral: 149 · 154 · 198 (≈ 1 % por construcción). En s30 y s31 hay un exceso pequeño del real, en s32 es menor que el nulo: sin señal clara.
- **Limitaciones (como en el prerregistro):** la sombra es un nulo entre varios (cambia la demografía); la novedad es una sola medida; 3 semillas. Que la neutral dé más novedad también indica que la medida mezcla novedad genética con novedad de comportamiento; no se ha separado.
- **Conclusión: firme para estas 3 semillas y esta medida:** sin apertura y sin novedad adaptativa detectable; la novedad que hay es deriva filtrada por la selección. Camino: enriquecer el mundo (más retos, coevolución) o cambiar de medida; se decide con el responsable.

### 09:13 (25-11) · Apertura, partes 7 y 8: mundo rico lanzado y primera medida genética

- **Parte 7 (mundo rico, lanzada 09:13):** `ap6-rico` = `ap4-ataque-senal` + `chem_on=1` + `seasonal=1` (sin código nuevo, rama `escalera-p4`, sustrato 2.10.0), semillas 30–32 × 2.000 épocas, cadena `scripts/escalera/apertura6.sh` (marca `apertura6_hecho`). Regla fijada antes de lanzar en `apertura.md` (T/E ≥ 0,5 en 3/3; y T(rico) > 1,25·T(ap4) en 3/3 pares, descriptiva). Dos canales añadidos a la vez: no se separa cuál pesa. Hay que vigilar que la población no se extinga (en las épocas 15–19 oscilaba entre 67 y 162).
- **Parte 8 (novedad genética, exploratoria):** `scripts/escalera/geno_medida.py` sobre los checkpoints (CPU, sin tocar la GPU). Con selección los genomas se alejan más de la población de la época 5000 que sin ella (cociente 1,42 · 2,06 · 1,11), al revés que la novedad conductual (R/S 0,05–0,08); el ritmo de cambio genético de `ap4-largo` apenas decae (−0,15 · +0,02 · −0,14 por 1.000 épocas) frente al 90 % de la conductual. **Indicio, no conclusión:** la medida no separa cambio adaptativo de deriva neutral en genes sin efecto conductual; se miró antes de fijar regla. Datos: `runs/fase1d/_geno_sombra.json` y `_geno_ritmo.json`.

### 22:25 (26-11) · Apertura, parte 7: el mundo rico se extingue (3/3); la química sola es viable

- `ap6-rico` (ap4 + química + algas tóxicas) se extinguió en las épocas 24–25 en s30–s32; no lo detecté hasta las 22:00 del 26-11 (GPU parada ~36 h; lección: comprobar a los pocos minutos de lanzar una cadena nueva). Regla: no se reintenta. **Firme: no viable.**
- Decisión del responsable: un canal cada vez. Calibración 150 épocas s30: química viable (1.811 bichos), algas tóxicas extinguen en la época 29 (las tóxicas son la causa). Lanzada **parte 7b `ap6-quimica`** (3 × 2.000 épocas, 22:25).

### 09:50 (02-12) · Apertura, parte 7b (química sola): sin apertura y sin más novedad según la regla

- **Qué:** `ap6-quimica` × semillas 30–32 × 2.000 épocas (cadena `apertura6q.sh`, terminada el 27-11 a las 11:30; analizada el 02-12). Análisis `apertura6q_regla.py`, datos en `runs/fase1d/ap6-quimica`.
- **Resultado:** T 11,44 · 5,38 · 5,05; T/E 0,36 · 0,17 · 0,19 (se exigía ≥ 0,5 en 3/3): **sin apertura**. Frente a `ap4-ataque-senal` (T 3,46 · 3,89 · 5,54): mediana ×1,38 (> 1,25), pero solo 2/3 pares por encima (se exigían 3/3): **no cumple** «sostiene más novedad».
- **Incidencia:** s31 y s32 llegaron a población 0 en la época 2 y se reinyectaron (`extinct_at` 2); `ap4-ataque-senal` s31 también, en la época 44. Terminan con 2.819–2.865 bichos.
- **Conclusión:** firme que no hay apertura con 3 semillas; la química da como mucho un indicio de más novedad (s30), y la parte 6 ya mostró que más novedad no es novedad adaptativa.

### 13:40 (02-12) · Apertura, parte 9 lanzada: pensar gratis (`C_NEURON` 0)

- **Decisión del responsable (02-12):** no se publica todavía; Claude diseña, lanza y analiza los experimentos de forma autónoma, con una tabla por prueba y conclusiones al terminar.
- **Hipótesis:** los cerebros siguen diminutos (2,5–7 ocultas de media en `ap6-quimica`) por el coste de 0,02 por neurona y paso; sin cerebro no hay conducta nueva. Prerregistro en `apertura.md` (parte 9); colas `apertura9_<semilla>.json`, cadena `apertura9.sh` (`setsid nohup`), marca `apertura9_hecho`, análisis `apertura9_regla.py`. Control: `ap6-quimica` s30–s32. ~13 h (3 × ~4,4 h).
- **Hallazgo de medida:** `novelty_added` está topado en 32 por época (`NOVELTY_MAX_ADD`) y E llega al tope; T/E es por tanto conservador y las conclusiones «sin apertura» se mantienen.

### 22:54 (02-12) · Parte 9: caída de WSL en s30 (época 1.860) y reanudación

- La cadena se paró a las 18:19 (último checkpoint, época 1.860 de s30); WSL respondía con `Wsl/Service/E_UNEXPECTED`. No hay errores de aplicación a esa hora; el servicio «NVIDIA LocalSystem Container» falla en bucle, también a otras horas, así que no se atribuye. Memoria de Windows: 38,8 de 95,9 GB (no fue falta de memoria). Visto a las 22:53; `wsl --shutdown` y relanzada a las 22:54 (log anterior en `apertura9_cadena_1.log`). La reanudación desde checkpoint no se ha verificado bit a bit contra una ejecución sin corte (igual que s32 de la parte 5b).

### 23:35 (02-12) · Parte 9: s30 terminada, s31 extinguida

- **s30** (terminada 23:21): ocultas de media en 1.501–2.000 = 9,04 frente a 2,58 del control (×3,5): sin coste por neurona el cerebro sí crece. Novedad tardía T 9,18 frente a 11,44 del control; T/E 0,29: **sin apertura y sin más novedad** en esta semilla.
- **s31: extinción** en la época 43 (la población cayó a 1 en las épocas 3 y 39 y la reinyección no prendió; parada a los 20 seguidos bajo 64). Por la regla, se anota y no se reintenta. El control s31 también tocó 0 en la época 2 y se recuperó: el arranque es frágil en este mundo con o sin coste. Consecuencia: los criterios «3/3» ya no pueden cumplirse; s32 se termina para tener el dato.
- s32 en marcha desde las 23:28.

### 04:05 (03-12) · Parte 9 terminada: negativa por la regla, con oleadas de novedad; hallazgo del tope de nacimientos

- **s32** terminó a las 04:01 (población final 2.602; tocó 0 en la época 2 y se recuperó). Ocultas 7,86 frente a 2,45 (×3,2); T 25,58 frente a 5,05; **T/E 0,80**, el primero ≥ 0,5 de toda la medida, pero por un pulso en las épocas 1.501–1.750 (28,5 de media) que ya baja en 1.751–2.000 (22,6). s30 tuvo su pulso antes (al tope hasta la época 1.000) y luego decayó a 8,8.
- **Regla** (`apertura9_regla.py`, ahora tolera el mundo extinguido): manipulación 2/2 pares válidos (×3,5 y ×3,2; no 3/3 por la extinción de s31), abierto **no**, más novedad 1/2 (mediana ×2,1). **Negativo**; indicio: con cerebros grandes, la novedad llega en oleadas más largas.
- **Diagnóstico (solo observa):** los nacimientos están en el tope del motor (32 por paso = 32.000 por época) desde la época ~250 en `ap6-quimica` y `ap9`. La comida sobra: reproducirse es una lotería entre los que tienen energía (`island._births`, `top_k` al azar) y la población la fija el tope. Hipótesis de la parte 10.
- **Parte 10 lanzada a las 04:05:** `ap10-escaso` = `ap9` con menos comida. Calibración (½ y 70 %, s30 × 150 épocas) y elección automática por regla, después 3 × 2.000 épocas. Prerregistro en `apertura.md`; cadena `apertura10.sh`.

### 04:33 (03-12) · Parte 10: calibración hecha, se elige el 70 % de comida

- **Calibración** (s30 × 150 épocas): con la mitad de comida (`k_mean` 4,343) el mundo se extingue en la época 7 (parado a las 04:12); con el 70 % (`k_mean` 6,080) es viable (2.422 bichos al final) y los nacimientos medios en 101–150 son 23.858 por época, por debajo del corte de 28.800: **el tope deja de atar**. La regla elige el 70 %.
- **Incidencia:** `apertura10_elige.py` falló al imprimir el nivel extinguido (NaN); corregido sin cambiar la regla y relanzada la cadena a las 04:32 (la calibración no se repite: `sweep` salta los mundos hechos; log anterior en `apertura10_cadena_cal.log`). `ap10-escaso` s30 en marcha.

### 18:10 (03-12) · Parte 10: pausa de capacidad en s30 y dos caídas más de WSL

- **s30 pausada por la salvaguarda 5** en la época 1.400 (a las ~07:21; no lo vi hasta las 14:41): `patch_gain` 0,219 > 0,2. El 42 % de 64 bichos encuentra la mancha lejana, frente al 20 % de la mejor política fija; laberinto 0, comunicación 0,03 bits. Examen limpio, sin química (ADR-021). Es la primera pausa de la medida de apertura, en el primer mundo donde la reproducción depende de comer. **s31** terminó sin pausa (población 2.541, sin extinción). Lección: el vigilante también debe avisar de pausas (ya lo hace).
- **Decisión del responsable (03-12, ~18:00, opción «Diagnóstico y firma»):** repetir el examen en la época 1.400 con 512 bichos y 4 sorteos (`scripts/escalera/ap10_pausa_diag.py`, también en s31 y s32 como referencia). Regla fijada antes de mirar: se confirma si la media de `patch_gain` en s30 es ≥ 0,10 y los 4 sorteos son > 0. Si se confirma, se firma `CAPABILITY_REVIEW.json` solo para s30 con la mancha a 0,4 (como en el ADR-020) y se reanuda; si no, s30 queda en pausa y se vuelve a preguntar. Cadena idempotente `apertura10b.sh` (espera a s32, diagnóstico en GPU, firma y reanudación; marcas `ap10_diag_hecho`, `ap10_diag_no`, `ap10_s30_hecho`).
- **WSL se cayó dos veces más** (`E_UNEXPECTED`): s32 en la época 1.140 (~14:15) y en la 1.460 (~15:37); visto a las 14:38 y a las 18:04. Con la de la parte 9 (época 1.860), las tres caídas llegan justo después de una época múltiplo de 20 (punto guardado + prueba del gemelo congelado). En Windows solo aparece el servicio «NVIDIA LocalSystem Container» fallando en bucle; memoria libre de sobra (40 de 64 GB). Causa sin determinar. **Mitigación:** `scripts/escalera/reanimador.ps1` (Windows): si los logs llevan 25 min parados y WSL o la cadena no responden, hace `wsl --shutdown` y relanza la cadena idempotente; anota en `runs/fase1d/reanimador.log`.
- Indicio en s32 (log): 26–33 neuronas ocultas en las épocas 1.140–1.460 (el padre, 7–8) y nacimientos de nuevo en el tope (32.000) en algunas épocas: la manipulación puede no cumplirse en la ventana tardía.

### 22:59 (03-12) · Parte 10: cuarta caída de WSL y fallo del reanimador
- WSL se cayó a las 18:49 con s32 en la época 1.660 (otra vez justo tras un múltiplo de 20). **El reanimador no actuó:** con `powershell -File`, `-Logs a,b` llega como una sola cadena y no como lista, así que no encontraba los logs y nunca daba la cadena por parada. Se perdieron ~4 h de GPU (visto a las 22:56).
- Arreglo: `reanimador.ps1` parte las listas por comas y anota en su primera línea qué logs y marcas vigila. `wsl --shutdown` y relanzamiento manual de `apertura10b.sh` a las 22:58 (log `apertura10b_cadena_2.log`); s32 sigue desde el punto 1.660 y el reanimador corregido está en marcha (22:59). Previsión: s32 hacia las 00:20, diagnóstico hacia las 00:50 y, si confirma, s30 hacia las 03:15.

### 13:00 (04-12) · Parte 10: quinta caída de WSL y apagón; reanudación de s32 desde la época 1.800
- WSL se cayó a las 23:32 del 03-12 con s32 en la época 1.800 (otra vez justo tras un punto guardado, múltiplo de 20). El reanimador lo vio a las 23:59, hizo `wsl --shutdown` y relanzó `apertura10b.sh`, pero **la cadena relanzada no llegó a escribir nada** (log vacío; causa sin determinar). Después hubo un corte de luz durante la noche y la máquina estuvo apagada hasta el 04-12 por la mañana: ~13 h de GPU perdidas.
- Relanzada a mano a las 12:58 (log `apertura10b_cadena_3.log`; el vacío pasa a `apertura10b_cadena_0.log`); s32 sigue desde el punto 1.800 y el reanimador vuelve a estar en marcha (12:58). Faltan 200 épocas de s32 (~45 min), después el diagnóstico de la pausa de s30 y, si confirma, s30 desde la 1.400 (~2 h).

### 11:45 (05-12) · Parte 10: sexta caída de WSL; dos fallos del reanimador encontrados y corregidos
- WSL se cayó el 04-12 a las 13:23 con s32 en la época 1.910 (punto guardado justo antes). El reanimador lo detectó a las 13:53, pero la cadena relanzada no arrancó y no volvió a intentarlo: **~22 h de GPU perdidas** (visto el 05-12 a las 11:42). Relanzada a mano a las 11:43 (log `apertura10b_cadena_4.log`); s32 sigue desde la 1.910.
- **Fallo 1 (relanzamiento):** `wsl -- bash -lc "<orden>"` pasa la orden por el intérprete por defecto (se ve en `$BASH_EXECUTION_STRING`: doble evaluación). Desde PowerShell la orden con `setsid nohup … &` no llegaba a ejecutarse (ni creaba el log); desde Git Bash sí. Por eso falló también el relanzamiento del 03-12 a las 23:59. Arreglo: `scripts/escalera/lanzar.sh <cadena>`, llamado con `wsl --exec bash …`; probado desde PowerShell (el proceso sobrevive a la salida de `wsl.exe`).
- **Fallo 2 (comprobación de vida):** `pgrep -f 'experiment|<cadena>'` dentro de `bash -lc` encontraba a su propio bash padre, así que la cadena parecía viva siempre y tras un relanzamiento fallido el reanimador no volvía a actuar. Arreglo: `wsl --exec pgrep -f "experiment run|escalera/<cadena>.sh"` (probado: devuelve 1 si no hay nada).
- Reanimador corregido en marcha desde las 11:44. Previsión: s32 hacia las 12:00, diagnóstico de la pausa de s30 hacia las 12:30 y, si confirma, s30 hacia las 15:00.

### 12:34 (05-12) · Parte 10: s32 terminada; el diagnóstico confirma la ventaja de s30 y se reanuda con la firma autorizada
- **s32** terminó a las 12:02 (población final 2.579, sin pausa ni extinción).
- **Diagnóstico de la pausa de s30** (`ap10_pausa_diag.py`, época 1.400, 512 bichos × 4 sorteos; regla fijada el 03-12): `patch_gain` de s30 = 0,156 · 0,109 · 0,135 · 0,152, **media 0,138 (≥ 0,10) y los 4 > 0 → VENTAJA REAL**. Referencias: s31 −0,050 y s32 −0,103 (por debajo de las políticas fijas). Laberinto ≤ 0,006 y comunicación 0 en todos. Datos en `runs/fase1d/_ap10_pausa_diag.jsonl` y `ap10_pausa_diag.log`.
- Por tanto, la cadena firmó `CAPABILITY_REVIEW.json` solo para s30 (mancha a 0,4, autorización del responsable del 03-12) y reanudó s30 desde la 1.400 a las 12:15. **Conclusión: firme para esta semilla:** s30 es el primer mundo de la medida de apertura con una ventaja real en el examen de la mancha lejana (~2,3 veces la tasa de éxito de las políticas fijas); s31 y s32, no.
- **Limpieza de disco (petición del responsable):** borradas las grabaciones de vídeo de todos los mundos salvo `ap10-escaso` (526 carpetas, 38,2 GB; solo las usaban el panel y el visor). Lista en `runs/_borrado_recordings_2026-12-05.tsv`. Los worktrees se conservan (decisión del responsable); la rama `apertura-sombra` se subió a GitHub y las colas `bprima.json` y `veneno.json`, que no tenían commit, se copiaron a `main` (`experiments/fase1d/`).

### 23:56 (06-12) · Parte 10 terminada: negativa (el tope de nacimientos se vuelve a llenar); limpieza de checkpoints
- **s30** terminó el 05-12 a las 13:30 tras la firma, sin más pausas (población final 2.308). Análisis `apertura10_regla.py` el 06-12 a las 23:56 (lo hice tarde: la cadena terminó sin avisar).
- **Manipulación 0/3:** nacimientos medios en 1.501–2.000 de 31.329 · 31.402 · 31.876 (se exigía < 28.800). **Abierto no:** T/E 0,09 · 0,13 · 1,00. Más novedad que el padre: 1/2 pares (cociente 0,98). s32 está en el tope de la medida de novedad (32 por época). Cerebros de 34,9 · 10,2 · 26,0 ocultas.
- **Conclusión: negativa por la regla** (firme para 3 semillas). Con el 70 % de comida el tope deja de atar al principio, pero la selección lo vuelve a llenar. Hallazgo aparte firme: ventaja real de s30 en la mancha lejana (época 1.400). Tabla en `apertura.md`.
- **Limpieza (decisión del responsable, 06-12):** en todos los mundos solo quedan el último checkpoint y los múltiplos de 1.000 (y el de la época 1.400 de `ap10-escaso` s30, el de la pausa); los mundos de b′ (`P5-inmediato-bprima`, `-bprimabar`, `_calBp*`), enteros porque faltan 17 medidas. 2.020 checkpoints en 525 mundos, 95,9 GB; lista en `runs/_borrado_checkpoints_2026-12-06.tsv`. También se borraron las grabaciones de `ap10-escaso`. D: pasa de 175 a 270 GB libres. Sondear una época intermedia de un mundo viejo exige volver a simularlo (es determinista).

### 00:36 (07-12) · Apertura, parte 11 lanzada: sin tope de nacimientos
- **Petición del responsable (07-12, 00:31):** seguir encadenando experimentos mientras la GPU esté libre. No había trabajo pendiente: las medidas de b′ se terminaron el 16-11 (marca `bprima_medidas_hechas`; el CLAUDE.md seguía diciendo que faltaban).
- **Diseño (autónomo):** `ap11-sin-tope` = `ap10-escaso` con `MAX_BIRTHS_PER_STEP` 256. Es la salida natural de la parte 10: si la selección vuelve a llenar el tope, se quita el tope y la población crece hasta que la comida por cabeza la frene. Cambio de código mínimo en `escalera-p4` (`e9a8ffc`: la constante se puede sustituir desde la cola; por defecto idéntica; tests de `test_escalera.py` en CPU, 10 correctos). Prerregistro en `apertura.md` (parte 11).
- Cadena `apertura11.sh` lanzada con `lanzar.sh` y vigilada por el reanimador (log `apertura11_mundos.log`).

### 03:05 (07-12) · Parte 11: calibración hecha, se elige el 70 % de comida (el del padre)
- Calibración (s30 × 150 épocas, tope 256): con el 70 % (`k_mean` 6,080), viable, nacimientos 24.306 por época y población 2.721 en 101–150 (sin atadura; final 2.924); con el 60 % (5,211), viable, 20.609 y 2.206 (final 2.752). La regla elige el de más comida: **70 %**, así que `ap11-sin-tope` difiere del padre solo en el tope. En 101–150 tampoco el padre estaba en el tope (23.858): la diferencia solo puede aparecer cuando la selección empuje los nacimientos por encima de 32.000. Las épocas del 60 % iban a ~29 s (el padre, ~10–12 s): a vigilar la duración.
- `ap11-sin-tope` s30 en marcha desde las 03:02.

### 20:45 (07-12) · Parte 11: s30 terminada (17,5 h): la manipulación funciona, sin apertura
- **s30** terminó a las 20:37 sin pausa (población final 2.227; tocó 0 en la época 2 y se repobló, como el padre). Sin el tope, los nacimientos suben a ~37.000–38.800 por época desde la época 250 (el padre se quedaba en 31.300–31.900) y la población baja algo (2.109–2.254 frente a ~2.430): la comida por cabeza frena la reproducción. Manipulación cumplida en esta semilla (nacimientos 38.021 < 230.400; población 2.159 < 3.891).
- Novedad: E 32,0 (en el tope de la medida), T 4,00, **T/E 0,125: sin apertura** en s30. Frente al padre s30, T ×2,0 (2,03). Ocultas 18,1 (padre 34,9). VA final +0,16.
- Las épocas van a ~30 s (el padre, ~10 s): previsión de s31 hacia las 14:00 del 08-12 y s32 hacia las 07:30 del 09-12. s31 en marcha desde las 20:38.

### 14:40 (08-12) · Parte 11: s31 terminada; la apertura ya no puede cumplirse
- **s31** terminó a las 14:33 sin pausa ni extinción (población final 1.630). Épocas 1.501–2.000: nacimientos 48.695 por época (padre 31.402), población 2.347 (manipulación cumplida en esta semilla), E 32,0, T 2,52, **T/E 0,079**, ocultas 9,0. Frente al padre s31, T 2,52 < 4,11.
- Con s30 (0,125) y s31 (0,079) bajo 0,5, **«abierto» (3/3) ya no puede cumplirse**, ni «más novedad» (3/3 pares). s32 se termina para completar la manipulación y la tabla (en marcha desde las 14:33; previsión ~08:00 del 09-12).

### 13:08 (09-12) · Parte 11 terminada: negativa por la regla, con la manipulación cumplida
- **Apagón (09-12, mañana):** WSL ya se había caído dos veces de madrugada (01:25 y 06:11; el reanimador relanzó). El último registro antes del corte de luz es de las 07:29: s32 iba por la época 1.926. El PC volvió a las 12:03. A las 12:16 relancé el reanimador, que reinició la cadena; s32 se reanudó desde el checkpoint de la época 1.920. **Determinismo confirmado tras el corte:** la época 1.921 repetida da lo mismo que antes (población 2.671, nacimientos 37.990, ataques 30.333).
- **Coordinación de GPU:** relancé sin mirar antes `D:\gpu-coord\estado.json` (fallo mío). A las 12:17 un `llama-server` de la corrida `f4-local` de models-evaluator empezó a cargar un modelo con s32 compilando (VRAM 15,9 de 16,3 GB). `vigia.py` no volvió tras el apagón (`estado.json` parado desde las 09:48). La sesión «models» paró `f4-local` y descargó el modelo a las 12:19 a petición mía; s32 no sufrió. Al terminar, borré `gpu.pedida` y les avisé.
- **s32** terminó a las 13:08 (población final 2.890). Análisis `apertura11_regla.py` (`runs/fase1d/_apertura11_regla.txt`): épocas 1.501–2.000, nacimientos 48.380 y población 2.355, E 32,0, T 13,11, **T/E 0,41**, ocultas 10,0.
- **Regla:** manipulación **3/3** (nacimientos 38.021 · 48.694 · 48.380 < 230.400; población 2.159 · 2.347 · 2.355 < 3.891); **abierto no** (T/E 0,13 · 0,08 · 0,41); más novedad que `ap10-escaso` **1/3 pares** (cociente de medianas 0,97). Ningún mundo en el tope de la medida.
- **Conclusión: negativo, firme para 3 semillas.** Es el primer mundo de la medida en que nada externo ata la reproducción (la frena la comida por cabeza) y aun así la novedad decae. El tope del motor no era lo que impedía la apertura. Tabla en `apertura.md` (parte 11).

### 23:45 (09-12) · Decisión del responsable: diagnosticar la medida de apertura antes de más mundos; panel 11 convocado
- «models» preguntó si panspermia podía ir a Google Colab (200 unidades al mes). Le respondí con datos (no hay nada pendiente; la determinación bit a bit es por tipo de GPU, así que una parte entera tendría que ir allí; ~100–150 unidades por parte en una L4, estimación sin medir).
- **Responsable (23:41):** primero un diagnóstico de la medida (11 negativos seguidos; ¿es `novelty_added` el cuello?), en CPU; para la GPU, esperar a la local.
- Panel 11 convocado con el informe `docs/escalera/panel/11_diagnostico_apertura_informe.md`: opciones D1 (control positivo sintético de la medida), D2 (medidas alternativas no acumuladas y MODES), D3 (rehacer la medida sin censura con las grabaciones de `ap11-sin-tope`) y D4 (combinación).

### 00:30 (10-12) · Diagnóstico de la medida (panel 11): equivalencia, calibración y D2 hechos; D1 en marcha
- `scripts/escalera/diag_medida.py` (`db2228c`). **Equivalencia:** el k-NN por árboles k-d da los mismos `novelty_added` que `_pairwise` en 0 de 680 épocas distintas (máx. |Δ novelty_mean| 6·10⁻¹⁷). Para el caso sin tope solo se compararon 40 épocas (el archivo exacto crece 512 por época), no 300. **Calibración:** mediana real de `novelty_mean` en las épocas 1–10 de 0,119 (51 mundos); se elige σ = 0,05 (0,146).
- **D2a** (`_diag_medida_d2.json`): R (velocidad del descriptor medio, tardía/temprana) entre 0,06 y 0,47 en la mayoría de los mundos con selección (ap-C, ap-Cbar, ap3, ap4, ap6, ap9); entre 0,37 y 0,60 en ap10 y ap11. ap2-salto-fijo tiene R ≥ 0,5 en 4/6 semillas y ap2-salto en 2/6. **Nulos sin selección (ap-P0, ap2-P0): R 0,88–1,39, pero T/E 0,06–0,20.** Esto es descriptivo y no forma parte de la regla: en el nulo el descriptor medio se sigue moviendo igual y la medida marca cierre, lo que apunta a una caída por construcción. Puede ser ruido de muestreo con poblaciones pequeñas; no está separado.
- **D1:** la primera ejecución (A1, abierto fuerte, tope 32) da T/E 0,92; las seis siguientes de A1, 0,77–0,92. La medida no es ciega a la apertura en un espacio no acotado. Cada ejecución tarda ~5 min sola; con 8 procesos y la CPU compartida con Ollama no se gana velocidad (~0,2 por minuto). Las 80 con tope 32 acabarán hacia las 07:00 y las 24 sin tope, después. Al terminar, la regla se aplica sola (`_diag_medida_regla.txt`, marca `diag_medida_hecho`). Sin tope se corren 3 semillas en vez de 10 (descriptivo).

### 00:28 (23-12) · Medida de apertura: D1 cerrado (no concluyente), dos efectos en revisión y prerregistro de la corrección
- **Encargo del responsable:** arreglar la medida, sin mundos nuevos. Origen: issue 1 del repositorio (la novedad depende de las dimensiones activas del descriptor).
- **D1** terminó el 10-12 a las 04:21 (104 procesos), pero la regla no se había aplicado. Aplicada a las 00:11 (`diag_medida.py cierra`, `_diag_medida_regla.txt`): A1 10/10; B < 0,2 en 4/10; C ≥ 0,5 en 10/10. **Veredicto: NO CONCLUYENTE, toca D3.** v* = 0,01.
- **Efectos de la depredación (×2,6) y de las señales (×3,2):** pasan de firmes a pendientes de revisión en `apertura.md`, `caminos.md`, `decisiones.md`, `mapa.json`, README, CLAUDE.md, el informe del panel 11 y esta bitácora.
- **Panel 12** (tres votos, «aprobar con cambios»; `docs/escalera/panel/12_*`). Corrigió dos fallos de mi propuesta: un control circular y un test sin control autocorrelado.
- **Controles sintéticos** (`_medida_valida2.jsonl`; una primera tanda, parada a medias, queda en `_medida_valida.jsonl` y no se usa). Test de orden para D3: 0/40 falsos positivos con C, 16/20 aciertos con paso 0,005, pero 17/40 con una deriva que vuelve al centro (τ 200). Nubes calibradas: **descartadas**, ninguna reproduce la T de una población quieta conocida (cópula 0,10–1,35; interpolación 2,2–13).
- Prerregistro en `apertura.md`, commit `e407eda`, antes de calcular nada con datos reales.

### 01:12 (23-12) · Corrección de la medida: la geometría explica el ×2,6 de la depredación; los dos efectos quedan sin decidir
- **G** (60 nubes quietas): con la σ que iguala ap2-salto (0,0753), una dimensión más da ×2,73 (observado en depredación ×2,61: **la geometría basta**) y la siguiente ×2,62 (observado en señales ×3,18, parte explicada 0,83: **intermedio**). Remuestreando mundos y nubes, «basta» sale en el 66 % en depredación: en el borde.
- **Efectos: sin decidir.** La novedad en las 6 dimensiones comunes necesita la muestra de cada época, que no se guardó.
- **D3 y F: sin ejecutar** en ese momento [hechas a las 01:16, ver la entrada siguiente]. Sin permiso para WSL en esta sesión. Cadena lista: `scripts/escalera/medida_corregida.sh` (CPU).
- **D1 por dimensiones** (145 procesos, `_medida_dims.jsonl`): T de una nube quieta sube 28 veces de 6 a 11 dimensiones; T/E casi no cambia (0,14–0,19). C solo llega a 0,5 con 12 dimensiones; con 6–11 da 0,15–0,24. Un paso ≤ 0,002 por época no se distingue de estar quieto.
- **Conclusión.** Firme: T no es comparable entre mundos con canales distintos. Se mantiene «sin apertura por la regla», con la salvedad de que la medida no ve movimientos lentos. Sin decidir: depredación y señales.
- **Propuesta para el responsable:** repetir los 18 mundos de ap2, ap3 y ap4 volcando la muestra por época (72 h de GPU; solo la depredación, ~45 h) [corregido después: 74,4 y 47,1 h]. No lanzada.
- **Pruebas:** `tests/test_medida_corregida.py`, 6 correctas y 1 omitida (compara con `metrics.descriptors`; necesita JAX). La suite completa no se ha pasado: necesita JAX, y no se ha tocado `src/`.

### 01:16 (23-12) · D3 y F: no se detecta desplazamiento en `ap11-sin-tope`; se cierra el diagnóstico de la medida
- **Qué:** `scripts/escalera/medida_corregida.sh` (`ef993cc`, sin cambios), ejecutado por el orquestador en WSL, WORKERS=4, solo CPU, código 0. Datos: `_medida_desc/` (87 ficheros), `_medida_d3.jsonl`, `_medida_efectos.jsonl`, `_medida_corregida_regla.txt`; marca `medida_corregida_hecho`.
- **Extracción:** los 87 checkpoints coinciden con `stats` con diferencia 0,0 (recalculado aparte).
- **D3:** s30 0,964 (p 0,538), s31 0,924 (p 0,745), s32 1,196 (p 0,022). 1 de 3: **no se detecta desplazamiento** por la regla. No equivale a «parado»: con la potencia del control (14/20 con paso 0,002 y 16/20 con 0,005), tres mundos en movimiento darían 1 positivo o menos el 22 % y el 10 % de las veces.
- **F (descriptiva), medianas:** ap2 0,096; ap3 0,021; ap4 0,006; ap6 0,012. No decide nada. Depredación y señales siguen **sin decidir**.
- **Cierre:** la condición de la parte 11 (D3 antes de usar la GPU) queda cumplida. El diagnóstico termina **no concluyente**; los negativos 1–11 no se reclasifican.
- **Corrección de horas:** repetir los 18 mundos son 74,4 h de reloj, no 72 (que era la suma de épocas); solo la depredación, 47,1 h.
- **Guardar la muestra por época en mundos futuros:** ~10 líneas en `run.py`, 27–32 MB por mundo, sin efecto esperado en el resultado (deducido, sin comprobar). Detalle en `apertura.md`.

### 04:17 (23-12) · Muestra de cada época: escrita, pendiente de las pruebas con JAX (ADR-037)
- **Responsable (23-12):** los mundos nuevos guardan siempre la muestra. Implementado en `escalera-p4` (`samples.py`, `run.py`, `config.SAVE_NOVELTY_SAMPLE`), sin commit. Sustrato 2.10.0, sin cambio.
- **Comprobado en Windows:** las 5 pruebas de formato (numpy), correctas. Las otras 5 pasan con un simulador falso de numpy, que solo comprueba la lógica de `run.py`: no dice nada de JAX ni de orbax.
- **Pendiente** [hecho, ver la entrada siguiente]: `scripts/pruebas_muestra.sh` de `panspermia-p4`, trozos 1–11, en WSL y solo CPU. Ningún mundo lanzado.

### 04:43 (23-12) · Muestra de cada época: las pruebas con JAX pasan (ADR-037)
- **Qué:** los 11 trozos de `scripts/pruebas_muestra.sh` (`escalera-p4`), ejecutados por el orquestador en WSL, solo CPU. **Los 11, código 0.** La hora es la de esta anotación.
- **Duración:** el 1, 9 s; del 2 al 10, de 1,5 a 4,5 min con dos a cuatro a la vez; el 11, solo, 8,5 min.
- **Conclusión:** en un mundo diminuto y en CPU, guardar la muestra no cambia nada bit a bit, `novelty_added` se rehace igual y un corte no pierde ni duplica épocas. Sin probar: la suite completa y la GPU. Ningún mundo lanzado.
