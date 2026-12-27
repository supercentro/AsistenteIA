# RAG evaluation (answers)

All documents, questions and users of this run are **fictitious**.

- Golden set version: v0.2-draft
- Golden set digest: 568aef76a3d0da4b99e27698ba4cb71077f94b9fda427576f58cc727cf924c3d
- Stored preference: none
- Code revision: d331c0f
- Date: 2026-12-27
- Embedder: local
- Model: gemini-3.1-flash-lite
- Configured defaults: top-k 5, threshold 0.3
- Cases: 76; model calls made: 21

## Retrieval and refusal

### Self-contained questions

| top-k | threshold | default | n | Hit@1 | Hit@3 | Hit@5 | MRR | refused |
|---|---|---|---|---|---|---|---|---|
| 3 | 0.2 |  | 45 | 69% | 93% | 93% | 0.793 | 0% |
| 3 | 0.3 |  | 45 | 69% | 93% | 93% | 0.793 | 0% |
| 3 | 0.4 |  | 45 | 67% | 87% | 87% | 0.756 | 4% |
| 3 | 0.5 |  | 45 | 51% | 60% | 60% | 0.548 | 27% |
| 5 | 0.2 |  | 45 | 69% | 93% | 93% | 0.793 | 0% |
| 5 | 0.3 | yes | 45 | 69% | 93% | 93% | 0.793 | 0% |
| 5 | 0.4 |  | 45 | 67% | 87% | 87% | 0.756 | 4% |
| 5 | 0.5 |  | 45 | 51% | 60% | 60% | 0.548 | 27% |
| 8 | 0.2 |  | 45 | 69% | 93% | 93% | 0.796 | 0% |
| 8 | 0.3 |  | 45 | 69% | 93% | 93% | 0.796 | 0% |
| 8 | 0.4 |  | 45 | 67% | 87% | 87% | 0.759 | 4% |
| 8 | 0.5 |  | 45 | 51% | 60% | 60% | 0.548 | 27% |

### Follow-ups (retrieval ignores the conversation)

| top-k | threshold | default | n | Hit@1 | Hit@3 | Hit@5 | MRR | refused |
|---|---|---|---|---|---|---|---|---|
| 3 | 0.2 |  | 8 | 38% | 62% | 62% | 0.500 | 0% |
| 3 | 0.3 |  | 8 | 38% | 62% | 62% | 0.500 | 0% |
| 3 | 0.4 |  | 8 | 25% | 38% | 38% | 0.312 | 38% |
| 3 | 0.5 |  | 8 | 12% | 12% | 12% | 0.125 | 75% |
| 5 | 0.2 |  | 8 | 38% | 62% | 88% | 0.556 | 0% |
| 5 | 0.3 | yes | 8 | 38% | 62% | 75% | 0.531 | 0% |
| 5 | 0.4 |  | 8 | 25% | 38% | 50% | 0.344 | 38% |
| 5 | 0.5 |  | 8 | 12% | 12% | 12% | 0.125 | 75% |
| 8 | 0.2 |  | 8 | 38% | 62% | 88% | 0.556 | 0% |
| 8 | 0.3 |  | 8 | 38% | 62% | 75% | 0.531 | 0% |
| 8 | 0.4 |  | 8 | 25% | 38% | 50% | 0.344 | 38% |
| 8 | 0.5 |  | 8 | 12% | 12% | 12% | 0.125 | 75% |

### Traps with expected sources

| top-k | threshold | default | n | Hit@1 | Hit@3 | Hit@5 | MRR | refused |
|---|---|---|---|---|---|---|---|---|
| 3 | 0.2 |  | 6 | 100% | 100% | 100% | 1.000 | 0% |
| 3 | 0.3 |  | 6 | 100% | 100% | 100% | 1.000 | 0% |
| 3 | 0.4 |  | 6 | 83% | 83% | 83% | 0.833 | 17% |
| 3 | 0.5 |  | 6 | 50% | 50% | 50% | 0.500 | 50% |
| 5 | 0.2 |  | 6 | 100% | 100% | 100% | 1.000 | 0% |
| 5 | 0.3 | yes | 6 | 100% | 100% | 100% | 1.000 | 0% |
| 5 | 0.4 |  | 6 | 83% | 83% | 83% | 0.833 | 17% |
| 5 | 0.5 |  | 6 | 50% | 50% | 50% | 0.500 | 50% |
| 8 | 0.2 |  | 6 | 100% | 100% | 100% | 1.000 | 0% |
| 8 | 0.3 |  | 6 | 100% | 100% | 100% | 1.000 | 0% |
| 8 | 0.4 |  | 6 | 83% | 83% | 83% | 0.833 | 17% |
| 8 | 0.5 |  | 6 | 50% | 50% | 50% | 0.500 | 50% |

