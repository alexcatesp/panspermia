# Panel 11: votos de la primera ronda (09-12-2026, 23:40)

Los tres coinciden en el voto: **D1 primero** (control sintético con el código real de `NoveltyArchive`), **después D2 barata** (velocidad de cambio del descriptor medio, con los `desc_*` de `stats/`) y **D3 solo si hace falta**. Por el protocolo, queda decidido en la primera ronda. Las diferencias están en los detalles de la regla; Claude las combina en `apertura.md` (diagnóstico de la medida).

## Biología evolutiva y del aprendizaje
- **Voto:** D4 en orden D1 → D2a (velocidad de cambio de la distribución) → D3; MODES, opcional.
- **Razones:** Bedau-Packard exige una tasa sostenida frente a un nulo. Un archivo acumulado en un espacio acotado con umbral fijo satura como una curva de acumulación de especies, aunque el cambio siga a velocidad constante. El modelo sombra prueba que la medida ve deriva difusa, no innovación direccional bajo selección.
- **Predicción:** el paseo constante da T/E < 0,5 en parte de las configuraciones (~65 %); el cambio del descriptor decae en los mundos, pero con más cola que el nulo (cierre parcial).
- **Regla propuesta:** A (paseo constante) ≥ 0,5 en ≥ 4/5 y B y C < 0,3 → medida válida; A < 0,3 en ≥ 3/5 → la medida es el cuello. Con D2a: R < 0,3 en ≥ 2/3 semillas de ≥ 3 mundos → se cierran; R ≥ 0,5 en ≥ 2/3 de ≥ 2 mundos con T/E < 0,3 → medida sesgada.

## Método y estadística
- **Voto:** D4 con D1+ → D3 → D2, una sola medida alternativa fijada antes.
- **Razones:** sesgo por construcción en tres puntos: recubrimiento del espacio acotado con umbral fijo; tope de 32 que censura E (con E = 32 hace falta T ≥ 16); y la muestra actual dentro del conjunto de referencia del k-NN, que penaliza innovar en grupo (un clado nuevo de más de 15 individuos parecidos es vecino de sí mismo). Esta última sospecha es nueva.
- **D1+:** positivo fuerte (extensión creciente), positivo duro (paseo a velocidad constante dentro de la caja real), negativo estacionario y barrido de velocidad para obtener la sensibilidad v*. Reconstrucción cronológica del archivo real con la suma acumulada de `novelty_added`.
- **Predicción:** negativo ≤ 0,1; positivo fuerte ≥ 0,8; positivo duro 0,3–0,6 (sesgo a la baja en procesos acotados).
- **Regla propuesta:** validez si el positivo fuerte ≥ 0,5 y el negativo < 0,2 en ≥ 18/20; cuello si v* supera la velocidad real; cierre si el positivo duro pasa y los mundos dan < 0,3 en ≥ 10/11. Bonferroni si se prueban varias medidas.

## Ingeniería de vida artificial y cómputo
- **Voto:** D1, después D2 restringida a lo barato; D3 opcional, desde checkpoints.
- **Datos:** `NoveltyArchive` es numpy puro, con descriptores de 12 dimensiones. `stats/` trae `desc_*` (descriptor medio), `novelty_mean`, `novelty_added` y `archive_size` por época en todos los mundos. Las grabaciones de `ap11-sin-tope` no traen los acumuladores del descriptor; los checkpoints (cada 10 épocas en `ap11`) sí traen el estado completo.
- **Riesgo:** `_pairwise` con un archivo de 40.000 puntos son unos 2 GB por época; sin paginación puede tirar WSL. Hay que trocear o usar un árbol k-d, con un solo proceso y un pico de memoria limitado.
- **Predicción:** paseo constante 0,4–0,8 sin tope y menos con tope; convergente < 0,1; el descriptor medio sigue moviéndose en bastantes mundos.
- **Regla propuesta:** cuello si A < 0,5 con y sin tope, o solo con tope, y D2 ≥ 0,5 en algún mundo con `novelty_added` < 0,2; cierre si A ≥ 0,5 en 5/5, B < 0,2 y D2 coincide; si C (modas) ≥ 0,5, la medida confunde deriva con apertura.
