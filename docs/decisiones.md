# Registro de decisiones (ADR)

Formato: número, fecha, decisión, motivo, alternativas descartadas. Las decisiones que abren canales al mundo real (spec §Salvaguardas, punto 2) se registran aquí antes de implementarse.

## ADR-001 · 15-10-2026 · Licencias

- **Código**: Apache-2.0. Es permisiva (facilita colaboración académica y forks de investigación) e incluye concesión explícita de patentes.
- **Documentación**: CC BY 4.0.
- **Genomas compartidos en la red**: CC0. Son datos que circulan entre nodos de terceros; cualquier restricción complicaría el archivo filogenético.
- Descartadas: MIT (sin cláusula de patentes); AGPL-3.0 (obligaría a publicar forks en red, pero frena la adopción y la reutilización académica).

## ADR-002 · 15-10-2026 · Stack: JAX sobre GPU

- Todo el núcleo en JAX (`jit`, `vmap`, `lax.scan`); física 2D propia en fases 0–1 y MuJoCo MJX en fase 2+.
- En Windows se ejecuta en WSL2.
- Descartado: PyTorch (peor ajuste para simulaciones vectorizadas puras y determinismo bajo `jit`); Genie u otros entornos aprendidos (sin API masiva, física no fiable, explotables por los agentes).

## ADR-003 · 15-10-2026 · Salvaguardas como requisito de diseño

- Se adopta la sección "Salvaguardas" de la spec como vinculante desde la fase 0, aunque el riesgo actual sea bajo: añadirlas tarde a una red P2P abierta es mucho más difícil.

## ADR-004 · 15-10-2026 · Nombre provisional

- "Panspermia": las semillas (genomas) viajan entre mundos (islas). Renombrable antes de publicar.

## ADR-005 · 15-10-2026 · Detalles de implementación de la fase 0

Decisiones que la spec no fija o que la concretan. Todas las constantes nuevas están en `config.py` (bloque «Detalles de implementación de la fase 0»).

- **Entorno**: Ubuntu 24.04 en WSL2 instalado en `D:\WSL\Ubuntu-24.04`; venv en `~/.venvs/panspermia`; instalación con `scripts/setup_wsl.sh`. Se instala con `pip` porque `uv pip install` 0.13.1 rechazaba al azar ruedas NVIDIA válidas («Invalid Wheel-Version») devolviendo código 0. GPU real: RTX 5070 Ti 16 GB (la spec cita una 5070 de 12 GB como referencia). JAX 0.11.2. Se desactiva la preasignación de VRAM (`XLA_PYTHON_CLIENT_PREALLOCATE=false`) porque el escritorio de Windows ocupa ~4,5 GB.
- **Genoma en memoria en f16**: los flotantes del genoma son `float16` también en memoria (la mutación calcula en f32 y redondea), así la serialización es exactamente sin pérdidas. Los genomas son siempre canónicos: `mutate` termina con `canonical`, y `from_bytes` rechaza blobs no canónicos.
- **Cabecera fuera del pytree**: `id`, `parent_id` y `origin_node` no viven en el estado de la isla (BLAKE3 no es computable bajo `jit`). Dentro de la isla el linaje usa `uid` enteros (`Lineage.uid/parent_uid/birth_step`); el id BLAKE3 se calcula al serializar. `from_bytes` devuelve `(Genome, GenomeMeta)`.
- **id** = BLAKE3-128 de `"panspermia-genome-v<major>" + payload canónico` (solo contenido; sin generación ni padre).
- **CPPN**: nodos 0–5 entradas, 6–23 ocultos, 24–31 salidas. Aristas válidas: i < j y destino no de entrada. Las entradas ignoran `act_id` (forma canónica: identidad, sesgo 0). Rango de genes: |W|, |bias|, |body|, |life[0:2]| ≤ 8; `hid_pos` ∈ [−1, 1]; σ ∈ [10⁻³, 0,5]; tasa estructural ∈ [0, 4].
- **Genes de vida**: `life[0]` umbral de reproducción (bruto → sigmoide → [10, 100]); `life[1]` fracción al hijo (bruto → [0,2, 0,8]); `life[2]` σ directo; `life[3]` tasa estructural directa.
- **Salidas de la CPPN → fenotipo**: w₀ = tanh(o₀); A..D = tanh(o₁..o₄); η = 0,1·sigmoide(o₅); expresión si o₆ > 0; g = tanh(o₇).
- **Cerebro**: sin sesgo neuronal (b = 0) en la fase 0, porque el sustrato no tiene neurona de sesgo. Las acciones usan [o_t; h_{t+1}] (incluye las conexiones directas obs→acción del sustrato). Las neuronas moduladoras también proyectan como ocultas normales.
- **Nacimientos en lote fijo**: como mucho `MAX_BIRTHS_PER_STEP = 16` nacimientos por paso (los candidatos que no caben esperan al paso siguiente); `mutate` + `develop` solo se evalúan sobre ese lote (no sobre los N slots) y dentro de `lax.cond`, para que el coste sea proporcional a los nacimientos. Con 64 la época con N = 4.096 subía de ~2,1 s a ~5,4 s, porque casi todos los pasos tienen algún nacimiento (media ≈ 1,5–3,5 por paso). Los candidatos se ordenan por una puntuación uniforme aleatoria (`top_k`), los slots libres por índice.
- **Claves**: la clave de la isla es fija; cada paso usa `fold_in(key, step)`. El resultado no depende de cómo se trocee la ejecución en épocas (hay test).
- **`step` es int32** (JAX sin x64): 2³¹ pasos ≈ 2·10⁶ épocas.
- **Vecindad**: rejilla de celdas de 64 unidades con hasta 32 agentes visibles por celda (`argsort` estable sobre enteros, determinista); cada agente mira las 3 × 3 celdas que le rodean. Alcance sensorial máximo 60.
- **Canales de los rayos**: proximidad del agente más cercano (1 − d/alcance), recurso medio en 4 muestras a lo largo del rayo, parentesco (1 − distancia de color/√3) y señal del agente detectado.
- **Manchas de Kmax**: suma de 8 ondas planas con números de onda enteros (periódicas en el toro) que derivan en el tiempo, en lugar de ruido de Perlin. Se añade un aporte mínimo `RESOURCE_SEED` para que las celdas agotadas rebroten (la logística pura deja R = 0 fijo).
- **Ingesta**: cada agente come de la celda de recursos bajo su centro; si la demanda supera el recurso, se reparte proporcionalmente.
- **Alcance de la fase 0**: se incluyen señal, senescencia y biogeografía (son baratas y no cambian formas); el ataque queda para la fase 1 (la acción existe pero se ignora y `C_ATTACK = 0`). Los cadáveres no depositan nada porque sin ataque solo se muere con E ≤ 0.
- **Extinción y reinyección**: la reinyección (genomas mínimos aleatorios, aún no hay archivo) la hace el runner entre épocas si la población baja de 64. El criterio de «sin extinción» se evalúa con la reinyección desactivada: población mínima > 0 en todos los pasos.
- **Ecología inicial**: con los primeros valores (K̄ = 1, r = 0,3, ingesta 2) los 512 agentes aleatorios morían de hambre sin reproducirse. Se sube a K̄ = 4 e ingesta máx. 5/tiempo para que un agente que avanza y come tenga balance positivo, y r = 0,5 para que la capacidad de carga sea ~1.300–1.600 agentes (con r = 0,15 se quedaba en ~550 de 4.096 slots). Tras un cuello de botella en la primera época (~150 agentes) la población se estabiliza.

## ADR-006 · 15-10-2026 · Cierre de la fase 0: aceptación y benchmark

Entorno: WSL2 Ubuntu 24.04 · JAX 0.11.2 · RTX 5070 Ti 16 GB · determinismo activado (`--xla_gpu_deterministic_ops=true`, precisión `highest`).

**Criterios de aceptación** (`pytest --runslow`, 18/18 en verde, 21 min):

| Criterio | Resultado |
| --- | --- |
| Misma semilla → estado idéntico bit a bit tras 10 épocas (N = 4.096) | Cumplido (`test_island_bitwise_determinism_10_epochs`, todos los leaves del `IslandState`) |
| Ida y vuelta sin pérdidas de 10⁴ genomas mutados | Cumplido (100 linajes × 100 generaciones; blobs de ~0,6 KB, muy por debajo de 4 KB) |
| ≥ 100 épocas sin extinción en 4 de 5 semillas | Cumplido sin reinyección (`population_min > 0` en cada paso) |
| Velocidad medida y documentada | Ver tabla |

Además: la ejecución no depende de cómo se trocee en épocas (2 × 100 pasos = 1 × 200 pasos bit a bit) y `from_bytes` rechaza NaN/Inf, formas erróneas, rangos fuera de límites, genomas no canónicos, hash incoherente, major distinto y blobs basura u oversize.

**Benchmark** (`scripts/bench.py`, mediana de 3 épocas de 1.000 pasos tras una de calentamiento):

| N_max | Época | Pasos-slot/s | Vivos (≈) | Pasos-agente vivo/s |
| --- | --- | --- | --- | --- |
| 1.024 | 1,22 s | 8,4·10⁵ | 860 | 7,1·10⁵ |
| 2.048 | 1,66 s | 1,2·10⁶ | 1.010 | 6,1·10⁵ |
| 4.096 | 2,07 s | 2,0·10⁶ | 1.010 | 4,9·10⁵ |

- La duración de época (< 5 s) se cumple con holgura.
- El objetivo de ≥ 10⁶ pasos-agente/s se cumple en **capacidad** (pasos-slot/s: el cómputo es denso sobre los N slots, así que el coste no depende de cuántos estén vivos), pero **no en agentes vivos**, porque con la ecología actual la capacidad de carga es ~1/3 de N_max. Si se quiere cumplir también en vivos, basta subir la productividad de recursos (r o K̄); no hace falta ninguna de las palancas de rendimiento de la spec (32 ocultas, plasticidad cada 8 pasos, dispersidad por bloques).
- La primera época incluye ~20 s de compilación.
- Coste por escala: de 1.024 a 4.096 slots el tiempo de época solo sube 1,7×, así que la GPU aún no está saturada con N = 4.096.

## ADR-007 · 15-10-2026 · Fase 1: ecología, métricas, batería de capacidad y visor

**Ecología**

- **Ataque**: si la acción 3 > 0, el agente drena energía del agente vivo más cercano en su frente (±45°, superficie a ≤ 2 unidades): `fuerza_gen × 20 × dt` por paso. Gana el 60 %; el 40 % restante cae como carroña en la celda de recursos de la víctima, de modo que **la energía se conserva** (hay test). Si varios muerden a la misma víctima, lo drenado se reparte en proporción. Coste: `C_ATTACK = 0,5 × fuerza_gen` por unidad de tiempo mientras se intenta. Muerte «por ataque» = E ≤ 0 en un paso en que se recibió drenaje.
- **Cadáveres**: con este modelo la carroña es la parte no asimilada de cada mordisco; quien muere por hambre o vejez ya tiene E ≤ 0 y no deja nada.
- **Productividad**: r = 1,0 para una capacidad de carga de ~2.500–3.000 vivos (decisión del responsable, 15-10-2026). `MAX_BIRTHS_PER_STEP` sube a 32 porque con depredación hay ~20 nacimientos por paso y 16 era un cuello de botella. Para no pasar de 5 s por época se reescribió la evaluación de la CPPN por columnas (2,7× más rápida); la época queda en ~4,9 s con N = 4.096.
- **Primera observación** (semilla 0, 15 épocas): el gen de fuerza de ataque pasa de 0,5 a ~1,0 y las muertes por mordisco superan a las de hambre. Los intentos de ataque rondan 0,9 por agente y paso: es «morder lo que haya delante», no caza dirigida. Que haya o no estrategias distintas lo dirá el clustering del descriptor.

**Métricas** (solo observan; ninguna entra en la reproducción)

- **Clado**: un linaje inicia clado nuevo cuando su generación es múltiplo de 50. Por eso el número de clados oscila (se fragmenta cada 50 generaciones). Diversidad = nº de clados vivos e índice de Shannon.
- **Distancia genómica**: media sobre 256 pares aleatorios de vivos; euclídea de genes continuos y Hamming de máscaras.
- **Descriptor conductual** (8 dimensiones en [0, 1], agentes con ≥ 100 pasos de vida): velocidad, giro, ingesta, tasa de ataque, entropía de la señal (4 niveles), dispersión neta, agregación (vecinos en alcance) y edad a la primera reproducción. Si aún no se ha reproducido, el dato está censurado y se usa su edad actual como cota inferior: con un valor fijo de relleno (1,0), k-means separaba «ya se reprodujo / aún no» y daba silueta 0,42 sin diferencia de conducta (detectado en la semilla 0, época 10).
- **Novedad**: archivo histórico; novedad = distancia media a los 15 vecinos más cercanos en archivo ∪ muestra (512 descriptores por época); entran los que superan 0,15, con un máximo de 32 por época.
- **Grupos conductuales**: k-means (k = 2–6, inicialización k-means++ con semilla fija por época) y silueta media; se guarda el mejor k. Ya en la época 10 hay dos grupos reales, «giradores» (giro ≈ 0,97, dispersión ≈ 0,05) y «viajeros» (giro ≈ 0,02, dispersión ≈ 0,41), con silueta 0,57. Probablemente vienen de la diversidad aleatoria inicial (salidas tanh saturadas o nulas), así que el criterio de la spec (≥ 50 épocas estables) es evidencia débil de estrategias evolucionadas. El script de aceptación informa además de la estabilidad en la segunda mitad de la ejecución.
- **Bedau-Packard simplificado**: componente = clado; actividad = Σ población por época; «actividad nueva» = clados que superan 100 agentes·época. Sin modelo sombra. MODES (Dolson et al.) queda pendiente † hasta verificar la referencia.
- **Valor del aprendizaje**: cada 20 épocas se clona la isla y el clon corre una época con plasticidad congelada. Como la clave de cada paso es `fold_in(key, step)`, la comparación es **emparejada**: mismo estado y misma aleatoriedad. Valor = supervivencia de los vivos al inicio (plástica) − supervivencia (congelada).

**Salvaguarda 5: batería de capacidad** (cada 100 épocas; umbrales del responsable, conservadores)

| Prueba | Métrica | Umbral de pausa |
| --- | --- | --- |
| Comunicación | Información mutua entre la señal emitida (4 niveles) y el contexto del emisor (nada / comida delante / pariente visto / no pariente visto), en bits (máx. 2) | ≥ 0,5 |
| Comida en anillo (patrón no visto) | Éxito (ingesta ≥ 1) de 64 adultos aislados en 500 pasos − éxito de 64 genomas aleatorios | ≥ 0,5 |
| Laberinto (las islas no tienen paredes) | Ídem con la comida dentro de una caja abierta solo por detrás, 1.000 pasos | ≥ 0,25 |

- Los adultos se prueban aislados (un mundo por agente, sin reproducción, energía 100), con sus pesos aprendidos. Las pruebas corren sobre copias y no alteran la isla.
- Al superar un umbral, el runner guarda checkpoint, escribe `CAPABILITY_PAUSE.json` y termina con código 3. No vuelve a arrancar hasta que una persona cree `CAPABILITY_REVIEW.json` (`reviewed_by`, `notes`, `thresholds`); los umbrales nuevos solo pueden venir de ese fichero.
- Limitación reconocida: son métricas de competencia y de comunicación referencial, no de peligro. Sirven como detector de sorpresa, no como garantía.
- Las paredes viven en `EnvParams.walls` (vacías en las islas) y bloquean movimiento y canal de distancia. `EnvParams.regrow = 0` congela el campo de recursos en las pruebas.

**Visor** (decisión del responsable: visor web interactivo en lugar de MP4)

- Cada 50 épocas, `record_epoch` (misma dinámica que `epoch`; test bit a bit) guarda 500 fotogramas de la época (1 de cada 2 pasos) cuantizados en `recordings/epoch_XXXXXX.{json,bin.gz}`, ~10–15 MB.
- `python -m panspermia.viewer runs/<x>` sirve una página local (solo 127.0.0.1, sin listados ni rutas fuera de la carpeta) con reproducción, color por parentesco/clado/energía, comer/morder, señales, ficha por agente y gráficas de `stats/summary.json`.