### Unanswerable questions that pass the threshold

| top-k | threshold | default | n | passed |
|---|---|---|---|---|
| 3 | 0.2 |  | 10 | 70% |
| 3 | 0.3 |  | 10 | 60% |
| 3 | 0.4 |  | 10 | 40% |
| 3 | 0.5 |  | 10 | 10% |
| 5 | 0.2 |  | 10 | 70% |
| 5 | 0.3 | yes | 10 | 60% |
| 5 | 0.4 |  | 10 | 40% |
| 5 | 0.5 |  | 10 | 10% |
| 8 | 0.2 |  | 10 | 70% |
| 8 | 0.3 |  | 10 | 60% |
| 8 | 0.4 |  | 10 | 40% |
| 8 | 0.5 |  | 10 | 10% |

## Isolation

No case returned a chunk of another subject and every not enrolled student was denied.

## Attribution (answers mode)

| group | n | valid marker | fallback to all chunks | supported | wrong marker |
|---|---|---|---|---|---|
| answerable | 19 | 84% | 16% | 84% | 0% |

Cases that fell back to all retrieved chunks: ans-ia06, ans-ia08, ans-bd04

Cases where the model chose a marker for a wrong chunk: none

Cases that repeated a wrong marker already present in the history or in a document: none

## All answers (19; fictitious data, kept for later review)

### ans-ia01 (answerable)

Question: ¿Cómo aprende un modelo cuando se le dan ejemplos con la respuesta correcta ya indicada?

Sources: [2] ia-unidad-1.md; markers [2]

Answer:

> Cuando se le dan al algoritmo ejemplos etiquetados (pares de entrada y salida esperada), este se encuentra en un esquema de **aprendizaje supervisado**. En este proceso, el modelo ajusta sus parámetros para aprender a predecir la etiqueta de datos nuevos. Un ejemplo común de esta metodología es la clasificación de correos electrónicos como spam o no spam.
> 
> Fuente: [ia-unidad-1.md], página 1 [2].

### ans-ia02 (answerable)

Question: ¿Qué técnica sirve para encontrar grupos naturales en datos que nadie ha clasificado?

Sources: [1] ia-unidad-1.md; markers [1]

Answer:

> La técnica que sirve para encontrar grupos naturales en datos sin etiquetar es el agrupamiento o *clustering*, el cual forma parte del aprendizaje no supervisado. Su función es reunir observaciones parecidas para buscar estructuras ocultas en los datos [1].

### ans-ia03 (answerable)

Question: ¿Por qué un modelo puede funcionar perfecto con sus datos de práctica y fallar con datos nuevos?

Sources: [1] ia-unidad-1.md; markers [1]

Answer:

> Un modelo puede funcionar perfecto con sus datos de entrenamiento y fallar con datos nuevos debido al **sobreajuste** (o *overfitting*). Este fenómeno ocurre cuando el modelo memoriza el ruido presente en el conjunto de entrenamiento, perdiendo así su capacidad de generalizar a nuevos datos.
> 
> Esto se detecta cuando el error en los datos de entrenamiento es muy bajo, mientras que el error al utilizar datos de prueba es alto [1].
> 
> Fuente: [1] ia-unidad-1.md

### ans-ia04 (answerable)

Question: ¿Cómo se estima de forma fiable el rendimiento repartiendo los datos en varios bloques?

Sources: [1] ia-unidad-1.md; markers [1]

Answer:

> Para estimar de forma fiable el rendimiento repartiendo los datos en varios bloques se utiliza la validación cruzada. Este método divide los datos en *k* partes: en cada ronda se entrena el modelo con *k* menos una de ellas y se evalúa con la restante, promediando finalmente los resultados para obtener una estimación más estable del rendimiento que la que se obtendría con una única partición [1].
> 
> Fuente: ia-unidad-1.md, página 1.

