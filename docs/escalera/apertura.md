# Medida de apertura evolutiva (ADR-036, rec. 3 de la auditoría) — prerregistro, 16-11-2026

> **Aviso (23-12-2026): dos efectos, pendientes de revisión.** `novelty_added` usa un umbral fijo en 12 dimensiones, y cada canal encendido (ataque, señal, química) activa dimensiones que en el mundo de control son constantes. Una población quieta da más «novedad» cuantas más dimensiones activas tiene. Por eso el efecto de la depredación (×2,6, parte 3) y el de las señales (×3,2, parte 4) **dejan de ser firmes y quedan pendientes de revisión**: no se declaran falsos. También quedan en revisión el orden «P0 ≪ salto < depredación < depredación + señales» y toda comparación de T entre mundos con canales distintos (con los nulos P0, y `ap6-quimica` frente a `ap4`). No les afecta a las comparaciones entre mundos con los mismos canales (partes 2, 6, 9, 10 y 11). La sensibilidad del umbral T/E ≥ 0,5 también cambia con las dimensiones. Detalle al final: «Corrección de la medida».

**Pregunta (sí/no):** ¿sigue apareciendo novedad conductual en la última cuarta parte de una ejecución de 2.000 épocas más de lo que aparece sin selección?

**Mundos (3 semillas cada uno, 30–32, 2.000 épocas, sustrato 3.8.0 de `escalera-c`):** `ap-C` (P5-inmediato con δ), `ap-Cbar` (δ barajado: el mismo mundo sin aprendizaje guiado) y `ap-P0` (nulo sin selección: mundo feliz). Cola `scripts/escalera/apertura_<semilla>.json`, cadena `scripts/escalera/apertura.sh` (marca `apertura_hecho`, log `runs/fase1d/apertura_mundos.log`).

**Medida (solo observa):** columnas por época de `stats/` ya existentes: `novelty_added` (nuevas entradas del archivo de novedad en el espacio de descriptores, ADR-007), `bp_new_activity`, `groups_k`, `clades_alive`. Script `scripts/escalera/apertura_datos.py` (CPU).
Por mundo: T = media de `novelty_added` en las épocas 1.501–2.000; E = media en las épocas 101–300 (tramo ya conocido de las ejecuciones de 300).

**Reglas (fijadas antes de lanzar):**
- **Abierto frente al nulo:** T(ap-C) > 2·mediana T(ap-P0) en 3/3 semillas **y** T(ap-C) ≥ 0,5·E(ap-C) en 3/3 (no decae a menos de la mitad).
- **Contribuye el aprendizaje:** además, mediana T(ap-C) > 1,25·mediana T(ap-Cbar).
- **Lectura:** C abierto y Cbar no → el aprendizaje guiado sostiene novedad. Ambos abiertos y > P0 → lo sostiene el mundo/la selección, no el aprendizaje (decisión del responsable 2: «a dónde ir» no era puerta). Ninguno por encima de P0 o todos decaen → el cuello está en el mundo (hay que enriquecerlo: coevolución, más de un reto).
- Descriptivas sin puerta: `bp_new_activity` (ojo: el nulo la infla por deriva neutral, `clades_alive` ≈ 330 frente a ≈ 90), `groups_k`, tamaño de cerebro.

**Datos previos (CPU, 300 épocas, medianas; `apertura_datos.py`):** `novelty_added` por tramos de 100 épocas: P0-escalera 6,4 → 2,7 → 1,6; P0-feliz-neutral 8,7 → 1,6 → 1,6; C 9,0 → 8,0 → 6,0; Cbar 11,7 → 10,4 → 5,8; b′ 9,8 → 10,9 → 6,8; P3-escaso 18 → 2,3 → 0,8. C y Cbar decaen menos que el nulo y que los peldaños anteriores, pero C ≈ Cbar: si sigue así, no es el aprendizaje.
**Limitación:** una sola métrica de novedad (archivo de descriptores medios); MODES y Bedau-Packard con modelo sombra siguen sin implementar.

## Resultado (17-11-2026, 12:55; 9 mundos terminados, `apertura_regla.py`)

`novelty_added` medio: E (101–300) → T (1.501–2.000), T/E.
- ap-C: 7,96 → 0,52 (0,07); 9,59 → 0,83 (0,09); 7,78 → 0,67 (0,09).
- ap-Cbar: 8,12 → 0,38 (0,05); 8,57 → 0,23 (0,03); 8,05 → 0,68 (0,08).
- ap-P0: 1,03 → 0,07 (0,07); 1,69 → 0,16 (0,09); 2,19 → 0,36 (0,17).

**Veredicto por la regla fijada: no hay apertura.** T(C) > 2·mediana T(P0) (0,32) se cumple en 3/3, pero T/E ≥ 0,5 en 0/3: la novedad cae un 91–93 % en C. Cola de C frente a Cbar: mediana 0,67 frente a 0,38 (×1,76 > 1,25), pero con 3 semillas y solapamiento (0,68 de Cbar s32 frente a 0,52 de C s30); indicio débil, sin potencia. Lectura de la regla: todos decaen → el cuello está en el mundo, no en el aprendizaje.
**Cautelas:** (1) `novelty_added` mide entradas nuevas en un archivo de descriptores medios; un archivo que se llena y la rampa de comida (épocas 1–100) pueden bajarla sin que la evolución se pare. (2) Las variables por época (cerebro, masa, distancia de genomas, descriptores) siguen derivando al final en los tres tipos de mundo, también en el nulo P0 (deriva neutral), y las pruebas z por época están inflados por la autocorrelación (`apertura_deriva.py`): no discriminan. Falta un modelo sombra (Bedau-Packard completo) para separar deriva de novedad adaptativa.

## Parte 2: mundo que cambia (prerregistro, 17-11-2026, 13:20)

**Motivo:** con el mundo estático todo decae (parte 1). En los mundos de 300 épocas, el que más novedad conservó fue P4-salto64 (comida desplazada 64 u cada 1.000 pasos: 11,3 → 4,7, T/E 0,42), y los E1/E2 con toxicidad cambiante la mantuvieron en el techo (32 altas por época, `NOVELTY_MAX_ADD`; no comparable en magnitud). Hipótesis: un mundo que cambia exige novedad sostenida. (El código excluye `ALGA_PATCH_FAMILIES` con `FOOD_JUMP_PERIOD`, así que no se puede añadir el salto al mundo de C sin un sustrato nuevo.)
**Mundos (rama `escalera-p4`, sustrato 2.10.0; semillas 30–32, 2.000 épocas; cadena `scripts/escalera/apertura2.sh`, marca `apertura2_hecho`):** `ap2-salto` (P4-salto64 con plasticidad), `ap2-salto-fijo` (mismo mundo con plasticidad apagada: control sin aprendizaje en vida) y `ap2-P0` (nulo sin selección en el mismo sustrato).
**Reglas (las de la parte 1):** abierto si T(ap2-salto) > 2·mediana T(ap2-P0) y T/E ≥ 0,5 en 3/3; el aprendizaje en vida contribuye si mediana T(ap2-salto) > 1,25·mediana T(ap2-salto-fijo). Una extinción se anota y no se reintenta.

### Resultado de la parte 2 (18-11-2026, 18:50; mundos terminados a las 17:49, sin caídas)

| mundo | T/E por semilla (30, 31, 32) | T (épocas 1.501–2.000) | mediana T |
|---|---|---|---|
| ap2-salto (plástico) | 0,09 · 0,20 · 0,05 | 0,48 · 0,77 · 0,33 | 0,48 |
| ap2-salto-fijo (sin plasticidad) | 0,04 · 0,03 · 0,04 | 0,20 · 0,11 · 0,34 | 0,20 |
| ap2-P0 (nulo) | 0,06 · 0,09 · 0,20 | 0,06 · 0,17 · 0,41 | 0,17 |