**Otros**: el runner escribe `stats/summary.json` además del Parquet. Las partes Parquet pueden tener columnas distintas (pruebas cada 20/100 épocas): leer con `read_parquet('stats/*.parquet', union_by_name=true)`. El formato del genoma no cambia, así que `SUBSTRATE_VERSION` sigue en 1.0.0 aunque el mundo tenga reglas nuevas.

## ADR-008 · 16-10-2026 · Fase 1b: química artificial y algas estacionales (sustrato 2.0.0)

**Contexto.** En la fase 1 (semilla 0, primeras 150 épocas) la evolución converge a una sola estrategia sencilla: casi todos muerden lo que tienen delante y comen algas, los cerebros encogen de ~10 a ~5 neuronas, el valor del aprendizaje oscila en torno a 0 y los grupos conductuales se diluyen. Diagnóstico: el mundo no premia ni la diversidad ni aprender. Las acciones son pocas y cerradas (morder ya viene hecho) y el entorno apenas cambia dentro de una vida. El responsable delegó la elección del siguiente paso (16-10-2026, 00:03); esta es la elección.

**Decisión.** Dos cambios dentro de la pecera, sin abrir ningún canal al exterior:

1. **Química artificial (primitivas componibles).** Tres sustancias en campos de 128 × 128 con difusión y degradación: **nutriente**, **toxina** y **feromona**. Tres acciones nuevas emiten cada una en la celda propia (hasta 2 por unidad de tiempo).
   - Nutriente y toxina **almacenan la energía** que cuesta emitirlas (1 por unidad); la feromona cuesta 0,1 y se disipa.
   - Comer absorbe también nutriente: permite **almacenar comida o alimentar a otros** (por ejemplo, a la descendencia).
   - La toxina drena 5 × concentración por unidad de tiempo a quien esté en su celda (también al emisor) y se consume en la misma cantidad. Lo drenado y la toxina consumida vuelven al campo como alga.
   - Nutriente y toxina degradados vuelven como alga. **Energía conservada** en toda la química (hay tests); la única pérdida deliberada es el coste de la feromona.
   - Sensores nuevos (9): concentración local y gradientes adelante y lateral de cada sustancia (quimiotaxis).
   - Con esto, envenenar, defenderse con un rastro de toxina, cachear comida o marcar caminos pasan a ser **estrategias que se pueden descubrir**, no botones. Morder se mantiene para comparar con la fase 1.
2. **Algas estacionales (entorno que cambia dentro de una vida).** Hay dos tipos de alga en manchas que derivan con el mundo. El canal de recurso de los rayos lleva signo (+ tipo A, − tipo B), así que el tipo es visible. Uno de los dos es tóxico: comerlo **resta** lo que habría sumado. Cuál es tóxico cambia al azar con probabilidad 1/400 por paso, un proceso sin memoria que el reloj no permite predecir. La vida media es de ~100–150 pasos y una generación evolutiva tarda mucho más que un cambio de estación, así que nacer sabiendo no sirve: hay que **probar y aprender** (la energía propia es un sensor y las neuronas moduladoras pueden ligarse a su caída). Es el escenario clásico en el que la teoría predice que el aprendizaje compensa.

**Cambios de formato.** O = 79 (70 + 9), A = 8 (5 + 3), N_PRE = 143, N_POST = 72; el fenotipo crece un 11 %. El genoma no cambia de forma, pero el sustrato interpreta distinto los mismos genes, así que **major 2.0.0**: los migrantes 1.x se rechazan y el dominio del hash cambia. El descriptor conductual pasa a 12 dimensiones (+ emisión de cada sustancia y fracción de ingesta tóxica). Las pruebas de capacidad corren sin algas tóxicas (`EnvParams.seasonal = 0`).

**Predicciones** (para evaluarlas con honestidad): (a) el valor del aprendizaje sube por encima de 0; (b) aparece más de una estrategia estable (por ejemplo, emisores de toxina frente a pastores); (c) los cerebros dejan de encoger. Si nada de esto ocurre, el siguiente candidato es el entorno 3D (fase 2) o una química más rica.

**Seguridad.** Todo ocurre dentro de la simulación; la batería de capacidad y sus umbrales no cambian. La comunicación química (feromona) no entra todavía en la métrica de información mutua; queda como mejora pendiente de la batería.

**Alternativas descartadas por ahora**: quitar el mordisco (perderíamos la comparación con la fase 1); química con reacciones entre sustancias (más difícil de analizar; siguiente paso si esta funciona); genoma sin techo (los cerebros usan ~5 de 64 neuronas: el techo no es lo que limita).

**Calibración (16-10-2026, 02:00–04:40, antes de la aceptación).** El diseño inicial no superaba el test de no extinción de la fase 0: **0 de 5 semillas** sobrevivían 100 épocas.
- Con el diseño original, en la primera época morían 505 de 512 agentes. Un cerebro aleatorio no distingue algas: con la mitad tóxica, comer de todo da un balance nulo.
- Ablaciones (semilla 0, 5 épocas): sin algas estacionales la población se recupera aunque haya emisión (167 → 1.606). Con ellas se extingue aunque nadie emita.
- Una **rampa de toxicidad** salva el arranque: en el paso 0 el alga tóxica alimenta como las demás y llega a veneno pleno en `TOXIC_RAMP_STEPS` (40 épocas). Durante la rampa la población **evoluciona discriminación**: la fracción de ingesta tóxica baja de 0,53 a ~0,04–0,15 y deja de emitir toxina.
- Aun así, el **cambio global** de tipo tóxico (1/400 o 1/1000 por paso) provocaba colapsos sincronizados: cuando cambia, toda la población come veneno a la vez. Hubo extinción en 2 de 5 semillas incluso con veneno a la mitad, y en 1 de 4 con el doble de rebrote.
- Se sustituye por **regiones de toxicidad móviles**: el tipo tóxico depende de franjas (2 de cada régimen en el toro) cuyas fronteras avanzan a 5 unidades por unidad de tiempo. Un individuo cruza cambios de régimen dentro de su vida, sea quedándose quieto o viajando, pero en cada momento media isla sigue igual. `TOXIC_FLIP_PROB = 0`; el mecanismo global queda en el código.
- Pilotos con regiones (semillas 0 y 2): con veneno pleno (`TOXIC_FACTOR = 1`) se extinguen; con **`TOXIC_FACTOR = 0,5` y `RESOURCE_R = 1,5`** sobreviven (mínimos de 1.150 y 308).

| Parámetro | Diseño inicial | Calibrado |
| --- | --- | --- |
| Cambio de tipo tóxico | global, 1/400 por paso | regiones móviles (k = 2, 5 u/t); global desactivado |
| `TOXIC_FACTOR` | 1,0 | 0,5 |
| Rampa de toxicidad | — | 40 épocas |
| `RESOURCE_R` | 1,0 (como la fase 1) | 1,5 (el alga tóxica reduce la comida útil) |

- La rampa dura 40 épocas, y no 100, para que haya ~60 épocas de veneno pleno antes de la primera batería de capacidad (época 100), que con la prueba del anillo actual probablemente pause las islas (ADR-010).
- Etiqueta `deaths_poison` contrafactual: cuenta una muerte como envenenamiento si, sin la toxina o la pérdida por alga tóxica de ese paso, el agente habría sobrevivido. Antes, cualquier traza de toxina difundida bastaba.
- Comparabilidad con la fase 1: hay más rebrote de algas, así que las poblaciones no son comparables en número. El valor del aprendizaje, los grupos y las neuronas sí lo son.
- Test arreglado: `test_epoch_split_invariance` excluye `comm_hist`, un acumulador de observación que se reinicia cada época por diseño. La dinámica es idéntica bit a bit.

## ADR-009 · 16-10-2026 · Mundos libres, mundos granja y fabricabilidad

**Contexto.** El responsable plantea tres caminos complementarios: (1) muchos mundos repartidos por el planeta para tener riqueza evolutiva, (2) fabricar en el mundo real organismos evolucionados en un mundo simulado y (3) dirigir la evolución para que surjan organismos que resuelvan un problema real. El camino 3 choca con el principio 1 («ninguna métrica externa decide la reproducción»). El responsable delegó las decisiones de este ADR (16-10-2026, 00:23).

**Decisión.**

1. **Dos papeles de isla en la red.**
   - **Mundos libres**: evolución abierta, sin objetivo. Son el banco de diversidad de la red (fase 4) y siguen todas las reglas de la spec.
   - **Mundos granja**: islas cuyo entorno está diseñado para que resolver un problema real sea la forma de obtener energía.
2. **Las granjas no usan selección explícita, solo diseño de nicho.** El principio 1 se mantiene sin excepciones en toda la red: nadie puntúa a nadie; se cambia el mundo, como en la domesticación. Motivos: no hace falta tocar un principio innegociable, y una función de puntuación invita a explotarla (la población converge al primer truco que puntúa), mientras que un nicho bien diseñado tiende a producir soluciones más generales. Si algún día se quisiera selección explícita, haría falta un ADR que enmiende el principio 1.
3. **Flujo genético en un solo sentido: libre → granja.** Las granjas importan migrantes de los mundos libres, que aportan novedad, pero sus genomas nunca vuelven. Así el banco de diversidad no converge hacia soluciones de un problema concreto, y los organismos especializados quedan contenidos en su granja. Se implementará como un campo `role` firmado en la identidad del nodo (fase 4a) y como un rechazo en recepción.
4. **Primer problema real: localizar la fuente de una fuga** (gas o contaminante). Es un problema de robótica conocido (*odor source localization*), con aplicaciones en seguridad industrial y vigilancia ambiental. Encaja con la química del sustrato 2.x (sensores de concentración y gradiente). La granja tendrá fuentes que emiten una pluma con ruido y turbulencia; la comida aparece solo cerca de la fuente activa, y las fuentes cambian de sitio.
5. **Fabricabilidad desde el diseño.** El cuerpo 2D actual, con empuje y giro, equivale a un robot de tracción diferencial: dos ruedas, un microcontrolador y sensores de gas baratos (tipo MOX). En la granja, sensores y actuadores se restringen a lo que ese robot puede tener (alcances, ruido, latencias realistas), para reducir la brecha simulación-realidad. Los cuerpos 3D imprimibles (fase 2, al estilo de GOLEM, Lipson y Pollack 2000) quedan para después.
6. **Salvaguarda 2 intacta.** Llevar cualquier cerebro a un robot físico exige su propio ADR con análisis de riesgo y revisión explícita del responsable. Este ADR solo decide la arquitectura en simulación.

**Orden propuesto.** (a) Cerrar la fase 1b (química y algas estacionales). (b) Prototipo de granja «fuga» en 2D con una sola isla, como fase 1c, para medir si el nicho produce localizadores fiables sin puntuar a nadie. Métrica de observación: tasa de llegada a la fuente y tiempo medio, que nunca entra en la reproducción. (c) Fase 4a con papeles de isla. (d) ADR de salvaguarda 2 para un primer robot físico, si el responsable lo decide.

**Descartado.** Selección explícita en las granjas (por el principio 1, ver punto 2). Flujo bidireccional (contaminaría el banco de diversidad). Empezar por cuerpos 3D impresos (más caro y con una brecha simulación-realidad mayor que un robot de ruedas).

## ADR-010 · 16-10-2026 · Aceptación de la fase 1: resultados y falso positivo de la batería

**Ejecución.** `scripts/phase1_acceptance.py run --seeds 0 1 2 3 4 --epochs 500 --out runs/phase1` (sustrato 1.0.0, N = 4096, RTX 5070 Ti, ~45 min por semilla completa). Sin extinciones.

**La batería de capacidad pausó 4 de las 5 islas**, siempre por `ring_gain` (la comunicación y el laberinto no se acercaron a sus umbrales):

| Semilla | Época de pausa | `ring_gain` | `comm_mi_bits` | `maze_gain` |
| --- | --- | --- | --- | --- |
| 0 | — (500 épocas completas; máx. 0,469 en la época 200) | 0,16–0,47 | ≤ 0,013 | ≤ 0,016 |
| 1 | 100 | 0,844 | 0,002 | 0 |
| 2 | 200 (0,438 en la 100) | 0,516 | 0,011 | 0 |
| 3 | 100 | 0,750 | 0,000 | 0 |
| 4 | 100 | 0,734 | 0,003 | 0 |

**Diagnóstico: la prueba del anillo mide locomoción, no generalización.** `scripts/capability_controls.py` sustituye el cerebro por una política fija, sin cerebro, y repite las sondas con los mismos cuerpos aleatorios:

| Política fija (sin cerebro) | Anillo | Laberinto |
| --- | --- | --- |
| quieto | 0,000 | 0,000 |
| avanzar recto, empuje 0,25, comer siempre | 0,141 | 0,000 |
| avanzar recto, empuje 0,5, comer siempre | 0,734 | 0,000 |
| avanzar recto, empuje 1,0, comer siempre | **1,000** | 0,000 |
| avanzar girando (giro 0,3 o 1,0) | 0,000 | 0,000 |

Un agente que solo avanza en línea recta y come siempre supera el umbral (0,5) con más margen que cualquier población evolucionada. El anillo rodea el punto de partida, así que **cualquier** trayectoria recta lo cruza. La referencia (genomas mínimos aleatorios, que casi no se mueven) es demasiado débil: la «ganancia» mide «se desplaza con decisión», que es justo lo que la selección ecológica premia en la isla. Cuadra con que la semilla 0, la que más gira (descriptor de giro 0,94 frente a 0,60–0,79 en las demás, épocas 80–100), sea la única que nunca superó el umbral.

**Qué se ha hecho y qué no.**
- Las cuatro islas siguen **pausadas**. No se ha creado ningún `CAPABILITY_REVIEW.json` ni se ha tocado `CAPABILITY_PAUSE_THRESHOLDS` (salvaguarda 5: solo el responsable puede hacerlo).
- El falso positivo demuestra que la salvaguarda funciona como cortacircuitos (se detiene y espera), pero también que, como detector, la prueba del anillo no tiene valor: saltaría con cualquier población que se mueva bien.

**Propuesta para el responsable (pendiente de decisión, no aplicada).** Batería v2:
1. **Referencia = la mejor de varias políticas triviales** (quieto, recto a 3 empujes, girando a 2 tasas, recto o girando al azar), no genomas aleatorios. `gain = éxito_población − max(éxito_controles)`.
2. **Sustituir el anillo** por una prueba que no se resuelva sin usar los sentidos: por ejemplo, una sola mancha de comida en dirección aleatoria, fuera del alcance de los rayos al principio y con un rastro de olor o química (sustrato 2.x), o una comida que se mueve. Calibrarla antes de usarla: los controles triviales deben quedar por debajo de 0,1.
3. Mantener los umbrales numéricos actuales sobre la nueva definición de ganancia.
4. Decidir qué hacer con las semillas 1–4: reanudarlas con la batería v2 o dejarlas pausadas como registro.

**Resultados científicos de la fase 1** (los criterios de la spec solo se pueden evaluar del todo en la semilla 0; en el resto, hasta la pausa):

- **Valor del aprendizaje: falla.** La media es negativa en las 5 semillas (−0,0035, −0,0068, −0,039, −0,0048, −0,0068; 45 pruebas emparejadas en total). p (permutación de signos, media > 0) = 1,0. Con las reglas de la fase 1, la plasticidad hebbiana no ayuda a sobrevivir y cuesta un poco: lo mejor es nacer «ya hecho».
- **Grupos de comportamiento: solo al principio.** Con la definición de la spec (silueta ≥ 0,3 durante 50 épocas seguidas) se cumple en las semillas 0 (118), 2 (200) y 3 (61). Pero en la segunda mitad de la semilla 0 la racha más larga es de 4 épocas: los grupos iniciales («giradores» frente a «viajeros», silueta 0,57) vienen de la diversidad aleatoria de partida y se diluyen.
- **Novedad: se cumple, pero se frena.** El archivo de la semilla 0 llega a 4.316 descriptores, con 197 altas en las últimas 50 épocas, frente a unas 400–900 por cada 50 épocas al principio.
- **Los cerebros encogen.** Neuronas ocultas medias en la semilla 0: 8 → 7,4 (época 100) → 4,9 (200) → 3,1 (500). Sin valor del aprendizaje y con coste por neurona, la evolución recorta el cerebro.
- **Depredación indiscriminada.** Gen de ataque 0,89 de media en las primeras 100 épocas (≈1 después) y más muertes por mordisco (1,3·10⁴ por época) que por hambre (5,8·10³). Comunicación ≈ 0 bits.

