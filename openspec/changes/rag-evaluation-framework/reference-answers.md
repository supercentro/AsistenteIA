# Reference answers for golden set v0.2-draft (version v0.2-refs-3: 32 of 32 approved)

Written by the assistant only from the fictitious corpus; no model call was made. They are Spanish because they are evaluation data of a Spanish product. Mark each row `OK`, correct its text, or `NO`.

| Case | Question (short) | Reference answer | Source | Validation |
|---|---|---|---|---|
| ans-ia01 | Aprender con la respuesta indicada | Con el aprendizaje supervisado: el algoritmo recibe ejemplos etiquetados y ajusta sus parámetros para predecir la etiqueta de datos nuevos. | ia-unidad-1 | OK (owner, 2026-12-22) |
| ans-ia02 | Grupos naturales sin clasificar | La técnica es el agrupamiento o clustering. | ia-unidad-1 | OK (owner, 2026-12-22) |
| ans-ia03 | Funciona con datos de práctica y falla con nuevos | Por sobreajuste: el modelo memoriza el ruido del conjunto de entrenamiento y deja de generalizar. | ia-unidad-1 | OK (owner, 2026-12-22) |
| ans-ia04 | Estimar rendimiento con varios bloques | Con validación cruzada: se dividen los datos en k partes, en cada ronda se entrena con k-1 y se evalúa con la restante, y se promedian los resultados. | ia-unidad-1 | OK (owner, 2026-12-22) |
| ans-ia06 | Correcciones de cada capa | Con la retropropagación, que calcula los gradientes capa por capa aplicando la regla de la cadena desde la salida hacia la entrada. | ia-unidad-2 | OK (owner, 2026-12-22) |
| ans-ia07 | Pasos de ajuste demasiado grandes | Si la tasa de aprendizaje es demasiado grande, el entrenamiento oscila o diverge. | ia-unidad-2 | OK (owner, 2026-12-22) |
| ans-ia08 | Red para reconocer objetos en fotos | Se emplean redes convolucionales. | ia-unidad-2 | OK (owner, 2026-12-22) |
| ans-ia09 | Cada palabra considera el resto | Es el mecanismo de atención de los transformadores. | ia-unidad-2 | OK (owner, 2026-12-22) |
| ans-bd02 | Distinguir cada registro | El campo es la clave primaria. | bd-unidad-1 | OK (owner, 2026-12-22) |
| ans-bd03 | Borrar el registro principal | Con borrado en cascada, al eliminar la fila principal se eliminan también las filas que dependen de ella. | bd-unidad-1 | OK (owner, 2026-12-22) |
| ans-bd04 | Formas cada vez más estrictas | Se evita con la normalización. | bd-unidad-1 | OK (owner, 2026-12-22) |
| ans-bd06 | Conservar todas las filas o solo coincidentes | INNER JOIN devuelve solo las filas con correspondencia en ambas tablas; LEFT JOIN conserva todas las de la izquierda. | bd-unidad-2 | OK (owner, 2026-12-22) |
| ans-bd07 | Acelera rangos, encarece escrituras | La estructura es un índice de árbol B. | bd-unidad-2 | OK (owner, 2026-12-22) |
| ans-bd08 | Completa o nada | Lo garantiza la atomicidad de las transacciones. | bd-unidad-2 | OK (owner, 2026-12-22) |
| ans-bd10 | Dos procesos esperándose | Es un interbloqueo: ninguna transacción puede avanzar; el gestor lo detecta, aborta una y la otra continúa. | bd-unidad-2 | OK (owner, 2026-12-22) |
| ans-bd12 | Consistente y siempre disponible | Por el teorema CAP: no se pueden garantizar a la vez consistencia, disponibilidad y tolerancia a particiones; ante una partición hay que responder con datos quizá antiguos o rechazar la petición. | bd-unidad-3 | OK (owner, 2026-12-22) |
| ans-hi01 | Comienzo del levantamiento de 1808 | Empezó con el levantamiento del pueblo de Madrid contra las tropas francesas de Napoleón. | hist-unidad-1 | OK (owner, 2026-12-22) |
| ans-hi02 | Texto de Cádiz | El texto es la Constitución de 1812. | hist-unidad-1 | OK (owner, 2026-12-22) |
| ans-hi03 | Turno de partidos y comicios | El partido conservador y el liberal se turnaban pacíficamente, y las elecciones se manipulaban mediante el caciquismo, pactando el resultado de antemano. | hist-unidad-1 | OK (owner, 2026-12-22) |
| ans-hi04 | Pérdidas de fin de siglo | Se perdieron Cuba, Puerto Rico y Filipinas; la derrota causó una crisis moral y dio origen a la generación de escritores que reflexionaron sobre el problema de España. | hist-unidad-1 | OK (owner, 2026-12-22) |
| ans-hi05 | Gobierno con apoyo del rey | Gobernó el general Miguel Primo de Rivera. | hist-unidad-1 | OK (owner, 2026-12-22) |
| ans-hi06 | Elecciones de abril de 1931 | Fueron las elecciones municipales. | hist-unidad-2 | OK (owner, 2026-12-22) |
| ans-hi08 | Economía de la posguerra | Una política de autarquía, con control estatal de la economía y racionamiento de alimentos, marcada por la escasez, el hambre y el estraperlo. | hist-unidad-2 | OK (owner, 2026-12-22) |
| ans-hi09 | Medidas de 1959 | El Plan de Estabilización liberalizó la economía, devaluó la peseta y abrió el país a la inversión extranjera y al turismo. | hist-unidad-2 | OK (owner, 2026-12-22) |
| follow-01 | El que no usa etiquetas | El aprendizaje no supervisado trabaja con datos sin etiquetar y busca estructura oculta en ellos. | ia-unidad-1 | OK (owner, 2026-12-22) |
| follow-02 | Cómo se ajustan los pesos | Con el descenso de gradiente, que actualiza los pesos en dirección contraria al gradiente de la función de pérdida. | ia-unidad-2 | OK (owner, 2026-12-22) |
| follow-03 | Responder con documentos propios | Con generación aumentada por recuperación (RAG): se buscan primero fragmentos relevantes en una base de conocimiento y se incluyen en el contexto del modelo. | ia-unidad-3 | OK (owner, 2026-12-22) |
| follow-04 | Relacionar tablas | Con una clave foránea: una columna que referencia la clave primaria de otra tabla. | bd-unidad-1 | OK (owner, 2026-12-22) |
| follow-05 | Dos transacciones bloqueadas | Se produce un interbloqueo; el gestor lo detecta, aborta una y permite que la otra continúe. | bd-unidad-2 | OK (owner, 2026-12-22) |
| follow-06 | Dividir una tabla enorme | Con el particionado: la tabla se divide en trozos más pequeños según un criterio, por ejemplo la fecha. | bd-unidad-4 | OK (owner, 2026-12-22) |
| follow-07 | Política económica posterior | Después de la Guerra Civil, el franquismo aplicó en sus primeros años la autarquía, con control estatal y racionamiento. | hist-unidad-2 | OK (owner, 2026-12-22) |
| follow-08 | La Constitución de 1978 | Fue ratificada en referéndum y establece una monarquía parlamentaria, un Estado social y democrático de derecho y las comunidades autónomas; reconoce derechos fundamentales y la separación de poderes. | hist-unidad-3 | OK (owner, 2026-12-22) |