- **Apertura: no** (T/E ≥ 0,5 en 0/3; el máximo es 0,20). Aun con el mundo cambiando cada 1.000 pasos, la novedad cae un 80–95 % entre las épocas 101–300 y la cola.
- **Aprendizaje en vida contribuye: sí por la regla** (0,48 > 1,25 × 0,20, ×2,4), y ap2-salto supera a 2·P0 en 2/3 semillas (no en s32, donde el nulo sube a 0,41). Solo 3 semillas y valores absolutos pequeños: indicio, no conclusión. Mismo patrón que en C (≈ ×1,8).
- Los clados vivos son ~72 en los mundos con selección y ~343 en el nulo (menos diversidad con selección); la actividad Bedau-Packard simplificada es mayor en el nulo (6,9 frente a ~1): sin modelo sombra no distingue novedad adaptativa de deriva.
- Script: `scripts/escalera/apertura2_regla.py`.

### Réplica de la parte 2 (prerregistro, 18-11-2026, 18:57)

El único indicio positivo (aprendizaje en vida ×2,4) se replica con **semillas 33–35** de `ap2-salto` y `ap2-salto-fijo` (sin nuevo P0; cadena `scripts/escalera/apertura2b.sh`, marca `apertura2b_hecho`). Regla: con las 6 semillas de cada tipo (30–35), el aprendizaje contribuye si mediana T(salto) > 1,25·mediana T(salto-fijo) **y** T(salto) > T(salto-fijo) en ≥ 5 de 6 pares por semilla. Si no se cumple, el indicio se descarta. No cambia la conclusión de apertura (0/3).

### Resultado de la réplica (19-11-2026, 18:55; mundos terminados a las 17:47)

T (épocas 1.501–2.000) por semilla 30–35. ap2-salto: 0,48 · 0,77 · 0,33 · 0,15 · 0,50 · 0,64 (mediana 0,49). ap2-salto-fijo: 0,20 · 0,11 · 0,34 · 0,81 · 0,52 · 0,78 (mediana 0,43). T/E de ap2-salto: 0,02–0,24 (máx. 0,24, otra vez < 0,5).
- **El indicio de la parte 2 no se replica:** mediana ×1,14 (< 1,25) y salto > fijo en 2/6 pares (se exigían ≥ 5/6). **Descartado**: el ×2,4 de 3 semillas era ruido de muestra pequeña. La novedad tardía es igual con y sin plasticidad en vida en este mundo.
- La conclusión de apertura no cambia: 0/6 semillas con T/E ≥ 0,5. Script: `scripts/escalera/apertura2b_regla.py`.

## Parte 3: coevolución (prerregistro, 19-11-2026, 18:58)

**Motivo:** ni el mundo estático (0/3) ni el que cambia (0/6) dan novedad sostenida, y el aprendizaje no la explica. Último eje barato con los interruptores existentes: una presión que cambia porque los propios bichos cambian (depredación, `attack_on=1`; ADR-036: coevolución).
**Mundos (rama `escalera-p4`, sustrato 2.10.0):** `ap3-ataque` = `ap2-salto` + `attack_on=1`; semillas 30–32, 2.000 épocas; cadena `scripts/escalera/apertura3.sh`, marca `apertura3_hecho`. Nulo: los `ap2-P0` ya existentes (mismo sustrato).
**Regla (la de la parte 1):** abierto si T(ap3-ataque) > 2·mediana T(ap2-P0) y T/E ≥ 0,5 en 3/3. Si el mundo se extingue o la batería lo pausa, se anota y no se reintenta ni se tocan umbrales.

### Resultado de la parte 3 (20-11-2026, 08:55; mundos terminados a las 06:51, sin extinciones ni caídas)

| mundo | T/E (s30, s31, s32) | T (épocas 1.501–2.000) | mediana T |
|---|---|---|---|
| ap3-ataque | 0,13 · 0,28 · 0,15 | 1,34 · 1,40 · 1,21 | 1,34 |
| ap2-P0 (nulo) | 0,06 · 0,09 · 0,20 | 0,06 · 0,17 · 0,41 | 0,17 |

- **Apertura por la regla: no** (T/E ≥ 0,5 en 0/3; máx. 0,28). La novedad inicial también sube (E 5–10 frente a 4–6 sin ataque), y el cociente sigue siendo bajo.
- **Indicio (no prerregistrado como criterio de éxito, pero la regla lo mide):** T(ap3-ataque) > 2·T(P0) en 3/3, y la novedad tardía absoluta es ≈ 3× la de ap2-salto (1,2–1,4 frente a 0,5) y ≈ 8× la del nulo. La depredación mantiene más novedad en valor absoluto, aunque decae igual en proporción. Clados vivos ~110–130 (frente a ~72 sin ataque y ~343 en el nulo).
- Siguiente: no un cuarto mundo al azar; implementar la medida sombra (Bedau-Packard con modelo nulo) y comprobar si ese resto es novedad adaptativa o saturación del archivo (el archivo crece 7–8 mil entradas). Script: `scripts/escalera/apertura3_regla.py`.

### Réplica de la parte 3 (prerregistro, 20-11-2026, 08:58)

Semillas 33–35 de `ap3-ataque` (`scripts/escalera/apertura3b.sh`, marca `apertura3b_hecho`). Con las 6 semillas (30–35), el indicio de que la depredación sostiene más novedad se confirma si T(ap3-ataque) > 2·mediana T(ap2-P0) (= 0,34) **y** T(ap3-ataque) > mediana T(ap2-salto, 6 semillas) (= 0,49) en ≥ 5/6 semillas. Si no, se descarta. La apertura (T/E ≥ 0,5) se evalúa aparte, con la regla original.

### Resultado de la réplica de la parte 3 (20-11-2026, 20:50; terminada a las 20:31)

T de ap3-ataque, semillas 30–35: 1,34 · 1,40 · 1,21 · 1,35 · 0,68 · 0,81 (mediana 1,27). T/E: 0,13 · 0,28 · 0,15 · 0,19 · 0,22 · 0,05.
- **[Pendiente de revisión desde el 23-12: el mundo con ataque tiene una dimensión activa más]** **El indicio se confirma** por la regla prerregistrada: 6/6 semillas con T > 0,34 (2·mediana P0) y > 0,49 (mediana ap2-salto); mínimo 0,68. La depredación sostiene ≈ 2,6× más novedad tardía absoluta que el mismo mundo sin ataque (mediana 1,27 frente a 0,49) y ≈ 7× el nulo.
- **Apertura: no** (T/E ≥ 0,5 en 0/6; máx. 0,28). Sigue siendo una novedad que decae en proporción, aunque a un nivel más alto. Queda abierto si ese nivel es adaptativo o saturación del archivo (se llena hasta ~8,6 mil entradas): hace falta el modelo sombra. Script: `scripts/escalera/apertura3b_regla.py`.

## Parte 4: depredación y señales (prerregistro, 20-11-2026, 20:55)

**Motivo:** la depredación es lo único que movió la novedad tardía (×2,6, 6/6 semillas), sin llegar a apertura (T/E ≤ 0,28). Más coevolución con el mismo interruptor barato: señales entre bichos (`signal_on=1`), que abren un canal de interacción evolucionable.
**Mundos (rama `escalera-p4`):** `ap4-ataque-senal` = `ap3-ataque` + `signal_on=1`; semillas 30–32 × 2.000 épocas (`scripts/escalera/apertura4.sh`, marca `apertura4_hecho`). (Un control P0 con depredación se descartó: sin metabolismo los ataques ya son selección.)
**Regla:** abierto si T > 2·mediana T(ap2-P0) y T/E ≥ 0,5 en 3/3. Efecto secundario: la señal añade novedad si mediana T(ap4) > 1,5·mediana T(ap3-ataque, 6 semillas = 1,27) en ≥ 2/3. Extinción o pausa: se anota, sin reintento ni cambio de umbrales.

### Resultado de la parte 4 (21-11-2026, 10:50)

Cadena acabada a las 09:48 sin caídas ni extinciones (pob. final 3.189 en s32). `scripts/escalera/apertura4_regla.py`:
T (épocas 1501–2000) = 3,46 / 3,89 / 5,54; E = 27,4 / 15,5 / 30,4; T/E = 0,13 / 0,25 / 0,18. clados vivos ≈ 107–131 (P0 ≈ 345).
- **Apertura: no** (T/E < 0,5 en 3/3; T sí > 2·P0 = 0,34 en 3/3).
- **[Pendiente de revisión desde el 23-12]** **Las señales añaden novedad absoluta: sí** (mediana T 3,89 > 1,5·1,27 = 1,9 en 3/3; ×3,1 sobre ap3-ataque, ×≈ 20 sobre P0).
- Cautela: el archivo llega a ~18.500 entradas; la novedad absoluta puede ser saturación. T/E sigue bajando. Pendiente: modelo sombra.

