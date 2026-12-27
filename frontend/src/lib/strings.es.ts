/** Single location for all user-facing (Spanish) copy. Do not hardcode UI strings in JSX. */
const dateTime = (iso: string) =>
  new Date(iso).toLocaleString('es-AR', { dateStyle: 'short', timeStyle: 'medium' })

export const strings = {
  app: {
    name: 'AsistenteIA',
    tagline: 'Tu asistente académico basado en el material de cada asignatura.',
  },
  notFound: {
    title: 'Página no encontrada',
    backHome: 'Volver al inicio',
  },
  admin: {
    title: 'Administración',
    empty: 'Todavía no hay herramientas de administración disponibles.',
    toUsage: 'Ver el consumo del modelo',
    toQuality: 'Ver la calidad de IA',
  },
  quality: {
    title: 'Calidad de IA',
    subtitle: 'Resultados de las evaluaciones del asistente RAG.',
    badge: 'Datos sintéticos · Solo lectura',
    loading: 'Cargando las evaluaciones…',
    notEnabled: 'Los resultados de calidad no están activados en esta instalación.',
    noRuns: 'Todavía no hay ejecuciones de evaluación que mostrar.',
    unreadable: (count: number) =>
      count === 1
        ? 'Hay 1 resultado que no se pudo leer y no se muestra.'
        : `Hay ${count} resultados que no se pudieron leer y no se muestran.`,
    tabsLabel: 'Vistas de calidad',
    tabs: {
      summary: 'Resumen',
      runs: 'Ejecuciones',
      comparison: 'Comparativas',
      cases: 'Detalle por caso',
    },
    engines: { ragas: 'RAGAS', deepeval: 'DeepEval' },
    metrics: {
      'ragas.faithfulness': 'Fidelidad',
      'ragas.answer_relevancy': 'Relevancia',
      'ragas.reference_coverage': 'Cobertura de referencia',
      'deepeval.correctness': 'Corrección experimental',
    } as Record<string, string>,
    metricNotes: {
      'ragas.faithfulness': 'Respaldo en el contexto recuperado',
      'ragas.answer_relevancy': 'Indicador informativo',
      'ragas.reference_coverage': 'No es exactitud ni umbral de aprobación',
      'deepeval.correctness': 'No equivale a una tasa de aciertos',
    } as Record<string, string>,
    baseline: 'Línea base',
    goLimited: 'GO limitado',
    unavailable: 'No disponible',
    notScored: 'Sin puntuar',
    summary: {
      experimentalTitle: 'Evaluación experimental.',
      experimental:
        'No equivale a precisión general ni a validación humana. Las abstenciones se analizan por separado.',
      cases: 'Casos evaluados',
      casesNote: 'Conjunto de referencia',
      answered: 'Respuestas contestadas',
      answeredNote: 'Incluidas en las medias',
      abstentions: 'Abstenciones',
      abstentionShare: (share: string) => `${share} · Informadas aparte`,
      runs: 'Ejecuciones disponibles',
      onePerEngine: 'Una línea base por motor',
      baselines: (count: number) => (count === 1 ? '1 línea base' : `${count} líneas base`),
      varies: 'Varía',
      variesNote: 'Difiere según el motor',
      indicators: 'Indicadores por motor',
      scale: 'Medias de respuestas contestadas · Escala de 0 a 1',
      engineLine: (date: string, answered: number) =>
        `${date} (UTC) · ${answered} respuestas contestadas`,
      scored: (scored: number, total: number) => `${scored} de ${total} puntuadas`,
      controls: 'Controles negativos detectados',
      controlsNote: 'La puntuación bajó más de 0,15',
      agreement: (origin: 'ai_assisted' | 'human') =>
        origin === 'human' ? 'Acuerdo con etiquetas humanas' : 'Acuerdo con etiquetas de IA',
      includesAbstentions: 'Incluye abstenciones',
      excluded: 'Se excluyen las abstenciones de la puntuación.',
      aiLabels: 'Etiquetas de referencia asistidas por IA; no humanas.',
      comparisonTitle: 'Comparación y regresiones',
      noComparable:
        'Aún no hay ejecuciones compatibles para comparar. Solo se comparan ejecuciones del mismo motor.',
      comparable: 'Hay más de una ejecución de un mismo motor. Revísalas en Comparativas.',
      consumption: 'Consumo de evaluación',
      consumptionNote: 'Solicitudes al juez, no al generador',
      footer:
        'Datos de las evaluaciones archivadas de KAN-5 y KAN-6. Esta pantalla no realiza llamadas al modelo.',
      sameModel: 'El juez es el mismo modelo que generó las respuestas.',
    },
    columns: {
      engine: 'Motor',
      date: 'Fecha (UTC)',
      requests: 'Solicitudes',
      inputTokens: 'Tokens entrada',
      outputTokens: 'Tokens salida',
      retries: 'Reintentos',
      latency: 'Latencia de generación',
    },
    assessment: {
      title: 'Evaluación frente a la referencia',
      note: 'Cada ejecución se compara con la referencia de su serie. Es informativa y no bloquea nada.',
      status: {
        reference: 'Referencia',
        no_reference: 'Sin referencia',
        not_comparable: 'No comparable',
        regression: 'Regresión',
        incomplete: 'Ejecución incompleta',
        uncalibrated: 'Umbrales sin calibrar',
        review: 'Para revisar',
        ok: 'Sin regresión detectada',
      },
      chart: { regression: 'Regresión', incomplete: 'Incompleta' },
      latest: (date: string) => `Ejecución del ${date}`,
      lostAnswers: 'Respuestas perdidas',
      gainedAnswers: 'Respuestas nuevas',
      missingCases: 'Casos ausentes',
      lostScores: 'Puntuaciones ausentes',
      referenceMissing: 'Casos que faltan en la referencia',
      referenceUnscored: 'Respuestas sin puntuar en la referencia',
      drops: 'Casos con caída',
      why: {
        abstained: 'se abstuvo',
        partial_refusal: 'negativa parcial',
        unrecorded: 'sin motivo registrado',
        retrieved_nothing: 'no recuperó material',
        answer_call_failed: 'falló la llamada',
        not_reproduced: 'no se pudo reproducir',
        not_run: 'no se ejecutó',
      },
      incompatible: 'Difiere en',
      paired: (cases: number) => `sobre ${cases} casos puntuados en ambas`,
      column: 'Estado',
      answered: 'Contestadas',
      missing: 'Ausentes',
    },
    runs: {
      table: 'Ejecuciones de evaluación',
      version: 'Versión',
      judge: 'Modelo juez',
      revision: 'Revisión',
      answered: 'Contestadas',
      abstentions: 'Abstenciones',
      unscored: 'Sin puntuar',
      history: (metric: string) => `Histórico: ${metric}`,
      mean: 'Media',
      coverage: 'Puntuadas',
      series: 'Serie',
      seriesOf: (at: number, total: number) => `${at} de ${total}`,
      seriesHistory: (metric: string, at: number, total: number) =>
        `Histórico: ${metric} · serie ${at} de ${total}`,
      seriesNote:
        'Las ejecuciones de un motor que no son comparables se muestran en series separadas. Comparativas indica en qué difieren.',
    },
    compare: {
      baseline: 'Ejecución base',
      run: 'Ejecución comparada',
      option: (engine: string, date: string, id: string) => `${engine} · ${date} · ${id}`,
      same: 'Elige dos ejecuciones distintas.',
      incompatible: 'Estas ejecuciones no son comparables. Difieren en:',
      fields: {
        engine: 'Motor',
        engine_version: 'Versión del motor',
        judge_model: 'Modelo juez',
        golden_set_digest: 'Conjunto de referencia',
        reference_digest: 'Respuestas de referencia',
        metric_settings: 'Configuración de las métricas',
        endpoint: 'Tipo de proveedor',
      } as Record<string, string>,
      means: 'Medias por métrica',
      metric: 'Métrica',
      before: 'Base',
      after: 'Comparada',
      difference: 'Diferencia',
      noise: 'Ruido declarado',
      coverageBefore: 'Puntuadas (base)',
      coverageAfter: 'Puntuadas (comparada)',
      coverage: (scored: number, total: number) => `${scored} de ${total}`,
      otherCases: (metrics: readonly string[]) =>
        `Las medias de ${metrics.join(', ')} no se calculan sobre los mismos casos: su diferencia no es directa.`,
      review: 'Casos para revisar',
      case: 'Caso',
      nothing: 'Ningún caso cambia más que el ruido declarado.',
    },
    cases: {
      run: 'Ejecución',
      filter: 'Mostrar',
      filters: {
        all: 'Todos los casos',
        abstention: 'Abstenciones',
        errors: 'Con error',
        unscored: 'Sin puntuar',
      },
      count: (shown: number, total: number) => `${shown} de ${total} casos`,
      table: 'Casos de la ejecución',
      case: 'Caso',
      kind: 'Tipo',
      kinds: { answerable: 'Directa', follow_up: 'Seguimiento' } as Record<string, string>,
      errorTypes: 'Tipos de error',
      abstention: 'Abstención',
      partialRefusal: 'Negativa parcial',
      answered: 'Contestada',
      answer: 'Respuesta',
      none: 'Ninguno',
      notClassified: 'Sin clasificar',
      notPerformed: 'No se clasifica',
      withheld: 'No se muestra (abstención)',
      errors: {
        wrong_abstention: 'Abstención con respuesta de referencia existente',
        contradiction: 'Contradicción',
        unsupported_addition: 'Añadido sin respaldo',
        omission: 'Omisión',
      } as Record<string, string>,
      empty: 'Ningún caso cumple el filtro.',
      classificationNote:
        'Solo se clasifican los errores de las respuestas de DeepEval con menos de 0,8. RAGAS no clasifica errores.',
    },
  },
  usage: {
    title: 'Consumo del modelo',
    loading: 'Cargando el consumo…',
    estimate:
      'Cifras agregadas por día (UTC) y modelo. Los costes son estimaciones según los precios configurados, no una factura.',
    unknown: 'Desconocido',
    from: 'Desde',
    to: 'Hasta',
    model: 'Modelo',
    allModels: 'Todos los modelos',
    apply: 'Aplicar filtros',
    reset: 'Quitar filtros',
    reversed: 'La fecha inicial no puede ser posterior a la final.',
    invalidFilter:
      'El filtro no es válido: las fechas deben estar dentro del periodo que se conserva y no ser futuras.',
    notRecording:
      'La medición está desactivada: las llamadas actuales no se registran y no están en estas cifras.',
    callsWithoutTokens: 'Sin tokens',
    notEnabled: 'El panel de consumo no está activado en el servidor.',
    period: (first: string, last: string) => `Periodo mostrado: ${first} a ${last}.`,
    noData: 'No hay registros de consumo en el periodo elegido.',
    indicators: 'Indicadores del periodo',
    calls: 'Llamadas al modelo',
    failures: 'Fallos',
    retries: 'Reintentos',
    inputTokens: 'Tokens de entrada',
    outputTokens: 'Tokens de salida',
    cost: 'Coste estimado',
    latencyAvg: 'Latencia media',
    latencyMax: 'Latencia máxima',
    withoutAttempts: (n: number) => `Llamadas sin número de intentos: ${n}.`,
    withoutTokens: (n: number) => `Llamadas sin cifras de tokens: ${n}.`,
    withoutCost: (n: number) => `Llamadas que el coste estimado no incluye: ${n}.`,
    fakeCalls: (n: number) => `Llamadas del modelo simulado (aparte y sin precio): ${n}.`,
    callsWithoutCost: 'Sin coste',
    day: 'Día',
    outcome: 'Tipo de error',
    byDayCalls: 'Llamadas y fallos por día',
    byDayTokens: 'Tokens por día',
    byDayCost: 'Coste estimado por día',
    byDayLatency: 'Latencia por día',
    byOutcome: 'Errores por tipo',
    outcomes: {
      blocked: 'Respuesta bloqueada',
      empty: 'Respuesta vacía',
      timeout: 'Tiempo agotado',
      provider_error: 'Error del proveedor',
    },
    detail: 'Detalle por día y modelo',
    backend: 'Origen',
    backends: { gemini: 'Proveedor', fake: 'Simulado' },
    budget: {
      heading: 'Estado del presupuesto',
      note: 'No depende de los filtros. Superar un límite no bloquea el chat.',
      requests: (n: number) => `Solicitudes al proveedor hoy (UTC): al menos ${n}.`,
      requestsLimit: (n: number) => `Límite diario: ${n} solicitudes.`,
      monthCost: (value: string) => `Coste estimado del mes: ${value}.`,
      costLimit: (value: string) => `Límite mensual: ${value}.`,
      states: {
        within: 'Dentro del límite',
        passed: 'Límite superado',
        not_configured: 'Sin límite configurado',
        cannot_be_checked: 'No se puede comprobar',
      },
    },
  },
  forbidden: {
    title: 'Acceso no permitido',
    body: 'La cuenta no tiene acceso a esta sección.',
    backHome: 'Volver al inicio',
  },
  theme: {
    label: 'Tema',
    system: 'Sistema',
    light: 'Claro',
    dark: 'Oscuro',
  },
  nav: {
    label: 'Navegación principal',
    subjects: 'Asignaturas',
    account: 'Mi cuenta',
    usage: 'Consumo del modelo',
    quality: 'Calidad de IA',
    administration: 'Administración',
    signOut: 'Cerrar sesión',
    signedInAs: (name: string) => `Sesión de ${name}`,
    menu: 'Menú',
    collapse: 'Contraer navegación',
    expand: 'Expandir navegación',
    overview: 'Progreso general',
    thisSubject: 'Esta asignatura',
    breadcrumb: 'Ruta de navegación',
    chat: 'Chat',
    practice: 'Practicar',
    history: 'Historial',
    subjectHome: 'Ficha',
    materials: 'Materiales',
    activity: 'Actividad',
    topics: 'Temas',
    signals: 'Señales',
    suggestions: 'Sugerencias',
  },
  auth: {
    login: {
      title: 'Iniciar sesión',
      email: 'Correo electrónico',
      password: 'Contraseña',
      submit: 'Entrar',
      submitting: 'Entrando…',
      createAccount: 'Crear una cuenta',
    },
    register: {
      title: 'Crear cuenta de estudiante',
      name: 'Nombre',
      email: 'Correo electrónico',
      password: 'Contraseña',
      passwordHint: 'Entre 10 y 128 caracteres.',
      submit: 'Crear cuenta',
      submitting: 'Creando cuenta…',
      haveAccount: 'Iniciar sesión',
      privacyLink: 'Política de privacidad',
    },
    mfa: {
      title: 'Verificación en dos pasos',
      intro: 'Ingrese el código de seis dígitos que muestra su aplicación de autenticación.',
      code: 'Código de verificación',
      submit: 'Verificar',
      submitting: 'Verificando…',
      back: 'Volver',
    },
    notices: {
      mfaExpired: 'La verificación venció. Ingrese de nuevo su correo y contraseña.',
      registered: 'La cuenta se creó correctamente. Ya se puede iniciar sesión.',
      expired: 'La sesión expiró. Es necesario iniciar sesión de nuevo.',
      unauthorized: 'La sesión ya no es válida. Es necesario iniciar sesión de nuevo.',
      signedOut: 'La sesión se cerró correctamente.',
      accountDeleted: 'La cuenta se eliminó. Ya no se puede iniciar sesión con ella.',
      loginFailed: 'No se pudo completar el inicio de sesión. Inténtelo de nuevo.',
    },
    errors: {
      invalidCredentials: 'Correo o contraseña incorrectos.',
      emailTaken: 'Ya existe una cuenta con ese correo electrónico.',
      loginIncomplete: 'No se pudo completar el inicio de sesión. Inténtelo de nuevo.',
      invalidCode: 'El código es incorrecto o venció.',
    },
    validation: {
      required: 'Este campo es obligatorio.',
      emailInvalid: 'Ingrese un correo electrónico válido.',
      emailAscii: 'El correo electrónico solo puede contener caracteres ASCII.',
      emailTooLong: 'El correo electrónico no puede superar los 255 caracteres.',
      nameTooLong: 'El nombre no puede superar los 100 caracteres.',
      passwordTooShort: 'La contraseña debe tener al menos 10 caracteres.',
      passwordTooLong: 'La contraseña no puede superar los 128 caracteres.',
      formInvalid: 'Revise los campos marcados.',
      codeFormat: 'Ingrese los seis dígitos del código.',
    },
  },
  privacy: {
    title: 'Política de privacidad',
    versionLabel: (version: string) => `Versión ${version}`,
    intro:
      'AsistenteIA responde preguntas con el material que el personal docente sube a cada asignatura. Esta política explica qué datos personales se guardan, a quién se envían, cómo se borran y qué derechos reconoce la Ley 25.326 de Protección de los Datos Personales.',
    back: 'Volver al inicio',
    /** Draft lines, shown only where the preferences panel is switched on; pending the owner's approval. */
    preferences: {
      heading: 'Preferencias de explicación (versión de prueba)',
      items: [
        'Si la función está activada, se guardan por estudiante y por asignatura hasta dos elecciones opcionales: el largo de la respuesta (breve o detallada) y el estilo de la explicación (paso a paso o con ejemplos). No hay texto libre ni se deduce nada de las preguntas.',
        'Esas elecciones se envían a Gemini, como una indicación de estilo, junto con cada pregunta que se hace en esa asignatura.',
        'Solo las ve la persona que las eligió: el personal docente no las ve.',
        'Se borran si se deja de estar inscrito en la asignatura. Se pueden quitar en cualquier momento desde el chat de la asignatura o, para todas las asignaturas, desde la página «Mi cuenta».',
        'Las copias de seguridad pueden conservar elecciones ya borradas hasta que se renueven.',
      ] as readonly string[],
    },
    sections: {
      controller: {
        heading: 'Responsable del tratamiento',
        paragraphs: [
          '[A COMPLETAR POR LA INSTITUCIÓN: nombre, domicilio y medio de contacto del responsable de la base de datos.]',
        ],
        items: [] as readonly string[],
      },
      audience: {
        heading: 'A quién está dirigido el servicio',
        paragraphs: [
          'AsistenteIA está destinado exclusivamente a personas mayores de 18 años. Los estudiantes lo declaran al aceptar esta política.',
        ],
        items: [] as readonly string[],
      },
      mandatory: {
        heading: 'Datos necesarios y consecuencias de no aceptar',
        paragraphs: [
          'Los datos de la cuenta (nombre, correo electrónico y contraseña) son necesarios para crearla y usar el servicio.',
          'La aceptación de esta política se solicita a los estudiantes, que son quienes hacen preguntas al asistente. Aceptar esta política es necesario para usar el asistente: sin la aceptación, la aplicación solo permite leer esta política, entrar a la página «Mi cuenta» y cerrar la sesión.',
        ],
        items: [] as readonly string[],
      },
      stored: {
        heading: 'Qué datos se guardan',
        paragraphs: [] as readonly string[],
        items: [
          'Los datos de la cuenta: nombre, correo electrónico y contraseña. La contraseña se guarda transformada con un algoritmo de un solo sentido, nunca en texto claro.',
          'Las conversaciones: cada pregunta que se escribe y cada respuesta del asistente.',
          'Por cada respuesta, las fuentes citadas: nombre del archivo, página y la referencia al fragmento del material.',
          'La versión de esta política que se acepta y la fecha y hora de la aceptación.',
          'Si se retira el consentimiento, la fecha y hora del retiro y la versión retirada; la fecha de la aceptación anterior se conserva.',
          'Las prácticas que se decide guardar, si la función está disponible: de cada pregunta respondida, la opción elegida, si fue correcta, su tema, y la fecha. No se guardan sin esa decisión, solo las ve quien las guardó y no se envían a Gemini.',
        ],
      },
      purpose: {
        heading: 'Para qué se usan y con qué base',
        paragraphs: [
          'Los datos se usan para dar el servicio: autenticar la cuenta, generar respuestas con el material de la asignatura y mostrar el historial de conversaciones. Por cada fuente citada también se guardan su posición y su puntuación de similitud, para poder analizar la calidad de las respuestas. Los registros técnicos de la aplicación no incluyen el contenido de los mensajes.',
          'La práctica que se decide guardar se usa solo para mostrar a quien la guardó su historial, sus cifras acumuladas, la comparación entre intentos y sugerencias de repaso hechas con reglas fijas y, calculadas en el momento de mostrarlas, la evolución de sus resultados en el tiempo por documento, cuántas de las preguntas publicadas ya respondió, un resumen de sus asignaturas y una lista de hasta 5 sugerencias de qué practicar a continuación en cada asignatura. Para eso no se guarda nada más, no se compara con otras personas, no se califica y no se envía a Gemini.',
          'Las sugerencias de qué practicar se calculan en el momento de mostrarlas, con cuatro reglas fijas, a partir de sus propios resultados guardados y de las preguntas publicadas de la asignatura: temas con respuestas incorrectas, documentos con preguntas sin responder y documentos todavía no practicados. No usan un modelo de inteligencia artificial, no se guardan, no las ve nadie más que usted y no dicen nada de su capacidad: son una ayuda para elegir qué practicar y pueden ser equivocadas, por ejemplo si una pregunta tiene errores. Solo se muestran si guardó práctica en esa asignatura; si borra su práctica guardada, dejan de mostrarse.',
          '[A COMPLETAR POR LA INSTITUCIÓN (revisión legal): fundamento jurídico del tratamiento conforme a la Ley 25.326, incluido el alcance del consentimiento.]',
        ],
        items: [] as readonly string[],
      },
      processor: {
        heading: 'Tratamiento por Gemini (Google)',
        paragraphs: [
          'Para generar cada respuesta, el sistema envía a Gemini, el servicio de inteligencia artificial de Google, los siguientes datos:',
        ],
        items: [
          'La pregunta que se escribe.',
          'Los mensajes más recientes de la misma conversación, para dar continuidad.',
          'Los fragmentos del material de la asignatura que son relevantes para la pregunta, con el nombre del archivo y la página de los que provienen.',
        ],
        notes: [
          'No se envían el nombre, el correo electrónico ni la contraseña de la cuenta.',
          'No se envía nada a Gemini mientras no se haya aceptado esta política.',
          'Gemini es un servicio de un tercero y puede procesar estos datos fuera de la República Argentina, incluso en países que la normativa argentina no reconoce como de protección adecuada; según la lista de la Disposición 60-E/2016, Estados Unidos no figura entre los reconocidos.',
          '[A COMPLETAR POR LA INSTITUCIÓN (revisión legal): condiciones de Google aplicables a este tratamiento (servicio contratado, acuerdo de tratamiento de datos, conservación y uso de los datos), lugar donde se realiza y fundamento de la transferencia internacional.]',
        ],
      },
      retention: {
        heading: 'Cuánto tiempo se conservan',
        paragraphs: [
          'Las conversaciones se conservan hasta que se borran. Si el personal docente elimina un documento, sus fragmentos se borran, pero las respuestas ya dadas conservan el nombre del archivo y la página como referencia.',
          'Si el personal docente elimina una asignatura, o si se elimina la cuenta, las conversaciones correspondientes se eliminan con ellas.',
          'Si se deja de estar inscrito en una asignatura, sus conversaciones dejan de mostrarse, pero no se borran: vuelven a verse si se inscribe de nuevo, y se pueden borrar en cualquier momento.',
          'La práctica guardada se conserva hasta que se borra, con un máximo de 50 intentos por documento: al guardar otro se borra el más antiguo. También se borra con el documento, la asignatura o la cuenta. Si se deja de estar inscripto, deja de mostrarse pero no se borra: vuelve a verse al inscribirse de nuevo.',
          '[A COMPLETAR POR LA INSTITUCIÓN: plazo máximo de conservación de las cuentas, si lo hay.]',
        ],
        items: [] as readonly string[],
      },
      deletion: {
        heading: 'Cómo borrar los datos',
        paragraphs: [] as readonly string[],
        items: [
          'Se puede borrar una conversación concreta: se eliminan sus mensajes y las fuentes asociadas de la base de datos de la aplicación.',
          'Se pueden borrar todas las conversaciones de una vez.',
          'La práctica guardada se puede borrar intento por intento o por asignatura desde la pantalla «Práctica guardada», mientras la función esté disponible, se siga inscripto y el consentimiento esté vigente, y toda junta, en cualquier momento, desde la página «Mi cuenta».',
          'Se puede eliminar la cuenta desde la página «Mi cuenta», con la contraseña actual: se borran la cuenta (nombre, correo electrónico y contraseña), el registro del consentimiento, las inscripciones, todas las conversaciones y la práctica guardada. No se puede deshacer. Una cuenta docente con asignaturas a su cargo no se puede eliminar.',
        ],
        notes: [
          'Eliminar la cuenta no modifica las copias de seguridad ni los registros técnicos de la aplicación, que pueden conservar el identificador de la cuenta.',
          '[A COMPLETAR POR LA INSTITUCIÓN: si existen copias de seguridad, cuánto tiempo se conservan y cuándo dejan de contener los datos borrados.]',
        ],
      },
      rights: {
        heading: 'Sus derechos',
        paragraphs: [
          'La Ley 25.326 y su decreto reglamentario reconocen, entre otros, estos derechos sobre sus datos personales:',
        ],
        items: [
          'Acceso: conocer qué datos suyos se tratan. El responsable debe responder en 10 días corridos y el acceso es gratuito a intervalos de al menos seis meses (art. 14).',
          'Rectificación, actualización y supresión de sus datos. El responsable debe resolver el pedido en 5 días hábiles (art. 16).',
          'Retirar en cualquier momento el consentimiento dado, sin efectos retroactivos.',
          'Si el responsable no responde o la respuesta es insuficiente, puede acudirse a la acción de hábeas data (arts. 14, 16 y 33 y siguientes).',
        ],
        notes: [
          'El consentimiento se puede retirar y la cuenta se puede eliminar en la página «Mi cuenta». Retirarlo no borra datos: para quien estudia, el asistente, las asignaturas y las conversaciones dejan de estar disponibles hasta aceptar de nuevo, aunque desde esa página se puede borrar todo el historial. Lo que ya se envió a Gemini no se recupera.',
          'También puede dirigirse a la autoridad de control en materia de protección de datos personales.',
        ],
      },
      notSelfService: {
        heading: 'Lo que todavía no se puede hacer sin ayuda',
        paragraphs: [] as readonly string[],
        items: [
          'Pedir el acceso a los datos y su rectificación.',
          'Eliminar una cuenta docente que tenga asignaturas a su cargo.',
        ],
        notes: [
          'Para esto, y para ejercer los demás derechos descritos arriba, es necesario contactar con el responsable de la base de datos.',
          '[A COMPLETAR POR LA INSTITUCIÓN: medio concreto y responsable de atender los pedidos de acceso, rectificación, supresión y retiro del consentimiento, y nombre y datos de contacto de la autoridad de control competente.]',
        ],
      },
    },
  },
  consent: {
    title: 'Aceptar la política de privacidad',
    firstTime: 'Para usar el asistente es necesario leer y aceptar la política de privacidad.',
    changed:
      'La política de privacidad cambió desde la última vez que se aceptó. Es necesario aceptar la versión vigente para continuar.',
    checkbox: (version: string) =>
      `He leído y acepto la política de privacidad (versión ${version}) y declaro ser mayor de 18 años`,
    accept: 'Aceptar y continuar',
    accepting: 'Guardando…',
    signOut: 'Cerrar sesión',
    policyLink: 'Abrir la política en una pestaña nueva',
    account: 'Ir a Mi cuenta',
    withdrawn:
      'El consentimiento fue retirado. Para usar el asistente es necesario aceptar la política de privacidad de nuevo.',
    neutral: 'Para usar el asistente es necesario aceptar la política de privacidad vigente.',
    versionChanged:
      'La política cambió mientras tanto. Recargue la página para ver la versión vigente.',
  },
  account: {
    title: 'Mi cuenta',
    preferences: {
      heading: 'Mis preferencias de explicación',
      intro:
        'Son elecciones opcionales sobre el largo y el estilo de las respuestas, por asignatura. Esta acción las borra todas.',
      action: 'Borrar todas mis preferencias',
      question: '¿Borrar las preferencias de explicación de todas las asignaturas?',
      body: 'Se quitan las elecciones de explicación de todas las asignaturas. No se puede deshacer y las copias de seguridad no se modifican. No se borra nada más y el asistente vuelve a explicar como antes. Después puede volver a elegir, si la función está disponible.',
      confirm: 'Borrar mis preferencias',
      cancel: 'Cancelar',
      working: 'Borrando…',
      done: 'Se borraron las preferencias de explicación de todas las asignaturas.',
      unknownOutcome:
        'No se pudo confirmar el resultado. Puede repetir la acción: borrar de nuevo no tiene otro efecto.',
    },
    consent: {
      heading: 'Consentimiento',
      loading: 'Consultando el estado del consentimiento…',
      loadError: 'No se pudo consultar el estado del consentimiento.',
      recorded: (version: string) =>
        `Hay un consentimiento registrado para la versión ${version} de la política de privacidad.`,
      none: 'No hay un consentimiento vigente registrado.',
      withdrawn: 'El consentimiento fue retirado.',
      action: 'Retirar el consentimiento',
      question: '¿Retirar el consentimiento a la política de privacidad?',
      bodyStudent:
        'No se borra ningún dato: la cuenta, las inscripciones y las conversaciones se conservan. Hasta aceptar de nuevo no se podrá usar el asistente y la aplicación no mostrará las asignaturas ni las conversaciones; sí se podrá borrar todo el historial desde esta página. Lo que ya se envió a Gemini no se recupera.',
      bodyTeacher:
        'No se borra ningún dato: la cuenta y las asignaturas se conservan. La aplicación no ofrece una pantalla para volver a aceptar la política.',
      confirm: 'Retirar consentimiento',
      cancel: 'Cancelar',
      working: 'Retirando…',
      doneStudent:
        'Se retiró el consentimiento. No se borró ningún dato. El asistente no está disponible hasta aceptar de nuevo.',
      doneTeacher: 'Se retiró el consentimiento. No se borró ningún dato.',
      unknownOutcome:
        'No se pudo confirmar el resultado. Consulte de nuevo el estado del consentimiento antes de repetir la acción.',
      check: 'Consultar de nuevo',
      acceptAgain: 'Ir a aceptar la política de nuevo',
    },
    deletion: {
      heading: 'Eliminar la cuenta',
      action: 'Eliminar la cuenta',
      question: '¿Eliminar la cuenta de forma definitiva?',
      bodyStudent:
        'Se borran la cuenta (nombre, correo electrónico y contraseña), el registro del consentimiento, las inscripciones, todas las conversaciones y la práctica guardada. No se puede deshacer. Las asignaturas y su material no se borran. Las copias de seguridad y los registros técnicos no se modifican con esta acción. Lo que ya se envió a Gemini no se recupera.',
      bodyTeacher:
        'Se borran la cuenta (nombre, correo electrónico y contraseña) y el registro del consentimiento. No se puede deshacer. Una cuenta con asignaturas a su cargo no se puede eliminar. Las copias de seguridad y los registros técnicos no se modifican con esta acción.',
      passwordLabel: 'Contraseña actual',
      confirm: 'Eliminar la cuenta definitivamente',
      cancel: 'Cancelar',
      working: 'Eliminando…',
      wrongPassword: 'La contraseña no es correcta. La cuenta no se eliminó. Escríbala de nuevo.',
      tooManyAttempts: (seconds: number | null) =>
        seconds === null
          ? 'Se hicieron demasiados intentos. Espere un momento antes de volver a intentarlo. La cuenta no se eliminó.'
          : `Se hicieron demasiados intentos. Espere ${seconds} segundos antes de volver a intentarlo. La cuenta no se eliminó.`,
      hasSubjects:
        'La cuenta todavía tiene asignaturas a su cargo y no se puede eliminar. Al borrar una asignatura también se borran su material y las conversaciones de sus estudiantes. Para eliminar la cuenta, consulte con el responsable de la base de datos indicado en la política de privacidad.',
      unknownOutcome:
        'No se pudo confirmar el resultado. Si la cuenta se eliminó, ya no se podrá iniciar sesión con ella. Inicie sesión de nuevo para comprobarlo antes de repetir la acción.',
    },
  },
  subjects: {
    titleStudent: 'Mis asignaturas',
    titleTeacher: 'Asignaturas a mi cargo',
    loading: 'Cargando asignaturas…',
    emptyStudent: 'Todavía no hay asignaturas en las que la cuenta esté inscrita.',
    emptyTeacher: 'Todavía no hay asignaturas a cargo de esta cuenta.',
    loadError: 'No se pudieron cargar las asignaturas.',
    listLabel: 'Lista de asignaturas',
    create: {
      heading: 'Crear una asignatura',
      name: 'Nombre',
      description: 'Descripción (opcional)',
      submit: 'Crear asignatura',
      submitting: 'Creando…',
      nameTaken: 'Ya existe una asignatura con ese nombre.',
      validation: {
        nameRequired: 'Ingrese el nombre de la asignatura.',
        nameTooLong: 'El nombre no puede superar los 150 caracteres.',
        descriptionTooLong: 'La descripción no puede superar los 2000 caracteres.',
      },
    },
  },
  materials: {
    title: 'Materiales',
    open: 'Ver materiales',
    crumbSubjects: 'Asignaturas',
    backToSubject: 'Volver a la asignatura',
    backToList: 'Volver a los materiales',
    back: 'Volver a las asignaturas',
    loading: 'Cargando asignatura…',
    notFound: {
      title: 'Asignatura no encontrada',
      body: 'La asignatura no existe o la cuenta no tiene acceso a ella.',
    },
    documents: {
      columns: ['Nombre', 'Tipo', 'Tamaño', 'Fragmentos', 'Estado', 'Acciones'],
      heading: 'Documentos',
      loading: 'Cargando documentos…',
      empty:
        'Todavía no se subió ningún documento. Use el formulario de arriba para subir el primero.',
      listLabel: 'Documentos de la asignatura',
      refresh: 'Actualizar lista',
      pollFailed: 'No se pudo actualizar la lista. Se muestra la última versión conocida.',
      chunks: (count: number) => `${count} ${count === 1 ? 'fragmento' : 'fragmentos'}`,
      size: (bytes: number) =>
        bytes < 1024
          ? `${bytes} B`
          : bytes < 1024 * 1024
            ? `${Math.round(bytes / 1024)} KB`
            : `${(bytes / (1024 * 1024)).toFixed(1)} MB`,
      types: {
        'application/pdf': 'PDF',
        'text/plain': 'Texto',
        'text/markdown': 'Markdown',
      } as Record<string, string>,
      otherType: 'Otro',
    },
    status: {
      pending: 'Pendiente',
      processing: 'Procesando',
      ready: 'Listo',
      failed: 'Con error',
    },
    announce: {
      ready: (name: string) => `El documento ${name} está listo.`,
      failed: (name: string) => `El documento ${name} no se pudo procesar.`,
    },
    failures: {
      NO_EXTRACTABLE_TEXT:
        'No se pudo extraer texto del archivo. Puede ser un PDF escaneado o sin texto.',
      ENCRYPTED_PDF: 'El PDF está protegido con contraseña. Suba una versión sin protección.',
      CORRUPT_FILE: 'El archivo está dañado o no se pudo leer.',
      TOO_MANY_PAGES: 'El PDF tiene demasiadas páginas. Divídalo en partes más pequeñas.',
      TEXT_TOO_LARGE: 'El texto del archivo es demasiado extenso. Divídalo en partes más pequeñas.',
      TOO_MANY_CHUNKS: 'El archivo genera demasiados fragmentos. Divídalo en partes más pequeñas.',
      PROCESSING_TIMEOUT:
        'El procesamiento tardó demasiado y se canceló. Inténtelo de nuevo con un archivo más pequeño.',
      RESOURCE_LIMIT_EXCEEDED: 'El archivo superó los recursos permitidos para procesarlo.',
      EMBEDDING_FAILED:
        'No se pudo preparar el contenido para las consultas. Inténtelo de nuevo más tarde.',
      PROCESSING_INTERRUPTED:
        'El procesamiento se interrumpió. Elimine el documento y vuelva a subirlo.',
      JOB_EXPIRED:
        'El procesamiento no se completó a tiempo. Elimine el documento y vuelva a subirlo.',
      PROCESSING_FAILED: 'No se pudo procesar el documento. Inténtelo de nuevo.',
      generic: 'El documento no se pudo procesar.',
    },
    upload: {
      choose: 'Elegir archivo',
      dropHint: 'O arrastre un archivo aquí.',
      selected: (name: string) => `Archivo seleccionado: ${name}`,
      oneAtATime: 'Se sube un archivo por vez. No se seleccionó ninguno.',
      heading: 'Subir material',
      fileLabel: 'Archivo',
      notice:
        'Formatos admitidos: PDF, texto (.txt) y Markdown (.md). Esta versión es un MVP de pruebas: suba únicamente documentos ficticios, sin datos personales ni contenido confidencial.',
      submit: 'Subir documento',
      submitting: 'Subiendo…',
      noFile: 'Elija un archivo para subir.',
      timeout:
        'La subida tardó demasiado y no se sabe si el archivo llegó. Revise la lista de documentos antes de volver a intentarlo.',
      reasons: {
        MALFORMED_MULTIPART: 'La solicitud de subida no es válida. Vuelva a elegir el archivo.',
        FILE_PART_MISSING: 'No se recibió ningún archivo. Vuelva a elegirlo.',
        UNEXPECTED_FIELDS: 'La solicitud incluye datos inesperados. Vuelva a intentarlo.',
        EMPTY_FILE: 'El archivo está vacío.',
        INVALID_FILENAME: 'El nombre del archivo no es válido. Cámbielo e inténtelo de nuevo.',
      },
    },
    remove: {
      short: 'Eliminar',
      action: (name: string) => `Eliminar ${name}`,
      confirmQuestion: (name: string) => `¿Eliminar «${name}»?`,
      confirmBody:
        'Esta acción no se puede deshacer. También se borran los fragmentos del documento.',
      confirmBodyWithPractice:
        'Esta acción no se puede deshacer. También se borran los fragmentos del documento y las prácticas que sus estudiantes hayan guardado sobre él.',
      confirm: 'Eliminar definitivamente',
      cancel: 'Cancelar',
      working: 'Eliminando…',
      gone: 'El documento ya no existía.',
    },
  },
  enrollments: {
    heading: 'Estudiantes inscritos',
    loading: 'Cargando estudiantes…',
    empty:
      'Todavía no hay estudiantes inscritos. Use el formulario de arriba para inscribir al primero.',
    listLabel: 'Estudiantes inscritos en la asignatura',
    form: {
      field: 'Correo electrónico del estudiante',
      hint: 'La cuenta del estudiante ya debe existir: la persona se registra primero.',
      submit: 'Inscribir estudiante',
      submitting: 'Inscribiendo…',
    },
    errors: {
      notFound: 'No se encontró un estudiante registrado con ese correo.',
      alreadyEnrolled: 'Ese estudiante ya está inscrito en la asignatura.',
    },
    remove: {
      short: 'Quitar',
      action: (email: string) => `Quitar a ${email}`,
      question: (email: string) => `¿Quitar a ${email} de la asignatura?`,
      body: 'El estudiante dejará de ver la asignatura y sus conversaciones en ella. No se borra nada: si se lo vuelve a inscribir, las recupera.',
      confirm: 'Quitar de la asignatura',
      cancel: 'Cancelar',
      working: 'Quitando…',
      gone: 'La inscripción ya no existía.',
    },
  },
  chat: {
    back: 'Volver a las asignaturas',
    loading: 'Cargando asignatura…',
    unavailable: {
      title: 'Asignatura no disponible',
      body: 'La asignatura no existe o la cuenta ya no tiene acceso a ella.',
    },
    notice:
      'Versión de prueba: las preguntas y los fragmentos del material se envían a Gemini (Google) para generar la respuesta. Use solo datos ficticios. Mencione el tema en cada pregunta: el asistente no usa la conversación anterior para buscar en el material.',
    policyLink: 'Política de privacidad (borrador)',
    openChat: (name: string) => `Preguntar sobre ${name}`,
    openChatShort: 'Preguntar',
    box: {
      label: 'Pregunta',
      placeholder: 'Escriba su pregunta',
      send: 'Enviar',
      sending: 'Enviando…',
      required: 'Escriba una pregunta.',
      tooLong: 'La pregunta no puede superar los 2000 caracteres.',
      counter: (count: number) => `${count} de 2000 caracteres`,
    },
    answering: 'El asistente está respondiendo…',
    thread: {
      label: 'Mensajes de la conversación',
      empty: 'Escriba la primera pregunta de esta conversación.',
      you: 'Usted',
      assistant: 'Asistente',
    },
    sources: {
      cited: 'Material citado en la respuesta',
      retrieved: 'Material recuperado (la respuesta no indica cuáles fragmentos usó)',
      marker: (rank: number) => `[${rank}]`,
      page: (page: number) => `página ${page}`,
      snippet: 'Ver fragmento',
      panel: 'Fuentes de la respuesta',
      of: (number: number) => `Respuesta ${number} de la conversación`,
      show: (number: number) => `Ver fuentes de la respuesta ${number}`,
      none: 'Ninguna respuesta de esta conversación tiene fuentes para mostrar.',
      note: 'Fragmentos del material asociados a esta respuesta. Compruebe la información en el documento original.',
    },
    conversations: {
      heading: 'Conversaciones',
      loading: 'Cargando conversaciones…',
      empty: 'Todavía no hay conversaciones en esta asignatura.',
      listLabel: 'Conversaciones de la asignatura',
      toggle: 'Mostrar u ocultar conversaciones',
      new: 'Nueva conversación',
      // Used when the API gives no preview of the conversation: the date tells them apart.
      untitled: (createdAt: string) =>
        `Conversación del ${new Date(createdAt).toLocaleString('es-AR', { dateStyle: 'short', timeStyle: 'short' })}`,
      messagesUnavailable: 'Esta conversación ya no está disponible.',
      gone: 'La conversación ya no existía.',
      remove: {
        action: (preview: string) => `Eliminar la conversación «${preview}»`,
        question: (preview: string) => `¿Eliminar la conversación «${preview}»?`,
        body: 'Se borran la conversación y todos sus mensajes. No se puede deshacer.',
        confirm: 'Eliminar conversación',
        cancel: 'Cancelar',
        working: 'Eliminando…',
      },
    },
    history: {
      heading: 'Mi historial',
      action: 'Borrar todo mi historial',
      question: '¿Borrar todo el historial de conversaciones?',
      body: 'Se borran todas las conversaciones de la cuenta en todas las asignaturas, también las de asignaturas que ya no ve. No se puede deshacer. La cuenta no se elimina.',
      confirm: 'Borrar todo el historial',
      cancel: 'Cancelar',
      working: 'Borrando…',
      done: 'Se borró todo el historial de conversaciones.',
      unknownOutcome:
        'No se pudo confirmar el resultado. Revise las conversaciones antes de repetir la acción.',
    },
    errors: {
      sharedLimit: 'El límite puede compartirse con otras personas que usen la misma conexión.',
      timeout:
        'La consulta tardó demasiado y la respuesta puede haberse guardado. Revise la conversación abierta y la lista de conversaciones antes de volver a preguntar.',
    },
  },
  preferences: {
    heading: 'Cómo prefiere que le expliquen',
    intro:
      'Es opcional. Solo cambia la forma de las respuestas de esta asignatura y puede cambiarlo o quitarlo cuando quiera.',
    lengthLegend: 'Largo de la respuesta',
    styleLegend: 'Estilo de la explicación',
    none: 'Sin preferencia',
    options: {
      brief: 'Breve',
      detailed: 'Detallada',
      step_by_step: 'Paso a paso',
      with_examples: 'Con ejemplos',
    },
    notice:
      'Se guardan estas dos elecciones para esta asignatura. Se envían a Gemini, como una indicación de estilo, con cada pregunta que haga en esta asignatura. Solo usted las ve. Se borran si deja de estar inscrito en la asignatura, y puede quitarlas aquí o, para todas las asignaturas, desde Mi cuenta.',
    save: 'Guardar preferencias',
    saving: 'Guardando…',
    remove: 'Quitar mis preferencias de esta asignatura',
    removing: 'Quitando…',
    saved: (labels: readonly string[]) =>
      labels.length === 0
        ? 'No hay preferencias guardadas. El asistente explica como antes.'
        : `Se guardaron sus preferencias: ${labels.join(', ')}. Se aplican desde la próxima pregunta.`,
    removed:
      'Se quitaron sus preferencias de esta asignatura. Se aplica desde la próxima pregunta.',
    loading: 'Cargando preferencias…',
    loadFailed: 'No se pudieron leer las preferencias.',
    retry: 'Reintentar',
    unavailable: 'Esta función no está disponible por ahora.',
    saveFailed:
      'No se pudieron guardar las preferencias. Se muestran las últimas guardadas; puede elegir y guardar de nuevo.',
    removeFailed: 'No se pudieron quitar las preferencias. Se muestran las últimas guardadas.',
    unknownOutcome:
      'No se pudo confirmar el resultado. Lea de nuevo lo guardado antes de repetir la acción.',
    readAgain: 'Volver a leer lo guardado',
    notEnrolled:
      'No se pudo guardar: no está inscrito en esta asignatura o la función ya no está disponible.',
    staleRead: 'No se pudo actualizar lo guardado: se muestran los últimos valores leídos.',
  },
  topics: {
    link: 'Ver temas más consultados',
    shortLink: 'Temas',
    documentLink: (name: string) => `Temas de ${name}`,
    ranking: {
      title: 'Temas más consultados',
      back: 'Volver a la actividad',
      loading: 'Cargando temas…',
      caption: 'Temas y respuestas que citaron su material',
      topic: 'Tema',
      document: 'Documento',
      since: (date: string) => `Cuenta desde el ${date}`,
      answers: 'Respuestas',
      pages: (from: number, to: number) =>
        from === to ? `Página ${from}` : `Páginas ${from} a ${to}`,
      alsoIn: 'También aparece en',
      noTopics:
        'Esta asignatura todavía no tiene temas. Salen de los marcadores de cada PDF o los define el docente.',
      nothingToShow: 'Ningún tema reúne datos suficientes para mostrarse.',
      withoutHeading: 'Documentos sin temas',
      reasons: {
        not_defined: 'Temas sin definir',
        no_pages: 'Sin páginas: no admite temas',
      },
      define: (name: string) => `Definir temas de ${name}`,
      restartedHeading: 'Documentos con páginas modificadas',
      restartedItem: (name: string, date: string) => `${name}: cuenta desde la semana del ${date}.`,
      note: (minimumGroup: number) =>
        `Cada cifra cuenta las respuestas que citaron material del tema; una respuesta puede contar en varios temas, así que las cifras no se suman. No mide dificultad ni comprensión, ni todo lo que preguntaron los estudiantes, y solo incluye documentos con temas. Las cifras son agregadas y solo se muestran cuando se calculan sobre al menos ${minimumGroup} estudiantes; esto no garantiza el anonimato.`,
    },
    editor: {
      title: 'Temas del documento',
      back: 'Volver a la asignatura',
      loading: 'Cargando temas del documento…',
      pagesHelp: (last: number) =>
        `Las páginas son las posiciones dentro del archivo (de 1 a ${last}), no los números impresos.`,
      fromBookmarks: 'Temas tomados de los marcadores del PDF.',
      countingFrom: (date: string) =>
        `Por un cambio de páginas, las cifras de este documento cuentan desde la semana del ${date}.`,
      empty: 'Este documento no tiene temas.',
      fieldTitle: 'Título del tema',
      from: 'Desde la página',
      to: 'Hasta la página',
      add: 'Agregar tema',
      remove: (position: number) => `Quitar tema ${position}`,
      save: 'Guardar temas',
      saving: 'Guardando…',
      saved: 'Temas guardados.',
      reload: 'Recargar temas',
      warning: {
        question: '¿Guardar el cambio de páginas?',
        body: (date: string) =>
          `Las cifras de este documento volverán a contar desde la semana del ${date} y se mostrarán cuando esa semana termine. Cambiar solo los títulos no las afecta.`,
        confirm: 'Guardar el cambio',
        cancel: 'Cancelar',
      },
      errors: {
        title: 'Cada tema necesita un título de hasta 200 caracteres.',
        pages: (last: number) =>
          `Las páginas deben ser números enteros entre 1 y ${last}, y la primera no puede superar a la última.`,
        overlap: 'Los rangos de páginas no pueden superponerse.',
        stale:
          'Los temas cambiaron desde que abrió esta página. Recárguelos antes de guardar; lo que escribió sigue aquí.',
        invalid: 'No se pudieron guardar los temas. Revise los títulos y las páginas.',
      },
      unavailable: {
        no_pages: 'Este documento no tiene páginas, así que no admite temas.',
        not_ready: 'El documento todavía no está listo.',
      },
    },
  },
  // Copy of change `learning-difficulty-signals`, approved by the owner on 2026-11-29.
  signals: {
    link: 'Ver temas para revisar',
    title: 'Temas para revisar',
    experimental:
      'Función experimental. Las frases y las reglas que usa todavía no fueron revisadas por docentes.',
    back: 'Volver a la asignatura',
    loading: 'Cargando temas para revisar…',
    rule: 'En «Preguntaron» figuran los estudiantes que preguntaron sobre el tema. En «Usaron esas frases», los que además escribieron al menos una vez una frase de una lista fija sobre no entender, no poder resolver algo o pedir otra explicación, por ejemplo «no entiendo», «no me sale» o «explicámelo más fácil». Cada estudiante cuenta una sola vez por tema.',
    linking: (minutes: number) =>
      `Una pregunta se vincula con un tema por las páginas que citó su respuesta. Si no nombra un asunto propio, como «no entendí», toma el tema de la pregunta anterior de la misma conversación, hecha hasta ${minutes} minutos antes.`,
    caption: 'Temas en los que algunos estudiantes usaron esas frases',
    topic: 'Tema y documento',
    asked: 'Preguntaron',
    withSignal: 'Usaron esas frases',
    notEnough: 'No hay datos suficientes para mostrar temas.',
    notEnoughNote: 'Esto no significa que no haya temas para repasar.',
    noteHeading: 'Cómo leer esta información',
    check:
      'Son un punto de partida para conversar con la clase. No son evidencia de que los estudiantes no hayan entendido.',
    explanations:
      'También pueden deberse a una respuesta que no ayudó, a material que falta, a una semana de evaluación, a la forma de estudiar o a la manera de escribir. No todos los que tienen dudas lo dicen.',
    limits: (minimumGroup: number) => [
      'La lista es incompleta.',
      `Un tema necesita al menos ${2 * minimumGroup} estudiantes que hayan preguntado: ${minimumGroup} que hayan usado esas frases y ${minimumGroup} que no.`,
      'Por esa regla, puede no mostrarse un tema en el que casi todos las hayan usado.',
      'El conteo puede omitir estudiantes y también incluir a quienes quisieron decir otra cosa, como una queja sobre la aplicación, o a quienes ya resolvieron su duda.',
      'Algunas negaciones, como «no estoy perdido», no se cuentan. Otras sí pueden contarse por error, y a veces se puede descartar una frase que sí expresaba una duda.',
      'En mensajes de más de 600 caracteres solo se leen el principio y el final.',
      'Una misma pregunta puede contar en varios temas.',
      'Solo se cuentan semanas completas y estudiantes inscriptos.',
    ],
    anonymity:
      'Las cifras son agregadas, pero no son anónimas: en grupos pequeños, al comparar consultas de distintas semanas o con cuentas de estudiante creadas a propósito podría deducirse información sobre una persona.',
  },
  recommendations: {
    link: 'Ver sugerencias para la clase',
    title: 'Sugerencias para la clase',
    loading: 'Cargando sugerencias…',
    experimental: 'Función experimental. Estas sugerencias no fueron validadas por docentes.',
    decision: 'Son ideas opcionales. Vos decidís si corresponde hacer algo.',
    deepenHeading: 'Para profundizar (temas más consultados)',
    interest: 'Que se consulte mucho muestra interés, no dificultad.',
    deepenText: 'Podrías profundizar este tema.',
    deepenEvidence: (answers: number) => `${answers} respuestas citaron material de este tema.`,
    practiceInterest: (from: number, to: number) =>
      from === to
        ? `Idea de práctica, por interés: proponer una actividad de aplicación sobre la página ${from}.`
        : `Idea de práctica, por interés: proponer una actividad de aplicación sobre las páginas ${from} a ${to}.`,
    reinforceHeading: 'Para reforzar (posible dificultad, a verificar)',
    counted:
      'Se cuenta con una lista fija de expresiones: puede omitir estudiantes y también incluir a quienes quisieron decir otra cosa o ya resolvieron su duda. No es evidencia de que no hayan entendido.',
    reinforceText: 'Conviene verificar este tema con la clase y, si hace falta, reforzarlo.',
    reinforceEvidence: (asked: number, withSignal: number) =>
      `De ${asked} estudiantes que preguntaron sobre este tema, ${withSignal} usaron al menos una vez una frase de no entender, de no poder resolver algo o de pedir otra explicación.`,
    practiceDifficulty: (from: number, to: number) =>
      from === to
        ? `Idea de práctica, por posible dificultad: proponer un ejercicio breve sobre la página ${from} y revisarlo en clase.`
        : `Idea de práctica, por posible dificultad: proponer un ejercicio breve sobre las páginas ${from} a ${to} y revisarlo en clase.`,
    noReinforce:
      'No hay datos suficientes para sugerir temas para reforzar. Esto no significa que no haya temas para repasar.',
    absence: (minimum: number) =>
      `Que un tema no aparezca en una lista no significa que se haya entendido. Para profundizar se muestran como máximo cinco temas. Para reforzar se necesitan al menos ${minimum} estudiantes que hayan usado esas frases y ${minimum} que no: puede no mostrarse un tema con pocos estudiantes o en el que casi todos las hayan usado.`,
    changed: 'Los datos cambiaron entre las dos consultas. Volvé a intentar.',
    limits:
      'Las listas son incompletas: solo hay temas de documentos con temas, el ranking muestra hasta cinco y los grupos chicos no se muestran. Solo se cuentan semanas completas y estudiantes inscriptos. Las cifras pueden deberse a una evaluación cercana, a material que falta, a una respuesta que no ayudó o a la forma de preguntar.',
    anonymity:
      'Las cifras son agregadas, pero no son anónimas. Al combinarlas, al comparar consultas de distintas semanas o con cuentas de estudiante creadas a propósito podría deducirse información sobre una persona, sobre todo en grupos pequeños.',
  },
  activity: {
    link: 'Ver actividad',
    back: 'Volver a la asignatura',
    loading: 'Cargando actividad…',
    title: 'Actividad de la asignatura',
    window: (start: string, end: string) => `Semanas del ${start} al ${end}`,
    insufficient: 'Datos insuficientes',
    cards: {
      enrolled: 'Estudiantes inscriptos',
      active: 'Estudiantes activos',
      activeNote: 'Estudiantes que hicieron al menos una pregunta en estas semanas.',
    },
    weekly: {
      caption: 'Preguntas por semana',
      week: 'Semana',
      questions: 'Preguntas',
    },
    shares: {
      heading: 'Proporción de respuestas',
      noMaterial: 'Respuestas sin material encontrado',
      noCitedSource: 'Respuestas sin fuente citada',
      noCitedSourceNote: 'Incluye las respuestas sin material encontrado.',
    },
    documents: {
      caption: 'Documentos citados en las respuestas',
      name: 'Documento',
      cited: 'Veces que una respuesta citó el documento',
      note: 'Cuenta citas; no mide comprensión ni uso del material.',
    },
    note: (minimumGroup: number) =>
      `Las cifras de actividad son agregadas y solo se muestran cuando se calculan sobre al menos ${minimumGroup} estudiantes; si no, se indica «Datos insuficientes». Esto no garantiza el anonimato: en grupos pequeños, o al combinar cifras o comparar consultas, podría deducirse información sobre una persona, sobre pocas o sobre toda la clase. Las cifras pueden cambiar entre consultas.`,
    allSuppressed: 'Todavía no hay datos suficientes para mostrar la actividad de esta asignatura.',
    wholeWeeksOnly: 'Se muestran solo semanas completas.',
    limited:
      'Por un cambio en las inscripciones, solo se muestran las semanas posteriores a ese cambio.',
    noWeeks: 'Por un cambio en las inscripciones, todavía no hay semanas completas para mostrar.',
  },
  states: {
    loading: 'Cargando…',
    retry: 'Reintentar',
    dismiss: 'Cerrar aviso',
  },
  studentPractice: {
    title: 'Practicar',
    link: (name: string) => `Practicar con preguntas de ${name}`,
    linkShort: 'Practicar',
    documentsCrumb: 'Documentos',
    notice:
      'Preguntas generadas con inteligencia artificial y revisadas por su docente. Pueden contener errores: contraste con el material. Es una práctica sin calificación y sus respuestas no se guardan.',
    noticeSaving:
      'Preguntas generadas con inteligencia artificial y revisadas por su docente. Pueden contener errores: contraste con el material. Es una práctica sin calificación; sus respuestas solo se conservan si usted decide guardar la práctica.',
    loading: 'Cargando la práctica…',
    empty: 'Todavía no hay preguntas publicadas en esta asignatura.',
    listLabel: 'Documentos con preguntas',
    document: (name: string) => `Practicar con ${name}`,
    count: (count: number) => (count === 1 ? '1 pregunta' : `${count} preguntas`),
    runTitle: (name: string) => `Práctica: ${name}`,
    heading: (number: number, total: number) => `Pregunta ${number} de ${total}`,
    check: 'Comprobar',
    right: 'Respuesta correcta.',
    wrong: (option: string) => `Respuesta incorrecta. La correcta es: ${option}`,
    sources: 'Fuentes',
    page: (page: number) => `Página ${page}`,
    next: 'Siguiente pregunta',
    restart: 'Empezar de nuevo',
    back: 'Volver a los documentos',
    backToSubjects: 'Volver a las asignaturas',
    unavailable: {
      title: 'Práctica no disponible',
      body: 'No hay preguntas publicadas en este documento o ya no tiene acceso a la asignatura.',
      subject: 'La asignatura no existe o ya no tiene acceso a ella.',
    },
    summary: {
      title: 'Resumen de esta práctica',
      answered: (count: number) => `Respondidas: ${count}`,
      right: (count: number) => `Correctas: ${count}`,
      wrong: (count: number) => `Incorrectas: ${count}`,
      percent: (value: number) => `Aciertos: ${value} %`,
      nothingToReview: 'No hay respuestas incorrectas en esta práctica.',
      topicsTitle: 'Temas con respuestas incorrectas',
      topic: (title: string, from: number, to: number, wrong: number, answered: number) =>
        `«${title}» (páginas ${from} a ${to}): ${wrong} de ${answered} incorrectas`,
      reinforce: 'Conviene reforzarlo según esta práctica.',
      look: 'Para echarle una mirada.',
      fewAnswers: 'Con pocas respuestas no se puede concluir que un tema presente dificultades.',
      reviewTitle: 'Material para revisar',
    },
  },
  practiceRecommendations: {
    title: 'Qué practicar ahora',
    notice:
      'Es una sugerencia hecha con reglas fijas a partir de su práctica guardada, sin ningún modelo de inteligencia artificial. Solo usted la ve. No es una nota ni dice nada de su capacidad, y puede equivocarse: las preguntas pueden tener errores y, si borra intentos, la lista cambia.',
    loading: 'Cargando las sugerencias…',
    error: 'No se pudieron leer las sugerencias. El resto de la página sigue disponible.',
    retry: 'Reintentar',
    needsPractice: 'Guarde una práctica de esta asignatura para recibir sugerencias.',
    nothing: 'Con lo que guardó no hay nada para sugerir por ahora.',
    listLabel: 'Sugerencias de práctica',
    shown: (shown: number, total: number) => `Se muestran ${shown} de ${total} sugerencias.`,
    few: 'Son pocas respuestas para concluir algo.',
    reinforce: (topic: string, filename: string, wrong: number, answered: number) =>
      `Reforzar «${topic}» de ${filename}: ${wrong} de ${answered} preguntas distintas están mal en su última respuesta.`,
    look: (topic: string, filename: string, wrong: number, answered: number) =>
      `Mirar de nuevo «${topic}» de ${filename}: ${wrong} de ${answered} preguntas distintas están mal en su última respuesta.`,
    continue: (filename: string, answered: number, published: number) =>
      `Seguir con ${filename}: respondió ${answered} de ${published} preguntas publicadas en su versión actual.`,
    start: (filename: string, published: number) =>
      `Empezar ${filename}: tiene ${published} preguntas publicadas y no guardó respuestas.`,
    rule: {
      reinforce: 'Regla: al menos 3 preguntas publicadas distintas y la mitad o más mal.',
      look: 'Regla: hay respuestas mal a preguntas publicadas, pero no alcanzan ese punto.',
      continue: 'Regla: quedan preguntas publicadas sin responder.',
      start: 'Regla: documento con preguntas y sin respuestas guardadas.',
    },
    practise: (filename: string) => `Practicar ${filename}`,
  },
  learningProgress: {
    link: 'Mi progreso',
    evolutionLink: (name: string) => `Ver la evolución de ${name}`,

    missing: 'La asignatura o el documento no existe o la cuenta ya no tiene acceso a él.',
    notice:
      'Solo lo ve usted. Son resultados de su propia práctica guardada, sin calificación. Las preguntas pueden contener errores. Si borra intentos, estas cifras cambian.',
    overview: {
      title: 'Mi progreso',
      empty: 'Todavía no guardó ninguna práctica.',
      listLabel: 'Asignaturas con práctica guardada',
      summary: (attempts: number, at: string) =>
        `${attempts === 1 ? '1 intento guardado' : `${attempts} intentos guardados`}; el último, el ${dateTime(at)}`,
      figure: (correct: number, answered: number, percent: number) =>
        `Acumulado: ${correct} de ${answered} preguntas distintas correctas (${percent} %)`,
      open: (name: string) => `Práctica guardada de ${name}`,
      newer: 'Más recientes',
      older: 'Más antiguas',
      range: (from: number, to: number, total: number) => `${from} a ${to} de ${total}`,
    },
    evolution: {
      title: (name: string) => `Evolución de ${name}`,
      empty: 'Todavía no guardó ninguna práctica de este documento.',
      stored: 'Cubre los intentos que siguen guardados.',
      chartLabel: (attempts: number, first: number, last: number) =>
        `Gráfico de ${attempts} intentos guardados: el acumulado va de ${first} % a ${last} %. Los mismos datos están en la tabla.`,
      legendSession: 'Resultado de cada intento',
      legendCumulative: 'Acumulado después de cada intento',
      axisAttempt: 'Intento',

      pointLabel: (number: number, session: number, cumulative: number) =>
        `Intento ${number}: ${session} % en el intento, ${cumulative} % acumulado`,
      table: {
        caption: 'Datos del gráfico',
        at: (iso: string) => dateTime(iso),
        attempt: 'Intento',
        date: 'Fecha',
        session: 'Resultado del intento',
        cumulative: 'Acumulado después',
        sessionCell: (correct: number, answered: number, percent: number) =>
          `${correct} de ${answered} (${percent} %)`,
        cumulativeCell: (correct: number, answered: number, percent: number) =>
          `${correct} de ${answered} (${percent} %)`,
      },
      change: (points: number) => {
        const sign = points > 0 ? '+' : points < 0 ? '−' : ''
        return `Diferencia del acumulado entre el primer y el último intento: ${sign}${Math.abs(points)} puntos porcentuales.`
      },
      tooFew: 'Con menos de 3 intentos guardados no se indica una diferencia.',
      coverage: (answered: number, published: number) =>
        `Preguntas publicadas respondidas con su redacción actual: ${answered} de ${published}.`,
      noPublished: 'Este documento no tiene preguntas publicadas.',
      coverageNote: 'Si el docente cambia una pregunta, deja de contarse como respondida.',
      history: 'Ver la práctica guardada',
    },
  },
  practiceHistory: {
    title: 'Práctica guardada',
    link: (name: string) => `Práctica guardada de ${name}`,
    crumb: 'Práctica guardada',
    notice: 'Solo la ve usted. Son resultados de práctica, sin calificación.',
    loading: 'Cargando la práctica guardada…',
    empty: 'Todavía no guardó ninguna práctica de esta asignatura.',
    listTitle: 'Intentos',
    listLabel: 'Intentos guardados',
    attempt: (name: string, at: string) => `${name}, ${dateTime(at)}`,
    result: (correct: number, answered: number, percent: number) =>
      `Resultado de este intento: ${correct} de ${answered} correctas (${percent} %)`,
    open: (at: string) => `Ver el intento del ${dateTime(at)}`,
    newer: 'Más recientes',
    older: 'Más antiguos',
    range: (from: number, to: number, total: number) => `${from} a ${to} de ${total}`,
    save: {
      action: 'Guardar esta práctica',
      actionAtLimit: 'Guardar y borrar el intento más antiguo',
      atLimit: (limit: number) =>
        `Ya tiene ${limit} intentos guardados de este documento, el máximo. Si guarda esta práctica se borrará el más antiguo. Si prefiere conservarlo, no guarde o bórrelo antes desde la práctica guardada.`,
      working: 'Guardando…',
      notice: (limit: number) =>
        `Al guardar se conservan, de cada pregunta respondida, la opción elegida, si fue correcta, su tema, y la fecha. No se copia el texto de las preguntas. Solo usted puede verlo y borrarlo. Se conservan hasta ${limit} intentos por documento: al guardar otro se borra el más antiguo. Una práctica guardada ya no cambia.`,
      done: (correct: number, answered: number, percent: number) =>
        `Práctica guardada: ${correct} de ${answered} correctas (${percent} %).`,
      skipped: (count: number) =>
        count === 1
          ? 'No se guardó 1 respuesta porque su pregunta cambió o dejó de estar publicada.'
          : `No se guardaron ${count} respuestas porque sus preguntas cambiaron o dejaron de estar publicadas.`,
      removedOldest: (limit: number) =>
        `Ya había ${limit} intentos de este documento: se borró el más antiguo.`,
      changed:
        'No se guardó: las preguntas cambiaron desde que empezó. Vuelva a entrar en la práctica.',
      history: 'Ver la práctica guardada',
      unknownOutcome:
        'No se pudo confirmar si se guardó. Revise la práctica guardada antes de volver a intentarlo.',
    },
    cumulative: {
      title: 'Acumulado de las prácticas guardadas',
      explanation:
        'Cada pregunta cuenta una sola vez, con su última respuesta. Si borra intentos, estas cifras pueden cambiar.',
      subject: (correct: number, answered: number, percent: number) =>
        `${correct} de ${answered} preguntas distintas correctas (${percent} %)`,
      topic: (title: string, name: string, correct: number, answered: number, percent: number) =>
        `${title} (${name}): ${correct} de ${answered} correctas (${percent} %)`,
      noTopic: 'Sin tema',
      reinforce: 'Conviene reforzarlo según estas prácticas.',
      look: 'Para echarle una mirada.',
      fewAnswers:
        'Con menos de 3 preguntas distintas no se puede concluir que un tema presente dificultades.',
    },
    compare: {
      title: 'Comparación de dos intentos',
      hint: 'Marque dos intentos del mismo documento para compararlos.',
      select: (at: string) => `Comparar el intento del ${dateTime(at)}`,
      score: (at: string, correct: number, answered: number, percent: number) =>
        `${dateTime(at)}: ${correct} de ${answered} correctas (${percent} %)`,
      changes: (common: number, improved: number, worsened: number) =>
        `Preguntas respondidas en los dos: ${common}. Pasaron de incorrectas a correctas: ${improved}. De correctas a incorrectas: ${worsened}.`,
      nothingShared: 'Los dos intentos no comparten preguntas sin cambios.',
    },
    detail: {
      question: (number: number) => `Pregunta ${number}`,
      right: 'Respuesta correcta.',
      wrong: 'Respuesta incorrecta.',
      chosen: (option: string) => `Su respuesta: ${option}`,
      correct: (option: string) => `La correcta es: ${option}`,
      changed:
        'Esta pregunta cambió o ya no está publicada: se conserva el resultado, no el texto.',
      missing: 'El intento no existe o ya no tiene acceso a la asignatura.',
      back: 'Volver a la práctica guardada',
    },
    remove: {
      one: (at: string) => `Borrar el intento del ${dateTime(at)}`,
      subject: 'Borrar la práctica guardada de esta asignatura',
      all: 'Borrar toda mi práctica guardada',
      oneShort: 'Borrar el intento',
      oneQuestion: '¿Borrar este intento?',
      subjectQuestion: '¿Borrar todos los intentos de esta asignatura?',
      allQuestion: '¿Borrar toda la práctica guardada, de todas las asignaturas?',
      body: 'No se puede deshacer. Las copias de seguridad pueden conservarla hasta que se renueven.',
      confirm: 'Sí, borrar',
      working: 'Borrando…',
      cancel: 'Cancelar',
      done: 'Se borró la práctica guardada.',
      unknownOutcome:
        'No se pudo confirmar el borrado. Revise la lista antes de intentarlo de nuevo.',
    },
  },
  practice: {
    title: 'Preguntas de práctica',
    shortLink: 'Preguntas',
    documentLink: (name: string) => `Preguntas de práctica de ${name}`,
    back: 'Volver a la asignatura',
    loading: 'Cargando preguntas…',
    notice:
      'Solo para material ficticio. Al generar, fragmentos del documento se envían a un servicio externo de inteligencia artificial (Google Gemini). Las respuestas pueden ser erróneas: revise cada pregunta con sus fuentes antes de publicarla. Por ahora los estudiantes no las ven.',
    noticeStudents:
      'Solo para material ficticio. Al generar, fragmentos del documento se envían a un servicio externo de inteligencia artificial (Google Gemini). Las respuestas pueden ser erróneas: revise cada pregunta con sus fuentes antes de publicarla. Los estudiantes inscriptos ven las preguntas publicadas.',
    count: 'Cantidad',
    topic: 'Tema',
    wholeDocument: 'Todo el documento',
    generate: 'Generar borradores',
    generating: 'Generando…',
    generated: (stored: number, discarded: number, duplicates: number) =>
      `Borradores generados: ${stored}. Descartados por no cumplir las reglas o por exceder la cantidad: ${discarded}.` +
      (duplicates > 0 ? ` No se agregaron porque ya estaban en el banco: ${duplicates}.` : ''),
    empty: 'Este documento todavía no tiene preguntas.',
    listLabel: 'Preguntas del documento',
    heading: (number: number) => `Pregunta ${number}`,
    states: { draft: 'Borrador', published: 'Publicada' },
    correct: '(respuesta correcta)',
    fromTopic: (title: string, from: number, to: number) =>
      `Generada del tema «${title}» (páginas ${from} a ${to})`,
    sources: (count: number) => `Fuentes (${count})`,
    page: (page: number) => `Página ${page}`,
    publish: (number: number) => `Publicar la pregunta ${number}`,
    unpublish: (number: number) => `Retirar la pregunta ${number}`,
    edit: (number: number) => `Editar la pregunta ${number}`,
    editNotice: 'Al guardar, la pregunta vuelve a borrador.',
    fieldText: 'Enunciado',
    option: (number: number) => `Opción ${number}`,
    markCorrect: (number: number) => `La opción ${number} es la correcta`,
    fieldExplanation: 'Explicación',
    save: 'Guardar cambios',
    cancel: 'Cancelar',
    reload: 'Volver a cargar las preguntas',
    remove: {
      action: (number: number) => `Eliminar la pregunta ${number}`,
      confirmQuestion: (number: number) => `¿Eliminar la pregunta ${number}?`,
      confirmBody: 'No se puede deshacer.',
      confirm: 'Eliminar',
      working: 'Eliminando…',
    },
    errors: {
      stale: 'La pregunta cambió desde que se cargó. Vuelva a cargar las preguntas.',
      not_ready: 'El documento todavía no está listo.',
      no_material: 'No hay texto del que generar preguntas en esa selección.',
      limit_reached: 'El documento alcanzaría el máximo de 100 preguntas. Elimine alguna.',
      invalidOutput: 'El servicio no devolvió preguntas utilizables. Inténtelo de nuevo.',
      blocked: 'El servicio no generó preguntas con este material.',
      incomplete: 'Complete el enunciado, las cuatro opciones y la explicación.',
    },
  },
  errors: {
    byCode: {
      UNAUTHORIZED: 'La sesión no es válida. Inicie sesión de nuevo.',
      FORBIDDEN: 'No hay permiso para realizar esta acción.',
      NOT_FOUND: 'No se encontró lo solicitado.',
      CONFLICT: 'La operación entra en conflicto con los datos existentes.',
      VALIDATION_ERROR: 'Los datos enviados no son válidos. Revise los campos.',
      INVALID_CREDENTIALS: 'Correo o contraseña incorrectos.',
      RATE_LIMITED: 'Se realizaron demasiados intentos. Espere un momento e inténtelo de nuevo.',
      SERVICE_UNAVAILABLE:
        'El servicio no está disponible en este momento. Inténtelo de nuevo más tarde.',
      PAYLOAD_TOO_LARGE: 'El archivo supera el tamaño máximo permitido.',
      UNSUPPORTED_MEDIA_TYPE: 'El tipo de archivo no es admitido. Suba un PDF, un .txt o un .md.',
      DOCUMENT_QUOTA_EXCEEDED:
        'La asignatura alcanzó el máximo de documentos. Elimine alguno para subir otro.',
      INGESTION_QUEUE_FULL:
        'El servicio está procesando muchos documentos. Inténtelo de nuevo en unos minutos.',
      REQUEST_TIMEOUT: 'La subida tardó demasiado. Compruebe la conexión e inténtelo de nuevo.',
      LLM_UNAVAILABLE: 'El asistente no está disponible en este momento. Inténtelo de nuevo.',
      LLM_BLOCKED: 'No se pudo dar una respuesta a esa pregunta. Reformúlela e inténtelo de nuevo.',
    },
    byStatus: {
      unauthorized: 'La sesión no es válida. Inicie sesión de nuevo.',
      forbidden: 'No hay permiso para realizar esta acción.',
      notFound: 'No se encontró lo solicitado.',
      conflict: 'La operación entra en conflicto con los datos existentes.',
      validation: 'Los datos enviados no son válidos. Revise los campos.',
      rateLimited: 'Se realizaron demasiados intentos. Espere un momento e inténtelo de nuevo.',
      server: 'El servicio no está disponible en este momento. Inténtelo de nuevo más tarde.',
      client: 'No se pudo completar la solicitud. Inténtelo de nuevo.',
    },
    network: 'No se pudo conectar con el servidor. Compruebe la conexión e inténtelo de nuevo.',
    timeout: 'El servidor tardó demasiado en responder. Inténtelo de nuevo.',
    unknown: 'Ocurrió un error inesperado. Inténtelo de nuevo.',
    waitSeconds: (seconds: number) => `Espere ${seconds} segundos antes de intentarlo de nuevo.`,
    rateLimitedIn: (seconds: number) =>
      `Se realizaron demasiados intentos. Espere ${seconds} segundos e inténtelo de nuevo.`,
  },
} as const