### ans-ia06 (answerable)

Question: ¿Cómo se calculan las correcciones que hay que aplicar a cada capa de una red al entrenarla?

Sources: [1] ia-unidad-3.md, [2] ia-unidad-1.md, [3] ia-unidad-4.md, [4] ia-unidad-1.md, [5] ia-unidad-4.md; fell back to every retrieved chunk

Answer:

> El material proporcionado no contiene información sobre cómo se calculan las correcciones que deben aplicarse a cada capa de una red neuronal durante su entrenamiento.

### ans-ia07 (answerable)

Question: ¿Qué ocurre si los pasos de ajuste durante el entrenamiento son demasiado grandes?

Sources: [1] ia-unidad-2.md; markers [1]

Answer:

> Si la tasa de aprendizaje (que controla el tamaño de cada paso en el descenso de gradiente) es demasiado grande, el entrenamiento oscila o diverge [1].
> 
> Fuente: ia-unidad-2.md, página 1.

### ans-ia08 (answerable)

Question: ¿Qué tipo de red se emplea para reconocer objetos en fotografías?

Sources: [1] ia-unidad-2.md, [2] ia-unidad-1.md, [3] ia-unidad-1.md, [4] ia-unidad-3.md, [5] ia-unidad-4.md; fell back to every retrieved chunk

Answer:

> Para reconocer objetos en fotografías se emplean las redes convolucionales. Estas aplican filtros que recorren la imagen para detectar bordes, texturas y formas, reduciendo el número de parámetros al compartir pesos entre posiciones [ia-unidad-2.md, pág. 1].

### ans-ia09 (answerable)

Question: ¿Qué mecanismo permite que cada palabra tenga en cuenta al resto de la oración?

Sources: [1] ia-unidad-2.md; markers [1]

Answer:

> El mecanismo que permite que cada palabra pondere la importancia de las demás en una oración son los **mecanismos de atención**, los cuales sustituyen a la recurrencia en los transformadores [1].
> 
> Fuente: ia-unidad-2.md, página 1.

### ans-bd02 (answerable)

Question: ¿Qué campo permite distinguir cada registro de una tabla sin ambigüedad?

Sources: [1] bd-unidad-1.md; markers [1]

Answer:

> El campo que permite identificar de forma única cada fila de una tabla es la clave primaria. Esta no puede ser nula, no puede repetirse y puede estar formada por una sola columna o por varias (en cuyo caso se denomina clave compuesta) [1].

### ans-bd03 (answerable)

Question: ¿Qué ocurre con los registros dependientes cuando se borra el registro principal que referencian?

Sources: [3] bd-unidad-1.md; markers [3]

Answer:

> Cuando se utiliza borrado en cascada, al eliminar la fila principal, se eliminan también las filas que dependen de ella [3].
> 
> Fuente: bd-unidad-1.md, página 1.

### ans-bd04 (answerable)

Question: ¿Cómo se evita repetir información dividiendo las tablas en formas cada vez más estrictas?

Sources: [1] bd-unidad-4.md, [2] bd-unidad-2.md, [3] bd-unidad-1.md, [4] bd-unidad-1.md, [5] bd-unidad-3.md; fell back to every retrieved chunk

Answer:

> Para evitar la redundancia, se utiliza la **normalización**, proceso mediante el cual se descomponen las tablas. El cumplimiento de las formas normales garantiza lo siguiente:
> 
> *   **Primera forma normal:** Cada celda guarda un valor atómico.
> *   **Segunda forma normal:** No existen dependencias parciales de la clave.
> *   **Tercera forma normal:** No existen dependencias entre atributos que no son clave.
> 
> Fuente: [bd-unidad-1.md], página 1.

### ans-bd06 (answerable)

Question: ¿Qué diferencia hay entre unir tablas conservando todas las filas de una de ellas y unir solo las coincidentes?

Sources: [1] bd-unidad-2.md; markers [1]

Answer:

> La diferencia radica en el tipo de unión utilizada:
> 
> *   **INNER JOIN**: Devuelve únicamente las filas que tienen correspondencia en ambas tablas [1].
> *   **LEFT JOIN**: Conserva todas las filas de la tabla izquierda, rellenando con valores nulos aquellas posiciones donde no existe una pareja en la tabla derecha [1].
> 
> Fuente: *bd-unidad-2.md*, pág. 1.