### Réplica de la parte 4 (prerregistro, 21-11-2026, 12:55)

`ap4-ataque-senal` con semillas 33–35 (`scripts/escalera/apertura4b.sh`, marca `apertura4b_hecho`). Regla: el efecto de las señales se confirma si mediana T(6 semillas) > 1,5·1,27 y T > 1,27 en ≥ 5/6; apertura solo si T/E ≥ 0,5 en todas. Sin reintentos ni cambios de umbrales.

### Resultado de la réplica de la parte 4 (22-11-2026, 04:50)

Terminó a las 03:09 sin incidencias. T = 2,04 / 5,45 / 4,25; T/E = 0,09 / 0,17 / 0,15. Con las 6 semillas: T 2,04–5,54, mediana 4,07 > 1,9 y T > 1,27 en 6/6: **efecto de las señales confirmado** por la regla de entonces **[pendiente de revisión desde el 23-12: una dimensión activa más que `ap3-ataque`]**. Apertura: no (T/E ≤ 0,25 en 6/6).

## Parte 5: ¿la caída relativa continúa? (prerregistro, 22-11-2026, 05:00)

**Motivo:** con depredación + señales, T/E ≤ 0,25 en 6/6 a 2.000 épocas, pero la novedad absoluta es alta. ¿Es una meseta o sigue cayendo? **Mundo:** `ap4-largo` = `ap4-ataque-senal`, semilla 30, 5.000 épocas (un solo mundo; `scripts/escalera/apertura5.sh`, marca `apertura5_hecho`).
**Medida:** novedad media por época en 1501–2000 (T) y 4501–5000 (T5), y E (101–300). Lectura (descriptiva, no decide apertura): T5/T ≥ 0,8 → meseta; < 0,5 → sigue decayendo. Apertura solo si T5/E ≥ 0,5. Sin reintentos ni cambios de umbrales.

### Resultado de la parte 5 (22-11-2026, 17:50)

`ap4-largo` s30 terminó a las 17:12 (5.000 épocas, sin incidencias; `scripts/escalera/apertura5_regla.py`). Novedad media por época: E (101–300) 27,4; T (1501–2000) 3,46; T5 (4501–5000) 2,03. T5/T = 0,59 (entre meseta y caída: ni ≥ 0,8 ni < 0,5); **T5/E = 0,07: sin apertura**. Por tramos de 500 épocas: 24,4 · 7,8 · 4,0 · 3,5 · 3,4 · 2,5 · 2,2 · 2,0 · 1,6 · 2,0 (decae despacio, sin llegar a cero). La actividad BP simplificada (`bp_new_activity`) es casi plana, 1,1–1,5 en todo el recorrido.

### Parte 5b: réplica de la cola larga (prerregistro, 22-11-2026, 18:55)

`ap4-largo` con semillas 31 y 32 (`scripts/escalera/apertura5b.sh`, marca `apertura5b_hecho`), para saber si T5/T ≈ 0,59 y T5/E ≈ 0,07 se repiten. Misma lectura descriptiva; apertura solo si T5/E ≥ 0,5. Sin reintentos ni cambios de umbrales.

### Resultado de la parte 5b (24-11-2026, 22:51)

`ap4-largo` s31 y s32 terminaron las 5.000 épocas sin extinción (`scripts/escalera/apertura5b_regla.py`). s32 se cortó por un apagón de luz en la época 4.740 (23-11, 18:06) y se reanudó desde su último checkpoint (24-11, 11:43–12:23); su `result.json` solo cuenta las horas del tramo reanudado. Con las 3 semillas: T5/T 0,59 · 0,38 · 0,35 (< 0,5 en 2/3: la novedad sigue decayendo; mediana 0,38); T5/E 0,07 · 0,10 · 0,06: **sin apertura en 3/3**. T5 absoluta 1,5–2,0 por época, sin llegar a cero. La cola decae, no hay meseta (solo s30 se acerca).

## Parte 6: modelo sombra neutral (prerregistro, 24-11-2026, 23:50)

**Pregunta (sí/no):** la novedad tardía de `ap4-largo` (T5 ≈ 1,5–2 por época), ¿es mayor que la que daría el mismo mundo sin selección, o es deriva y saturación del archivo?
**Diseño:** se bifurca cada mundo (s30–s32) en la época 5000 con su archivo de novedad y su actividad, y se corren 500 épocas (hasta la 5500) de dos maneras desde el mismo checkpoint: `sombra-real` (la dinámica de siempre) y `sombra-neutral`. En la sombra (`config.NEUTRAL_MODE`, sustrato 2.10.1, apagado = idéntico bit a bit a 2.10.0, comprobado con `scripts/escalera/bitwise_hash.py`) la muerte y la reproducción no dependen del genoma ni de la energía: muerte al azar con riesgo por paso solo según la edad (menores de 200 pasos y adultos), padres al azar entre los adultos y población objetivo. Los riesgos y la población se calibran por semilla con la edad real del checkpoint (`scripts/escalera/sombra_calibra.py`): población 2.898 · 3.193 · 3.281; riesgo juvenil 0,0236 · 0,0230 · 0,0207; adulto 0,000185 · 0,000175 · 0,000289 (solo el 1–1,6 % de los nacidos llega a adulto, como en el mundo real). Colas `scripts/escalera/sombra_<semilla>.json`, cadena `sombra.sh`, marca `sombra_hecho`, log `runs/fase1d/sombra_mundos.log`. Cada época se vuelca también la población por clado (`clades.jsonl`).
**Medida (solo observa):** R = media de `novelty_added` en 5001–5500 del real; S = ídem de la sombra, misma semilla. Actividad de Bedau-Packard por clado A_c = Σ población en 5001–5500; umbral = percentil 99 de A_c de la sombra de esa semilla; se cuentan los clados reales por encima.
**Reglas (fijadas antes de lanzar):**
- **Novedad adaptativa:** R/S ≥ 1,5 en 3/3 semillas.
- **Deriva o saturación:** R/S ≤ 1,2 en al menos 2/3.
- Cualquier otro caso: no concluyente. La actividad de Bedau-Packard (clados reales sobre el umbral de la sombra) es descriptiva, sin puerta.
**Limitaciones:** la sombra neutral es un nulo entre varios posibles (sin selección también cambia la demografía: una cola larga de adultos); la novedad es una sola medida; 3 semillas. Sin reintentos ni cambios de umbrales.

### Resultado de la parte 6 (25-11-2026, 07:26)

R/S = 0,045 · 0,072 · 0,079 (R 1,34 · 1,27 · 1,40; S 29,97 · 17,58 · 17,70). Por la regla fijada de antemano: **deriva o saturación** (≤ 1,2 en 3/3). La sombra neutral genera 13–22 veces más novedad que el mundo con selección: la selección poda la novedad, no la crea. Clados reales sobre el p99 de la sombra: 153 · 163 · 138 (la propia sombra: 149 · 154 · 198), sin señal clara. Script `scripts/escalera/sombra_regla.py`; datos `runs/fase1d/_sombra_regla.json`. Limitaciones: un solo nulo, una sola medida, 3 semillas.

## Parte 7: mundo rico (prerregistro, 25-11-2026)