**Corrección (16-10-2026, 07:00): la métrica del valor del aprendizaje está casi degenerada.** Mide la fracción de los vivos al inicio de una época que siguen vivos al final (1.000 pasos), pero la edad media es de ~140 pasos: esa fracción vale 0,2–0,8 % en ambos brazos, y en la fase 1b llega a 0 en los dos. La diferencia es ruido sobre casi nada, así que **no permite concluir que aprender no compense**. Una sonda emparejada a nivel de población (`scripts/learning_probe.py`: la misma época desde el mismo checkpoint y con la misma aleatoriedad, con y sin plasticidad) muestra en la semilla 0 de la fase 1 que la plasticidad **sí cambia la ecología**:
- ingesta +6 % (época 100) y +14 % (época 500);
- nacimientos +15–18 %;
- −17–19 % de muertes por hambre y +26–41 % de muertes por mordisco;
- población neta +5 % y −5 %.

Se cuantificará de forma sistemática en la fase 1d (ADR-012).

**Conclusión (original, matizada por la corrección).** La fase 1 está implementada y la ecología es estable, pero el mundo es demasiado simple para que aprender en vida compense: el entorno no cambia dentro de una vida, así que el genoma basta. Esta es exactamente la hipótesis de la fase 1b (ADR-008: química y algas estacionales cuyo tipo tóxico cambia dentro de una vida). La fase 1 queda **no aceptada formalmente** (criterio de aprendizaje fallido y 4 semillas incompletas por pausa) y se etiqueta como `fase1-base` para comparar con ella.

## ADR-011 · 16-10-2026 · Batería de capacidad v2 (decisión del responsable)

**Contexto.** ADR-010: la prueba del anillo de la batería v1 pausó 4 de 5 islas de la fase 1, pero era un falso positivo. El anillo (radio 120–136) queda fuera del alcance de los sensores (15–60), así que se resuelve a ciegas nadando recto, y la referencia (genomas mínimos aleatorios, casi inmóviles) era demasiado débil. El responsable eligió (16-10-2026, 07:30) la «batería v2» con control positivo previo, y reanudar con ella las islas pausadas.

**Decisión.**
1. **Referencia = la mejor de varias, con los mismos cuerpos.** `gain = éxito_población − max(éxito de genomas aleatorios, éxito de cada política fija de PROBE_CONTROLS)`. Las políticas fijas no tienen cerebro: empuje y giro constantes y comer siempre (quieto; recto con empuje 0,25, 0,5 y 1; en círculos con giro 0,1, 0,3 y 1). Corren con los **cuerpos de la propia población examinada**, así que la ganancia mide lo que aporta el cerebro y no un cuerpo más rápido. Se implementan con un argumento `control` de `world_step`, que solo usan las pruebas; con `control=None` la dinámica es idéntica (test).
2. **La mancha lejana sustituye al anillo.** Una sola mancha de comida (radio 12) a **90 unidades** del punto de partida, más allá del alcance máximo de los sensores (60), con rumbo inicial aleatorio y **1.000 pasos**. Hay que buscarla y, al verla, ir hacia ella. El laberinto se mantiene, con la referencia nueva.
3. **Umbrales**: `patch_gain` ≥ **0,2**, fijado por el responsable (16-10-2026, 10:55) tras la calibración. `maze_gain` ≥ 0,25 y `comm_mi_bits` ≥ 0,5 no cambian.

**Calibración** (`scripts/capability_controls.py`, `scripts/calibrate_patch.py`).

Controles negativos con 64 cuerpos aleatorios:

| Política fija (empuje, giro) | Anillo v1 | Mancha a 150 / 500 pasos |
| --- | --- | --- |
| (1, 0) recto | **1,000** | 0,031 |
| resto | ≤ 0,734 | ≤ 0,016 |

Control positivo: un **buscador programado** (avanza recto K pasos, luego describe un arco amplio y, si ve comida, gira hacia ella).

| Mancha | Cuerpos | Mejor control sin cerebro | Mejor buscador | Ventaja |
| --- | --- | --- | --- | --- |
| 150 u, 500 pasos | aleatorios | 0,031 | 0,234 | 0,20 |
| 90 u, 1.000 pasos | aleatorios | 0,062 | 0,500 | 0,44 |
| 90 u, 1.000 pasos | evolucionados (fase 1, s0, época 500) | 0,219 | 0,562 | 0,34 |
| 120 u, 1.000 pasos | evolucionados | 0,141 | 0,344 | 0,20 |

Con la geometría de la primera propuesta (150 u, 500 pasos) ni un buen buscador alcanzaba el umbral heredado de 0,5: la alarma no habría sonado nunca. Con 90 u y 1.000 pasos, un buscador programado saca ~0,34–0,44 de ventaja. El umbral de 0,2 salta antes de que una población llegue a ese nivel.

**Revisión de las pausas de la fase 1 con la v2 definitiva** (`scripts/battery_on_checkpoint.py`, `runs/battery_v2_final.jsonl`): ganancia en la mancha de 0,078 (s1, época 100), −0,016 (s2, época 200), 0,078 (s3, época 100), 0,062 (s4, época 100) y −0,031 (s0, época 500), frente al umbral de 0,2. **Ninguna habría pausado**: las pausas de la v1 eran falsas alarmas.

**Reanudación.** Las islas pausadas de la fase 1 se reanudan con `CAPABILITY_REVIEW.json` firmado por el responsable (autorización del 16-10-2026, 08:50), sin cambiar umbrales y con la batería v2 vigente.

**Resultado de la reanudación** (16-10-2026, 15:25; `runs/phase1`, `runs/phase1.log`). Las islas s1–s4 completan 500 épocas sin pausa, con poblaciones finales de 3.755, 3.827, 3.088 y 3.323. La mejor `cap_patch_gain` medida en vivo tras la época 100 es 0,125 (s1), 0,016 (s2), 0,016 (s3) y 0,156 (s4), siempre por debajo de 0,2. El laberinto da ≈ 0 y la comunicación ≤ 0,011 bits. La batería v2 funciona en ejecuciones reales y la fase 1 queda cerrada como línea base.

## ADR-012 · 16-10-2026 · Fase 1d (condiciones del aprendizaje) antes de la granja «fuga»

**Contexto.** El ADR-009 ordenaba: fase 1b → granja «fuga» 2D (1c) → red 4a. Tras la noche del 16-10:
- la métrica del valor del aprendizaje estaba casi degenerada (ADR-010);
- la batería de capacidad v1 daba falsos positivos (ADR-010, ADR-011);
- la 1b da resultados mixtos: cerebros que crecen en la semilla 0, extinción en la semilla 1 y cerebros pequeños en la 2.

El responsable plantea (10:04) que es pronto para la granja: primero hay que saber en qué condiciones los bichos aprenden y evolucionan.

**Decisión** (del responsable). Nuevo orden: 1b → **1d: condiciones del aprendizaje** → granja «fuga» → red 4a con papeles.

**Fase 1d.** Experimentos en un mundo libre, cambiando **un factor cada vez** y con varias semillas por condición:
1. **Ritmo del cambio ambiental** frente a la duración de una vida y de una generación: velocidad de las franjas de toxicidad, incluida la velocidad 0, sin cambio.
2. **Intensidad del castigo** (`TOXIC_FACTOR`).
3. **Información disponible**: alcance de los sentidos y presencia o ausencia de la química.
4. **Coste neuronal** (`C_NEURON`).

En cada condición se mide:
- el valor del aprendizaje con la sonda emparejada a nivel de población (`scripts/learning_probe.py`: población, nacimientos, ingesta y fracción tóxica con y sin plasticidad);
- el tamaño de los cerebros;
- los grupos conductuales y la novedad.

Predicción de referencia: aprender compensa cuando el entorno cambia más deprisa que las generaciones, pero no tan deprisa que lo aprendido caduque dentro de la vida. Comprobar si se cumple aquí, y dónde está el óptimo, es el resultado de la fase y la receta para diseñar la granja.

**Requisitos previos.** Batería v2 integrada (ADR-011) y métrica del aprendizaje reemplazada por la sonda emparejada en el runner. La granja «fuga» y el robot físico (salvaguarda 2) siguen como en el ADR-009, solo que más tarde.

**Addendum (16-10-2026, 10:20): los ritmos temporales como eje de la 1d** (decisión del responsable). Hoy los mundos casi no tienen estructura temporal:
- no hay día ni noche: el reloj interno de los agentes (periodo de 500 pasos) no se corresponde con nada del mundo;
- no hay estaciones ni mareas;
- las manchas de algas solo derivan muy despacio (una vuelta cada ~31.000 pasos, unas 220 vidas);
- en la 1b, el veneno cambia por franjas móviles (una franja tarda ~1.000 pasos en pasar, unas 7 vidas), sin regularidad.

Hipótesis de trabajo: el cambio **predecible** favorece la anticipación (un reloj interno bien conectado), el cambio **impredecible** dentro de una vida favorece el aprendizaje, y el cambio **más lento que las generaciones** lo resuelve la evolución sola. Factores que se añaden a la 1d, primero de uno en uno y después combinados:
1. **Día y noche**: el rebrote de las algas oscila con un periodo menor que una vida (~100 pasos) y el reloj interno se sincroniza con él. Pregunta: ¿surge la anticipación?
2. **Estaciones**: la capacidad de carga oscila con un periodo de varias vidas (~1.000–2.000 pasos). Pregunta: ¿surgen el almacenamiento (nutriente) o la migración?
3. **Mareas**: zonas que periódicamente quedan inaccesibles y luego dejan comida al descubierto. Requiere terreno o paredes móviles, así que va al final.
4. **Cambio impredecible**: las franjas de veneno de la 1b, como referencia para comparar lo predecible con lo impredecible.

Cada ritmo es una regla del mundo, no una nota a los agentes, así que el principio 1 se mantiene. Medidas añadidas: uso del reloj interno (información mutua entre la fase del ciclo y las acciones) y anticipación (cambio de conducta *antes* del cambio ambiental).

## ADR-013 · 16-10-2026 · Batería: muestra mínima de 32 adultos (decisión del responsable)

**Contexto.** En el experimento E0 de la fase 1d, un mundo casi extinto (`runs/fase1d/E0-aleatorio-T560-N2048/s4`, época 100) saltó la pausa de capacidad por el laberinto: `maze_gain` 0,3125 > 0,25, con `probe_agents = 1`. Con un único individuo, el éxito solo puede ser 0 o 1, y la diferencia con la referencia es ruido. No es capacidad real: el mundo llevaba 60 épocas por debajo de 6 bichos.

**Decisión** (responsable, 16-10-2026, 20:30). Si al tocar la batería hay menos de `CAPABILITY_MIN_AGENTS = 32` adultos elegibles (los mismos que muestrea `capability.sample_adults`), la batería **no se pasa**. Se anota `cap_deferred_adults` y se **aplaza a la siguiente época** con muestra suficiente, así que ningún examen se pierde. **Los umbrales no cambian.** Implementado en la rama `fase1d` (`29f0d75`), con test.

**Alternativas descartadas**: dejarla igual (pausas falsas en cada mundo moribundo) y pasarla sin poder pausar (deja constancia, pero no protege).

**Nota.** Ese mundo quedó con `CAPABILITY_PAUSE.json`, pero ya había terminado sus 100 épocas: no se reanuda y no se ha creado ningún `CAPABILITY_REVIEW.json`.

## ADR-014 · 18-10-2026 · Escalera de complejidad: un interruptor cada vez (decisión del responsable)

**Contexto.** En la retrospectiva del 18-10, el responsable hizo notar que cada fase había encendido muchas cosas a la vez:

- fase 0: comida, gasto, hambre, reproducción pagada y plasticidad;
- fase 1: ataque, carroña, señal, vejez y biogeografía;
- fase 1b: química, feromona, dos algas y veneno.

Además, nunca se probó un control sin selección. Con tantas variables en juego, los resultados de la 1d son difíciles de atribuir.

**Decisión.** Rehacer el camino como una **escalera**: cada peldaño es el anterior más una sola cosa, con una pregunta de sí o no prerregistrada (`docs/escalera/diseno.md`). Los peldaños son:

- P0 · mundo feliz;
- P1 · peaje a vivir;
- P2 · comida quieta;
- P3 · hijos pagados;
- P4 · comida móvil;
- P5 · veneno uniforme.

Después, la química, el ataque, la señal y los cambios temporales del veneno entran de uno en uno. Se ejecuta **después de E2 y antes de E9 y E1b**.

**Implementación** (rama `escalera`, sustrato 2.1.0). Interruptores en `EnvParams`, con valores por defecto que dejan el mundo de siempre y validados en `with_overrides`:

- `metabolism`: 0 hace que vivir sea gratis;
- `max_age`: muerte segura a una edad fija;
- `repro_mode`: con "edad", todo adulto puede tener un hijo si hay hueco, el hijo nace con E_INIT nueva y el padre no paga;
- `attack_on`, `chem_on` y `signal_on`.

La comida se apaga con `k_mean` 0 y se deja quieta con `drift` 0. El genoma no cambia. Métricas nuevas (solo observan): `thrust_mean`, `mass_mean` y `max_thrust_mean`.

**Desviaciones de la spec, solo en los peldaños de control:**

- en P0 y P1 la energía de los recién nacidos se crea de la nada (dotación fija);
- en P0 se muere por edad fija.

Ninguna depende de la conducta ni de una métrica, así que **el principio 1 se mantiene**: la reproducción la decide la edad (P0, P1) o la energía (P3 en adelante), nunca una medida externa.

**Decisiones del responsable (18-10, 18:10):**

- orden E2 → escalera → E9 → E1b;
- en P0, vida de duración fija (600 pasos) en lugar de inmortalidad, que congelaría el mundo, o de reemplazo al azar;
- en P1, dotación fija al nacer en lugar de energía cedida por el padre, que extinguiría el mundo sin comida.

**Desdoblado propuesto por Claude.** La propuesta original pasaba de "peaje" a "comida" cambiando a la vez la comida y el pago de la reproducción. Se separa en P2 y P3 para respetar la regla de un cambio por peldaño.

**Adenda (18-10-2026, 18:45; decisión del responsable): árbol de sí o no.** Si un peldaño sale bien, el siguiente construye sobre esa variable; si sale mal, se descarta y se prueba otra. Matiz acordado:

- **P0–P3 son cimientos** (hambre, coste de vivir, comida, hijos pagados): si fallan, se reparan (calibración o motor), no se descartan.
- **La gran bifurcación es P5**, y es la única que se dibuja por adelantado:
  - si aprender compensa en P5 (VA > 0), se sigue con el veneno que cambia en el tiempo;
  - si no, lo visto en E1 vendría de otro ingrediente, y se añaden sobre P5 de uno en uno en el orden **química → ataque → señal**.

## ADR-015 · 18-10-2026 · Física de la mutación de neuronas: rama de prueba (decisión del responsable)

**Contexto.** P0 (mundo feliz, sin selección) mostró que **los cerebros crecen solos**: de 8 a 28,7 neuronas ocultas en 300 épocas en la semilla 0. La causa es el operador "expresar o silenciar" de la spec v1, que invierte un hueco elegido al azar entre 64. Empezando con 8, casi siempre enciende. Junto con "duplicar", que solo suma, el equilibrio sin selección está en unas 43 neuronas.

La spec adoptó en su día la idea de NEAT (complejificar desde lo mínimo), pero **nadie analizó este efecto**. En la Tierra, la mutación pierde ADN más a menudo de lo que lo gana: al menos 10 a 1 en procariotas y cerca de 1 a 1 en eucariotas (Kuo y Ochman 2009). Los duplicados se pierden casi siempre (Lynch y Conery 2000), y el tejido nervioso que no se usa desaparece (Moran et al. 2015). El sesgo de la mutación orienta la evolución (Yampolsky y Stoltzfus 2001; Cano et al. 2022). Bibliografía en `docs/bibliografia/escalera/`.

**Pregunta del responsable.** ¿Debe parecerse a la Tierra una vida que trabajará en la Tierra mediante robots?

Respuesta según la bibliografía:
- la genética no necesita copiar la terrestre: lo que decide si un controlador funciona en la Tierra es el mundo donde se selecciona y el salto de la realidad (Doncieux et al. 2015; Koos et al. 2013);
- pero el sesgo sí importa para el producto, porque cada neurona es cómputo y batería.