Note on `follow-07`: "después" is read as "after the Civil War"; the 1959 Stabilisation Plan is not expected, because the case accepts only the autarky passage.

## Standalone versions of the follow-up questions (added 2026-12-22, approved)

A follow-up such as "Y la de 1978?" cannot be understood alone. Answer relevancy compares the answer
with the question only, so it uses these versions. One validation covers the row of the case above and
its standalone question.

| Case | Original follow-up | Previous question | Standalone version |
|---|---|---|---|
| follow-01 | Y el que no usa etiquetas, como funciona? | Que es el aprendizaje supervisado? | ¿Cómo funciona el aprendizaje que no usa ejemplos etiquetados? |
| follow-02 | Y como se ajustan esos pesos al entrenar? | Que es una neurona artificial? | ¿Cómo se ajustan los pesos de una neurona artificial durante el entrenamiento? |
| follow-03 | Y como se usa eso para responder con documentos propios? | Que es un embedding? | ¿Cómo se usan los embeddings para responder con documentos propios? |
| follow-04 | Y como se relaciona una tabla con otra? | Que es una clave primaria? | ¿Cómo se relaciona una tabla con otra en una base de datos relacional? |
| follow-05 | Y que pasa cuando dos se bloquean mutuamente? | Que son las transacciones? | ¿Qué pasa cuando dos transacciones se bloquean mutuamente? |
| follow-06 | Y si la tabla es enorme, como se divide? | Para que sirve un indice? | Si una tabla de una base de datos es enorme, ¿cómo se divide? |
| follow-07 | Y que politica economica aplico el regimen despues? | Cuando empezo la Guerra Civil? | ¿Qué política económica aplicó el régimen de Franco después de la Guerra Civil? |
| follow-08 | Y la de 1978? | Que fue la Constitucion de 1812? | ¿Qué fue la Constitución de 1978? |

Owner approval of 2026-12-22: first the references of the 10 spike cases and the standalone questions of
`follow-05`, `follow-07` and `follow-08`; after the revision below, the other 26 references and standalone
questions as presented, including the cut of `ans-bd04`. `follow-03` is treated as a case that the material
covers only partly: its reference claims only what the corpus says, it is scored and averaged like the
others, and every report names it (`material_note`).

## Revision of 2026-12-22 (assistant, no model call)

The metric is now **reference answer coverage**, so every claim of a reference is expected in the answer. Facts
the question does not ask for were cut and short references rewritten as sentences. Each was compared with the
corpus passage of its case. The changed rows went back to pending, the four approved ones included
(`ans-bd03`, `ans-bd04`, `ans-hi03`, `ans-hi04`), and the owner approved them again the same day.

- Judgement calls, confirmed with the approval: `ans-bd04` no longer defines the three normal forms; `ans-hi01` no longer says
  "mayo"; `ans-bd08` no longer says "ACID" or "todas o ninguna"; `ans-hi02` no longer names the Cortes of Cádiz.
- `follow-03`: the standalone question keeps "embeddings", which is what "eso" refers to, so it is unchanged
  (the alternative suggested earlier would have changed the intent). Its reference answers with RAG, the passage
  of the case. The corpus does not say that RAG searches by embeddings, so the reference does not claim it.
- `follow-06`: the standalone question now says it is about a database.
- Many references now hold one claim, so their coverage can only be 0 or 1.