**Motivo:** la parte 6 mostró que la novedad que queda en `ap4-largo` es deriva filtrada por la selección (R/S 0,05–0,08). Primera de las dos vías abiertas: enriquecer el mundo (más retos a la vez), a ver si la presión sostenida abre la evolución.
**Mundo:** `ap6-rico` = `ap4-ataque-senal` (P4-salto64 + depredación + señales) con **química** (`chem_on=1`: los bichos emiten y huelen sustancias) y **algas tóxicas** (`seasonal=1`: franjas de alga dañina que se mueven). Interruptores que ya existían; sin código nuevo (rama `escalera-p4`, sustrato 2.10.0; comparable con `ap4-ataque-senal`). Semillas 30–32, 2.000 épocas. Colas `scripts/escalera/apertura6_<semilla>.json`, cadena `apertura6.sh`, marca `apertura6_hecho`, log `runs/fase1d/apertura6_mundos.log`.
**Medida (solo observa):** T/E como en las partes anteriores (`apertura6_regla.py`).
**Reglas (fijadas antes de lanzar):**
- **Abierto:** T/E ≥ 0,5 en 3/3 semillas.
- **Sostiene más novedad que el mundo de la parte 4:** mediana T(rico) > 1,25 · mediana T(ap4-ataque-senal) y T(rico) > T(ap4) en 3/3 pares por semilla. Es descriptivo: con la parte 6 en la mano, más novedad absoluta no implica novedad adaptativa.
- Una extinción se anota y no se reintenta. Sin cambios de umbral.
**Limitaciones:** se añaden dos canales a la vez (no se separa cuál pesa); 3 semillas; la novedad es conductual y puede inflarse por deriva (parte 6).

## Parte 8: novedad genética (exploratoria, 25-11-2026, 09:13)

**Motivo:** la medida conductual (`novelty_added`, 8 descriptores de conducta) no distingue deriva de adaptación, y la parte 6 la dejó en «deriva o saturación». Segunda vía: medir el cambio **en los genomas** (CPU, solo observa; `scripts/escalera/geno_medida.py`, `geno_carga.py`). **Estado: exploratoria.** Se miró antes de fijar una regla, así que no tiene puerta; sirve para formular la regla de la réplica.
**Medida:** de cada checkpoint, genomas de hasta 1.000 vivos (muestra fija por semilla) como vector [W enmascarada, sesgos, cuerpo, vida, nº de ocultas, nº de aristas], cada rasgo dividido por max(desv. típica de la población de referencia, 0,05); distancia = RMS. `desp` = distancia media al vecino más cercano de la población de referencia; `div` = ídem dentro de la misma población.
**Resultado 1, real frente a sombra neutral desde la época 5000** (`_geno_sombra.json`; `desp` en la 5500, real · neutral): s30 2,52 · 1,77; s31 2,58 · 1,25; s32 2,17 · 1,96 (cociente 1,42 · 2,06 · 1,11). Al revés que la novedad conductual (R/S 0,05–0,08): con selección los genomas se alejan *más* de la población de partida que sin ella.
**Resultado 2, ritmo de cambio de `ap4-largo`** (cada muestra frente a la de 300 épocas antes, `_geno_ritmo.json`): `desp` mediana 2,36 → 1,67 (s30), 1,56 → 1,59 (s31), 2,26 → 1,58 (s32), entre las épocas 200–1.700 y 3.500–5.000; pendiente −0,15 · +0,02 · −0,14 por 1.000 épocas. El cambio genético **no decae** como el conductual (que cae un 90 %).
**Lectura:** los genomas siguen cambiando a ritmo casi constante, y más con selección, mientras la conducta ya no produce novedad. O bien hay adaptación que no se ve en los 8 descriptores, o bien deriva genética neutral en genes sin efecto conductual (el genoma tiene ~1.000 dimensiones, casi todas probablemente neutrales). **Esta medida no separa las dos:** mide cambio, no cambio adaptativo.
**Siguiente (por decidir):** una regla prerregistrada que ligue cambio genético con efecto en la conducta (p. ej. repetir los genomas en un entorno fijo y comparar descriptores) o con aptitud relativa (trasplantar genomas de épocas distintas al mismo mundo).

**Estado de la parte 7 (09:13, 25-11):** lanzada con la cadena `apertura6.sh` (log `runs/fase1d/apertura6_cadena.log`, ~3,4 s por época al principio; 3 mundos × 2.000 épocas). Regla de análisis: `scripts/escalera/apertura6_regla.py`.

### Resultado de la parte 7 y enmienda (26-11-2026, 22:25)

`ap6-rico` **no es viable**: se extinguió en las épocas 24–25 en 3/3 semillas (la cadena terminó el 25-11 a las 09:22; no se vio hasta el 26-11 a las 22:00, con la GPU parada ~36 h). Por la regla, no se reintenta. **Decisión del responsable (26-11): un canal cada vez.** Calibración de 150 épocas (semilla 30, `apertura6cal.json`): `ap6-quimica` viable (1.811 bichos en la 150); `ap6-toxica` se extingue en la época 29 (**las algas tóxicas son lo que mata el mundo**; queda descartada en este mundo). **Parte 7b:** `ap6-quimica` = ap4 + `chem_on=1`, semillas 30–32 × 2.000 épocas, cadena `apertura6q.sh` (marca `apertura6q_hecho`, log `runs/fase1d/apertura6q_mundos.log`) desde las 22:25; mismas reglas que la parte 7, análisis `apertura6q_regla.py`.

### Resultado de la parte 7b (02-12-2026, 09:50; la cadena terminó el 27-11 a las 11:30)

T 11,44 · 5,38 · 5,05 y T/E 0,36 · 0,17 · 0,19: **sin apertura**. Mediana T 5,38 frente a 3,89 de `ap4-ataque-senal` (×1,38), pero T(química) > T(ap4) solo en 2/3 pares: **no cumple** «sostiene más novedad». s31 y s32 se reinyectaron en la época 2.

## Parte 9: pensar gratis (prerregistro, 02-12-2026, 13:40)

**Hipótesis:** los cerebros se quedan diminutos (2,5–7 neuronas ocultas de media en `ap6-quimica` a las 2.000 épocas) porque cada neurona cuesta 0,02 por paso (4 % del basal de 0,5), y sin cerebro no aparecen conductas nuevas. `C_NEURON` nunca se ha variado (auditoría, H4).
**Mundo:** `ap9-neurona-gratis` = `ap6-quimica` con `C_NEURON` 0 (una sola cosa; sin código nuevo, rama `escalera-p4`, sustrato 2.10.0). Semillas 30–32 × 2.000 épocas; control: `ap6-quimica` s30–s32. Colas `scripts/escalera/apertura9_<semilla>.json`, cadena `apertura9.sh`, marca `apertura9_hecho`, análisis `apertura9_regla.py`.
**Reglas (fijadas antes de lanzar):**
- **Manipulación (crece el cerebro):** media de `hidden_mean` en las épocas 1.501–2.000 > 1,5 × la del control en 3/3 pares. Si no se cumple, el coste no era el freno y el resto no se interpreta como efecto del cerebro.
- **Abierto:** T/E ≥ 0,5 en 3/3 (como en las partes anteriores).
- **Más novedad (descriptivo):** T(gratis) > T(control) en 3/3 pares y mediana × ≥ 1,25. Por la parte 6, más novedad no implica novedad adaptativa.
- Una extinción se anota y no se reintenta. Sin cambios de umbral.
**Nota de medida (02-12):** `novelty_added` está topado en `NOVELTY_MAX_ADD` = 32 por época, y E (épocas 101–300) llega al tope en varios mundos (32,0 exacto en `ap6-quimica` s30 y s31). La E real es mayor, así que T/E sobrestima la novedad tardía relativa: la conclusión «sin apertura» de las partes anteriores es conservadora y se mantiene.

### Resultado de la parte 9 (03-12-2026, 04:05)

| Semilla | Ocultas 1.501–2.000 (control) | T (control) | T/E |
|---|---|---|---|
| s30 | 9,04 (2,58) ×3,5 | 9,18 (11,44) | 0,29 |
| s31 | extinguida en la época 43 (no se reintenta) | — | — |
| s32 | 7,86 (2,45) ×3,2 | 25,58 (5,05) | 0,80 |

- **Manipulación:** el cerebro crece >1,5× en los 2 pares válidos (×3,5 y ×3,2), pero no en 3/3 por la extinción: **no se cumple** formalmente; descriptivamente, el coste por neurona sí frenaba el cerebro.
- **Abierto:** no (s31 extinguida; s30 0,29). s32 es el primer mundo con T/E ≥ 0,5 de toda la medida (0,80), pero por un **pulso** de novedad en las épocas 1.501–1.750 (28,5 de media, casi el tope) que ya baja en 1.751–2.000 (22,6). s30 tuvo el pulso antes (al tope hasta la época 1.000) y después decayó. La novedad llega en oleadas, no sostenida.
- **Más novedad:** 1/2 pares (mediana ×2,1): **no se cumple**.
- **Hallazgo lateral (diagnóstico, 03-12):** en todos estos mundos (`ap6-quimica`, `ap9`) los nacimientos están en el tope del motor (`MAX_BIRTHS_PER_STEP` = 32 por paso, 32.000 por época) desde la época ~250. Con la comida de sobra, reproducirse es una lotería entre los que tienen energía, no una consecuencia de comer mejor que el vecino; el tamaño de la población lo fija el tope (N ≈ 32 × vida media).
- **Conclusión:** negativo por la regla; indicio de que, con cerebros grandes, la novedad llega en oleadas más largas. Sigue la parte 10.