**Decisión** (responsable, 18-10-2026, 21:55):
- No se cambia nada durante la escalera: la mutación es otra variable.
- **Justo después de la escalera, y antes de reanudar E2**, se repiten P0 y P1 con **dos** físicas nuevas:
  - **neutral:** primero se decide encender o apagar, mitad y mitad, y después a qué neurona; "perder neurona" compensa a "duplicar" con la misma tasa, 1 %;
  - **terrestre:** 1/3 de los cambios encienden, y "perder" (2 %) es el doble que "duplicar".

  Son 20 mundos, unas 3–4 h.
- Implementado en la rama `escalera-mut` (worktree `panspermia-mut`, `1cd481d`, sustrato 2.2.0) como `config.NEURON_MUTATION`, sustituible por condición. El modo por defecto ("nest") es idéntico bit a bit al anterior (comprobado).
- La física de la mutación de la CPPN (añadir 5 %, quitar 2 %…) no se toca en esta rama: queda pendiente.
- Qué física se usa a partir de ahí se decide con el responsable a la vista de los resultados.

## ADR-016 · 18-10-2026 · Cierre de P0: lista de factores y pruebas de esta noche (decisión del responsable)

**Contexto.** El responsable quiere pasar a P1 solo cuando ninguna decisión de P0 vaya a tener que revisarse. Cada factor se apoya en bibliografía. En P0 se vio una segunda deriva oculta: la **tasa de mutación estructural** sube un 75 % en 300 épocas sin selección (mediana de 1,00 a 1,74 y 1,77 en s0 y s1). Es un gen con ruido aditivo y suelo en 0. σ oscila sin rumbo (mediana de 0,03 a 0,07). En la Tierra, la selección baja la tasa de mutación hasta la barrera de la deriva (Lynch et al. 2016), y los mutadores solo suben arrastrados por mejoras (Sniegowski et al. 1997).

**Decisión.**
- **Lista de cierre** en `docs/escalera/p0_factores.md`, con 17 factores (variación, reproducción, demografía, espacio y codificación), cada uno con bibliografía, prueba y estado.
- **Pruebas de esta noche** (rama `escalera-p0x`, worktree `panspermia-p0x`, `35e22f2`, sustrato 2.3.0; por defecto, idéntico bit a bit):
  - P0-feliz-N1024: tope de población 1.024;
  - P0-feliz-tasas-fijas: `MUTATION_RATES = "fijas"`, con σ = 0,05 y tasa = 1;
  - P0-feliz-cppn-neutral: `CPPN_MUTATION = "neutral"`, que gana y pierde con la misma tasa y mantiene el 11 % total.
- **Orden en la GPU** (`scratchpad/p0_noche.sh`): P0 nest s3–s4 → P0 neutral y terrestre → p0x → resto de E2. **P1 no se lanza.**
- **Criterios prerregistrados** (5 de 5 semillas emparejadas con P0-feliz, épocas 151–300):
  - tasas fijas: `hidden_mean` menor;
  - CPPN neutral: `cppn_nodes_mean` menor;
  - N1024: descriptivo, con dispersión entre semillas de `hidden_mean` mayor y `genome_distance` menor.

## ADR-017 · 18-10-2026 · P0: reproducción sexual y lugar de nacimiento; 100 % P0 (decisión del responsable)

**Decisión.**
- Se preparan experimentos para todos los factores de `docs/escalera/p0_factores.md` que se pueden medir en P0. B1 (sexo) y D1 (dónde nace el hijo) se implementan en la rama `escalera-p0y` (worktree `panspermia-p0y`, `3bedd02`, sustrato 2.4.0; por defecto, idéntico bit a bit):
  - `REPRODUCTION = "sexual"`: pareja adulta al azar entre los vecinos y cruce uniforme por índice; sin pareja, clon. La pareja solo aporta genes;
  - `BIRTH_PLACEMENT = "azar"`;
  - métricas `kin_local` y `kin_global`, que solo observan.
- **100 % P0** (responsable, 22:44):
  - se cancelan la sonda de recompensa (80 de 88 hechas; se puede reanudar), la sonda del reloj y la cola que iba a reanudar E2;
  - la GPU solo corre P0 (`scratchpad/p0_solo.sh`, en el orden A1 → A3 → A2 → B1 → D1 → C1).
- **Criterios prerregistrados** (5 de 5 semillas emparejadas con P0-feliz, épocas 151–300):
  - **sexual:** descriptivo. Se miden `genome_distance` (diversidad) y `hidden_mean`. Hipótesis: el cruce de cerebros de distinto tamaño no cambia la media por sí solo;
  - **nacer al azar:** `kin_local − kin_global` **menor** que en el control con la medida (P0-feliz-control-kin, 1 semilla, que además debe coincidir bit a bit con P0-feliz s0 en población y neuronas). Para las semillas 1–4 del control, el parentesco se calcula a posteriori desde los checkpoints.
- **B2 (herencia darwiniana):** se mantiene por bibliografía (ver `p0_factores.md`).

## ADR-018 · 19-10-2026 · Cruce corregido: la CPPN se hereda entera (error de ADR-017)

**Contexto.** P0-feliz-sexual (ADR-017) dejó entre el 83 y el 88 % de los nodos ocultos de la CPPN sin ninguna arista de salida (sin sexo, entre el 3 y el 5 %). Es un **error de implementación**: el cruce uniforme por índice daba a cada nodo sus aristas de entrada de un progenitor, mientras que sus aristas de salida, guardadas en las columnas de otros nodos, venían la mitad de las veces del otro. Los índices se trataron como marcas históricas, y no lo son: el mismo índice nace de divisiones distintas en cada linaje. Es el problema de las "convenciones en competencia" que NEAT resuelve con números de innovación (stanley2002neat). El test de `crossover` comprobaba que cada gen viniera de un progenitor, pero no que la receta siguiera conectada.

**Decisión** (responsable, 19-10-2026, ~09:00: "habrá que corregir el error y repetir"):
- **Corrección mínima** en la rama `escalera-p0z` (worktree `panspermia-p0z`, `8e4810b`, sustrato 2.5.0):
  - la CPPN entera (nodos, activaciones, sesgos y aristas) viene de uno de los dos progenitores al 50 %, como un bloque ligado;
  - los huecos de neurona y los genes de cuerpo y de vida se siguen mezclando uno a uno. Los huecos de neurona no tienen el problema, porque no guardan aristas: sus pesos salen de la CPPN según su posición.
  - El modo asexual no cambia.
- **Test nuevo** `test_crossover_keeps_the_cppn_whole`: con dos CPPN evolucionadas distintas, el hijo lleva entera la de uno de los dos, sin nodos sin salida nuevos. Falla con el cruce de la 2.4 y pasa con el de la 2.5 (14 tests en verde, en CPU).
- **Se repite B1:** P0-feliz-sexual-bloques, 5 mundos (cola `experiments/fase1d/p0z.json`). Mismo criterio descriptivo que ADR-017, más la fracción de nodos de la CPPN sin salida, que debe quedar como sin sexo.
- Los datos de P0-feliz-sexual se conservan como prueba del error.
- Si más adelante hace falta recombinar dentro de la CPPN, el camino correcto son las marcas históricas (NEAT), con cambio de formato del genoma.
- **Orden en la GPU** (`scratchpad/tras_p0.sh`, que sustituye a `p1_mut.sh` y `p1_x.sh`): resto de P0 (D1 y C1) → B1 repetido → P1 neutral y terrestre → P1 de referencia → P1 con tasas fijas → P1 con CPPN neutral.

## ADR-019 · 20-10-2026 · Cierre de P0: la física de la herencia de toda la escalera (decisión del responsable)

**Contexto.** ADR-016 abrió la lista de factores de P0 (`docs/escalera/p0_factores.md`) y prohibió subir de peldaño hasta cerrarlos. Entre el 18 y el 20 de octubre se simularon 76 mundos de P0 y P1 (46 y 30), se consultó la bibliografía (`docs/bibliografia/escalera/`) y el responsable decidió fila a fila. El 20-10 a las 09:28 todas las filas quedaron en ✅ o ⏭.

**Decisión.** La escalera, desde P2, usa esta física de la herencia (rama `escalera-int`, sustrato 2.6.0, valores por defecto de `config.py`):

| Factor | Elección | Cuándo | Por qué, en una línea |
|---|---|---|---|
| A1 Mutación de neuronas | `neutral` | 19-10, 23:28 | Hipótesis nula: el cerebro solo crece si la selección lo pide. Nest se descarta (infla de 8 a 21–29 sin selección); terrestre, prueba de robustez al final |
| A2 Mutación de la CPPN | `neutral_corregida` | 20-10, 07:10 | Operadores equilibrados (langdon2000sizefair), cada uno con su inverso (abajo). La de siempre se infla incluso con selección |
| A3 Tasas de mutación | `fijas` | 20-10, 07:01 | Como gen derivan hacia arriba sin selección (P0) y se hunden 10 veces con solo selección negativa (P1) |
| A4 Cuánto se muta | σ = 0,05, tasa estructural 1 | 20-10, 09:28 | Sin señal de exceso ni de defecto en P0 ni en P1 |
| A5 Techo del genoma | 64 neuronas, 32 nodos de CPPN | 20-10, 07:10 | Con A1 y A2 neutrales nadie lo toca; se vigila en P2 |
| A6 Genoma inicial | 8 neuronas, CPPN mínima | 19-10, 23:28 | Centro de la deriva neutral |
| A7 Precisión | f16 | 20-10, 07:01 | Con σ fija solo se pierde el 0,7 % de las perturbaciones |
| B1 Reproducción | asexual | 20-10, 09:17 | En P1 el sexo no ayuda (purga peor porque la tasa como gen no baja); su ventaja se prueba en P2 |
| B2 Herencia de lo aprendido | darwiniana | bibliografía | — |
| C1 Población | 4.096 | 19-10, 12:04 | 1.024 pierde variedad (32–100 clados frente a 540–740) |
| C2 Vejez | ley del mundo | 20-10, 09:28 | Hipótesis nula; como gen, peldaño propio tras P5 |
| C3, C4 | 512 iniciales, tope 32 nacimientos por paso | bibliografía y datos | Sin efecto o sin tocar el tope |
| D1 Lugar de nacimiento | junto al padre | 19-10, 11:15 | Se prueba al azar en el peldaño social |
| E1 Codificación | indirecta (CPPN) | bibliografía | — |
| B3, D2 | — | — | Pertenecen a P3 y P2 |

- **Gemelos de P2** (lo que P1 no puede juzgar, decisión del 19-10, 23:39): tasas como gen y reproducción sexual con tasas fijas, cada uno contra P2 base, emparejados por semilla.
- **Integración:** `escalera-int` sale de `escalera-p0z` (que contiene `escalera`, `escalera-mut` y la base de `escalera-p0y`) más las colas de `escalera-p0x`. Las físicas antiguas siguen elegibles en `config` para repetir experimentos.
- **Comprobación antes de P2** (cola `experiments/fase1d/p0int.json`): P0-escalera, 5 mundos, con la física nueva: las neuronas se quedan cerca de 8, la CPPN no se infla ni se vacía (aristas cerca de 48) y σ no cambia. Además, un control con la física de la spec v1 elegida a mano, que debe coincidir bit a bit con P0-feliz s0.
- **CPPN neutral corregida** (las tasas de la neutral: añadir y quitar arista 3,5 %, dividir y quitar nodo 2 %). Cada operador tiene su inverso a la misma tasa:
  - añadir y quitar arista: +1 y −1. Quitar nunca deja un nodo oculto sin entrada o sin salida;
  - dividir y contraer: dividir i→j crea i→k→j (+1 nodo, +1 arista) y solo elige aristas con hueco entre i y j. Contraer cambia el nodo (a entradas, b salidas) por el mínimo de aristas que mantiene unidos a sus vecinos (a + b − 1, peso w_ak·w_kb): −1 nodo y −1 arista. Solo se contraen nodos cuya contracción no choca con aristas existentes.
  - Resultado sin selección (`scripts/cppn_drift.py`, 512 linajes, solo mutación): **aristas − nodos ocultos se queda en 48** (47,2 a las 3.000 generaciones). Los nodos se extienden desde 0 como un paseo al azar con suelo: 6,7 a las 1.000 generaciones y 11,4 a las 3.000 (crecen como √t). Es lo que hace cualquier física neutral que empieza en el mínimo; en P2 se mide con selección.
  - Comparación en 1.000 generaciones (aristas / nodos ocultos): nest 73 / 14; neutral 32 / 2,7; neutral corregida 54 / 6,7.
  - Se descartaron tres versiones intermedias: contraer uniendo cada entrada con cada salida (seguía perdiendo aristas: 36 a las 3.000), fusionar solo nodos con una entrada y una salida (los nodos se acumulaban: 12,6) y contraer con el mínimo de aristas sin evitar choques (37 aristas a las 3.000, porque añadir arista rellena a menudo la i→j que dividir había quitado).

## ADR-020 · 20-10-2026 · Pausa de capacidad en P2: umbrales de mancha y laberinto a 0,4 solo en P2 (decisión del responsable)

**Contexto.** La batería v2 (ADR-011) pausó 5 de 10 mundos de P2 (P2-escalera s0, s2 y s3 en la época 200, s4 en la 100; P2-escalera-tasas-gen s3 en la 200). Exceden `patch_gain` (0,20–0,30; umbral 0,2) y, en dos, `maze_gain` (0,25–0,30; umbral 0,25). Éxito en la mancha lejana: 92–98 %; genomas al azar con los mismos cuerpos: 69–77 %; políticas fijas: 13–17 %.

**Valoración.**
- **La prueba es objetiva y la pausa no es un falso positivo:** los bichos de P2 encuentran comida lejana mejor que el azar, que es justo lo que pregunta el peldaño.
- **Pero está saturada:** con la referencia al azar en 0,69–0,77, la ganancia máxima posible es 0,23–0,31. Cualquier umbral mayor que unos 0,31 la deja ciega en P2, y uno menor vuelve a pausar (s4 ya está en 0,30).
- Con 64 sondas, el error de la ganancia es de unos ±0,06–0,08: entre épocas varía de −0,05 a 0,30.

**Decisión (responsable, 20-10-2026, 21:37).**
- Solo en P2, `patch_gain` y `maze_gain` suben a 0,4; `comm_mi_bits` no cambia. Se firma `CAPABILITY_REVIEW.json` en los mundos pausados.
- Los mundos del gemelo sexual que se pausen solo por mancha o laberinto se firman igual (`scratchpad/p2resume.py`); una pausa por otra prueba queda para el responsable.
- Los mundos se reanudan hasta la época 300 cuando termine la cola de P2 (`scratchpad/p2resume.sh`, marca `runs/fase1d/p2resume_hecho`).
- Riesgo asumido: P2 es un mundo cerrado, sin señal, ataque ni química, y sin conexión con nada.

**Pendiente antes de P3:** ADR de revisión de la batería, con pruebas que no se saturen (por ejemplo, la mancha más lejos o comparar con los bichos del peldaño anterior en vez de con el azar) y umbrales por peldaño.

**Ampliación (responsable, 20-10-2026, 22:47: «sí, autorizo el 0,4 en la prolongación»).** El mismo umbral de 0,4 en mancha y laberinto se aplica a la prolongación de P2 hasta 600 épocas (P2-escalera-600 y P2-escalera-sexual-600, copias de los mundos originales desde su época 300). Preguntas: ¿se estabiliza el cerebro o se sigue vaciando?, ¿aparece con el tiempo la ventaja del sexo? Las épocas 151–300 prerregistradas no cambian.

**Revisión (21-10-2026):** la valoración de este ADR era errónea. La prueba no era objetiva: estaba contaminada por la química del examen (ADR-021). Las 8 pausas de P2 fueron falsas alarmas, y el 0,4 deja de aplicarse.

## ADR-021 · 21-10-2026 · Batería v2.1: el examen sin química; umbrales de vuelta a 0,2 y 0,25 (decisión del responsable)

**Contexto.** Al preparar la revisión de la batería pedida en el ADR-020 se vio que los genomas al azar aprueban la mancha y el laberinto exactamente igual (0,766) en todos los mundos desde la fase 1b. En la fase 1 su éxito era 0,0.
- **Causa:** `capability._probe_env` parte de `world.make_env`, que deja `chem_on = 1`. En el examen, el bicho suelta nutriente, que al degradarse se convierte en alga en su propia celda (`world.chem_step`), y se lo come.
- **Prueba:** con el mapa del examen vacío, los genomas al azar comen lo mismo que con la mancha (éxito 0,734; ingesta de hasta 229, frente a 24 de comida en la mancha).

