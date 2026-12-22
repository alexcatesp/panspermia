# Panel 12: corregir la medida de apertura (informe, 23-12-2026)

**Encargo del responsable (23-12):** arreglar la medida, sin mundos nuevos y con la regla fijada antes de mirar los datos.

## Qué pasa

- `novelty_added` cuenta puntos cuya distancia media a 15 vecinos es ≥ 0,15, en 12 dimensiones. Un canal apagado deja su dimensión constante. `ap2-salto` tiene 6 dimensiones activas, `ap3-ataque` 7, `ap4-ataque-senal` 8, y `ap6-quimica` y `ap11-sin-tope` 11.
- Una nube quieta, sin ninguna evolución, da más novedad tardía cuantas más dimensiones activas tiene (σ 0,05: T 0,08 · 0,19 · 0,39 con 6 · 7 · 8). Los efectos dados por firmes son del mismo orden: depredación ×2,6 (6 → 7) y señales ×3,2 (7 → 8).
- D1 está cerrado: «NO CONCLUYENTE: toca D3». A1 cumple 10/10; B queda bajo 0,2 en 4/10; C (alternar entre 4 modas) da T/E ≥ 0,5 en 10/10. Con C no se sabe si falla por alternar o solo por ser una nube quieta en 12 dimensiones: falta el control de una sola moda.
- La sensibilidad es baja: v* = 0,01 por época (s tardía 0,096). Muchos mundos se mueven más despacio (`ap3`, 0,016–0,057).

## Qué datos hay

- `stats/summary.json`: medias por época de los 12 descriptores y `novelty_added`. Sin varianzas.
- `novelty_archive.npy`: solo los puntos admitidos en 12 dimensiones. Pasarlos por 6 da un resultado sesgado: faltan los rechazados. No se usa.
- Checkpoints: épocas 1.000 y 2.000 en ap2, ap3, ap4 y ap6; cada 100 en `ap11-sin-tope`. Tienen los descriptores de todos los vivos, pero leerlos exige orbax/JAX en WSL, **sin permiso en esta sesión**.
- La novedad por época en las 6 dimensiones comunes **no se puede recalcular** con lo guardado: haría falta la muestra de cada época.

## Propuesta (`scripts/escalera/medida_corregida.py`)

1. **Q, nube calibrada (primaria de los efectos).** Por mundo: nube quieta con las marginales empíricas y las correlaciones de rango de sus checkpoints 1.000 y 2.000 (cópula gaussiana, solo dimensiones activas), pasada 2.000 épocas por la medida original. log Q = log[(T + 0,05)/(T_nube + 0,05)].
2. **F, 6 dimensiones comunes (guarda).** Fracción de la población de la época 2.000 a ≥ 0,15 (15 vecinos, 6 dimensiones) de la de la 1.000, menos la misma fracción frente a otra mitad de la propia época 2.000. Es una foto de dos instantes, no una tasa.
3. **Regla por efecto (6 frente a 6 semillas):** confirmado si Mann-Whitney exacto de una cola p ≤ 0,025, cociente de medianas de Q ≥ 1,25 y F no menor que en el control. Descartado si el cociente ≤ 1,1. Si no, sin decidir. Sin descriptores: sin decidir.
4. **G, geometría sola (se puede hacer ya).** σ común tal que la nube quieta en 6 dimensiones dé la T de ap2-salto; con esa σ se predicen los cocientes 7/6 y 8/7. Si explican todo el efecto en escala logarítmica, «la geometría basta» y el dato original deja de ser evidencia; < 0,5, «no basta»; en medio, intermedio. No confirma ni descarta el efecto: la nube isótropa gaussiana no es la real.
5. **D3, test de orden en ap11-sin-tope.** 20 checkpoints, todos los adultos (igualados al mínimo). L = distancia media a los 15 vecinos de la unión de los checkpoints anteriores, en los 5 últimos. Nulo: permutar el orden de los checkpoints (999). Una nube quieta o una alternancia entre estados ya vistos son intercambiables en el tiempo, sean cuales sean las dimensiones o la σ, así que el fallo de C no le afecta. Regla: p ≤ 0,05 en 3/3, «sigue llegando a sitios nuevos»; en ≤ 1/3, «no se detecta»; 2/3, sin decidir. Solo vale si la validación sintética da ≤ 2/20 falsos positivos en nube quieta, C, alternancia lenta y B, y ≥ 16/20 aciertos con paso 0,005.
6. **D1 con 6, 7, 8 y 11 dimensiones** (5 semillas), más la nube quieta en 12: sensibilidad del umbral T/E ≥ 0,5.

**Ya conocido y por tanto no ciego:** la velocidad tardía del descriptor medio (D2a) es menor en ap3 (0,016–0,057) que en ap2 (0,045–0,36). Se cita como descriptivo y no entra en ninguna regla.

## Qué se pide al panel

Voto: aprobar, aprobar con cambios (cuáles, con números) o rechazar. Buscar sobre todo errores que harían confirmar o descartar en falso.