## Parte 10: comida escasa (prerregistro, 03-12-2026, 04:05)

**Hipótesis:** en los mundos de la medida la comida sobra, la reproducción la limita el tope del motor (lotería) y no la competencia por comer; la selección solo poda. Si la reproducción depende de comer, la competencia sostiene la innovación.
**Mundo:** `ap10-escaso` = `ap9-neurona-gratis` (padre) con menos comida (`k_mean`; una sola cosa, sin código nuevo, rama `escalera-p4`, sustrato 2.10.0). Padre y no `ap6-quimica` porque sin coste por neurona el cerebro puede crecer si compensa.
**Calibración:** `k_mean` 4,343 (½) y 6,080 (70 %), s30 × 150 épocas (`apertura10cal.json`). Se elige el nivel con menos comida que sea viable (sin extinción y población mínima ≥ 64 en las épocas 101–150) y en el que el tope no ate (nacimientos medios < 28.800 por época en 101–150); lo aplica `apertura10_elige.py`, que escribe `apertura10_<semilla>.json`. Si ninguno vale, marca `apertura10_sin_nivel` y no se lanza.
**Mundos:** semillas 30–32 × 2.000 épocas. Cadena `scripts/escalera/apertura10.sh`; marcas `apertura10cal_hecho` y `apertura10_hecho`; análisis `apertura10_regla.py`.
**Reglas (fijadas antes de lanzar):**
- **Manipulación:** nacimientos medios en 1.501–2.000 < 28.800 por época en 3/3. Si no, el tope sigue atando y el resto no se interpreta como efecto de la escasez.
- **Abierto:** T/E ≥ 0,5 en 3/3.
- **Más novedad (descriptivo):** T(escaso) > T(padre) en todos los pares válidos (el padre s31 se extinguió: 2 pares) y mediana × ≥ 1,25.
- Una extinción se anota y no se reintenta. Sin cambios de umbral.

**Calibración (03-12, 04:32):** ½ comida se extingue en la época 7; 70 % viable (2.422 bichos; nacimientos 23.858 por época en 101–150, < 28.800). Elegido `k_mean` 6,080. Mundos lanzados a las 04:32.

**Pausa de capacidad (03-12):** s30 pausada en la época 1.400 por `patch_gain` 0,219 (42 % frente a 20 %). Diagnóstico con 512 bichos y 4 sorteos (`ap10_pausa_diag.py`; se confirma si la media ≥ 0,10 y los 4 > 0); si confirma, revisión solo para s30 (mancha a 0,4) y reanudación (decisión del responsable). La regla de la parte 10 se aplica cuando s30 llegue a 2.000 épocas; si queda en pausa, se analiza con s31 y s32 y la pausa se anota como resultado.

**Resultado (05-12, analizado el 06-12 a las 23:56; `apertura10_regla.py`):** s30 terminó el 05-12 a las 13:30 tras la firma (sin más pausas; población final 2.308), s31 2.541 y s32 2.579; ninguna extinción.

| Semilla | Nacimientos 1.501–2.000 | E | T | T/E | Ocultas (1.501–2.000) | Padre T |
|---|---|---|---|---|---|---|
| 30 | 31.329 | 22,9 | 2,03 | 0,09 | 34,9 | 9,18 |
| 31 | 31.402 | 32,0 | 4,11 | 0,13 | 10,2 | extinguido |
| 32 | 31.876 | 32,0 | 32,0 | 1,00 | 26,0 | 25,58 |

- **Manipulación: 0/3** (se exigía < 28.800 en 3/3). Con el 70 % de comida el tope dejó de atar al principio (23.858 en las épocas 101–150), pero la selección lo volvió a llenar. Por la regla, el resto no se interpreta como efecto de la escasez.
- **Abierto: no** (T/E ≥ 0,5 solo en s32). Más novedad que el padre: 1/2 pares, cociente de medianas 0,98.
- s32 añade 32 por época en toda la ventana tardía, el tope de `NOVELTY_MAX_ADD`: la medida está saturada en ese mundo y su T/E 1,00 no distingue apertura de deriva rápida (ya vimos en la parte 6 que más novedad no es novedad adaptativa).
- **Hallazgo aparte (firme para s30):** ventaja real en la mancha lejana en la época 1.400 (`patch_gain` medio 0,138 con 512 bichos × 4 sorteos; s31 −0,05 y s32 −0,10).
- **Conclusión: negativo por la regla.** Quitar comida de una vez no basta: la población se adapta y la reproducción vuelve al tope. Para que la competencia por comer limite de forma sostenida, haría falta escasez que siga a la población (p. ej., una rampa) o quitar el tope del motor.

## Parte 11: sin tope de nacimientos (prerregistro, 07-12-2026, 00:35)

**Hipótesis:** en la parte 10 la selección volvió a llenar el tope del motor (32 nacimientos por paso): la reproducción siguió siendo una lotería entre los que tienen energía. Si se quita el tope, la población crece hasta que la comida por cabeza la frene (competencia que sigue a la población, dependiente de la densidad) y la reproducción pasa a depender de comer mejor que el vecino; eso podría sostener la innovación.
**Mundo:** `ap11-sin-tope` = `ap10-escaso` (padre) con `MAX_BIRTHS_PER_STEP` 256 (una sola cosa; rama `escalera-p4`, `e9a8ffc`: la constante pasa a ser sustituible desde la cola; por defecto 32, idéntico bit a bit; test `test_birth_cap_is_overridable`). Decidido por Claude de forma autónoma (petición del responsable del 07-12: encadenar experimentos mientras la GPU esté libre).
**Calibración:** `k_mean` 6,080 (70 %, el del padre) y 5,211 (60 %), s30 × 150 épocas, ambos con tope 256 (`apertura11cal.json`). Se elige el nivel con **más** comida (el más cercano al padre) que sea viable (sin extinción y población mínima ≥ 64 en 101–150) y en el que nada externo ate la reproducción en 101–150: nacimientos medios < 230.400 por época (0,9 × 256.000) y población media < 3.891 (0,95 × 4.096 huecos). Lo aplica `apertura11_elige.py`; si ninguno vale, marca `apertura11_sin_nivel` y no se lanza. Si se elige el 60 %, el mundo difiere del padre en dos cosas y se dirá.
**Mundos:** semillas 30–32 × 2.000 épocas. Cadena `scripts/escalera/apertura11.sh`; marcas `apertura11cal_hecho` y `apertura11_hecho`; análisis `apertura11_regla.py`.
**Reglas (fijadas antes de lanzar):**
- **Manipulación:** en 1.501–2.000, nacimientos medios < 230.400 por época y población media < 3.891 en 3/3. Si no, algo externo sigue atando y el resto no se interpreta como efecto de quitar el tope.
- **Abierto:** T/E ≥ 0,5 en 3/3.
- **Más novedad (descriptivo):** T(sin tope) > T(ap10-escaso) en 3/3 pares y mediana × ≥ 1,25.
- Limitación conocida: `novelty_added` está topado en 32 por época (`NOVELTY_MAX_ADD`); un mundo en el tope (T ≥ 31,5) se señala, porque su T/E no distingue apertura de deriva rápida.
- Una extinción se anota y no se reintenta. Una pausa de capacidad se anota y se consulta al responsable (no se firma nada sin él). Sin cambios de umbral.

**Resultado (09-12-2026, 13:08; `apertura11_regla.py`, salida en `runs/fase1d/_apertura11_regla.txt`):** las tres semillas terminan 2.000 épocas sin pausa (poblaciones finales 2.227 · 1.630 · 2.890). s30 tocó 0 en la época 2 y se repobló, como su padre. s32 se cortó por un apagón en la época 1.926 y se reanudó desde la 1.920; la época 1.921 repetida coincide con la de antes del corte (población 2.671, nacimientos 37.990, ataques 30.333).