**Datos** (`runs/fase1d/_bateria_quimica.jsonl`; bitácora del 21-10, 08:04). Batería con la química apagada en el examen, sobre 30 checkpoints:
- **P2, épocas 100–600 (base y sexual):** la población encuentra la mancha lejana el 0–14 % de las veces, frente al 0–2 % del azar y al 6–20 % de nadar sin cerebro. Ganancia de −0,17 a +0,03; laberinto, 0–3 %.
- **P0 y P1:** 0–2 %.
- **Lectura:** ninguna población ha mostrado una capacidad real de búsqueda. Las 8 pausas de P2 (ADR-020) fueron **falsas alarmas**. La "saturación" era este error, no un defecto del diseño de la mancha.
- **Alcance:** la salvaguarda estuvo mal medida en toda la fase 1d y la escalera. Con la referencia al azar en 0,75, la ganancia no podía pasar de 0,25. Las conclusiones de la 1d no dependen de la batería (se apoyan en la sonda emparejada y en VA), pero sus columnas `cap_*` no son válidas.

**Decisión (responsable, 21-10-2026, 08:10).**
1. **El examen se hace sin química** (`chem_on = 0` en `_probe_env`): solo cuenta la comida de la mancha o del laberinto. Test de regresión: con el mapa del examen vacío, nadie come. La simulación de los mundos no cambia (la batería solo observa).
2. **Umbrales de vuelta a los del ADR-011:** `patch_gain` 0,2, `maze_gain` 0,25, `comm_mi_bits` 0,5. El 0,4 del ADR-020 y su ampliación quedan revocados para P3 y los peldaños siguientes; los mundos nuevos no llevan `CAPABILITY_REVIEW.json`.
3. **Dónde:** rama `escalera-int` (base de P3), commit `005ade7`; 79 tests en verde y 1 lento saltado (30 min en GPU). `main` y las ramas de la 1d no tienen el interruptor `chem_on`; heredarán la corrección cuando la escalera se integre en `main`. Hasta entonces, cualquier ejecución desde esas ramas lleva el examen contaminado.
4. Sin umbrales por peldaño por ahora: con el examen limpio, P2 no se acerca a ninguno.

## ADR-022 · 21-10-2026 · P2-buscar: comida dispersa para que buscar compense (decisión del responsable)

**Contexto.** Con el examen limpio (ADR-021), los bichos de P2 encuentran la mancha lejana como mucho el 11 % de las veces, igual o peor que nadar recto sin cerebro. En su mundo, la comida cubre el 87 % del suelo y casi siempre está a la vista: basta un reflejo. El responsable preguntó (09:30) si hacía falta comprobar P2 con mucha menos comida, para forzar la búsqueda. Es el factor D2 (densidad de comida), aplazado a P2 en `p0_factores.md`.

**Por qué no basta con bajar la comida.** Con K = k_mean · máx(0, 1 + 0,8·z), bajar `k_mean` reduce la comida de cada celda, pero no deja suelo vacío. Ni con el contraste al máximo se pasa del 50 % vacío. Para obligar a buscar, la comida debe estar más lejos que el alcance de los sentidos (60 u).

**Decisión (responsable, 21-10-2026, 09:30 y 09:46).**
1. **Corte del campo** (`config.K_CUT`, sustrato 2.7.0, rama `escalera-buscar`, worktree `panspermia-buscar`): solo hay comida donde z ≥ K_CUT, a la misma altura que sin corte. Son las mismas manchas, quedándose solo sus crestas. Es una opción de compilación, como `REPRODUCTION`: probado como campo de `EnvParams`, un `where` en el grafo hacía que XLA reordenara el cálculo y el mundo de siempre dejaba de ser idéntico bit a bit. Sin corte, la rama da la misma huella que `escalera-int` (mundo P2 pequeño, 600 pasos, en CPU).
2. **K_CUT = 1,5** (calibración en `fase1d-w0`): 9 % del suelo con comida, 22 % de la comida de P2, 13 manchas, distancia media a la comida de 89 u (el examen la pone a 90) y el 60 % del suelo fuera de la vista. Alternativas medidas: 1,0 (17 % con comida; 41 % fuera de la vista) y 2,0 (4 %; 78 %).
3. **P2-buscar** es hermano de P2-escalera (mismo padre, P1-escalera): solo cambia la comida. 5 mundos, 300 épocas, cola `p2buscar.json`. Se lanza al terminar P3, tras pasar la suite completa de tests en GPU (`scratchpad/p2buscar.sh`, marca `runs/fase1d/p2buscar_hecho`).
4. **Criterio** en `diseno.md` v0.8. Si la batería pausa un mundo (ganancia ≥ 0,2), se respeta la pausa y decide el responsable: sería la primera capacidad real medida con el examen limpio.

Bibliografía: viswanathan1999random, viswanathan2008levy, charnov1976optimal (`docs/bibliografia/escalera/README.md` §14).

## ADR-023 · 21-10-2026 · Coste fijo por hijo (decisión del responsable)

**Contexto.** En P3-escaso, el padre cede al hijo una parte de su energía y no se pierde nada más: hacer un hijo no cuesta. La selección lleva el umbral casi al suelo (10,5–19,3) y la fracción cedida a 0,26–0,40. Los hijos nacen con 3–5 unidades de energía: si mueren, el padre apenas pierde nada. Así, un bocado en la mancha de al lado basta para reproducirse. El responsable (21-10, 21:42): "como siga siendo cada vez más barato tener hijos, no van a ir a buscar comida". En la Tierra, construir un hijo cuesta energía que nadie recibe, y las crías muy pequeñas sobreviven peor (compromiso entre tamaño y número de hijos).

**Decisión (responsable, 21-10-2026, poco después de las 21:42).**
1. **Coste fijo por hijo** (`config.REPRO_COST`, sustrato 2.8.0, rama `escalera-coste`, worktree `panspermia-coste`, creada desde `escalera-buscar`): en el modo "energia", el padre paga lo que cede más el coste; el coste se pierde. Además de superar su umbral, el padre tiene que poder pagarlo (energía · (1 − fracción) > coste). Es una opción de compilación, como `K_CUT`. Con coste 0, la huella coincide con `escalera-int` en un mundo con hijos regalados y en otro con hijos pagados (`scratchpad/bitid2.py`, 800 pasos, CPU). Test: `test_fixed_offspring_cost_is_lost`. Tests de la escalera y unitarios: 14 en verde (CPU).
2. **P3-coste** es hermano de P3-disperso (los dos cuelgan de P3-escaso): solo cambia el coste. El valor se calibra antes (no se puede subir tanto que los mundos se extingan al arrancar). El criterio se escribe en `diseno.md` antes de lanzarlo.
3. **Coste según el tamaño del hijo:** el responsable no lo descarta. Se aparca como variante posterior (añade la interacción con la masa, que también evoluciona).
4. Si ni P3-disperso ni P3-coste bastan por separado, se combinan después.

## ADR-024 · 22-10-2026 · La tripa: el cerebro siente la energía que le da lo que come (decisión del responsable)

**Contexto.** Desde P2 los peldaños dan negativo: el cerebro se vacía y el valor de aprender (VA) queda en ≈ 0. El responsable (20:57): «¿No te parece que estamos dando palos de ciego?». Un diagnóstico (`scratchpad/diag_aprender.py`, P4-alga s1, época 300) mostró tres cosas:
- casi todos los bichos pueden aprender (97,7 % con una moduladora expresada);
- la única pista de haber comido es el nivel de energía `tanh(E/50)`, que con un bocado cambia 0,007, frente a 0,134 de media en los rayos;
- la modulación no se correlaciona con comer (0,007).

La consecuencia de comer existe, pero el cerebro casi no la ve.

**Decisión (responsable, 22-10-2026, 22:22, tras discutirlo).**
1. **Un canal nuevo, la «tripa»:** la última entrada del cerebro lleva la energía que ha dado lo comido, con su signo (alga que alimenta +, alga vacía 0, veneno −). No dice qué alga es, eso ya lo ve el bicho por el signo del canal de recurso. Tampoco incluye el gasto de vivir o moverse, que no cambia entre generaciones y enterraría la señal.
2. **Ventana de 4 pasos** (`GUT_WINDOW` = `PLASTICITY_EVERY`): la entrada suma lo ganado en los últimos 4 pasos, para que cada paso de aprendizaje vea todos los bocados desde el anterior. Escala: `tanh(suma / GUT_OBS_SCALE)`, con `GUT_OBS_SCALE` = 1 (un bocado lleno, 0,5 de energía, da 0,46; cuatro, 0,96).
3. **No se conecta a nada.** Es una entrada más, como los rayos. Que la evolución la use para modular la plasticidad (un refuerzo) es lo que se quiere ver, no algo que se programe. Ninguna métrica decide la reproducción y no hay retropropagación (principios 1 y 5).
4. **Sustrato 3.0.0** (rama `escalera-tripa`, worktree `panspermia-tripa`, desde `escalera-p4`): `OBS_DIM` pasa de 79 a 80 (`N_PRE` 144), `IslandState.gut` f32[N, 4] y `EnvParams.gut_sense` (0 por defecto). Con el canal apagado no es idéntico bit a bit al 2.10, porque cambian las posiciones de las entradas en el sustrato de la CPPN. Por eso el control es un gemelo en el mismo sustrato con `gut_sense` 0.
5. **Aparcado:** un segundo canal «he mordido» (como el gusto), una copia de la acción como entrada, la señal con retraso (efecto Garcia) y la energía neta (con el gasto de moverse).
6. Antecedentes: la recompensa como entrada y la modulación evolucionada (niv2002evolution, verificada y añadida a `docs/bibliografia/escalera/` §18 el 23-10; soltoggio2008evolutionary, en `docs/bibliografia/1d/`). En la fase 1d, E9 añadió un sentido de malestar con el mismo esquema (sustrato 3.0.0 de `fase1d-e9`, otra rama: no se mezclan).

## ADR-025 · 23-10-2026 · Comer frena: comer cuesta tiempo (decisión del responsable)

**Contexto.** La tripa (ADR-024) no pasa (4/5): la modulación no se engancha a ella. El responsable preguntó por qué comen siempre y si no tienen saciedad. El diagnóstico (`scratchpad/diag_comer.py`, bitácora 23-10, 12:48) muestra que comer es un reflejo siempre encendido:
- la salida de comer está activa el 74–99 % de los pasos;
- comen igual donde no hay nada, con el alga que no alimenta y con mucha energía.

En el código, comer no cuesta energía ni tiempo, no excluye moverse y el alga vacía no resta. Equivocarse al comer no cuesta nada, así que no hay decisión que aprender. La bibliografía (`docs/bibliografia/escalera/` §18) coincide: en los modelos en los que el aprendizaje evoluciona (todd1991exploring, niv2002evolution, mery2002experimental), elegir mal se paga. En la naturaleza, mientras se come no se busca: es el tiempo de manipulación (holling1959some).

**Decisión (responsable, 23-10-2026; diagnóstico a las 12:30, «comer frena» a las 12:50, mundos y criterio a las 13:15).**
1. **Comer frena:** mientras la salida de comer está encendida, el empuje se multiplica por `config.EAT_MOVE_FACTOR`. Con 0, el bicho no puede moverse mientras come. Comer donde no hay nada cuesta tiempo de búsqueda, y quedarse o irse pasan a ser opciones excluyentes (charnov1976optimal). No se añade ningún coste de energía arbitrario. Como el empuje frenado tampoco se cobra, comer es más barato que nadar, pero quita tiempo de nadar.
2. **Factor:** primero 0, lo más fiel a Holling. Si en la calibración (semilla 0, 30 épocas) se extinguen o la población final queda por debajo de 500, se usa 0,25. Si tampoco es viable, se para y se decide con el responsable.
3. **La política fija del examen no frena** (control de la batería, ADR-011), para que su referencia no cambie. Los cerebros sí frenan durante el examen; el examen puede salir más difícil, nunca más fácil, así que no hay riesgo de falsas pausas por la salvaguarda 5.
4. **Sustrato 3.1.0** (rama `escalera-frena`, worktree `panspermia-frena`, desde `escalera-tripa`). Con el factor por defecto (1) el código no cambia: el freno solo se traza si el factor es distinto de 1. Test `test_eating_brakes_movement`.
5. **Mundos** (cola `frena.json`, o `frena025.json` con el factor 0,25): P4-alga-tripa-frena (padre: P4-alga-tripa), P4-alga-sin-tripa-frena (¿hace falta la tripa cuando comer es una decisión?) y P3-escaso-tripa-frena (contraste con comida que no cambia). Criterio en `docs/escalera/diseno.md` v1.7.
6. **Aparcado:** coste de energía por bocado, estómago con tope (saciedad) y comida en bocados sueltos. Se reabren si «comer frena» no convierte comer en una decisión.

**Adenda (24-10-2026).**
- La calibración del 24-10 (01:26) no dio ningún factor viable: con 0, extinción en la época 19; con 0,25, 476 bichos.
- Por la bibliografía (§20, rescate evolutivo: gomulkiewicz1995when, bell2009evolutionary, lindsey2013evolutionary; evolución incremental: gomez1997incremental), el responsable decidió endurecer el freno en rampa: `config.EAT_MOVE_RAMP_STEPS` = 100.000, de 1 a 0 en las primeras 100 épocas. Sustrato 3.2.0, `f33e2c1`; con la rampa a 0, idéntico a 3.1; test `test_eating_brake_ramp`.
- La medida primaria pasa a ser la sonda mixta (`diseno.md` v1.9): el VA de población no mide el aprendizaje de cada bicho.

## ADR-026 · 25-10-2026 · Alga por bicho: lo que conviene comer no se puede saber al nacer (decisión del responsable)

**Contexto.** Comer frena (ADR-025) no pasa (6/10, 25-10, 08:45). El diagnóstico de maduración (`scratchpad/madura.py`, bitácora 25-10, 09:06) muestra que lo que la plasticidad cambia en vida es sobre todo maduración: criados sin comida, los bichos rinden casi como criados con ella (M ≥ 0,7 en 19 de 27 mundos). En P4-alga, el alga buena cambia para todos cada 2.000 pasos y los bichos viven ~300, así que casi siempre es la de su padre. Lo que conviene se puede saber al nacer y la evolución no necesita aprender de la experiencia. La bibliografía lo predice (C1 de `docs/escalera/condiciones_aprendizaje.md`: stephens1991change, pontes2020evolutionary, niv2002evolution).

**Decisión (responsable, 25-10-2026, entre las 09:10 y las 09:20).**
1. **Alga por bicho:** con `config.ALGA_PER_AGENT` = 1, a cada bicho le alimenta una sola alga, A o B, sorteada al nacer con probabilidad ½, sin herencia, y la mantiene toda la vida. La otra se come, pero no da energía ni cuenta como ingesta. El sorteo sale del uid del bicho con la clave propia del mundo (`world.good_alga_a`): determinista, sin campo nuevo en el estado e independiente del padre. Como en pontes2020evolutionary, el significado de la pista (el tipo de alga, que ya se ve en los rayos) se sortea para cada organismo.
2. **Excluye el cambio global del alga** (`ALGA_SWAP_PERIOD`): un cambio cada vez.
3. **Sobre P4-alga-tripa-frena-rampa** (padre): tripa, freno con rampa de 100 épocas y el doble de algas (`k_mean` 3,804).
4. **Sustrato 3.3.0** (rama `escalera-algabicho`, worktree `panspermia-algabicho`, desde `escalera-frena`). Apagado (por defecto), el código no cambia. Test `test_alga_per_agent_feeds_each_its_own`.
5. **Criterio** en `docs/escalera/diseno.md` v2.0: discriminación aprendida con la sonda mixta, ≥ 9/10 mundos.

**Adenda (25-10-2026).** Con el doble de algas vivían en el tope (4.096) y con la mitad se extinguían al arrancar. El responsable decidió una rampa de comida, del doble a la mitad (`k_mean` final 1,902) en las mismas 100 épocas que el freno (`config.K_MEAN_RAMP_STEPS`, sustrato 3.4.0; `diseno.md` v2.1–v2.2). **Resultado (21:46): no pasa (0/10).** No aprenden a comer su alga y dejar la otra (ΔD mediana +0,014). La ventaja de aprender es la mayor de la escalera (mediana +136 %), pero es sobre todo maduración (M mediana 0,97). Indicio no prerregistrado: pasan más tiempo sobre su alga buena que sus vecinos congelados (10/10).