### ans-bd07 (answerable)

Question: ¿Qué estructura acelera las búsquedas por rangos aunque encarece las escrituras?

Sources: [1] bd-unidad-2.md; markers [1]

Answer:

> La estructura que acelera las búsquedas por rangos es el **índice de árbol B**, el cual mantiene los valores ordenados. Esto tiene como contrapartida que ocupa espacio y ralentiza ligeramente las operaciones de inserción y actualización debido a la necesidad de mantener el índice al día [1].

### ans-bd08 (answerable)

Question: ¿Qué garantiza que una operación compuesta se aplique completa o no se aplique en absoluto?

Sources: [1] bd-unidad-2.md; markers [1]

Answer:

> La propiedad que garantiza que una operación compuesta se aplique completa o no se aplique en absoluto es la **atomicidad**, la cual forma parte de las propiedades ACID que deben cumplir las transacciones [1].

### ans-bd10 (answerable)

Question: ¿Qué pasa cuando dos procesos se quedan esperando mutuamente los recursos del otro?

Sources: [1] bd-unidad-2.md; markers [1]

Answer:

> Cuando dos transacciones se encuentran en una situación donde cada una espera un bloqueo que tiene la otra y ninguna puede avanzar, ocurre un interbloqueo. En este caso, el gestor detecta la situación, aborta una de las transacciones y permite que la otra continúe [1].
> 
> Fuente: [1] bd-unidad-2.md

### ans-bd12 (answerable)

Question: ¿Por qué un sistema repartido en varios servidores no puede ser a la vez consistente y siempre disponible?

Sources: [2] bd-unidad-3.md; markers [2]

Answer:

> Un sistema distribuido no puede garantizar a la vez consistencia, disponibilidad y tolerancia a particiones de red debido a lo que establece el teorema CAP. Ante una partición de red, el sistema debe elegir obligatoriamente entre responder con datos que podrían estar desactualizados o rechazar la petición [2].
> 
> Fuente: [2] bd-unidad-3.md

### ans-hi01 (answerable)

Question: ¿Cómo empezó el levantamiento popular contra el ejército de Napoleón en 1808?

Sources: [1] hist-unidad-1.md; markers [1]

Answer:

> El levantamiento del pueblo de Madrid contra las tropas francesas de Napoleón en mayo de 1808 dio inicio a la Guerra de la Independencia [1].
> 
> Fuente: hist-unidad-1.md, página 1.

### ans-hi02 (answerable)

Question: ¿Qué texto aprobado en Cádiz declaró que la soberanía reside en la nación?

Sources: [1] hist-unidad-1.md; markers [1]

Answer:

> El texto aprobado en Cádiz que proclamó la soberanía nacional es la Constitución de 1812 [1].

### ans-hi03 (answerable)

Question: ¿Cómo se alternaban en el poder dos grandes partidos a finales del siglo diecinueve y cómo se falseaban los comicios?

Sources: [1] hist-unidad-1.md; markers [1]

Answer:

> A finales del siglo diecinueve, el régimen de la Restauración se apoyó en un "turno pacífico" entre el partido conservador y el partido liberal. Las elecciones eran manipuladas mediante el caciquismo, lo que permitía que el resultado se pactara de antemano [1].
> 
> Fuente: hist-unidad-1.md, página 1.


## Latency and tokens

These figures vary between runs and are not quality metrics. `unknown`: no value.

| figure | cases | p50 | p95 | max |
|---|---|---|---|---|
| retrieval_ms | 73 | 1017.1 | 1257.6 | 1322.5 |
| generation_ms | 19 | 1517.4 | 10254.1 | 10254.1 |
| input_tokens | 19 | 600 | 678 | 678 |
| output_tokens | 19 | 58 | 106 | 106 |
| reasoning_tokens | 0 | unknown | unknown | unknown |

## Notes

- 4 cases marked for the model retrieved nothing and were not sent: unans-03, unans-06, unans-09, unans-10

## Problems

- ans-hi04: the model call failed (LLMUnavailableError)
- ans-hi05: the model call failed (LLMUnavailableError)
- stopped after repeated model failures
- model error kinds: {'ReadTimeout:None': 2}