| Semilla | Nacimientos 1.501–2.000 | Población | E | T | T/E | Ocultas | Padre T |
|---|---|---|---|---|---|---|---|
| 30 | 38.021 | 2.159 | 32,0 | 4,00 | 0,13 | 18,1 | 2,03 |
| 31 | 48.694 | 2.347 | 32,0 | 2,52 | 0,08 | 9,0 | 4,11 |
| 32 | 48.380 | 2.355 | 32,0 | 13,11 | 0,41 | 10,0 | 32,0 (en el tope) |

- **Manipulación: 3/3.** Sin el tope, los nacimientos suben un 21–55 % sobre el padre (31.300–31.900) y la población baja a ~2.150–2.360: la comida por cabeza, no el motor, frena la reproducción. Por primera vez en la medida de apertura, nada externo ata la reproducción.
- **Abierto: no** (T/E 0,13 · 0,08 · 0,41; ninguna ≥ 0,5). s32 es la más alta, sin llegar.
- **Más novedad que el padre: no** (1/3 pares; cociente de medianas 0,97). Ningún mundo de la parte 11 está en el tope de la medida; el padre s32 sí.
- **Conclusión: negativo por la regla, con la manipulación cumplida.** Es el negativo más limpio de la serie: la reproducción depende de comer mejor que el vecino y aun así la novedad decae como en los demás mundos. El tope de nacimientos no era lo que impedía la apertura.

## Diagnóstico de la medida (panel 11; prerregistro, 09-12-2026, 23:55)

**Motivo:** 11 negativos seguidos. Decisión del responsable (09-12, 23:41): comprobar si la medida es el cuello antes de lanzar más mundos, en CPU y con datos guardados. El panel 11 (`docs/escalera/panel/11_*`) votó por unanimidad D1 y después D2 barata; D3 solo si sale «no concluyente».

**D1, control sintético de la medida** (`scripts/escalera/diag_medida.py`, solo CPU). Usa la misma lógica que `NoveltyArchive.update`: `NOVELTY_K` 15, umbral 0,15, 512 muestras por época, 12 dimensiones y 2.000 épocas. El k-NN se calcula con un árbol k-d; su equivalencia con `_pairwise` se comprueba antes en 300 épocas, y los `novelty_added` tienen que coincidir en ≥ 99 % de las épocas.

Cada época, la población es una nube de 512 puntos, centro + N(0, σ²) por dimensión, recortada a [0,1]. Se calibra σ antes de mirar ningún resultado: se toma el valor de {0,01; 0,02; 0,03; 0,05; 0,08; 0,12} cuyo proceso estacionario (C con una sola moda en 0,5) da en las épocas 1–10 la `novelty_mean` más cercana a la mediana real de los mundos de apertura en esas épocas.

Procesos (10 semillas cada uno, con tope de 32 y sin tope, es decir, 512):
- **A1, abierto fuerte:** paseo con pasos de longitud 0,01 por época en dirección al azar, sin recortar el centro (espacio no acotado).
- **A2, paseo dentro de la caja:** igual, reflejado en [0,1], con longitudes de paso de 0,002, 0,005, 0,01, 0,02 y 0,05.
- **B, convergente:** paso 0,02 · 100/t, con t la época.
- **C, estacionario entre modas:** 4 centros fijos al azar; la población se reparte entre ellos con pesos de Dirichlet(1) nuevos en cada época.

T/E se calcula igual que en los mundos: T en 1.501–2.000, E en 101–300. **v\*** es la longitud de paso mínima de A2 con T/E ≥ 0,5 en ≥ 9/10 (con tope de 32).

**D2a, velocidad del descriptor medio en los mundos.** Con las columnas `desc_*` de `stats/`, s(t) = ‖d̄(t) − d̄(t−100)‖ y R = media de s en 1.501–2.000 / media de s en 101–300. Mundos: todos los de apertura con 2.000 épocas que no se extinguieron (ap-C, ap-Cbar, ap2-salto, ap2-salto-fijo, ap3-ataque, ap4-ataque-senal, ap4-largo, ap6-quimica, ap9-neurona-gratis, ap10-escaso y ap11-sin-tope); ap-P0 y ap2-P0 como referencia. El mismo s se calcula con los centros sintéticos para comparar en las mismas unidades.

**Reglas (fijadas antes de calcular):**
- **La medida es ciega**, y por tanto el cuello: A1 con tope de 32 da T/E < 0,3 de mediana. Los negativos de las partes 1–11 pasan a «no concluyentes».
- **La medida es válida:** A1 con tope de 32 da T/E ≥ 0,5 en ≥ 9/10, y B y C dan T/E < 0,2 en ≥ 9/10. Si C da ≥ 0,5 en ≥ 5/10, la medida confunde alternancia con novedad y se anota.
- **La medida es el cuello también si** es válida, pero los mundos se siguen moviendo mientras la medida dice que no: R ≥ 0,5 en ≥ 2/3 semillas de ≥ 2 tipos de mundo cuyo T/E sea < 0,3.
- **Los mundos se cierran de verdad:** la medida es válida y R < 0,3 en ≥ 2/3 semillas de ≥ 3 tipos de mundo (sin ninguno en el caso anterior).
- **No concluyente:** cualquier otro caso. Entonces se hace D3 (descriptores completos desde los checkpoints de `ap11-sin-tope`, sin muestreo ni tope) antes de usar la GPU.
- Descriptivo: v\* (sensibilidad) frente a la velocidad tardía real, la diferencia entre tope 32 y sin tope, y la sospecha del grupo (muestra dentro de la referencia del k-NN).
- Seguridad: un solo proceso en WSL, sin JAX en el camino y pico de memoria < 3 GB.

### Resultado de D1 y D2a (D1 terminó el 10-12 a las 04:21; regla aplicada el 23-12-2026, 00:11)

`diag_medida.py cierra`; salida en `runs/fase1d/_diag_medida_regla.txt`, marca `diag_medida_hecho`. **Veredicto: NO CONCLUYENTE, toca D3.**

| Proceso (tope 32) | T/E mediana | Se exigía | Cumple |
|---|---|---|---|
| A1, abierto | 0,88 (0,77–0,96) | ≥ 0,5 en ≥ 9/10 | 10/10 |
| B, convergente | 0,20 (0,19–0,23) | < 0,2 en ≥ 9/10 | 4/10 |
| C, alterna entre 4 modas | 0,54 (0,53–0,55) | < 0,2 en ≥ 9/10 | 0/10 |

- La medida no es ciega, pero **no es válida** por la regla: da novedad donde no la hay. C supera 0,5 en 10/10. Sin tope, C baja a 0,27: parte del fallo lo pone el tope, que deja E en 32.
- D1 no separa si C falla por alternar o por ser una nube quieta en 12 dimensiones. Se comprueba en la corrección.
- Sensibilidad: v\* = 0,01 por época (s tardía 0,096). Con paso 0,005 solo 1/10 llega a 0,5. Casi todos los mundos con selección se mueven más despacio, así que un T/E bajo no demuestra que estén quietos.
- D2a: R < 0,3 en ≥ 2/3 de las semillas en 6 tipos de mundo (ap-C, ap-Cbar, ap3, ap4, ap4-largo, ap6); solo `ap2-salto-fijo` se mueve con T/E < 0,3.

## Corrección de la medida (panel 12; prerregistro, 23-12-2026, 00:28)

**Motivo:** `novelty_added` compara mundos con distinto número de dimensiones activas: 6 en `ap2-salto` (`speed`, `turn`, `intake`, `dispersion`, `aggregation`, `repro_age`), 7 en `ap3-ataque`, 8 en `ap4-ataque-senal` y 11 en `ap6-quimica` y `ap11-sin-tope`. Informe y votos en `docs/escalera/panel/12_*`; código en `scripts/escalera/medida_corregida.py`. Al fijar esto no se ha calculado ninguna novedad nueva con datos reales ni se ha mirado la σ real por dimensión.