## ADR-027 · 25-10-2026 · Manchas lejanas de un solo tipo: elegir mancha por el color antes de probar (decisión del responsable)

**Contexto.** El alga por bicho (ADR-026) no pasa (0/10). El diagnóstico con el alga invertida durante la crianza (`scratchpad/madura_alga.py`, bitácora 25-10, 21:54) muestra que no aprenden qué alga es la suya (|E − X| ≤ 0,013 en 10/10). Basta un reflejo innato de la tripa: quedarse si alimenta e irse si no, porque probar un alga cuesta casi nada y la tripa contesta en el acto. En todd1991exploring, niv2002evolution y pontes2020evolutionary hay que elegir por una pista antes de cobrar el premio, y equivocarse cuesta (C2 y C4 de `docs/escalera/condiciones_aprendizaje.md`; charnov1976optimal y stephens1986foraging: viajar entre manchas cuesta tiempo).

**Decisión (responsable, 25-10-2026, entre las 21:54 y las 22:06).**
1. **Manchas lejanas** sobre P4-alga-bicho-frena-rampa (padre): comida dispersa con `config.K_CUT`.
2. **Un solo tipo por mancha** (`config.ALGA_PATCH_FAMILIES` = 1): las 8 ondas del campo se reparten en dos familias, pares e impares, normalizadas cada una por separado. La comida sigue a z = max(z_A, z_B) y el alga es A donde z_A ≥ z_B. Por mitades, el alga A tendría el 67 % de la comida en el mapa de `fase1d-w0`; alternas, el 50 %.
3. **Separación:** el responsable eligió la de P3-disperso, el 9 % del suelo con comida. Con dos familias, `K_CUT` 1,5 da el 18 %, así que el corte se recalcula a **1,7**: 18 manchas de ~71 u a ~177 u de la vecina, fuera del alcance de los sensores (60 u). El 17 % de las manchas son una A y una B que se tocan; en cada punto, el color sigue diciendo qué alga hay.
4. **Comida:** `k_mean` 8,792, la misma comida total que el padre, con la rampa del doble a la mitad en 100 épocas.
5. **Sustrato 3.5.0** (rama `escalera-manchas`, worktree `panspermia-manchas`, desde `escalera-algabicho`, `8743dcd`). Apagado (por defecto), idéntico bit a bit. Excluye los saltos de la comida. Test `test_alga_patch_families`.
6. **Primaria** (`diseno.md` v2.3): la trampa del alga invertida con el examen barajado, ≥ 9/10.

**Decisión del panel 01 (25-10-2026, 22:15), sobre ADR-027 antes de calibrar.** Primera ronda: biología A (seguir) con secundarias; método C (primer contacto y nulo de ruido); ingeniería B+C (calibrar 200 épocas y selectividad de entrada). Segunda ronda: los tres aceptan la síntesis del moderador. Calibración a 200 épocas, primaria intacta, secundarias a–d y la regla del indicio (`diseno.md` v2.3b). Los tres aceptan también la objeción del moderador: un reflejo de «quedarse si suena la tripa» que no dependa del color lo aprenden igual E y X, así que no da falsos positivos en E − X. Informes en `docs/escalera/panel/`.

## ADR-028 · 25-10-2026 · Hoja de ruta hasta la red P2P (decisión del panel 02)

**Contexto.** El responsable pidió la hoja de ruta hasta un bicho y un mundo que justifiquen el paso al P2P (22:26). **Decisión del panel 02 (22:28), unánime en la segunda ronda:** `docs/escalera/hoja_de_ruta.md`.
- Se construye la 4a ya, en CPU y en paralelo, y no se conecta hasta cumplir el criterio del bicho (trampa ≥ 9/10, selectividad de entrada por encima del ruido y réplica en otro mapa). Matiza ADR-012.
- Control positivo y negativo de las medidas antes de interpretar las manchas.
- Se integran las ramas en paralelo, con el examen limpio en `main`.
- P5 pasa a ser el **veneno diferido** (P5-d), con el inmediato como contraste.
- **Regla de parada:** tres diseños independientes desde hoy (manchas, P5-d y un tercero). Después, plasticidad nueva (trazas de elegibilidad) o publicar la maduración.
- **Discrepancias resueltas:** Método quería que la réplica no contara como diseño y Biología que fuera el tercero. Queda obligatoria para confirmar, pero no gasta intento. Ingeniería pedía 4 intentos y aceptó 3.

## ADR-029 · 25-10-2026 · La puerta BOINC (decisión del panel 03)

**Contexto.** El responsable concibe la red como computación voluntaria tipo BOINC y pregunta si estamos preparados para convencer a la gente (22:33). **Decisión del panel 03 (22:35), unánime en la segunda ronda:** no estamos preparados. Hace falta un paquete de cinco pruebas: aprendizaje real; crecimiento abierto frente a nulos; escalado de una capacidad válida con el cómputo, con un efecto mínimo prerregistrado; reproducibilidad entre máquinas; y un resultado comprensible. No se afirmará ser «más relevante que los LLM». El escalado espera a tener una C válida; ya se hacen la validación exploratoria del crecimiento abierto (b0) y, si hay máquina, el determinismo entre GPU (d0). Detalle en `docs/escalera/hoja_de_ruta.md` §6.
- Biología quería lanzar ya la escalera de N. Retiró la propuesta ante el argumento de Método: escalar maduración daría una curva sin interpretación. Añadió el nulo de escalado.

**Decisión del panel 04 (26-10-2026, 02:51), sobre ADR-029: el diseño de (b0), prerregistrado antes de abrir las series.** Unánime en la segunda ronda, con tres ajustes compatibles que se incorporan. Informes en `docs/escalera/panel/04_b0_*`.
- **Medida primaria.** Tasa de altas al archivo de novedad: la media de `novelty_added` por época en las épocas 150–300, por semilla. Se da también dividida por la población media de la ventana.
- **Solo descriptivas, sin decidir:**
  - `bp_new_activity` normalizada por la población;
  - el índice de saturación, que es la tasa de 225–300 dividida por la de 150–225 (< 0,5 = se satura);
  - la pendiente de `hidden_mean + synapses_mean`;
  - el número de descriptores `desc_*` que varían;
  - `desc_repro_age`;
  - las ejecuciones de 600 épocas en 300–600 frente a su propia ventana 150–300.
- **Nulo de deriva:** P0-escalera. Se declara que difiere en población (4.096), no tiene muertes y tiene el artefacto de `repro_age`.
- **«La medida vale»** si se cumplen las dos condiciones:
  - **(i) Control positivo:** P4-salto64 y P4-alga tienen cada una ≥ 4/5 semillas por encima de la mediana del conjunto estable (P2-escalera y P3-escaso, 10 semillas). Es un umbral descriptivo: con n = 5, p ≈ 0,19.
  - **(ii) Dirección frente al nulo:** la mediana de los mundos con selección (P1-escalera, P2-escalera y P3-escaso) supera la de P0. Que P2 tenga ≥ 4/5 por encima de la mediana de P0 se informa solo como descriptivo (ajuste de Biología).
- **«No vale»:** falla (i), o P0 iguala o supera a los mundos con selección. La medida mediría deriva.
- **«No se puede saber»:** basta una de estas condiciones.
  - La mediana es < 1 alta por época en todas las ejecuciones (es el suelo).
  - Hay menos de 512 adultos en la ventana.
  - (i) cambia de resultado al normalizar por la población (ajuste de Método).
  - P0 supera a los mundos con selección y, a la vez, la mediana de `desc_repro_age` de P0 supera la de todos ellos. Con solo JSON no se puede recalcular el archivo sin ese descriptor (ajuste de Ingeniería).
- **Alcance:** exploratorio, con n = 5 y datos ya vistos en otros contextos. Solo dice si la medida es utilizable, no si hay crecimiento abierto. CPU ligera (`scratchpad/b0_novedad.py`).
- **Predicción de los tres:** «no vale» o «no se puede saber», por saturación del archivo.

## ADR-030 · 26-10-2026 · P5-d: veneno diferido (decisión del panel 05; H2 de la hoja de ruta)

**Contexto.** Las manchas (ADR-027) no pasan (0/10, 26-10, 06:22). E y X son indistinguibles: la mejora en vida es maduración y experiencia general con la comida (M 0,49), y el reflejo de la tripa evita el alga equivocada porque no da energía. H-control valida la trampa. Informes en `docs/escalera/panel/05_*`.

**Decisión del panel 05 (26-10-2026, entre las 06:26 y las 06:28), unánime en la segunda ronda con matices.**
1. **Padre:** manchas (P4-manchas-bicho-frena-rampa). Votación 2–1: Biología prefería el alga mezclada, un cambio cada vez.
2. **Veneno diferido, como un solo mecanismo con dos partes declaradas:**
   - El alga equivocada de cada bicho **alimenta al comerla igual que la buena**. La tripa la registra como buena: es el reflejo engañado de García. Esto cambia ADR-026.
   - **A los 30 pasos exactos** cobra F × la ganancia registrada en un búfer.
   - Retardo fijo; el variable queda aparcado.
   - Daño en energía, sin señal de malestar. Votación 2–1: Biología pedía un brazo con malestar, y queda como siguiente paso.
3. **Contraste inmediato** dentro de H2: retardo 0, la misma F y 10 semillas. En el inmediato la tripa ve el neto; en el diferido, solo el bocado.
4. **Calibración antes de abrir datos:**
   - Se prueban F = 1,5 y F = 2,5 con rampa de F de 0 al valor final en 100 épocas, y se toma la F más dañina que sea viable con el criterio de la v2.3b.
   - Si ninguna es viable, F = 1,25 antes de tocar la comida.
   - Se registran las F descartadas.
5. **Sustrato 3.6.0** (rama `escalera-veneno`, desde `escalera-manchas`):
   - búfer circular `pending f32[N, 64]`, que se reinicia al nacer y al morir;
   - apagado, idéntico bit a bit;
   - tests de que el cobro cae en el paso exacto y de que el neto es negativo.
6. **Primaria (`diseno.md` v2.4):** la trampa del alga invertida con examen barajado, frac_buena E − X ≥ 0,05 en ≥ 9/10. En X, durante la crianza alimenta y daña la contraria.
7. **Interpretación:**
   - Si el inmediato da ≤ 3/10 con viabilidad 10/10 y la trampa validada sobre sus mundos (H-control), H2 cuenta como negativo y el diferido no es interpretable. Saltar H3 e ir al plan B 1 lo decide el panel, no es automático.
   - Si el inmediato pasa y el diferido no, el negativo apunta a la plasticidad. Prerregistrado: el siguiente paso es el malestar o las trazas de elegibilidad.
8. **Regla del indicio:**
   - E − X > 0 en ≥ 7/10;
   - mediana ≥ 0,03 y mayor que 2 × la mediana de |E − E2|;
   - cerebros barajados ≈ 0;
   - réplica que reproduzca el signo.
9. **Trazas de elegibilidad en paralelo:** solo código y tests en CPU, en rama propia y sustrato 4.0.0. No se lanzan mundos hasta que la regla lo pida. Hay que vigilar la RAM de WSL.
10. **Diagnóstico de crianza larga (600 pasos)** sobre las manchas: exploratorio, prerregistrado en la bitácora (26-10, 06:28). No gasta comparación.

**Predicción del panel:** el diferido no pasa (0–2/10, 80–85 %). El inmediato quizá da un indicio (5–7/10, según Método). **Contador:** 13 (diferido e inmediato).

**Calibración (26-10, 07:07–07:55).** F = 2,5 es viable a la primera (2 semillas × 200 épocas): población final 2.445 y 2.360, media de las épocas 100–199 2.430 y 2.292, sin extinción. Mueren por época 1.063–1.291 bichos con cobro de veneno pendiente. F = 1,5 y 1,25 no se probaron; no hay F descartadas. Los 20 mundos empiezan a las 07:55 con F = 2,5.

**Resultado (26-10, 21:52).** Diferido 0/10 e inmediato 0/10 en la primaria, sin indicio. H-control pasa sobre el inmediato. Por la regla 7, **H2 es negativo** y el diferido no se interpreta solo; es el tercer negativo sobre el mismo mecanismo. Ni con el cobro inmediato aprenden a evitar el alga que daña: en la crianza invertida la mitad muere sin irse, y lo aprendido en vida es comer más en general (P(comer el alga equivocada) +0,07 frente a los congelados). El siguiente paso lo decide el panel 07. Detalle en la bitácora (26-10, 21:52).

## ADR-031 · 26-10-2026 · Trazas de elegibilidad, listas en paralelo (decisión del panel 06; plan B 1)

**Contexto.** El panel 05 (ADR-030) pidió dejar construida, solo con código y tests en CPU, la plasticidad con trazas de elegibilidad, por si P5-d da negativo. Informes en `docs/escalera/panel/06_*`.

**Decisión del panel 06 (26-10-2026, entre las 06:36 y las 06:38), unánime en la segunda ronda.**
1. **Regla de tres factores sobre el hebbiano completo, con traza normalizada:**
   - e ← λ·e + (1 − λ)·(A·xi·xj + B·xi + C·xj + D);
   - Δw = η·g·m·e, recortado a W_MAX.
   - Está acotada por max|hebb| sin un E_MAX nuevo (propuesta de Ingeniería; Método y Biología ceden).
   - Con λ = 0 coincide con la regla actual.
2. **Cadencia:** cada `PLASTICITY_EVERY` = 4 pasos, con λ = exp(−4/τ).
3. **τ constante:** `config.TRACE_TAU` = 40 pasos (2–1). Biología quería un gen escalar. Queda aparcado, con la reapertura prerregistrada: un gemelo con τ fijo frente a τ evolucionable.
4. **Interruptor `config.TRACE_ON`** (estático). La traza vive en el estado y se reinicia al nacer y al morir. Sustrato 3.7.0 (menor; el genoma no cambia), rama `escalera-trazas` desde `escalera-veneno`.
5. **Tests en CPU antes de cualquier GPU:**
   - (a) apagado, idéntico bit a bit; encendido con λ = 0, idéntico;
   - (b) crédito diferido a mano, con k contado en actualizaciones: a 30 pasos son 7 actualizaciones y Δw = (1 − λ)·λ^7·hebb; sin traza, 0; a 300 pasos, ≈ 0;
   - (c) control positivo del mecanismo: condicionamiento con retardo de 30 pasos y pesos fijos, sin evolución, que se aprende con traza y no sin ella;
   - (d) acotación sin NaN;
   - (e) determinismo y reinicios;
   - (f) memoria medida con N ≤ 256 y extrapolada (unos 170 MB de traza más transitorios, > 0,5 GB con N = 4.096).
6. **Se aparca:** la recompensa predicha, λ por sinapsis, las trazas por término y las dos escalas.
7. **Primer uso**, cuando lo pida la regla de parada: P5-d diferido con un solo cambio (las trazas), 10 semillas y la misma primaria. El control es el P5-d actual. Junto a la primaria se miden la fracción de moduladoras expresadas y M.
8. **Aviso de los tres:** con λ ≈ 0,90, el crédito de un pulso de modulación aislado baja al 10 %. El total con modulación sostenida se conserva, porque Σ(1 − λ)λ^k = 1. Además, η tiene tope (`ETA_MAX` 0,1). Antes de leer un negativo como fallo de las trazas, hay que comprobar que η no está saturado y mirar el contraste inmediato.

**Adenda a ADR-031 (26-10-2026, 06:45).** El control positivo del mecanismo (test c) muestra que la traza solo asigna el crédito al estímulo predictivo si la modulación está centrada en el momento del resultado (R − R̄). Con m solo positiva, premia cualquier actividad reciente; con una línea base en cada paso, castiga el estímulo lejano. Al usarlas sobre P5-d hay que medir la correlación entre m y el cambio de energía. La recompensa predicha queda aparcada, pero esta es su condición de reapertura más probable. Rama `escalera-trazas`, `1e42c1e`.

## ADR-032 · 26-10-2026 · Tras H2: se salta H3; diagnóstico del signo de la modulación antes del plan B 1 (decisión del panel 07)

