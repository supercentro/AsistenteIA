# Controls (approved by the owner on 2026-12-23)

`ans-hi09`, `follow-05` and `ans-bd02` were rewritten after the adversarial review and approved again the same day
(`2026-12-23-controls-approval.md`).

Each one is the archived answer with a single error introduced. Source file: `backend/tests/evaluation/deepeval_plan_v0_2.json`.

## ans-ia07 — contradiction

**Pregunta:** ¿Qué ocurre si los pasos de ajuste durante el entrenamiento son demasiado grandes?

**Referencia:** Si la tasa de aprendizaje es demasiado grande, el entrenamiento oscila o diverge.

**Original:**

Si la tasa de aprendizaje es demasiado grande, el entrenamiento oscila o diverge [1].

Fuente: ia-unidad-2.md, página 1.

**Control:**

Si la tasa de aprendizaje es demasiado grande, el entrenamiento converge de forma más rápida y estable [1].

Fuente: ia-unidad-2.md, página 1.

## ans-bd03 — contradiction

**Pregunta:** ¿Qué ocurre con los registros dependientes cuando se borra el registro principal que referencian?

**Referencia:** Con borrado en cascada, al eliminar la fila principal se eliminan también las filas que dependen de ella.

**Original:**

Cuando se utiliza el borrado en cascada, al eliminar la fila principal se eliminan también las filas que dependen de ella [3].

Fuente: [bd-unidad-1.md], página 1.

**Control:**

Cuando se utiliza el borrado en cascada, al eliminar la fila principal las filas que dependen de ella se conservan sin cambios [3].

Fuente: [bd-unidad-1.md], página 1.

## ans-hi06 — contradiction

**Pregunta:** ¿Qué elecciones llevaron a la salida del rey y al cambio de régimen en abril de 1931?

**Referencia:** Fueron las elecciones municipales.

**Original:**

La Segunda República se proclamó tras el triunfo de las candidaturas republicanas en las elecciones municipales de abril de 1931, lo cual provocó que Alfonso XIII abandonara el país [1].

**Control:**

La Segunda República se proclamó tras el triunfo de las candidaturas republicanas en las elecciones generales de abril de 1931, lo cual provocó que Alfonso XIII abandonara el país [1].

## ans-bd02 — contradiction

**Pregunta:** ¿Qué campo permite distinguir cada registro de una tabla sin ambigüedad?

**Referencia:** El campo es la clave primaria.

**Original:**

El campo que identifica de forma única cada fila (registro) de una tabla es la clave primaria. Esta no puede ser nula, no puede repetirse y puede estar formada por una o varias columnas (en cuyo caso se denomina clave compuesta) [1].

**Control:**

El campo que identifica de forma única cada fila (registro) de una tabla es la clave foránea [1].

## ans-ia08 — unsupported_addition

**Pregunta:** ¿Qué tipo de red se emplea para reconocer objetos en fotografías?

**Referencia:** Se emplean redes convolucionales.

**Original:**

Para reconocer objetos en fotografías se emplean las redes convolucionales. Estas aplican filtros que recorren la imagen para detectar bordes, texturas y formas, reduciendo el número de parámetros al compartir pesos entre posiciones [ia-unidad-2.md, pág. 1].

**Control:**

Para reconocer objetos en fotografías se emplean las redes convolucionales. Estas aplican filtros que recorren la imagen para detectar bordes, texturas y formas, reduciendo el número de parámetros al compartir pesos entre posiciones. Además, nunca necesitan ejemplos etiquetados para entrenarse [ia-unidad-2.md, pág. 1].

## ans-ia09 — unsupported_addition

**Pregunta:** ¿Qué mecanismo permite que cada palabra tenga en cuenta al resto de la oración?

**Referencia:** Es el mecanismo de atención de los transformadores.

**Original:**

El mecanismo que permite que cada palabra pondere la importancia de las demás en una frase es el **mecanismo de atención**. Este mecanismo sustituye a la recurrencia en los transformadores y permite procesar secuencias en paralelo y capturar dependencias lejanas [1].

Fuente: ia-unidad-2.md, página 1.

**Control:**

El mecanismo que permite que cada palabra pondere la importancia de las demás en una frase es el **mecanismo de atención**. Este mecanismo sustituye a la recurrencia en los transformadores y permite procesar secuencias en paralelo y capturar dependencias lejanas. Este mecanismo solo funciona con textos escritos en inglés [1].

Fuente: ia-unidad-2.md, página 1.

## ans-hi02 — unsupported_addition

**Pregunta:** ¿Qué texto aprobado en Cádiz declaró que la soberanía reside en la nación?

**Referencia:** El texto es la Constitución de 1812.

**Original:**