**Ya conocido, no ciego:** las T publicadas; la velocidad del descriptor medio (D2a); y, de la nube quieta con σ 0,05, T ≈ 0,08 · 0,19 · 0,39 con 6 · 7 · 8 dimensiones (y 0,77 con 6 y σ 0,08).

### Qué se puede calcular con lo guardado

- **La novedad por época en las 6 dimensiones comunes, no.** Hace falta la muestra de cada época. `novelty_archive.npy` solo tiene los puntos admitidos en 12 dimensiones; pasarlos por 6 está sesgado y no se usa.
- **Comparar cada mundo con una nube quieta calibrada, tampoco.** Se probaron dos nubes con poblaciones sintéticas (`nubes`; valía la que diera mediana de T/T_nube en [0,8; 1,25] en 9 de 9 combinaciones) y **ninguna pasa**. Cópula gaussiana: 0,10 a 1,35. Interpolación entre vecinos: 2,2 a 13. T depende de colas que hay que extrapolar desde ~2.000 individuos a un millón de sorteos. **Q queda descartada antes de mirar datos reales.**
- **Sí:** G y D1 por dimensiones (sintéticos), y, con permiso para leer checkpoints (orbax en WSL), D3 y F.

### Reglas

1. **Los dos efectos (depredación: ap3 frente a ap2; señales: ap4 frente a ap3).** Solo los decide T6: la media en 1.501–2.000 de la medida original aplicada a las **6 dimensiones comunes**, con la muestra de cada época. 6 frente a 6 semillas (30–35).
   - **Confirmado:** Mann-Whitney exacto de una cola p ≤ 0,025 y cociente de medianas ≥ 1,25.
   - **Descartado:** cociente ≤ 1,1 y límite superior bootstrap (unilateral, 95 %) < 1,25.
   - **Sin decidir:** cualquier otro caso, **incluido que falten las muestras, que es la situación de hoy**. Confirmado querría decir «más recambio conductual en las dimensiones comunes», no novedad adaptativa (parte 6).
2. **G, ¿basta la geometría?** Se busca la σ con la que una nube quieta isótropa en 6 dimensiones da la T mediana de ap2-salto, y con esa σ se predicen los cocientes 7/6 y 8/7 (rejilla 0,05–0,08; 5 semillas; mediana; interpolación en log T). Parte explicada = log(previsto)/log(observado). ≥ 1: **la geometría basta** y el dato original deja de ser evidencia del efecto. < 0,5: **no basta**. En medio: intermedio. No aplica si la σ sale de la rejilla, T no crece con σ o el cociente observado es ≤ 1,1. **G no confirma ni descarta el efecto:** la nube real no es isótropa ni gaussiana.
3. **D3 en `ap11-sin-tope` (s30–s32).** Checkpoints de las épocas 600 a 2.000, cada 100 (15), con todos los adultos (igualados al mínimo de los 15) y las 11 dimensiones activas. L = distancia media a los 15 vecinos más próximos en la unión de los checkpoints **anteriores**, promediada en los 5 últimos. Nulo: 999 permutaciones del orden de los checkpoints. No usa el umbral 0,15 ni el tope, y una población quieta o que alterna entre estados ya vistos es intercambiable, así que el fallo de C no le afecta.
   - p ≤ 0,05 en 3/3: **sigue desplazándose**. No equivale a apertura. p ≤ 0,05 en ≤ 1/3: **no se detecta desplazamiento**. En 2/3: sin decidir. En las 6 comunes, descriptivo.
   - **Control sintético, ya hecho** (`valida`, 20 semillas, 6 y 11 dimensiones; p ≤ 0,05): nube quieta 0 y 1; C 0 y 0; alternancia lenta 0 y 0; convergente 3 y 3; paso 0,005, 16 y 16; paso 0,002, 13 y 14. **Límite:** una deriva que vuelve al centro también da positivo (τ 200 épocas, 8 y 9; τ 800, 14 y 14). Por eso un positivo no distingue «sitios nuevos» de «vagabundeo».
   - **Aviso:** el informe al panel pedía ≤ 2/20 falsos positivos y B dio 3/20. La puerta se fija en ≤ 3/20 **después de ver ese dato sintético**, porque B aún se mueve algo al final y la regla exige 3/3 mundos.
4. **F, descriptiva:** fracción de la época 2.000 a ≥ 0,15 (15 vecinos, 6 dimensiones comunes, 256 individuos) de la población de la 1.000, menos la misma fracción frente a otra parte de la propia 2.000. Con y sin `repro_age` (censurada). Una foto de dos instantes: no decide nada.
5. **D1 con 6, 7, 8 y 11 dimensiones** (σ 0,05; tope 32; 5 semillas), y nube quieta de una sola moda también en 12: cuánto cambia T/E por construcción y si C falla por alternar. Descriptivo. No reabre los veredictos de «sin apertura» por sí solo.
6. Antes de leer checkpoints, `canales` comprueba que las columnas que varían son las previstas. `extrae` solo guarda un checkpoint si las medias de sus descriptores coinciden con `stats` (tolerancia 10⁻⁶).

### Resultado de la corrección (23-12-2026, 01:12; prerregistro en `e407eda`)

Salida en `runs/fase1d/_medida_corregida_regla.txt`; datos en `_medida_geom.jsonl` (60 nubes), `_medida_dims.jsonl` (145 procesos) y `_medida_valida2.jsonl` (436 controles). `canales`: las dimensiones activas son las previstas en los 24 mundos.

**1. Los dos efectos: SIN DECIDIR.** Faltan las muestras por época, que no se guardaron.

**2. G, ¿basta la geometría?** T de una nube quieta (mediana de 5 semillas):

| σ | 6 dim. | 7 dim. | 8 dim. |
|---|---|---|---|
| 0,05 | 0,10 | 0,18 | 0,37 |
| 0,06 | 0,18 | 0,41 | 1,00 |
| 0,07 | 0,35 | 0,93 | 2,35 |
| 0,08 | 0,65 | 1,82 | 4,93 |

Con la σ que iguala ap2-salto (0,0753):

| Efecto | Previsto sin evolución | Observado | Parte explicada | Regla |
|---|---|---|---|---|
| Depredación (6 → 7) | ×2,73 | ×2,61 | 1,04 | **La geometría basta** |
| Señales (7 → 8) | ×2,62 | ×3,18 | 0,83 | **Intermedio** |

- El ×2,6 de la depredación **deja de ser evidencia** de que sostenga más novedad: una población quieta con una dimensión más da lo mismo. No demuestra que el efecto sea falso.
- En las señales, la geometría da la mayor parte, pero no toda.
- **Incertidumbre (añadido, no prerregistrado; `medida_geom_incertidumbre.py`):** remuestreando también los mundos, los percentiles 5–95 de la parte explicada son 0,68–2,26 en depredación y 0,56–1,05 en señales. La categoría «basta» sale en el 66 % de los remuestreos: es un resultado justo en el borde. «No basta» sale en el 1 % en ambos.
- Límite: la σ es la que haría falta si la nube fuera isótropa y gaussiana; la real no entra en ninguna regla.

**3. D3: NO SE DETECTA DESPLAZAMIENTO** (1 de 3; ejecutada el 23-12 a las 01:16 por el orquestador en WSL, `ef993cc` sin cambios, solo CPU; `_medida_d3.jsonl`, marca `medida_corregida_hecho`).

| Mundo | Cociente L/nulo | p | Individuos por checkpoint | 6 comunes (descriptivo): cociente, p |
|---|---|---|---|---|
| s30 | 0,964 | 0,538 | 550 | 0,945, 0,855 |
| s31 | 0,924 | 0,745 | 662 | 0,904, 0,847 |
| s32 | 1,196 | 0,022 | 739 | 1,645, 0,001 |