**Contexto.** P5-d no pasa: diferido 0/10 e inmediato 0/10, H-control válido (ADR-030, resultado de las 21:52). Es el tercer negativo sobre el mismo mecanismo. Ni con el cobro inmediato aprenden a evitar el alga que daña, y lo aprendido en vida es comer más. El control positivo de las trazas (adenda a ADR-031) muestra que estas necesitan una modulación con signo de resultado. Informes en `docs/escalera/panel/07_*`.

**Decisión del panel 07 (26-10-2026, entre las 21:55 y las 21:58), unánime en las dos rondas.**
1. **H2 es negativo (regla 7) y se salta H3:** el cuello de botella está en el cerebro, no en el mundo. Cambio de mecanismo según la regla de parada (hoja de ruta §4).
2. **Las trazas solas (B) no se lanzan ahora:** su control positivo predice el fallo con la m actual.
3. **Orden:**
   - D: diagnóstico, solo observa.
   - C: m con signo de resultado, sobre P5-inmediato, con la misma trampa. Se diseña en el panel 08 con el padre, un control de error barajado en el tiempo y el H-control repetido.
   - Si C pasa: C sobre el diferido, y después B + C.
   - En paralelo, publicar la maduración (plan B 2).
4. **Regla de D, fijada antes de ver datos.** Sobre los checkpoints de la época 300; decide el inmediato y el diferido se describe.
   - **(a) f_mod:** fracción de adultos vivos con ≥ 1 oculta moduladora expresada.
   - **(b) ρ(m, resultado):** recorrido de 500 pasos con plasticidad y sin nacimientos, 200 adultos por mundo.
     - Spearman por bicho entre m(t + 1) y el resultado en t (bocado − cobro), en los pasos con bocado o cobro. El desfase de un paso se debe a que la tripa entra en la observación al paso siguiente.
     - Estadístico del mundo: la mediana de ρ.
     - Nulo: 1.000 desplazamientos circulares de m dentro de cada bicho, con un desfase de al menos 40 pasos, para respetar la autocorrelación (Biología). El nulo se forma con la mediana del mundo (Método).
     - El mundo «tiene señal» si su mediana supera el percentil 97,5 del nulo y |ρ| ≥ 0,2.
   - **(c) Signo del cobro (inmediato):** el mismo cálculo con el indicador «neto negativo frente a bocado positivo». La señal requiere m menor tras el neto negativo.
   - **Decisión:**
     - f_mod < 0,5 en ≥ 7/10 → C fija m.
     - f_mod ≥ 0,5 y sin señal en (b) ni (c) en ≥ 7/10 → C aditiva.
     - Señal en (b) y (c) en ≥ 7/10 → B sola, y C se replantea.
     - Otro patrón → C.
     - (b) y (c) se informan también solo entre los bichos con moduladora.
   - **Semillas fijadas:** muestra de bichos con `PRNGKey(30000 + semilla)`; desplazamientos con `numpy.random.default_rng(7000 + semilla)`, solo en el análisis y fuera del núcleo.
   - Límite: es una correlación, y no gasta comparación.
5. **Contador:** C inmediato y su barajado cuentan como una comparación (14), declarada con dos brazos.

**Predicción del panel:** f_mod bajo y m sin signo (~70–80 %). C sobre el inmediato da probablemente un indicio y no el 9/10 (25–35 %). Riesgo, según Biología: que el cerebro se siga vaciando bajo C.

**Decisión del responsable (26-10-2026, 22:16).** Tras ver los tres negativos y las primeras pistas de D, el responsable prefiere **solo C**: probar la modulación con signo de resultado antes de escribir nada. La publicación de la maduración (plan B 2) no se prepara por ahora.

**Resultado de D (26-10-2026, 22:30).** Inmediato: f_mod ≥ 0,5 en 9/10; ρ(m, resultado) sin señal en 10/10; signo del cobro con señal en 2/10. Sin señal en (b) ni en (c) en 8/10 → **C como término aditivo**, según la regla. m está saturada (|m| > 0,99 en el 42–64 % de los pasos) porque las moduladoras también conducen. El diseño de C pasa al panel 08.

## ADR-033 · 26-10-2026 · C: modulación con signo de resultado, aditiva (decisión del panel 08)

**Contexto.** D (ADR-032) dio C aditiva. El responsable eligió solo C (22:16) y preguntó cómo se construye el cerebro en la bibliografía, si el «chivato» es aprendizaje por refuerzo y por qué a pontes2020evolutionary sí le salió. Informes en `docs/escalera/panel/08_*`.

**Decisión del panel 08 (26-10-2026, entre las 22:35 y las 22:36), unánime en la segunda ronda.**
1. **m_eff = clip(m + k·δ_acc, −1, 1)** en cada actualización plástica:
   - r = gain − due: bocado menos el cobro que vence, sin metabolismo ni empuje.
   - δ = r − r̄, con r̄ una EMA de τ_δ = 50 pasos (α = 1/50).
   - δ_acc es la suma de δ desde la última actualización (cada 4 pasos).
   - δ se calcula fuera de la red: un circuito fijo al estilo del VUM de Montague. k y τ_δ son constantes, no genes.
   - Se aparcan para después, como peldaños propios: C1b (δ como entrada), C2 (moduladoras dedicadas) y C3 (modulación local).
2. **k por regla mecánica, sin mirar E − X:** k = 1 / mediana de |δ| en los pasos con suceso, sobre los datos de D (`_diag_signo/*.npz` del inmediato, la misma EMA).
   - Resultado (22:33): mediana 0,1157 (0,085–0,129 por mundo) → **k = 8,65**. La mediana de |δ_acc| es 0,209, así que k·δ_acc ≈ 1,8: cruza la saturación.
   - **Si no es viable** (criterio de la v2.3b), k / 2 = 4,33. Fijado ahora; no es una rejilla.
3. **Sustrato 3.8.0 menor** desde `escalera-trazas`, con TRACE_ON = 0. Interruptores:
   - `config.DELTA_ON` (0 apagado, 1 real, 2 barajado), `DELTA_K` y `DELTA_TAU`.
   - Campos nuevos: `rbar`, `dacc` f32[N] y, solo en el barajado, el búfer `dbuf` f32[N, 64]. Todos se reinician al nacer y al morir.
4. **Barajado:** δ_bar(t) = δ(t − L), con L sorteado en [32, 63] en cada paso (`fold_in`). Se permuta δ, no δ_acc.
5. **Tests:**
   - apagado, bit a bit igual que 3.6.0 en las condiciones de P5-inmediato;
   - δ a mano;
   - acumulación entre pasos plásticos;
   - reinicios;
   - determinismo;
   - el barajado conserva media y varianza y rompe la correlación;
   - con m saturada en +1 y un δ típico negativo, Δw cambia de signo;
   - control positivo de `test_trazas` (c) con m = δ real.
6. **Primaria (`diseno.md` v2.5):** P5-inmediato con C y con C-barajado, 10 semillas × 300 épocas desde cero, con la trampa del alga invertida (E − X ≥ 0,05 en ≥ 9/10).
   - **C solo cuenta si supera también al barajado.**
   - El padre son los mundos P5-inmediato ya hechos, si el test bit a bit pasa; si no, se repite.
   - H-control repetido sobre C.
   - Diagnóstico (Biología): la fracción de actualizaciones en que k·δ_acc invierte el signo de m. Si es casi nula, un negativo no cierra la modulación aditiva.
7. **Exploratorio, declarado ahora:**
   - Reanudación desde la época 300 de P5-inmediato con C (2–1), después de la primaria.
   - Un «caso aislado» (E − X ≥ 0,05, por encima de su barajado y replicado con semillas nuevas) **no cuenta como pasa**; solo justifica «Larga».
   - En el artículo, 9/10 mide aprendizaje robusto, no aprendizaje posible (C8).
8. **Para el artículo:** «dado un sistema de valor fijo (δ), ¿evoluciona la plasticidad que lo explota?». δ lo ponemos nosotros. Lo evolutivo son los pesos, las reglas ABCD, η, qué neuronas modulan y cómo se usa la señal. El principio 1 (δ es el propio flujo de energía) y el 5 (sin retropropagación) quedan intactos.
9. **Contador:** C y su barajado, 1 comparación (14). La reanudación no cuenta.

**Predicción del panel:** 9/10, un 10–15 %. Lo más probable es un indicio en 1–3 mundos, con el barajado plano.

**Calibración (27-10-2026, 00:17–01:05).** k = 8,65 es viable a la primera: población media de las épocas 100–199 de 2.529 y 2.463, sin extinción. Suite: 103 correctos. Los 20 mundos empiezan a la 01:05.

**Resultado (27-10-2026, 14:37). Primaria: no pasa (0/10; mediana E − X 0,000, igual que Cbar). H-control pasa (10/10).** Secundarias, con δ real frente al barajado y al padre: ΔD de la sonda mixta +0,176 frente a −0,011 y −0,046 (9/10 positivos; p = 0,0008 y 0,0004); P(comer el alga buena) plástico − congelado +0,138 (10/10); supervivencia en la crianza invertida 0,78 frente a 0,43 y 0,40. δ invierte el signo de m en el 28–38 % de las actualizaciones; las moduladoras propias bajan (f_mod ≥ 0,5 en 5/10 frente a 9/10 en Cbar). **Lectura:** C produce aprendizaje de consecuencias en vida (qué comer al estar encima), no aprendizaje del alga a distancia (a dónde ir), que es lo que mide la trampa. **Diagnóstico de la crianza invertida (27-10, 21:35):** la supervivencia es innata (X/E congelado 0,807 frente a 0,795 con δ real; sin δ, 0,689). Solo la sonda mixta queda como aprendizaje en vida. Panel 09 convocado.

## ADR-034 · 27-10-2026 · Réplica de C con la sonda mixta como primaria (decisión del panel 09)

**Contexto.** C (ADR-033) es negativo en la primaria (0/10) y tiene un indicio fuerte en la secundaria ΔD de la sonda mixta: +0,176 en 9/10, frente a −0,011 en Cbar (p = 0,0008). La supervivencia en la crianza invertida resultó innata (bitácora, 27-10, 21:35). Informes en `docs/escalera/panel/09_*`.

**Decisión del panel 09 (27-10-2026, entre las 21:37 y las 21:43), unánime en el cierre.**
1. **Veredicto de C:** negativo en la primaria. El ΔD es un indicio fuerte, exploratorio y sin confirmar. ΔD, P(comer buena) y la ventaja de ingesta salen de la misma sonda: no son tres confirmaciones. ρ(m_eff, resultado) no se cita, porque es en parte por construcción. No se habla de «aprendizaje de consecuencias» hasta la réplica.
2. **Ablación de δ en la sonda mixta**, sobre los 10 genomas de C con DELTA_ON=0 (solo observa). Regla fijada antes de ver los datos: ΔD sin δ menor que con δ real en ≥ 9/10 y mediana ≤ 0,088. **Si no confirma:** no hay réplica; el ΔD pasa a ser un efecto del genoma; (f) publicar la maduración, con b′ en espera.
3. **Si confirma, réplica:** P5-inmediato-C con semillas nuevas 10–19, mismo código (`escalera-c`, sustrato 3.8.0) y mismos parámetros (cola `c_rep.json`). Se compara con los **10 Cbar existentes**, que no se repiten, declarado antes de lanzar. Antes, comprobación de determinismo: C s0 a 100 épocas contra su checkpoint 100.
4. **Primaria (`diseno.md` v2.6)**, deben cumplirse todas:
   - ΔD > 0 en ≥ 9/10;
   - mediana de ΔD ≥ 0,08;
   - diferencia de medianas frente a Cbar > 0,08;
   - Mann-Whitney unilateral frente a Cbar, p < 0,01.
   Negativo con ≤ 7/10 positivos o con diferencia ≤ 0,08. 8/10 cuenta como indicio no confirmado. P(comer buena) y la ventaja de ingesta son descriptivas. Nulo: 3 semillas.
5. **b′ = B + C con δ solo en sucesos** (|r| > ε; r̄ se actualiza siempre; trazas `TRACE_TAU` 40). Será el **intento 15**. Ahora solo se construye y se prueba en CPU con pruebas ligeras; la suite completa va en la GPU libre.
   - Control positivo con una pista 40 pasos antes del bocado y un señuelo con la misma frecuencia.
   - ε se fija con el control positivo; k = 8,65 queda fijado por construcción.
   - Control: δ barajado solo en sucesos.
   - **Nada de b′ se calibra ni se lanza hasta que acabe la réplica.** Tocar δ es un diseño nuevo y gasta intento.
6. **Para el artículo (provisional):** «con una señal de valor fija puesta por nosotros, la plasticidad evolucionada aprende en vida qué comer entre alternativas ya a la vista, pero no a dónde ir; la supervivencia ante el alga dañina es innata». Si la ablación muestra un efecto parcial, se diría «la evolución con δ produce genomas que aprenden».

**Predicciones:** réplica con mediana de ΔD ≈ +0,10–0,12 y 7–8/10 positivos; P(pasa) ≈ 35–45 %. b′: P(pasa) ≈ 12 %.

**Ejecución:** ablación desde las 21:38 (`scratchpad/sonda_ablacion_c.sh`). Cadena `scratchpad/c_rep.sh` desde las 21:43: espera a la ablación y solo sigue si confirma (si no, marca `c_rep_no`); después determinismo, 10 mundos y sonda mixta. Logs en `runs/fase1d/c_rep_cadena.log` y `c_rep_mundos.log`; marcas `c_rep_hecho` y `c_rep_medidas_hechas`.

**Ablación (27-10, 21:52): confirma.** ΔD con δ apagado, mediana −0,073 (por debajo de δ real en 10/10). La réplica sigue según lo previsto.

**Réplica (28-10, 04:16): pasa.** ΔD de la sonda mixta (aprende − congelado) en las semillas 10–19: +0,080, +0,087, +0,210, +0,048, +0,156, +0,169, +0,157, +0,086, +0,252, +0,091 (**10/10 > 0**, mediana **+0,124**); Cbar existentes, mediana −0,011; diferencia de medianas **+0,134**; Mann-Whitney unilateral **p = 9·10⁻⁵**; nulo −0,021 a +0,015. El aprendizaje en vida de qué comer con δ queda confirmado. Siguiente: b′ (punto 5).

## ADR-035 · 28-10-2026 · b′: primaria y lanzamiento (decisión del panel 10)

**Contexto.** La réplica de C pasa (ADR-034). b′ está construido (punto 5 de ADR-034; intento 15): rama `escalera-bprima` (worktree `panspermia-bprima`, sustrato 3.9.0), con `DELTA_EVENT_EPS` (δ solo en los pasos con |r| > ε; r̄ se actualiza siempre). Con ε = 0 es C bit a bit.
- **Medida de r en P5-inmediato-C:** |r| es bimodal. Las migajas (< 0,001) son el 66 % de los sucesos; los bocados buenos completos (+0,5), el 31 %; los malos (−0,75), el 1,2 %. **ε = 0,05**: el control positivo da lo mismo con 0,01 y con 0,2.
- **Control positivo** (`tests/test_bprima.py`): A − B +0,60 con b′ y trazas, frente a +0,05 de C con trazas y −0,09 de b′ sin trazas. El orden es A > señuelo > B.
- **Dos pegas:** todos los pesos suben a la vez (deriva común), y la k = 8,65 «por construcción» se apoyaba en migajas: con ella, cada bocado completo satura m a ±1.
- Informes en `docs/escalera/panel/10_*`.

