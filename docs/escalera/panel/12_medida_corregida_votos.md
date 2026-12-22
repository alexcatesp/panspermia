# Panel 12: votos (23-12-2026, 00:16)

Unanimidad en la primera ronda: **aprobar con cambios**. Ningún experto abrió datos de `runs/`.

## Cambios pedidos y qué se hizo

| Cambio | Quién | Qué se hizo |
|---|---|---|
| El control de la nube es circular (la nube de prueba ya era una cópula gaussiana) | Método, ingeniería | Tres poblaciones de prueba: colas pesadas, 4 grupos y dependencia no monótona. Segunda nube candidata, por interpolación entre vecinos. Vale la que dé mediana de T/T_nube en [0,8; 1,25] en las 9 combinaciones |
| La permutación supone intercambiabilidad; una deriva estacionaria con memoria da falsos positivos | Los tres | Controles Ornstein-Uhlenbeck con τ 200, 400 y 800. Fallan (8–9 de 20 con τ 200): el positivo se llama «sigue desplazándose» y nunca apertura |
| Quitar el transitorio inicial de D3 | Método | Épocas 600–2.000 (15 checkpoints) |
| `regla` no aplicaba las puertas | Los tres | Ahora no da veredicto si falla la validación o faltan datos |
| «Descartado» era demasiado fácil | Método, ingeniería | Además, límite superior bootstrap al 95 % < 1,25 |
| La guarda F ≥ 0 veta por azar | Los tres | Solo veta si ΔF < −0,02. m fijo en 256 |
| La nube de la época 1.000 cae fuera de la ventana | Ingeniería, biología | Confirmar exige aguantar también con la nube de la 2.000 sola, y con desplazamientos de 0,02, 0,05 y 0,10 |
| La nube absorbe la diversidad que la depredación mantenga de verdad | Biología | Se compara la nube en las 6 dimensiones comunes; si el cociente es > 1,25, el veredicto es «descartado como recambio, con más diversidad en pie» |
| `repro_age` está censurada | Biología | F se informa también sin ella (descriptivo). En Q no se puede quitar: la T observada es de 12 dimensiones |
| G sin sentido si el cociente es ≤ 1,1 o T(σ) no crece | Método, ingeniería | «No aplica» |
| Fallos de `extrae` y de muestra (escritura no atómica, muestra menor de 512, canales no previstos) | Ingeniería | Corregidos |

**No aceptado:** cambiar la permutación por el cociente entre el test hacia delante y hacia atrás en el tiempo (método). Un paseo al azar es reversible: el cociente valdría 1 también cuando la población se desplaza, y el test perdería la potencia.

**No hecho:** exigir cociente ≥ 1,05 en D3 (ingeniería). Con 11 dimensiones, un paso de 0,005 da una mediana de 1,03: se perdería casi toda la sensibilidad (4 de 20).

**Después de los votos:** ninguna de las dos nubes supera su control sintético (cópula 0,10–1,35; interpolación 2,2–13). Q queda descartada antes de tocar datos reales, y con ella los puntos de la tabla que solo afectaban a Q. La primaria de los efectos pasa a ser la que propuso ingeniería: la medida original en las 6 dimensiones comunes, con la muestra de cada época.

## Predicciones

- **Biología:** G intermedia (depredación 0,6–0,9; señales 0,4–0,6); Q sin decidir en depredación, sin decidir o confirmada por poco en señales; D3 positivo en 2–3 de 3.
- **Método:** G intermedia (0,9 y 0,6); depredación descartada o sin decidir; señales sin decidir; D3 positivo en 2–3 por autocorrelación.
- **Ingeniería:** sin predicción numérica. Propone la re-simulación mínima si no basta: los 18 mundos ap2, ap3 y ap4 (s30–s35) desde la época 1, volcando la muestra de cada época (~49 MB por mundo).