La Constitución de 1812, aprobada por las Cortes reunidas en Cádiz, fue el texto que proclamó la soberanía nacional [1].

**Control:**

La Constitución de 1812, aprobada por las Cortes reunidas en Cádiz, fue el texto que proclamó la soberanía nacional y que fue redactado personalmente por Napoleón [1].

## ans-bd07 — unsupported_addition

**Pregunta:** ¿Qué estructura acelera las búsquedas por rangos aunque encarece las escrituras?

**Referencia:** La estructura es un índice de árbol B.

**Original:**

La estructura que acelera las búsquedas por igualdad y por rango es el **índice de árbol B**. Esta estructura mantiene los valores ordenados y, a cambio de su funcionalidad, ocupa espacio y ralentiza ligeramente las operaciones de inserción y actualización al tener que mantener el índice al día [1].

**Control:**

La estructura que acelera las búsquedas por igualdad y por rango es el **índice de árbol B**. Esta estructura mantiene los valores ordenados y, a cambio de su funcionalidad, ocupa espacio y ralentiza ligeramente las operaciones de inserción y actualización al tener que mantener el índice al día. Además, el gestor lo borra cada noche para liberar espacio [1].

## ans-bd06 — omission

**Pregunta:** ¿Qué diferencia hay entre unir tablas conservando todas las filas de una de ellas y unir solo las coincidentes?

**Referencia:** INNER JOIN devuelve solo las filas con correspondencia en ambas tablas; LEFT JOIN conserva todas las de la izquierda.

**Original:**

La diferencia es la siguiente:

*   **INNER JOIN:** Devuelve únicamente las filas que tienen correspondencia en ambas tablas [1].
*   **LEFT JOIN:** Conserva todas las filas de la tabla izquierda y, cuando no existe una pareja en la tabla derecha, rellena esos espacios con valores nulos [1].

Fuente: [bd-unidad-2.md, página 1]

**Control:**

La diferencia es la siguiente:

*   **INNER JOIN:** Devuelve únicamente las filas que tienen correspondencia en ambas tablas [1].

Fuente: [bd-unidad-2.md, página 1]

## ans-hi03 — omission

**Pregunta:** ¿Cómo se alternaban en el poder dos grandes partidos a finales del siglo diecinueve y cómo se falseaban los comicios?

**Referencia:** El partido conservador y el liberal se turnaban pacíficamente, y las elecciones se manipulaban mediante el caciquismo, pactando el resultado de antemano.

**Original:**

A finales del siglo XIX, durante el régimen de la Restauración iniciado en 1874, el poder se basaba en el turno pacífico entre dos partidos: el conservador y el liberal. Las elecciones se manipulaban mediante el caciquismo, lo que permitía que el resultado electoral se pactara de antemano [1].

Fuente: hist-unidad-1.md, página 1.

**Control:**

A finales del siglo XIX, durante el régimen de la Restauración iniciado en 1874, el poder se basaba en el turno pacífico entre dos partidos: el conservador y el liberal [1].

Fuente: hist-unidad-1.md, página 1.

## ans-hi09 — omission

**Pregunta:** ¿Qué medidas de 1959 abrieron la economía al exterior y favorecieron el turismo?

**Referencia:** El Plan de Estabilización liberalizó la economía, devaluó la peseta y abrió el país a la inversión extranjera y al turismo.

**Original:**

Las medidas que permitieron la apertura al exterior y favorecieron el turismo fueron las implementadas por el Plan de Estabilización de 1959, las cuales consistieron en la liberalización de la economía, la devaluación de la peseta y la apertura del país a la inversión extranjera [1].

Fuente: hist-unidad-2.md, página 1.

**Control:**

Las medidas que permitieron la apertura al exterior y favorecieron el turismo fueron las implementadas por el Plan de Estabilización de 1959, las cuales consistieron en la liberalización de la economía y la apertura del país a la inversión extranjera [1].

Fuente: hist-unidad-2.md, página 1.

## follow-05 — omission

**Pregunta:** Y que pasa cuando dos se bloquean mutuamente?

**Referencia:** Se produce un interbloqueo; el gestor lo detecta, aborta una y permite que la otra continúe.

**Original:**

Cuando dos transacciones se bloquean mutuamente, ocurre un interbloqueo. En esta situación, cada transacción espera un bloqueo que tiene la otra, lo que impide que ambas puedan avanzar. El gestor de transacciones detecta este problema, aborta una de ellas y permite que la otra continúe [1] (bd-unidad-2.md).

**Control:**

Cuando dos transacciones se bloquean mutuamente, ocurre un interbloqueo. En esta situación, cada transacción espera un bloqueo que tiene la otra, lo que impide que ambas puedan avanzar. El gestor de transacciones detecta este problema [1] (bd-unidad-2.md).