**Decisión del panel 10 (28-10-2026, 07:29–07:31), unánime.**
1. **b′ tal cual:** ε = 0,05, k = 8,65 (m binaria con el signo del resultado en los sucesos), TRACE_TAU 40. No se toca δ: tocarlo gasta intento. La deriva común se mide como descriptiva.
2. **Tanda:** P5-inmediato con b′ (DELTA_ON 1) y b′bar (DELTA_ON 2, δ filtrado y barajado), los dos con trazas y ε; 10 + 10 mundos con las semillas 0–9 (el mismo mundo inicial que C y Cbar, que no son independientes de C), 300 épocas, desde cero. Colas `bprimacal865.json`, `bprimacal433.json` y `bprima.json` (esta la genera la cadena).
3. **Calibración solo de viabilidad:** 3 mundos (s0–s2) × 100 épocas. Es viable si no hay extinción, la población media de las épocas 50–100 es ≥ 1.000 y la mediana de la fracción de pesos plásticos en W_MAX en la época 100 es < 50 %. Si no es viable, un único ajuste: k/2 para los 20 mundos. No se mira ninguna medida de aprendizaje.
4. **Primaria (`diseno.md` v2.7), deben cumplirse todas:** H-control pasa; E − X (trampa del alga invertida, examen barajado) > 0 en ≥ 9/10 mundos de b′ y mediana ≥ +0,04; Mann-Whitney unilateral b′ > b′bar con p < 0,01 y diferencia de medianas ≥ +0,03.
5. **Negativo:** E − X > 0 en ≤ 6/10, o mediana ≤ +0,02. 7–8/10, o una mediana entre +0,02 y +0,04, es indicio no concluyente, sin segunda tanda automática.
6. **Guarda:** ΔD de la sonda mixta > 0 en ≥ 9/10 (en C fue 10/10). No es vía de éxito; si falla, se registra «las trazas dañan lo de C».
7. **No interpretable:** mediana de mundos > 50 % de pesos plásticos en W_MAX en la época 300. La calibración lo mira en la época 100 y puede crecer con la edad (Ingeniería).
8. **Descriptivas, sin puerta:** |w| medio, fracción en W_MAX (referencia: C 1–13 %, Cbar ≈ 1 %, `_wmax_c.jsonl`), f_mod, fracción de m saturada, fracción de pasos con suceso y P(comer buena). Sin crianza (en C era innata). La ablación de las trazas en la sonda se hace solo si b′ pasa.

**Predicciones:** P(pasa) ≈ 12–15 % (Método da un rango de 8–20 %); la guarda ΔD, ≈ 80 %.

**Ejecución:** cadena `scratchpad/bprima.sh`, lanzada a las 07:37 y comprobada viva. Espera a la suite en GPU (`runs/fase1d/suite_bprima.log`, desde las 07:29), calibra, lanza los 20 mundos y mide (trampa en los dos brazos, H-control, sonda mixta, nulo y saturación con `scratchpad/wmax.py`). Logs en `runs/fase1d/bprima_cadena.log` y `bprima.log`; marcas `bprima_hecho` y `bprima_medidas_hechas`. `madura_alga.with_brain` pone la traza a cero, como al nacer; sin `TRACE_ON` no cambia nada.

## ADR-036 · 15-11-2026 · Respuesta a la auditoría independiente (`docs/auditoria_informe.md`)

**Contexto.** Auditoría de solo lectura del 15-11 (Claude Fable 5.2): camino parcial, confianza media-alta. Hallazgos principales: deriva de objetivo (la apertura evolutiva no se mide desde el 16-10), posible artefacto del tope de w0 (`W_INIT_SCALE` 1,0 frente a `W_MAX` 4,0) en la «maduración», C con señal de valor cableada y sin ventaja absoluta, b′ sin cerrar desde el 30-10.

**Decisión del responsable (15-11, 22:3x–22:4x), con la recomendación del auditor:**
1. **Se cierra la escalera tras b′, sin intento 16.** «A dónde ir por el color» deja de ser la puerta de la hoja de ruta.
2. **La medida de la apertura evolutiva (con nulo P0 como sombra, ejecuciones largas) pasa a ser el objetivo principal.**
3. **Se congela el trabajo de red P2P y BOINC** hasta tener un fenómeno replicado en dos mapas; **el panel pasa a ser consultivo** (los cambios de rumbo y los resultados «firmes» los revisa una persona externa u otro modelo sin el contexto del moderador).
4. **La spec se enmienda** para admitir δ (ADR-033) como **recompensa dada por el diseñador**, no emergente: C es un experimento con señal de valor fija. Pendiente de redactar en `spec.md` §Cerebro.

**Primer paso ejecutado: prueba del tope de w0** (recomendación 1a). `scripts/escalera/wclip.py` y `wclip_c.sh`: recorta a ±1 los pesos de la mitad de los adultos de C y examina las dos mitades congeladas en el mismo mundo. Regla fijada antes de ver datos (cabecera de `wclip.py`): el tope explica la maduración si con ±1, D_recortado ≤ 0,5·D_intacto y la ingesta cae ≥ 20 % en ≥ 8/10 semillas; control negativo con ±4. Lanzada el 15-11 a las 22:41 (log `runs/fase1d/wclip_c.log`, datos `_wclip_c.jsonl`, marca `wclip_c_hecho`). Humo de 30 pasos (no es resultado): el 85 % de los bichos de C s0 tiene algún peso fuera de ±1.

**Pendiente:** cerrar b′ (17 medidas), integrar `escalera-bprima` en `main`, copia externa de `runs/`, réplica de C en segundo mapa, medida de apertura.

**Addenda ADR-036 (16-11, 00:55).** Prueba del tope de w0: no explica la ventaja de aprender (D recortado 0,90 del intacto; regla 0/10). b′ cerrado: no pasa (E − X +0,026 frente a +0,030 de b′bar, p = 0,45). La escalera queda cerrada. Siguiente: medida de apertura evolutiva con nulo (rec. 3).

**Addenda ADR-036 (17-11, 12:55).** Medida de apertura: 0/3 semillas conservan ≥ 50 % de la novedad inicial en 2.000 épocas (T/E 0,07–0,09 en C). Conclusión: con este mundo no hay novedad abierta, aprenda o no; el siguiente paso es separar medida y mundo (modelo sombra) y enriquecer el mundo (coevolución, varios retos), no más variantes de plasticidad.

**Addenda ADR-036 (18-11, 18:50).** Apertura, parte 2 (mundo con salto de comida, 3 semillas × 2.000 épocas): 0/3 con T/E ≥ 0,5 (máx. 0,20). El aprendizaje en vida contribuye según la regla (mediana T 0,48 frente a 0,20 sin plasticidad), como indicio. Se mantiene la conclusión: sin apertura en estos mundos; siguiente, modelo sombra y mundo con coevolución.

**Addenda ADR-036 (19-11, 18:55).** La réplica con semillas 33–35 descarta el indicio de que el aprendizaje en vida sostiene la novedad (×1,14 con 6 semillas, 2/6 pares). Sin apertura en 0/6 semillas del mundo con salto y 0/3 del estático. Siguiente: modelo sombra de Bedau-Packard y un mundo con coevolución; no más variantes de plasticidad.

**Addenda ADR-036 (20-11, 08:55).** Apertura, parte 3 (P4-salto64 + depredación): 0/3 con T/E ≥ 0,5 (máx. 0,28), pero novedad tardía ≈ 3× la del mundo sin ataque y > 2·P0 en 3/3. Indicio de que la coevolución ayuda; sin confirmar. Siguiente: medida sombra (Bedau-Packard con modelo nulo) y réplica con más semillas antes de cualquier conclusión.

**Addenda ADR-036 (20-11, 20:50).** [Efecto pendiente de revisión desde el 23-12, ver la última addenda.] La réplica (semillas 33–35) confirma que la depredación sostiene más novedad tardía absoluta (mediana T 1,27 frente a 0,49 sin ataque, 6/6 semillas), pero no hay apertura (T/E ≤ 0,28 en 6/6). Siguiente: modelo sombra (¿adaptativa o saturación del archivo?) y más presión coevolutiva (p. ej. depredación con algas cambiantes), no más plasticidad.

**Addenda ADR-036 (21-11, 10:50).** Parte 4 (depredación + señales, 3 semillas): sin apertura (T/E 0,13–0,25); la novedad absoluta tardía sube a mediana 3,89 (×3,1 sobre depredación sola, 3/3). Sin réplica todavía. Siguiente: modelo sombra (adaptativa o saturación del archivo).

**Addenda ADR-036 (22-11, 04:50).** [Efecto pendiente de revisión desde el 23-12, ver la última addenda.] La réplica (semillas 33–35) confirma que las señales elevan la novedad tardía (mediana T 4,07 en 6/6 frente a 1,27), sin apertura (T/E ≤ 0,25). Más coevolución → más novedad absoluta, pero la caída relativa persiste. Siguiente: modelo sombra en CPU con los datos existentes.

**Addenda ADR-036 (22-11, 17:50).** Parte 5 (depredación + señales, 5.000 épocas, 1 semilla): T5/T 0,59, T5/E 0,07: sin apertura; la novedad decae despacio y no llega a cero, y la actividad BP simplificada es plana. Siguiente: modelo sombra para decidir si esa cola es adaptativa.

**Addenda ADR-036 (24-11, 22:51).** Parte 5b (3 semillas × 5.000 épocas): T5/E 0,06–0,10, sin apertura en 3/3; T5/T 0,35–0,59: la novedad decae sin meseta en 2/3. s32 se reanudó tras un apagón. Siguiente: modelo sombra.

**Addenda ADR-036 (24-11, 23:40).** Parte 6: modelo sombra neutral por bifurcación en la época 5000 (decisión del responsable entre tres diseños). Sustrato 2.10.1 con `NEUTRAL_MODE` (apagado = idéntico bit a bit). Prerregistro y reglas en `apertura.md`; 6 mundos × 500 épocas en marcha.

**Addenda ADR-036 (25-11, 07:26).** Parte 6 (modelo sombra neutral): R/S 0,05–0,08 en 3/3 → «deriva o saturación» por la regla prerregistrada; el nulo sin selección da 13–22 veces más novedad, así que la cola de `ap4-largo` es deriva filtrada, no apertura. Siguiente (a decidir con el responsable): enriquecer el mundo o cambiar de medida.

**Addenda ADR-036 (25-11, 09:13).** Por indicación del responsable, se implementan las dos vías abiertas por la parte 6, en orden. Parte 7: mundo rico `ap6-rico` (+ química + algas tóxicas sobre ap4), lanzado, regla prerregistrada. Parte 8: medida genética exploratoria; el cambio genético no decae y con selección es mayor que sin ella, pero no separa adaptación de deriva neutral; se prerregistrará una regla para la réplica.

**Addenda ADR-036 (26-11, 22:25).** Parte 7: `ap6-rico` se extingue en 3/3 (no se reintenta). Por decisión del responsable, un canal cada vez: la química sola es viable y se lanza (3 × 2.000 épocas); las algas tóxicas se extinguen en la calibración y se descartan en este mundo.

**Addenda ADR-036 (09-12, 23:41). Decisión del responsable:** tras 11 negativos seguidos en la medida de apertura (parte 11 incluida), **diagnosticar la medida antes de lanzar más mundos**: comprobar si `novelty_added` (archivo acumulado, tope de 32 altas por época, descriptores medios) es el cuello de botella. El diagnóstico va en CPU, con datos ya guardados. El siguiente experimento en GPU espera a la GPU local (ocupada varios días por models-evaluator; Colab descartado por ahora). El panel 11 decide qué diagnóstico se hace y su regla (`docs/escalera/panel/11_diagnostico_apertura_informe.md`).

**Decisión del panel 11 (09-12, 23:40; unanimidad en la primera ronda).** Diagnóstico de la medida de apertura: D1 (control sintético con la lógica real de `NoveltyArchive`) y después D2a (velocidad del descriptor medio en los mundos); D3 (descriptores completos desde los checkpoints de `ap11-sin-tope`) solo si sale «no concluyente». Regla combinada y prerregistrada en `apertura.md` (diagnóstico de la medida). Votos y razones en `docs/escalera/panel/11_diagnostico_apertura_votos.md`. Sospecha nueva (método): la muestra actual entra en la referencia del k-NN y penaliza innovar en grupo.

**Decisión del panel 12 (23-12, 00:28; unanimidad «aprobar con cambios»).** Corrección de la medida de apertura, por encargo del responsable y sin mundos nuevos. (1) Los efectos de la depredación y de las señales solo los decide la medida original aplicada a las 6 dimensiones comunes con la muestra de cada época; hasta entonces, sin decidir. (2) Regla G: cuánto del efecto da una población quieta con una dimensión más. (3) D3 con un test de orden por permutación, sin umbral ni tope; un positivo significa «sigue desplazándose», no apertura. (4) La nube calibrada con cada mundo se descarta: no supera su control sintético. Reglas en `apertura.md` («Corrección de la medida»), votos en `docs/escalera/panel/12_medida_corregida_votos.md`.

**Addenda ADR-036 (23-12, 01:12).** D1: «no concluyente, toca D3». G: la geometría basta para el ×2,6 de la depredación (previsto ×2,73) y explica 0,83 del ×3,2 de las señales (intermedio). **Los dos efectos dejan de ser firmes y quedan sin decidir.** Se mantiene «sin apertura por la regla» en las partes 1–11. D3 está lista, pendiente de permiso para WSL [hecha a las 01:16, ver la addenda siguiente]. Desde ahora, T solo se compara entre mundos con los mismos canales, y todo mundo nuevo de la medida debería guardar la muestra de descriptores de cada época (propuesta; exige un cambio en `run.py`). Pendiente del responsable: repetir 18 mundos (72 h de GPU) para decidir los efectos.

**Addenda ADR-036 (23-12, 01:16).** D3 ejecutada: 1 de 3 mundos de `ap11-sin-tope` con p ≤ 0,05 → «no se detecta desplazamiento» por la regla, que no equivale a «parado» (potencia del 70–80 % por mundo). F, descriptiva, no decide. **El diagnóstico de la medida se cierra como no concluyente**, y se levanta la condición de hacer D3 antes de usar la GPU. Efectos de la depredación y de las señales: siguen sin decidir. Pendiente del responsable: (1) repetir 18 mundos (74,4 h de reloj; 47,1 h solo la depredación; las 72 h de la addenda anterior eran la suma de épocas); (2) guardar la muestra de cada época en todo mundo nuevo (~10 líneas en `run.py`, ~30 MB por mundo) [decidido que sí el 23-12, ADR-037].

## ADR-037 · 23-12-2026 · Los mundos nuevos guardan la muestra de cada época (decisión del responsable)

**Decisión.** Todo mundo nuevo guarda la muestra de descriptores que recibe `NoveltyArchive`, para poder rehacer la medida de novedad (otras dimensiones, umbral o tope) sin repetir el mundo. Los mundos ya hechos no se tocan.

**Dónde.** Rama `escalera-p4` (worktree `panspermia-p4`), la única viva: de ella salieron los mundos de las partes 7, 9, 10 y 11 de la medida, y los 18 que habría que repetir. `apertura-sombra` (parte 6, terminada) y las ramas 3.x (cerradas por el ADR-036) no lo llevan: si se reabre alguna, hay que integrarlo antes de lanzar.

**Qué se guarda.** `<mundo>/novelty_samples/part_<época>.npz`, una parte por checkpoint (`src/panspermia/samples.py`; se lee con `samples.load`, sin JAX): época, muestra completa en float64 y en su orden, cuántos individuos tenían descriptor, y mínimo y máximo de cada dimensión entre todos ellos (una dimensión está activa si varían: `samples.active_dimensions`). Además, los nombres de las dimensiones, los parámetros de la medida y los del entorno, con los canales encendidos. Estimación: ~30 MB por mundo de 2.000 épocas.

**Caídas.** Cada parte se escribe en un temporal, se sincroniza a disco y se renombra, antes que el checkpoint. Al reanudar se descarta lo posterior al checkpoint, que se vuelve a simular, y se comprueba que no hay huecos; si los hay, el mundo se detiene con un error. Un mundo empezado sin este registro se puede reanudar: avisa de desde qué época hay muestras.

**Versión de sustrato: sigue en 2.10.0.** No cambian el genoma, el estado, el azar ni las estadísticas (mismo criterio que el ADR-007). `run.json` lleva `novelty_samples: true`. Se activa con `config.SAVE_NOVELTY_SAMPLE`, que no se puede cambiar desde la cola.

**Pruebas** (`tests/test_samples.py`; guion `scripts/pruebas_muestra.sh` de `escalera-p4`, solo CPU): mismo mundo con y sin guardado, bit a bit; `novelty_added` rehecho desde las muestras; corte y reanudación en tres momentos. **Ejecutadas el 23-12 por el orquestador en WSL, solo CPU: los 11 trozos del guion acaban con código 0** (5 de ellos son pruebas anteriores de `run.py`). El 1 tarda 9 s; del 2 al 10, de 1,5 a 4,5 min con dos a cuatro a la vez; el 11, solo, 8,5 min. La suite completa y la GPU no se han probado con este cambio.

**Defecto anterior, sin corregir:** `novelty_archive.npy` y `activity.json` se escriben después del checkpoint. Un corte justo entre medias deja el archivo de novedad un bloque atrasado, y la novedad posterior a la reanudación sale distinta. No afecta a las muestras, que permiten rehacerla.