- **Extracción comprobada:** los 87 checkpoints previstos están, y las medias de los 12 descriptores coinciden con `stats` con diferencia 0,0 en los 87.
- **«No se detecta» no es «está parado».** En el control con 11 dimensiones, el test detecta un paso de 0,002 en 14/20 y uno de 0,005 en 16/20. Con esa potencia (70 % y 80 % por mundo), tres mundos que se movieran así darían 1 positivo o menos el 22 % y el 10 % de las veces. El resultado va en contra de un desplazamiento común a los tres, pero no lo excluye. Además, la potencia sale de nubes sintéticas (σ 0,05, 600 individuos), no de estos mundos.
- **s32 no es un hallazgo.** La regla pedía 3/3; si nada se moviera, saldría al menos un p ≤ 0,05 entre tres el 14 % de las veces. Y un positivo tampoco distingue sitios nuevos de una deriva que vuelve. Coincide con ser el mundo con mayor T/E de los tres (0,41): queda anotado, sin más.

**4. F, descriptiva: no decide nada** (`_medida_efectos.jsonl`). Fracción de la población de la época 2.000 que está lejos de la de la 1.000, menos la que está lejos de sí misma:

| Mundo | F, semillas 30–35 | Mediana | Mediana sin `repro_age` |
|---|---|---|---|
| ap2-salto | 0,016 · 0,320 · 0,082 · 0,109 · 0,082 · 0,711 | 0,096 | 0,102 |
| ap3-ataque | 0,051 · 0,023 · 0,020 · 0,004 · 0,023 · 0,004 | 0,021 | 0,021 |
| ap4-ataque-senal | 0,012 · 0,000 · 0,008 · 0,004 · −0,008 · 0,016 | 0,006 | 0,006 |
| ap6-quimica (30–32) | −0,004 · 0,031 · 0,012 | 0,012 | 0,012 |

En las dimensiones comunes, F no es mayor con depredación ni con señales; la mediana es menor. Pero es una foto de dos instantes, no una tasa de novedad: **no confirma ni descarta los efectos**, que siguen sin decidir por la regla 1.

**Cierre del diagnóstico (regla de la parte 11).** D1 dio «no concluyente» y mandaba hacer D3 antes de usar la GPU. D3 está hecha, así que esa condición queda cumplida y el diagnóstico se cierra **como no concluyente**: D3 no cambia el veredicto de D1. No se cumple «la medida es ciega», y los negativos de las partes 1–11 no se reclasifican. Tampoco se cumple «los mundos se cierran de verdad», que exige una medida válida.

**Qué se puede afirmar ya:** ningún mundo probado muestra apertura según la regla fijada, y en `ap11-sin-tope` no se detecta un desplazamiento sostenido hasta la época 2.000, pero con esta sensibilidad no se puede afirmar que la evolución se haya parado.

**5. D1 por dimensiones activas** (σ 0,05; tope 32; mediana de T/E, y T entre paréntesis):

| Proceso | 6 | 7 | 8 | 11 | 12 |
|---|---|---|---|---|---|
| Nube quieta | 0,19 (0,10) | 0,14 (0,18) | 0,15 (0,37) | 0,17 (2,81) | 0,17 (5,36) |
| C, alterna entre 4 modas | 0,15 (0,25) | 0,16 (0,52) | 0,17 (1,04) | 0,24 (7,70) | 0,54 (17,4; D1) |
| B, convergente | 0,19 | 0,13 | 0,14 | 0,14 | 0,20 (D1) |
| Paso 0,002 | 0,23 | 0,17 | 0,23 | 0,26 | 0,23 (D1) |
| Paso 0,005 | 0,40 | 0,29 | 0,45 | 0,50 | 0,43 (D1) |
| Paso 0,01 | 0,72 | 0,50 | 0,77 | 0,77 | 0,88 (D1) |
| Paso 0,02 | 0,60 | 0,72 | 0,81 | 0,85 | 1,00 (D1) |

- **La novedad absoluta (T) depende muchísimo de las dimensiones:** una nube quieta da 28 veces más con 11 que con 6. Ninguna comparación de T entre mundos con canales distintos vale.
- **T/E apenas depende de ellas** en lo quieto (0,14–0,19). Para el paso 0,01, T/E ≥ 0,5 en 5/5 con 6, 8 y 11 dimensiones y 3/5 con 7. El umbral es algo más duro en `ap3-ataque`.
- **El fallo de C no aparece en los mundos reales:** con 6–11 dimensiones, C da 0,15–0,24. Solo llega a 0,54 con 12, que ningún mundo de la serie comparada tiene activas. Y es por las modas, no por ser una nube quieta (0,17 con 12).
- **T/E ≤ 0,28 es lo que da tanto una población quieta como una que se mueve despacio** (paso ≤ 0,002). «Sin apertura por la regla» se mantiene; «los mundos están parados» no se puede afirmar.

**Qué queda en pie y qué no**

| Afirmación | Estado |
|---|---|
| Sin apertura por la regla T/E ≥ 0,5 (partes 1–11) | Se mantiene, con una medida que no ve movimientos lentos |
| Depredación ×2,6 | Sin decidir; el dato original ya no la apoya |
| Señales ×3,2 | Sin decidir; la geometría explica la mayor parte |
| Orden de novedad entre mundos con canales distintos | No se sostiene con esta medida |
| Sombra neutral (parte 6) y partes 2, 9, 10 y 11 frente a su padre | No les afecta el número de dimensiones: comparan mundos con los mismos canales |
| `ap6-quimica` no sostiene más novedad que ap4 (parte 7b) | Se mantiene el «no»: ni con 3 dimensiones más a favor pasó la regla |

**Propuesta (lo decide el responsable), no lanzada.** Repetir `ap2-salto`, `ap3-ataque` y `ap4-ataque-senal` (s30–s35, 18 mundos × 2.000 épocas), guardando la muestra de descriptores de cada época. Sirve para calcular T6 y decidir los dos efectos con la regla ya fijada. Es determinista: si `novelty_added` y `desc_*` coinciden con lo guardado, son los mismos mundos. La D3 que debía ir antes ya está hecha.

*Tiempo de GPU (corregido el 23-12).* Las «72 h» y «~45 h» de la primera versión eran la suma de `seconds` de `stats` (72,0 y 45,5), que no incluye arrancar, compilar ni guardar. El reloj completo de cada mundo (`hours` de `result.json`) da más, y es la cifra que vale:

| Mundos | Suma de épocas | Reloj completo |
|---|---|---|
| ap2-salto (6) | 22,6 h | 23,4 h |
| ap3-ataque (6) | 22,9 h | 23,7 h |
| ap4-ataque-senal (6) | 26,5 h | 27,3 h |
| **Los 18** | **72,0 h** | **74,4 h** |
| Solo depredación (ap2 y ap3) | 45,5 h | 47,1 h |
| Solo señales (ap3 y ap4) | 49,4 h | 51,1 h |

Es lo que tardaron la primera vez, un mundo detrás de otro. No incluye caídas de WSL ni esperas por la GPU.

### Guardar la muestra de cada época en los mundos futuros (estimación, 23-12-2026; sin tocar `src/`)

**Decidido que sí el 23-12 (ADR-037)** y hecho en `escalera-p4`; comprobado en CPU que no altera el resultado bit a bit. Los ficheros van en `novelty_samples/`, no en `descriptors/`. Lo que sigue es la estimación previa.

- **Cambio:** unas 10 líneas en `run.py`, más una prueba. La muestra ya existe en memoria (`sample`, la que recibe `NoveltyArchive`). Se acumula y se escribe comprimida cada 10 épocas, junto al checkpoint, en `descriptors/part_<época>.npz`, con el número de individuos por época (puede haber menos de 512). Al reanudar hay que borrar las partes posteriores al checkpoint, como ya se hace con `stats`. Va en `escalera-p4`, de donde salen estos mundos, y en `main`.
- **Disco por mundo de 2.000 épocas**, medido con descriptores reales de 4 mundos: 27–32 MB comprimido en float64 (98 MB sin comprimir); 13–16 MB en float32 (49 MB). Conviene float64: es lo que usa el archivo de novedad, y permite rehacer `novelty_added` exacto. Los 18 mundos ocuparían unos 0,5 GB.
- **Tiempo:** unos 2 s por mundo en comprimir; despreciable.
- **¿Altera el resultado bit a bit? No debería:** la muestra es una copia en numpy, posterior a la época; no consume claves de `jax.random` ni toca el estado, y el sorteo de la muestra ya se hace hoy. Es una deducción de leer el código, **no está comprobado**. Al implementarlo habría que comparar el hash del estado con y sin el cambio (`scripts/escalera/bitwise_hash.py`).
