> Detalla en esta sección los prompts principales utilizados durante la creación del proyecto, que justifiquen el uso de asistentes de código en todas las fases del ciclo de vida del desarrollo. Esperamos un máximo de 3 por sección, principalmente los de creación inicial o  los de corrección o adición de funcionalidades que consideres más relevantes.
Puedes añadir adicionalmente la conversación completa como link o archivo adjunto si así lo consideras


## Índice

1. [Descripción general del producto](#1-descripción-general-del-producto)
2. [Arquitectura del sistema](#2-arquitectura-del-sistema)
3. [Modelo de datos](#3-modelo-de-datos)
4. [Especificación de la API](#4-especificación-de-la-api)
5. [Historias de usuario](#5-historias-de-usuario)
6. [Tickets de trabajo](#6-tickets-de-trabajo)
7. [Pull requests](#7-pull-requests)

---

## 1. Descripción general del producto

**Prompt 1:**

```
En los archivos adjuntados esta la información sobre el Proyecto Final (readme.md, prompts.md y las
lecciones del máster). Ya realicé el fork y clonado en local del repo del proyecto final. Estos son
repos de ejemplo para referencia (2 completos con todos los entregables, 2 con solo la entrega 1).
La idea es darte contexto de la necesidad, no codifiques nada, quiero que me vayas consultando para
saber si entendiste correctamente y a partir de ahí vamos iterando para cumplimentar el trabajo.

Mi idea de proyecto: un agente de IA generativa diseñado para acompañar a estudiantes y tutores
durante el recorrido académico, generar interacciones de valor y ampliar las oportunidades de
aprendizaje (RAG). Debe estar disponible para varias asignaturas, permitiendo que los estudiantes
aprendan a su propio ritmo, consulten contenidos y resuelvan dudas relacionadas con sus cursos.
Cada asistente es alimentado por los docentes con la bibliografía y los contenidos de la asignatura.
Además contemplo un asistente de servicio al estudiante (matrícula, toma de ramos, titulación,
consultas académicas) y un módulo de monitoreo del aprendizaje para docentes, con integración a un
LMS tipo Moodle.
```

**Prompt 2:**

```
Quiero acotar el alcance del MVP: el foco principal va a ser el asistente académico RAG por
asignatura. La integración con Moodle queda fuera del MVP (los docentes suben material manualmente
vía la propia app). El módulo de monitoreo/analítica para docentes queda como should-have, no
obligatorio. Además quiero agregar protección de datos (GDPR) como parte del alcance.

Datos para la ficha del proyecto:
- Nombre completo: Alejandro Nicolaide
- Nombre del proyecto: AsistenteIA (descartamos "GuIA" por coincidir con un producto real existente)
- Descripción breve: un chatbot RAG diseñado para acompañar a estudiantes y tutores durante el
  recorrido académico, para generar interacciones de valor y ampliar las oportunidades de aprendizaje.
- URL del proyecto: pendiente de despliegue
- Repositorio: https://github.com/AlejandroNicolaide/AI4Devs-finalproject

Con esto, redacta el objetivo (1.1) usando un caso de uso de una institución educativa ficticia, y las
características y funcionalidades principales (1.2), incluyendo la eliminación de historial de
conversaciones como funcionalidad GDPR y dejando la analítica docente marcada como should-have.
```

---

## 2. Arquitectura del Sistema

### **2.1. Diagrama de arquitectura:**

**Prompt 1:**

```
Propón un patrón de arquitectura para el backend (FastAPI + React + Postgres/pgvector + LangChain +
Gemini). Sugiere si conviene una arquitectura por capas con Repository Pattern, cómo se comunican
frontend y backend, y justifica ventajas y déficits de la propuesta antes de escribir nada en el
README.
```

**Prompt 2:**

```
Antes de aceptar la arquitectura propuesta, revisá qué arquitectura usa realmente el repo de
referencia AI4Devs-finalproject-Example2 (README real del repo, no solo el resumen que tengo). Quiero
saber si coincide con lo que me proponés, para tomar una decisión informada y no copiar por
casualidad.
```

**Prompt 3:**

```
Confirmado el patrón (Layered Architecture + Repository Pattern + Service Layer, RAG con LangChain).
Generá el diagrama de arquitectura en formato mermaid (flowchart) mostrando frontend, capas del
backend, PostgreSQL+pgvector, y los servicios externos (Gemini, HuggingFace embeddings), y escribilo
en la sección 2.1 del readme.md junto con la justificación del patrón y sus déficits.
```

### **2.2. Descripción de componentes principales:**

**Prompt 1:**

```
A partir del diagrama de arquitectura ya definido, describe los componentes principales del sistema
(frontend, API layer, service layer -RAGService, SubjectService, ConversationService-, repository
layer, PostgreSQL+pgvector, Gemini, HuggingFace embeddings), indicando la tecnología y responsabilidad
de cada uno, para la sección 2.2 del readme.md.
```

### **2.3. Descripción de alto nivel del proyecto y estructura de ficheros**

**Prompt 1:**

```
Proponeme una estructura de carpetas para backend (FastAPI) y frontend (React+TS) que refleje las
capas ya definidas (api/services/repositories/models/schemas en backend; pages/components/hooks/
services en frontend). Explicá brevemente el propósito de cada carpeta principal y si obedece a algún
patrón específico.
```

### **2.4. Infraestructura y despliegue**

**Prompt 1:**

```
El proyecto todavía no está desplegado (estamos en la Entrega 1, solo documentación). Sugerime una
combinación de infraestructura simple y gestionada (sin Kubernetes/Terraform) para desplegar backend,
frontend y base de datos con pgvector, apta para un MVP académico, y documentala en la sección 2.4
como plan de despliegue (no como despliegue ya realizado), incluyendo un diagrama.
```

### **2.5. Seguridad**

**Prompt 1:**

```
Documenta las prácticas de seguridad del proyecto en la sección 2.5, incluyendo específicamente
protección de datos conforme a GDPR: minimización de datos, consentimiento explícito, derecho al
olvido (relacionado con la funcionalidad de borrado de historial ya definida en 1.2), cifrado en
tránsito y en reposo, retención de datos, gestión de secretos y validación de entrada.
```

### **2.6. Tests**

**Prompt 1:**

```
Como todavía no existe código (Entrega 1 es solo documentación), describe en la sección 2.6 la
estrategia de testing planificada para las próximas entregas: tests unitarios y de integración en
backend (Pytest), tests de componentes en frontend (Vitest + React Testing Library), y un test E2E
del flujo principal (Playwright) para la entrega final.
```

---

### 3. Modelo de Datos

**Prompt 1:**

```
A partir de las funcionalidades ya definidas (gestión de asignaturas y material por parte del
docente, consulta RAG por parte del estudiante, historial de conversación, borrado de historial por
GDPR), proponeme las entidades principales del modelo de datos (usuarios, asignaturas, documentos con
embeddings, conversaciones, mensajes), con sus relaciones.
```

**Prompt 2:**

```
Generá el diagrama del modelo de datos en formato mermaid (erDiagram) con el máximo detalle posible
(claves primarias, foráneas, tipos de dato, restricciones), y la descripción textual de cada entidad
(atributos, tipo, PK/FK, relaciones, restricciones unique/not null), para las secciones 3.1 y 3.2 del
readme.md. Tené en cuenta que la columna embedding debe soportar pgvector.
```

---

### 4. Especificación de la API

**Prompt 1:**

```
Definí los 3 endpoints principales de la API (máximo 3, según la plantilla) que cubran el flujo core
del producto: subida de material por parte del docente, consulta al asistente (chat RAG) por parte
del estudiante, y borrado de historial de conversación (GDPR).
```

**Prompt 2:**

```
Documenta esos 3 endpoints en formato OpenAPI (paths, requestBody, responses con sus schemas) para la
sección 4 del readme.md, agregando un ejemplo de petición y de respuesta en JSON para el endpoint de
chat.
```

---

### 5. Historias de Usuario

**Prompt 1:**

```
Documenta 3 historias de usuario principales del proyecto (una por cada endpoint/funcionalidad core ya
definida: carga de material, consulta RAG, borrado de historial GDPR), usando formato Gherkin (Dado/
Cuando/Entonces) para los criterios de aceptación, e indicando la priorización (MoSCoW) de cada una,
para la sección 5 del readme.md.
```

---

### 6. Tickets de Trabajo

**Prompt 1:**

```
Documenta 3 tickets de trabajo (uno de backend, uno de frontend, uno de base de datos) alineados con
la Historia de Usuario 2 (consulta al asistente RAG), con todo el detalle necesario para desarrollar
la tarea de inicio a fin: descripción, tareas técnicas, criterios de aceptación, estimación y
dependencias entre tickets, para la sección 6 del readme.md.
```

---

### 7. Pull Requests

**Prompt 1:**

```
Esta es la Entrega 1 (solo documentación, sin código). No corresponde documentar Pull Requests
todavía. Dejá la sección 7 del readme.md con una nota indicando que se completará a partir de la
Entrega 2, en lugar de inventar PRs ficticias.
```

---

## 8. Configuración de contexto técnico y SDD (Specboot + OpenSpec)

**Herramienta y modelo:** Claude Code (CLI), modelo Sonnet 5.5. Fase: preparación del contexto técnico del proyecto antes de la implementación (sin código de aplicación). Los prompts de las secciones 1–7 corresponden a la Entrega 1; esta sección se agregó después de ella.

**Contexto estructurado para la IA:** se adaptó Specboot (`docs/`, `ai-specs/`, punteros `CLAUDE.md`/`AGENTS.md`/`codex.md`/`GEMINI.md` hacia `docs/base-standards.md`) y se completó `openspec/config.yaml` con el contexto del producto y reglas por artefacto. No se usaron subagentes.

**Prompt 1 (resumido, no textual):**

```
Actuá como arquitecto de software senior (IA, RAG, seguridad, SDD). Adaptá la configuración de Specboot
a AsistenteIA sin generar código de aplicación. Leé los documentos del Máster, readme.md, prompts.md,
docs/, ai-specs/, AGENTS.md, CLAUDE.md y openspec/config.yaml. Trabajá en dos fases: (A) diagnóstico
sin modificar archivos, con inventario, decisiones confirmadas, inconsistencias por criticidad,
preguntas bloqueantes y plan exacto; detenete y pedí aprobación; (B) aplicá solo lo aprobado y
registrá lo relevante en prompts.md sin inventar interacciones.
```

**Resultado de la Fase A (hallazgos principales que cambiaron las decisiones):**
- Faltaba la entidad de inscripción (HU-2 exige estudiante inscrito).
- La entidad `Document` mezclaba archivo original, fragmento y embedding, y la cita admitía una sola fuente.
- Prompt injection, aislamiento por asignatura y GDPR (consentimiento, borrado total) no estaban cubiertos.
- Los `docs/` de Specboot eran de otro proyecto (Node/Prisma/Cypress/Bootstrap).
- En Windows los symlinks de Specboot quedaron como archivos de texto.

**Prompt 2 (decisión humana):**

```
aprobado con default
```

**Ajustes humanos y decisiones:**
- Se aprobó el plan con las opciones por defecto propuestas por la IA (idioma inglés en `docs/` y código, español en `readme.md`/`prompts.md`; Python 3.12, uv, ruff, mypy strict, Alembic, argon2, hnsw; Docker Compose como camino principal de ejecución).
- Tras la Fase B el usuario pidió actualizar `readme.md` (respuesta literal: "actualiza readme"). La IA alineó las secciones 2.2, 2.3, 2.5, 2.6, 3, 4, 5 (HU-1 y HU-2) y 6 (tickets 1, 2 y 3) con `docs/data-model.md` y `docs/api-spec.yml`, que siguen siendo la fuente canónica.
- El usuario aclaró que esta configuración es una prueba adicional posterior a la entrega ya realizada, por lo que no se consideran las fechas de entrega ni se crean ramas ni commits.

### 8.1 Integración de OpenSpec con Specboot

**Prompt 3 (resumido, no textual):**

```
Actuá como especialista senior en OpenSpec/Specboot/SDD. Integrá OpenSpec con los estándares y agentes de
Specboot para AsistenteIA con una única fuente de verdad por tipo de información. Verificá la versión
instalada de OpenSpec y su esquema de configuración (no asumas que los ejemplos de Specboot son compatibles),
usá solo claves soportadas, revisá CLAUDE.md y AGENTS.md sin duplicar ni contradecir, no crees symlinks sin
verificar en Windows, identificá los comandos reales instalados, validá todo y proponé el comando para
comenzar la primera funcionalidad. Sin código de aplicación.
```

**Ajustes detectados por la IA al verificar contra OpenSpec 1.15.0:**
- La clave `rules: _global`, copiada del ejemplo de Specboot (y usada por la IA en la configuración anterior), no es válida: las claves de `rules` deben ser IDs de artefacto (`proposal`, `specs`, `design`, `tasks`). Se corrigió.
- `docs/openspec-tasks-mandatory-steps.md` mencionaba comandos inexistentes (`/opsx:ff`, `/opsx:continue`); se reemplazaron por los instalados (`/opsx:propose`, `/opsx:update`).
- El flujo de trabajo de 8 pasos se documentó una sola vez en `docs/base-standards.md` §7.1 y `openspec/config.yaml` solo lo referencia.
- Durante la ejecución la IA detectó que permitir `role=teacher` en el registro público era una escalada de privilegios y lo corrigió: los docentes se crean por seed/CLI.
- Limitación detectada: no se pueden crear symlinks sin permisos de administrador, por lo que se usaron archivos puntero y copias en `.claude/` (documentado en `docs/base-standards.md` §6).

## 9. Migración a un repositorio de producto independiente (AsistenteIA)

**Herramienta y modelo:** Claude Code (CLI), modelo Sonnet 5.5. Fase: separar el trabajo de implementación del repositorio académico (`AI4Devs-finalproject`) hacia un repositorio de producto propio, sin código de aplicación. Esta sección se agregó con aprobación explícita del usuario; los prompts están resumidos, no son textuales.

**Prompt 1 (resumido, no textual):**

```
Aprobado el diagnóstico. El repositorio académico debe quedar exactamente como está (sin restore, clean,
reset, commits, push ni cambios en remotos). Preparar primero un plan para copiar el estado actual a una
carpeta hermana AsistenteIA: documentación, OpenSpec, Specboot, agentes, skills y prompts.md completo; sin
.git, repositorios anidados, logs de Playwright, dependencias ni secretos. Crear
docs/academic-requirements.md con un resumen fiel de los requisitos de LIDR. Aplicar las correcciones de
precedencia documental solo en la copia, distinguir Playwright MCP de Playwright Test (manteniendo
Playwright CLI como alternativa), establecer ramas feature/<change-name> con PR hacia main. Esperar mi
aprobación antes de copiar o inicializar Git.
```

**Prompt 2 (decisión humana, resumida):**

```
Apruebo el plan: no copiar lidr-specboot/; copiar readme.md y prompts.md completos con los cambios sin
commitear; main como rama inicial; el repositorio académico intacto; destino local AsistenteIA. Ya creé un
repositorio privado vacío en GitHub (supercentro/AsistenteIA). Ejecutá las fases A-D, inicializá Git solo en
AsistenteIA, configurá origin, y pedime aprobación antes de commit o push.
```

**Ajustes humanos y decisiones:**
- El usuario decidió no copiar `lidr-specboot/` (repositorio Git anidado) porque los componentes necesarios ya estaban instalados en `ai-specs/` y `.claude/`.
- La IA verificó la copia con hashes SHA-256 (84 archivos, 0 diferencias) y confirmó que el repositorio original conservó el mismo `HEAD` y el mismo `git status`.
- Correcciones aplicadas solo en la copia: jerarquía de precedencia documental (documentos originales del Máster > `docs/academic-requirements.md` > `docs/` técnico > `readme.md` §3-4); Playwright MCP (verificación interactiva del agente) separado de Playwright Test (suite E2E versionada) con Playwright CLI como alternativa; flujo `feature/<change-name>` → PR a `main`; `.gitignore` ampliado; URL de clonación de la guía de desarrollo actualizada.
- Divergencia a revisar por el usuario: `readme.md` y las secciones 1-8 de este archivo conservan la URL del repositorio académico (`AlejandroNicolaide/AI4Devs-finalproject`) porque son entregables históricos; no se modificaron.

## 10. Autenticación y roles (`auth-and-roles`, cambio OpenSpec 2 de 13)

**Herramienta y modelo:** Claude Code (CLI), modelo Sonnet 5.5, siguiendo el flujo OpenSpec del repositorio (`/opsx:propose` → validación estricta → `/opsx:apply` con TDD → revisión adversarial → PR → `/opsx:archive`). El contexto lo daban `CLAUDE.md` → `docs/base-standards.md` y `openspec/config.yaml`. Esta sección se agregó con aprobación explícita del usuario. Fase: implementación del backend de autenticación (usuarios, JWT, roles, consentimiento, CLI de administración); el frontend solo recibió una constante.

**Skills y subagentes usados:**
- Skill `adversarial-review`, ejecutada por la propia IA en la misma sesión que implementó (no es una revisión independiente).
- **Un subagente** de Claude Code (tipo `general-purpose`, lanzado con el parámetro `model=opus`), con contexto limpio y de solo lectura, como segunda revisión adversarial independiente.
- Skill `update-docs`: solo se aplicó su checklist a mano durante la implementación; **se invocó el skill propiamente dicho una sola vez**, al final, a petición del usuario.

**Formato de esta sección:** los bloques marcados *(fragmento textual)* son frases literales de los mensajes del usuario en la sesión; los marcados *(resumido, no textual)* son resúmenes. No se reconstruyó ninguna conversación ni se incluye la sesión completa.

### 10.1 Prompts y decisiones del usuario

**Prompt 1 — decisiones de diseño previas a la implementación (fragmentos textuales):**

```
El seed inicial contiene únicamente docente y estudiante, sin asignaturas. Debe ser explícito,
idempotente y no crear credenciales predeterminadas inseguras en producción.

El backend valida `consent_version` contra la versión vigente de la política de privacidad configurada
en el sistema. No se aceptan versiones arbitrarias.

Algoritmo HS256.
Claims sub, iat, exp, iss y aud.
Releer el rol desde PostgreSQL en cada petición autenticada.
```

**Prompt 3 — tras la primera revisión (fragmentos textuales):**

```
Incorporar rate limiting en POST /auth/register:
  - Límite inicial: 5 solicitudes/minuto por IP.
Incluir tests que comprueben el bloqueo y que la solicitud rechazada no ejecute Argon2id ni persista usuarios.

Realizar una segunda revisión adversarial en una sesión independiente de Claude Code o con otro revisor,
centrada en autenticación, autorización, rate limiting, CLI, JWT y consentimiento.
```

**Prompt 4 — tras la revisión independiente (fragmentos textuales):**

```
Restringir emails a caracteres ASCII.
Verificar si el skill de SpecBoot ya se ejecutó. Si no existe evidencia, ejecutarlo.
Autorizo el squash merge del PR #2.
```

**Otros pedidos y aprobaciones (resumido, no textual; los prompts elegidos conservan su número original):**

- Prompt 2: se aprobaron los artefactos OpenSpec (proposal, tres specs, diseño D1–D14 y tareas) y se pidió `/opsx:apply` solo para `auth-and-roles`, con TDD, pruebas unitarias y de integración, lint, tipos, auditorías y una revisión adversarial obligatoria sobre autenticación, roles, secretos, consentimiento y rate limiting, sin commit, push ni PR sin aprobación.
- Instrucciones de la IA al subagente revisor: alcance del PR #2, rutas de los artefactos y áreas de foco (autenticación, JWT, autorización, rate limiting, CLI, consentimiento, secretos y logs, migración y contratos); solo lectura (sin editar archivos, sin git que cambie estado y sin tocar la base de desarrollo); informe con ataques probados, hallazgos con severidad y evidencia, y veredicto.

### 10.2 Decisiones técnicas principales
- Argon2id (10–128 caracteres, verificación contra un hash falso cuando el email no existe), JWT HS256 con validación estricta de firma, algoritmo, emisor, audiencia exacta, `sub` canónico y expiración; el rol se relee de PostgreSQL en cada petición y nunca se emite ni se confía en un claim de rol.
- `JWT_SECRET` obligatorio en todos los entornos (≥ 32 bytes, sin marcadores de posición ni baja variedad).
- Rate limiting en memoria con la librería `limits` (login 10/min, registro 5/min por dirección de conexión), elegida frente a `slowapi` por tipado y menor acoplamiento; documentadas sus limitaciones.
- Consentimiento validado contra `PRIVACY_POLICY_VERSION`, con constante equivalente en el frontend y pruebas de consistencia; la exigencia del consentimiento vigente en `/chat` queda para el cambio 9.
- CLI `create-teacher` y `seed` fuera de la API (la contraseña nunca como argumento; seed solo en desarrollo/test y sin credenciales por defecto).

### 10.3 Correcciones y ajustes humanos / de la IA
- **Primera revisión (la propia IA):** un `name` con NUL u otro carácter de control producía un 500; el JWT aceptaba `aud` como lista, `sub` no canónico y booleanos como `iat`; el registro no tenía límite de tasa. Se corrigió todo con pruebas de regresión. Una validación defensiva de codificación agregada por la IA resultó código muerto (una mutación lo demostró) y se eliminó.
- **Segunda revisión (subagente independiente), veredicto PASS WITH GAPS:** F1 (mayor) un error SQL volcaba parámetros —email y hash Argon2id— al log del servidor; F2 (mayor) rotar `X-Forwarded-For` saltaba ambos limitadores porque Uvicorn confía por defecto en el loopback; F3 caracteres bidireccionales y separadores de línea en nombres; F4 el CLI no validaba `--name`; F5 argparse repetía el valor de `--password` en el error; F6 `maxLength` del login ausente del contrato; F7 una caída de la base devolvía 500 en lugar de 503; F8 (pregunta) emails Unicode sin normalizar. F1–F7 se corrigieron con pruebas, incluidas pruebas contra un Uvicorn real (`--no-proxy-headers`); **F8 lo resolvió el usuario**: emails solo ASCII y en minúsculas, validados en registro, login y CLI, más un check en la base de datos.
- **Errores de proceso reconocidos por la IA:** los guards de rol se escribieron junto con `get_current_user` antes de sus tests (se validaron luego por mutación); la primera revisión no detectó F1 ni F2 porque los tests usaban un cliente de prueba que no pasa por Uvicorn; el test de ventana del rate limit usa un `sleep` real porque `limits` no admite reloj inyectable; la variante interactiva de `create-teacher` solo se prueba con un prompt inyectado.

### 10.4 Resultados de validación
- Pruebas: 344 en el backend (unitarias e integración sobre PostgreSQL 15 + pgvector, incluidas pruebas con proceso real de Uvicorn y del CLI), cobertura 97 %; 3 de Vitest y 2 de Playwright en el frontend; `ruff`, `mypy --strict`, ESLint, Prettier y `tsc` limpios; `pip-audit` y `npm audit` sin vulnerabilidades; `openspec validate --strict` válido.
- Entrega: PR #2 con CI en verde (backend y frontend), squash merge `2e87864` y archivado OpenSpec `3ca9b6b` publicado en `main`.

### 10.5 Riesgos residuales (documentados en `docs/development_guide.md` y el PR)
- El rate limit en memoria se pierde al reiniciar, no se comparte entre procesos y no cubre rotación de IPv6 ni NAT compartido; detrás de un proxy todos los clientes comparten un límite hasta configurar proxies confiables.
- Los tokens no se revocan antes de expirar (60 minutos por defecto).
- El registro revela emails existentes (409, según el contrato aprobado); las contraseñas no se normalizan en Unicode.
- `APP_ENV` toma `development` por defecto y `/docs` está abierto en todos los entornos (pendiente para el cambio 13, despliegue).
- Las bases locales que aplicaron una versión previa de la migración `0002` requieren `downgrade -1` y `upgrade head`.

> Nota: el uso de IA del cambio 1 (`project-scaffold`) está en la sección 11.

## 11. Andamiaje del proyecto (`project-scaffold`, cambio OpenSpec 1 de 13)

**Herramienta y modelo:** Claude Code (CLI), modelo Sonnet 5.5, con el flujo OpenSpec del repositorio (`openspec new change`, `openspec instructions`, validación `--strict`, `/opsx:apply`, `openspec archive`). Fase: crear la base ejecutable del producto (backend, frontend, base de datos, Docker Compose, CI) antes de las funcionalidades. Esta sección se agregó con aprobación explícita del usuario y se redactó solo con evidencia verificable: los mensajes del usuario en la sesión, los informes archivados en `openspec/changes/archive/2026-10-27-project-scaffold/reports/`, el historial de Git (`e0e115a`, `d63efd5`) y el PR #1. Los bloques *(fragmento textual)* son frases literales del usuario; los *(resumido, no textual)* son resúmenes. No se usaron subagentes ni se invocó el skill `adversarial-review` en este cambio (la configuración solo lo exige para autenticación, autorización, subida, chat y datos personales); `update-docs` solo se aplicó como checklist manual.

### 11.1 Análisis del README y plan de implementación

**Prompt 1 (fragmentos textuales):**

```
Analizá íntegramente el archivo `readme.md` de este repositorio.
No modificar el alcance ni agregar funcionalidades sin mi autorización.
No implementar código todavía.
Presentar primero un plan de implementación para mi aprobación.
```

La IA leyó `readme.md`, `docs/`, `ai-specs/` y `openspec/config.yaml` y devolvió una tabla de 13 cambios en 5 etapas con dependencias, más contradicciones y vacíos detectados (por ejemplo: la HU-3 usa 403 donde el contrato dice 404; el Ticket 3 declaraba "sin dependencias" pese a depender de `subjects`; la fecha de la Entrega 2 ya había pasado).

**Prompt 2 — decisión humana (fragmentos textuales):**

```
Los recursos pertenecientes a otros usuarios deben responder 404 para evitar revelar su existencia.
El acceso al chat de una asignatura sin inscripción debe responder 403.
Utilizar SQLAlchemy síncrono para el MVP.
Mantener JWT en memoria en el frontend, sin utilizar localStorage.
Utilizar proveedores fake de LLM y embeddings para las pruebas automatizadas.
Ahora quiero comenzar exclusivamente con el primer cambio: `project-scaffold`.
```

### 11.2 Artefactos OpenSpec y ajustes del usuario

La IA creó proposal, cuatro specs (`service-health`, `api-error-handling`, `dev-environment`, `continuous-integration`), diseño (D1–D10) y 15 grupos de tareas, y los presentó antes de implementar.

**Prompt 3 — ajustes obligatorios antes de implementar (fragmentos textuales):**

```
`TEST_DATABASE_URL` debe ser obligatoria únicamente al ejecutar tests de integración, no para iniciar
el backend normalmente.
Garantizar que la base de datos de pruebas esté aislada de desarrollo y producción.
```

Del primer ajuste surgieron `APP_ENV`, la regla de CORS en producción y el guard de aislamiento de la base de pruebas (diseño D11).

### 11.3 Revisión y cierre

**Otros pedidos y aprobaciones (resumido, no textual; los prompts elegidos conservan su número original):**

- Prompt 4: revisión completa del diff contra `main` (seguridad, dependencias, configuración, migraciones y archivos no versionados); registrar en el informe final la desviación de TDD detectada en `/health` sin modificar código innecesariamente; añadir un timeout de conexión PostgreSQL de 5 segundos, configurable si corresponde, con su prueba automatizada.

### 11.4 Correcciones y hallazgos de la IA durante la implementación
- La plantilla de Vite traía React 19, TypeScript 7 y oxlint; se fijaron React 18, TypeScript 5.9 y ESLint/typescript-eslint según los estándares. ESLint quedó en la versión 9 porque la 10 choca con `eslint-plugin-jsx-a11y`.
- El puerto 5432 estaba ocupado por contenedores de otros proyectos locales: la base se publica en `127.0.0.1:5442`. Usar `localhost` colgaba las conexiones desde el host por resolverse primero a IPv6: se usa `127.0.0.1`.
- MSW 3 renombró `onUnhandledRequest` a `onUnhandledFrame`; `fileConfig` de Alembic deshabilitaba los loggers existentes y rompía un test de logs al correr toda la suite.
- La revisión del diff detectó un archivo sobrante de la plantilla (`.oxlintrc.json`), un `.gitattributes` con alcance excesivo y puertos de Docker publicados en todas las interfaces (pasaron a `127.0.0.1`).
- El timeout de conexión se agregó porque `/health` podía colgarse con una base que no responde; se probó con un servidor TCP que acepta y no contesta.
- **Desviación TDD reconocida:** el endpoint `/health` se escribió antes de sus tests de integración (el resto fue test primero); quedó registrada en el informe final archivado.

### 11.5 Resultados verificables
- 62 tests de backend (unitarios e integración sobre PostgreSQL 15 + pgvector), cobertura 98 %; 2 de Vitest y 2 de Playwright; `ruff`, `mypy --strict`, ESLint, Prettier y `tsc` limpios; `pip-audit` y `npm audit` sin vulnerabilidades; arranque limpio con `docker compose up --build`.
- PR #1 con CI en verde, squash merge `e0e115a`; archivado OpenSpec `d63efd5` con 4 specs principales (20 requisitos).

### 11.6 Riesgos residuales
- El guard de aislamiento es una convención de nombres y entorno, no una barrera de privilegios, y no frena un `alembic downgrade` manual contra la base de desarrollo.
- El timeout acota solo el establecimiento de la conexión, no la duración de las consultas.
- ESLint 9 está en desuso; las dependencias del backend usan rangos `>=` fijados por `uv.lock`.

## 12. Asignaturas e inscripciones (`subjects-and-enrollments`, cambio OpenSpec 3 de 13)

**Herramienta y modelo:** Claude Code (CLI), modelo Sonnet 5.5, con el flujo OpenSpec del repositorio (`/opsx:explore`, `/opsx:propose`, `/opsx:update`, `/opsx:apply`, `/opsx:archive`). El contexto lo daban `CLAUDE.md` → `docs/base-standards.md`, `docs/lessons-learned.md` y `docs/technical-debt.md`. Esta sección se agregó con aprobación explícita del usuario.

**Skills y subagentes usados:**
- Skills de OpenSpec `opsx:propose`, `opsx:update`, `opsx:apply` y `opsx:archive`.
- Skill `update-docs`, invocado explícitamente durante la implementación.
- **Dos subagentes** de Claude Code (tipo `general-purpose`, lanzados con `model=opus`), con contexto limpio y de solo lectura, como revisiones adversariales independientes: la primera sobre todo el cambio y la segunda, focalizada en la corrección de F6 y del contrato OpenAPI. Probaron únicamente contra la base de pruebas aislada `asistenteia_test`.

**Formato de esta sección:** los bloques marcados *(fragmento textual)* son frases literales de mensajes del usuario en la sesión; los marcados *(resumido, no textual)* son resúmenes. No se reconstruyó ninguna conversación. Las notas de trabajo están en `openspec/changes/archive/2026-10-28-subjects-and-enrollments/reports/2026-10-28-ai-usage-notes.md`.

### 12.1 Prompts y decisiones del usuario

**Prompt 1 — aprobación del plan, decisiones D1–D12 (fragmentos textuales):**

```
D1: devolver 404 para asignaturas de otros docentes; 403 para roles incorrectos.
D8: mantener listados sin paginacion durante el MVP y registrar TD-016 como deuda tecnica.
```

**Prompt 3 — resumido, no textual:** el usuario aprobó los ajustes B1–B10 derivados de `docs/lessons-learned.md` (evidencia TDD, revisión independiente, pruebas con entradas extremas y protección de logs, trazabilidad entre especificaciones y contrato), y que la corrección de la ruta de los informes de OpenSpec se publicara en un PR aparte antes de implementar.

**Prompt 5 — revisión final del PR #5 (fragmento textual, más resumen):**

```
Apruebo realizar una última corrección antes del merge.
```

*(Resumido, no textual:)* resolver F6 pasando `teacher_id` al repositorio con una restricción de titularidad en el SQL, mantener TD-018 abierto sin tocar el validador compartido, investigar la ausencia de `maxLength` del email en el OpenAPI generado y repetir una revisión independiente focalizada.

**Otros pedidos y aprobaciones (resumido, no textual; los prompts elegidos conservan su número original):**

- Prompt 2: mantener los nombres de asignaturas sensibles a mayúsculas, según el modelo aprobado, y aceptar como riesgo residual del MVP que la inscripción por email permite distinguir estudiantes registrados.
- Prompt 4: se aprobó implementar mediante el workflow oficial de OpenSpec y los estándares del proyecto, con evidencia de las pruebas fallidas, pruebas negativas y de concurrencia, protección de datos sensibles en errores y logs, revisión independiente y actualización del PR #5, deteniéndose antes de pedir el merge.
- Prompt 6: se autorizó cerrar la feature 3, terminar de publicar el archivado y preparar la actualización de `prompts.md`.
- Instrucciones de la IA a los subagentes revisores: alcance del diff, fuentes y áreas a atacar (aislamiento entre docentes y estudiantes, 404 idénticos, entradas extremas, concurrencia, migración y fugas en logs); prohibido editar el repositorio y tocar la base de desarrollo; informe con severidades y veredicto.

### 12.2 Decisiones técnicas principales
- Repositorios con alcance por actor: ninguna lectura ni borrado sin el usuario autenticado; el rol se comprueba antes que la titularidad (403 antes que 404) y una asignatura ajena responde el mismo 404 que una inexistente.
- Un email desconocido y el de una cuenta que no es estudiante devuelven el mismo 404 sin eco del email; no hay preinscripción.
- 409 para nombre de asignatura duplicado por docente (sensible a mayúsculas) y para inscripción duplicada; savepoints que convierten las violaciones únicas y de clave foránea en errores controlados.
- Migración `0003`: `ON DELETE CASCADE` en las inscripciones y `RESTRICT` para el docente con asignaturas.
- Validadores de nombre, descripción y email extraídos a `schemas/validators.py` sin cambiar el comportamiento de registro, login ni CLI.
- Listados sin paginación (TD-016); la inscripción por email revela qué emails son estudiantes (TD-017, riesgo aceptado).

### 12.3 Correcciones, desviaciones y hallazgos
- **Evidencia TDD:** se registró la ejecución fallida de cada grupo antes de implementar (`reports/2026-10-28-tdd-evidence.md`). No hubo desviaciones del orden. Hubo pruebas que pasaban antes de implementar porque esperaban un 404 (2 en las asignaturas y 7 en las inscripciones), y se compensaron con las pruebas de éxito y con comprobaciones por mutación.
- **Primera revisión independiente (PASS WITH GAPS, sin bloqueantes ni mayores):** F1 (menor) la carrera de borrado devolvía "Resource not found" en vez de "Student not found", corregido; F2 (menor) una descripción en blanco se guardaba como cadena vacía, ahora se recorta y pasa a null; F3 y F4 (menores) el validador compartido recorta espacios Unicode antes de comprobar ASCII y la lista bidi omite U+061C, registrados como TD-018 y sin tocar; F5 (menor) código muerto en un test, eliminado; F6 (pregunta) `EnrollmentRepository.add` no recibía el actor.
- **Corrección final de F6 (decisión del usuario):** `add(subject_id, teacher_id, student_id)` inserta con `INSERT ... SELECT` desde la asignatura del docente titular; el servicio conserva su comprobación. Tests escritos antes (13 fallos iniciales), una prueba de concurrencia con 12 hilos (1 creada, 6 respuestas 404, 5 conflictos) y una mutación detectada por 4 pruebas.
- **Contrato OpenAPI:** el `maxLength: 255` del email faltaba porque el límite vive en un validador. Se añadió a `json_schema_extra`, que solo afecta al esquema generado. Una prueba confirma que la validación no cambia.
- **Segunda revisión independiente (focalizada en F6 y el contrato):** PASS, sin hallazgos mayores ni bloqueantes; dos observaciones menores aceptadas y un test adicional de reutilización de sesión.
- **Incidentes de herramientas y de proceso (reconocidos por la IA):**
  - Las secuencias de escape Unicode y los saltos de línea escritos con barra invertida se colapsaron en heredocs y en la herramienta de escritura; se detectó escaneando caracteres no ASCII y se reconstruyó con puntos de código explícitos.
  - El contenedor de desarrollo ejecutó un `alembic downgrade -1` porque su imagen no incluía la migración `0003`; la base tenía 0 usuarios y no se perdieron datos. Quedó documentado en la guía de desarrollo y en la lección L15.
  - Una prueba de protección de logs pasaba en vacío por un marcador mal elegido; se corrigió y se comprobó que solo falla si se quitan a la vez `hide_parameters` y el middleware que oculta el traceback.
  - Se actualizaron dos pruebas existentes (seed y downgrade de `0002`) por la aparición de las nuevas tablas, manteniendo su intención.

### 12.4 Resultados de validación
- 488 pruebas de backend (344 antes del cambio), cobertura 98 % (servicios 100 %), `ruff`, `ruff format --check` y `mypy --strict` limpios, `alembic check` limpio, `pip-audit` y `npm audit` sin vulnerabilidades.
- 13 mutaciones sobre filtros por actor y comprobaciones de titularidad, todas detectadas.
- 40 casos con curl contra la pila real de Docker Compose y regresión del frontend (3 de Vitest, 2 de Playwright).
- `openspec validate --all --strict`: 9 de 9.
- Entrega: PR #5 con CI en verde, squash merge `9e50724` y archivado `2e25ddf` publicado en `main`.

### 12.5 Riesgos residuales
- TD-016: listados sin paginación.
- TD-017: la inscripción por email permite a un docente distinguir estudiantes registrados.
- TD-018: el validador compartido recorta espacios Unicode antes de comprobar ASCII y omite U+061C; pendiente de aprobación, porque afecta a registro y login.
- `alembic check` sigue siendo un paso manual, fuera de la CI.

## 13. Base del frontend (`frontend-foundation`, cambio OpenSpec 4 de 13)

**Herramienta y modelo:** Claude Code (CLI), modelo Sonnet 5.5, con el flujo OpenSpec del repositorio (`/opsx:explore`, `/opsx:propose`, `/opsx:apply`, `/opsx:archive`). El contexto lo daban `CLAUDE.md` → `docs/base-standards.md`, `docs/frontend-standards.md`, `docs/lessons-learned.md` y `docs/technical-debt.md`. Esta sección se agregó con aprobación explícita del usuario.

**Skills y subagentes usados:**
- Skills de OpenSpec `opsx:explore`, `opsx:propose`, `opsx:apply` y `opsx:archive`.
- Skill `update-docs`, invocado explícitamente durante la implementación.
- **Dos subagentes** de Claude Code (tipo `general-purpose`, `model=opus`), con contexto limpio y de solo lectura, como revisiones adversariales independientes: la primera sobre todo el cambio y la segunda, focalizada en la corrección de CORS (TD-021).
- Playwright MCP (navegador real) para la verificación interactiva contra el stack de Docker Compose.

**Formato de esta sección:** los bloques marcados *(fragmento textual)* son frases literales de mensajes del usuario; los marcados *(resumido, no textual)* son resúmenes. No se reconstruyó ninguna conversación. Las notas de trabajo están en `openspec/changes/archive/2026-10-28-frontend-foundation/reports/2026-10-28-ai-usage-notes.md`.

### 13.1 Prompts y decisiones del usuario

**Prompt 2 — aprobación de diseño, decisiones D1–D9 (fragmentos textuales):**

```
Documentar que este alcance se define mediante las decisiones actuales del proyecto y no mediante una especificación preexistente.
D2: sesión exclusivamente en memoria. Recargar la página requiere volver a iniciar sesión. Gestionar expiración automática del token.
D3: obtener usuario y rol mediante GET /users/me. El backend es la autoridad sobre permisos.
```

**Prompt 3 — ajustes a la planificación (fragmentos textuales):**

```
Registrar TD-019 diferenciando la pérdida de sesión al recargar del riesgo de exposición ante XSS.
Corregir los campos `required` únicamente cuando la evidencia confirme que son obligatorios.
```

**Prompt 5 — aprobación con condición (fragmentos textuales):**

```
Apruebo la implementación de `frontend-foundation`, condicionada a resolver TD-021 antes del squash merge.
Autorizo finalizar la feature 4 mediante squash merge y archivado OpenSpec.
```

**Otros pedidos y aprobaciones (resumido, no textual; los prompts elegidos conservan su número original):**

- Prompt 1: análisis de solo lectura de la feature 4 (alcance, dependencias, decisiones por aprobar, riesgos y arquitectura frontend). El alcance no estaba escrito en ningún artefacto, así que lo propuso la IA y se aprobó.
- Prompt 4: se autorizó publicar la planificación en un PR sin merge e implementar con TDD, pruebas contra backend real (autenticación, CORS, `Authorization`, 401 y expiración), revisión adversarial independiente y `update-docs`; las modificaciones temporales de JWT, solo en un entorno de pruebas aislado.
- Instrucciones de la IA a los subagentes revisores: alcance del diff, fuentes y áreas a atacar (exposición del token, ciclo de vida de la sesión, redirecciones abiertas, mensajes de error, entradas extremas, aislamiento de caché entre usuarios, CI y, en la segunda revisión, la política CORS antes y después); prohibido editar el repositorio y tocar la base de desarrollo; informe con severidades y veredicto.

### 13.2 Decisiones técnicas principales
- Sesión solo en memoria (un único almacén en `lib/session.ts`), sin `localStorage`, `sessionStorage`, cookies ni URL; expira por temporizador y por comprobación del reloj antes de cada petición; un 401 en una petición protegida la cierra una sola vez.
- El rol sale de `GET /users/me` y el token nunca se decodifica; las guardas de ruta son una capa de usabilidad y el backend sigue siendo la autoridad.
- Cliente Axios con `ApiError`: el mensaje en español se elige por `code`, nunca se muestra ni registra el texto del servidor; React Query sin reintentos en 4xx y caché por usuario.
- Tipos generados desde `docs/api-spec.yml` con `openapi-typescript`, con verificación en CI; formularios con React Hook Form y Zod.
- Alcance: login, registro de estudiantes, rutas protegidas por rol, shell y listado de asignaturas de solo lectura; sin gestión de asignaturas, documentos, chat ni consentimiento.

### 13.3 Correcciones, desviaciones y hallazgos
- **Evidencia TDD:** fallo previo registrado por grupo. Desviaciones: una sola ejecución roja combinada para los grupos 5 a 7 y el E2E con mocks escrito después de la UI; compensadas con 20 mutaciones de guardas (19 detectadas, 1 equivalente).
- **Hallazgos al ejecutar contra el navegador real:** un desborde horizontal a 320 px con nombres largos (corregido) y que `Retry-After` no llegaba al navegador por la configuración CORS del backend (TD-021).
- **Contrato:** el OpenAPI real confirmó los campos `required` de `User` y `Subject.description`; solo se añadieron esos.
- **Revisión independiente 1 (PASS WITH GAPS, sin bloqueantes ni mayores):** un 401 tardío de una sesión anterior cerraba la sesión del usuario siguiente; el filtro de destino de retorno no resolvía mayúsculas, `..` ni codificación porcentual; el siguiente usuario volvía a la página del anterior tras cerrar sesión; `LoginRequest` estaba escrito a mano; faltaban pruebas de teclado y de otros casos. Todo corregido con tests primero.
- **TD-021 (decisión del usuario):** `expose_headers=["Retry-After"]` en el middleware CORS, con test previo que fallaba, comprobación con curl y en Chrome real ("Espere 47 segundos") y revisión focalizada (PASS WITH GAPS; los huecos eran de documentación y de un test que no fijaba métodos ni `max-age`).
- **Incidentes de herramientas y de proceso (reconocidos por la IA):** el intérprete de comandos colapsó barras invertidas y rechazó heredocs con apóstrofes (se usaron la herramienta de escritura y `String.fromCharCode`); el contenedor de frontend conservó el volumen anónimo de `node_modules` tras añadir dependencias (hace falta `docker compose up -d --build -V frontend`); un intento de ejecutar un comando de reversión innecesario fue bloqueado y no se ejecutó; el primer proceso aislado de Uvicorn sobrevivió a la orden de detención y hubo que cerrarlo por su puerto.

### 13.4 Resultados de validación
- 236 pruebas de frontend (cobertura de sentencias 95,9 %, umbral de 70 % en componentes y hooks comprobado), 11 E2E con mocks en CI, una spec condicionada contra el backend real con 6 casos (5 ejecutados contra el stack de Compose, incluido un 429 real que muestra los segundos; la expiración con `JWT_EXPIRE_MINUTES=1` se ejecutó antes en un entorno aislado y pasó), 20 de 20 casos con curl y verificación interactiva con Playwright MCP.
- Backend: 494 pruebas, cobertura 98 %, `ruff`, `mypy --strict` y `pip-audit` limpios. Frontend: lint, Prettier, `tsc`, `check:api-types`, build y `npm audit` limpios. `openspec validate --all --strict`: 12 de 12 tras el archivado.
- Entrega: PR #6 con CI en verde y squash merge `e603ea4` y archivado `09f741e` publicado en `main`.

### 13.5 Riesgos residuales
- TD-019: (a) la sesión se pierde al recargar la página y (b) el token en memoria queda expuesto ante XSS; se registraron por separado.
- TD-020: el E2E con mocks puede divergir del backend real; se revisa en el cambio 12.
- TD-021 quedó resuelto. `alembic check` sigue siendo un paso manual fuera del CI.


## 14. Esquema de documentos y búsqueda vectorial (`documents-schema-pgvector`, cambio OpenSpec 5 de 13)

**Herramienta y modelo:** Claude Code (CLI), modelo Sonnet 5.5, con el flujo OpenSpec del repositorio (`/opsx:explore`, `/opsx:propose`, `/opsx:apply`, `/opsx:archive`). El contexto lo daban `CLAUDE.md` → `docs/base-standards.md`, `docs/backend-standards.md`, `docs/lessons-learned.md` y `docs/technical-debt.md`. Esta sección se agregó con aprobación explícita del usuario.

**Skills y subagentes usados:**
- Skills de OpenSpec `opsx:explore`, `opsx:propose`, `opsx:apply` y `opsx:archive`.
- Skills `adversarial-review` y `update-docs`.
- **Un subagente** de Claude Code (tipo `Explore`, `model=opus`), con contexto limpio y de solo lectura, como revisor adversarial independiente, en cuatro pasadas: la revisión del grupo 11 (revisión 1 y revisión 2 de las correcciones) y la revisión focalizada de las correcciones F5, F7 y F8 (pasada 1 y pasada 2). La IA le dio el alcance, las áreas a atacar y las restricciones, y ninguna de sus propias conclusiones.

**Formato de esta sección:** los bloques marcados *(fragmento textual)* son frases literales de mensajes del usuario, copiadas del registro `openspec/changes/archive/2026-11-08-documents-schema-pgvector/reports/2026-11-08-user-prompts-verbatim.md` (20 mensajes extraídos de forma mecánica de la transcripción de la sesión, entradas A1 a A20); los marcados *(resumido, no textual)* son resúmenes de la IA. No se reconstruyó ninguna conversación. El mensaje A18 llegó a la sesión cortado en su última sección y así está registrado. Las notas de trabajo por grupo están en `…/reports/2026-11-07-ai-usage-notes.md` (resúmenes) y el cierre del grupo 0 en `…/reports/2026-11-08-group-0-baseline.md`.

### 14.1 Prompts y decisiones del usuario

**Prompt 2 — aprobación de diseño, decisiones D1–D9 (A2, fragmentos textuales):**

```
No implementar ingesta, extracción, chunking, generación de embeddings, endpoints de documentos ni chat/RAG.
D1: usar FK compuesta para impedir inconsistencias entre documento, chunk y asignatura. Incorporar la restricción UNIQUE necesaria.
```

**Prompt 5 — resolución de las incidencias I1–I4 y grupo 2 (A5, fragmento textual, más resumen):**

```
Prohibir el registro de `exc.orig` y SQL con parámetros que puedan revelar embeddings o contenido documental.
```

*(Resumido, no textual:)* decidió mantener `alembic check` y ampliar los tests de migración con consultas al catálogo (I1), y pidió definir los límites numéricos de los embeddings únicamente con evidencia reproducible de un experimento aislado (I3).

**Prompt 16 — resolución de la revisión (A16, fragmentos textuales):**

```
No inventar prompts ni completar huecos con reconstrucciones de memoria.
No registrar secretos en documentos.
```

*(Resumido, no textual:)* corregir F5, F7 y F8 con TDD y revisión independiente focalizada, aceptar F6 como TD-027 y presentar el texto de F9 sin cambiar el enum, y ejecutar el grupo 0 con evidencia.

**Otros pedidos y aprobaciones (resumido, no textual; los prompts elegidos conservan su número original):**

- Numeración: en el registro textual citado arriba, el prompt N es la entrada AN (A1 a A20).
- Prompts 1, 3 y 4: análisis de la feature 5 con OpenSpec como fuente de verdad; aprobación condicionada de D1–D11 (mantener `vector(384)`, el aislamiento por actor dentro del SQL y la búsqueda exacta como referencia funcional del MVP); planificación en un PR sin merge y ejecución solo del grupo 1 (spike), con PostgreSQL y entorno Python desechables y aislados.
- Prompts 6 a 13: un grupo autorizado por vez, deteniéndose antes del siguiente. Detenerse si HNSW reducía el recall o entregaba resultados incompletos; registrar como deuda que HNSW no se usa y dejar su evaluación para el cambio 12; no aplicar la migración 0004 a la base de desarrollo fuera de la tarea 8.1 ni ejecutar un downgrade destructivo; no tratar `/tmp` del contenedor como almacenamiento duradero; documentar un Compose temporal para cuando los puertos 8000 y 5173 estén ocupados, sin cambiar los puertos por defecto.
- Prompts 14 y 15: revisión independiente por un subagente de contexto limpio y solo lectura, TDD para toda corrección funcional, solo un relevamiento (sin ejecutar) de las tareas pendientes del grupo 0, y espera del informe.
- Prompts 17 a 20: sobre los hallazgos F9, F12 y N3, no modificar la migración 0004 ni crear una 0005; detenerse si no se podía garantizar almacenamiento persistente; no reescribir el historial de Git; no comenzar la feature 6; squash merge sin borrar ramas; publicar el archivado y esta sección sin inventar prompts ni reconstruir conversaciones.
- Instrucciones de la IA al subagente revisor: alcance del diff y de la base de datos, fuentes y áreas a atacar (aislamiento, autorización en SQL, vectores extremos, fugas de errores y de logs, concurrencia, reversibilidad de la migración y planes con EXPLAIN); prohibido editar el repositorio y tocar la base de desarrollo; informe con bloqueantes, mayores, menores y riesgos aceptables.

### 14.2 Decisiones técnicas principales
- Tablas `documents` y `document_chunks` con clave foránea compuesta `(document_id, subject_id)` hacia `documents(id, subject_id)` (D1), CHECK de contenido no vacío y de la norma del embedding, y índices B-tree más un índice HNSW coseno (`m=16`, `ef_construction=64`).
- `ChunkRepository.find_similar(actor, subject_id, query_embedding, top_k)`: autorización dentro del SQL (estudiante matriculado o docente titular), solo documentos `ready`, orden por distancia y luego por id de chunk; actor no autorizado, asignatura desconocida o rol desconocido devuelven lista vacía sin error (D2, D11).
- Búsqueda exacta filtrada por asignatura como referencia funcional; el HNSW existe pero el plan no lo usa (TD-022). No se tocaron parámetros del planificador ni de pgvector.
- Validación compartida con la futura ingesta: 384 componentes finitos, norma entre `1e-6` y `1e6` medida sobre los valores en precisión simple con margen relativo de `1e-12`, `top_k` de 1 a 50, ids de asignatura y de actor como UUID; los mensajes de error no contienen valores (D8).
- Imagen `pgvector/pgvector:0.8.7-pg15` fijada en Compose y en CI; paquete Python `pgvector 0.5.1`.

### 14.3 Correcciones, desviaciones y hallazgos
- **Evidencia TDD:** fallo previo registrado por grupo y tablas de mutaciones (por ejemplo 13 de 13 mutaciones de `find_similar` detectadas y 10 de 10 en la corrección final de F5, F7 y F8). Desviaciones registradas en `…/reports/2026-10-28-tdd-evidence.md`.
- **Incidencias del spike (I1–I4):** `alembic check` no ve el operador HNSW, los CHECK ni las cascadas (se amplió con consultas al catálogo); riesgo de fuga de datos por errores de SQL; extensión de pgvector y magnitud de los embeddings (pgvector 0.8.7 devuelve `NaN` o distancias erróneas para magnitudes extremas).
- **Revisión independiente 1 (grupo 11, FAIL por un mayor):** el diseño prometía que `find_similar` traduce errores de base de datos y el código los propaga; se corrigió el artefacto (el usuario confirmó no introducir un tipo de error nuevo). También: un test de logs que no veía el embedding, un entero enorme y una secuencia con longitud falsa que escapaban del error controlado, y una contraseña desechable en un script (se lee ahora del entorno).
- **Revisión 2 (PASS WITH GAPS):** dos hallazgos menores adicionales (un `int` cuya conversión a `float` falla; numeración duplicada), corregidos; la contraseña desechable en el historial se aceptó (N3).
- **Correcciones decididas por el usuario tras la revisión:**
  - F5: el helper y el CHECK `vector_norm` discrepaban en los bordes; se corrigió con TDD y la revisión focalizada halló que la primera corrección era incompleta (valores en puntos medios de float32: 167 de 3.000 vectores; orden de suma de pgvector: 47 de 240); la corrección final devuelve los valores en precisión simple y añade el margen de `1e-12`. La garantía es unidireccional: si el helper acepta, el CHECK acepta.
  - F7: `find_similar` verifica el rol almacenado del usuario dentro del SQL; tests con roles falsos y cambiados en la base.
  - F8: un `subject_id` que no es UUID se rechaza antes del SQL (el revisor halló lo mismo en `actor.user_id`, también corregido).
  - Revisión focalizada: PASS WITH GAPS y luego PASS.
- **Grupo 0:** las tareas 0.1 a 0.4 no se ejecutaron al inicio; se cerraron al final con evidencia de Git, la línea base tomada en el grupo 2 (desviación cronológica registrada) y los prompts literales extraídos de la transcripción.
- **Incidentes de herramientas y de proceso (reconocidos por la IA):** una consulta de solo lectura al contenedor de otro proyecto antes de corregir el destino; la cuenta de GitHub CLI activa era otra y hubo que cambiarla a `supercentro`; los puertos 8000 y 5173 pertenecen a otro proyecto (se usaron 18000 y 15173 con un archivo de Compose fuera del repositorio); un script escribió un carácter de control en una ruta de un informe y se corrigió en un commit aparte; un permiso denegado de forma transitoria se reintentó una vez.

### 14.4 Resultados de validación
- Backend: 712 pruebas, cobertura de `app` 98 %, `ruff`, `ruff format --check`, `mypy --strict` (107 archivos) y `pip-audit` limpios. Frontend sin cambios (236 pruebas, 11 E2E con mocks pasan y 6 se saltan, `npm audit` sin vulnerabilidades).
- Migración `0004`: subida, `alembic check`, bajada a `0003` y subida en una base descartable; la base de desarrollo quedó en `0004` sin filas y con el esquema idéntico antes y después de la verificación final.
- `openspec validate --all --strict`: 14 de 14 tras el archivado.
- Entrega: PR #7 con CI en verde, squash merge `af7a2e2` y archivado `ab22f42` publicado en `main`; 47 de 47 tareas.

### 14.5 Riesgos residuales
- TD-022 (HNSW sin uso), TD-023 (sin cuota ni `statement_timeout`), TD-025 (parámetros HNSW) y TD-026 (sin guarda automática del plan): abiertas, a evaluar en los cambios 6 y 12. TD-024 (dimensión fija y supuestos del margen de F5), TD-027 (contenido que parece vacío) y TD-028 (enum `document_status` preexistente): aceptadas.
- El respaldo previo a `0004` tiene una única copia persistente en un disco local, fuera del repositorio; y una contraseña desechable de un contenedor del spike permanece en el historial de git (commit `f61ce6d`), sin uso en el proyecto.

---

## 15. Ingesta de documentos (`document-ingestion`, cambio OpenSpec 6 de 13)

**Herramienta y modelo:** Claude Code (CLI), modelo Sonnet 5.5, con el flujo OpenSpec 1.15.0 del repositorio (`/opsx:explore`, `/opsx:propose`, `/opsx:update`, `/opsx:apply`, `/opsx:archive`). El contexto lo daban `CLAUDE.md` → `docs/base-standards.md`, `docs/backend-standards.md`, `docs/lessons-learned.md` y `docs/technical-debt.md`. Esta sección se agregó con la autorización explícita del usuario (mensaje de la transcripción, línea 28830) y se revisa en el PR de documentación correspondiente.

**Skills y subagentes usados:**
- Skills de OpenSpec `opsx:explore`, `opsx:propose`, `opsx:update`, `opsx:apply` y `opsx:archive`.
- Skills `adversarial-review` y `update-docs`.
- **Tres subagentes** de Claude Code, de contexto limpio y solo lectura, como revisores adversariales independientes del grupo 16 (informes `2026-11-11-independent-review.md` sobre el HEAD `172288a`, y las secciones 6 y 9.3 de `2026-11-11-second-review-and-corrections.md` sobre `a9a489d` y sobre el cierre de S-01). La IA les dio el alcance, las áreas a atacar y las restricciones; ninguna de sus conclusiones. No se afirma aquí el uso de otros subagentes: los informes archivados no lo documentan.

**Formato de esta sección:** los bloques marcados *(fragmento textual)* son frases literales de mensajes del usuario, comprobadas por una búsqueda exacta contra la transcripción de la sesión (`~/.claude/projects/<proyecto>/37b9475e-8000-414a-a563-2a3020e73979.jsonl`, fuera del repositorio) y citadas con el número de línea y la fecha; los marcados *(resumido, no textual)* son resúmenes de la IA. Los mensajes completos de las etapas iniciales (exploración, decisiones, spike y grupos 0 y 3) están en `openspec/changes/archive/2026-11-11-document-ingestion/reports/2026-11-09-user-prompts-verbatim.md`; los de los grupos 4 a 17 y de las revisiones solo existen en la transcripción, y de ellos se citan únicamente fragmentos de los tres prompts elegidos como representativos. No se reconstruyó ninguna conversación ni se completó ningún mensaje. En la mayoría de los pasos el usuario autorizó un solo grupo, la IA informó y se detuvo a esperar la aprobación siguiente; la lista de prompts es una selección, no el registro completo.

### 15.1 Prompts y decisiones del usuario

**Prompt 2 — aprobación de la exploración, decisiones D1–D10 (transcripción, línea 14371, 2026-11-08; fragmento textual):**

```
D1: Diseñar un worker separado del proceso HTTP y una cola persistente en PostgreSQL.
D4: Utilizar el modelo real en ejecución local. Permitir Embedder falso únicamente en tests y entornos explícitamente controlados; nunca como fallback silencioso.
```

**Prompt 4 — endurecimiento de secretos del worker (transcripción, línea 24097, 2026-11-10; fragmento textual):**

```
Investigar por qué el servicio worker recibe JWT_SECRET y las demás variables del backend.
```

**Prompt 6 — S-01: corregir, no aceptar como deuda (transcripción, línea 25958, 2026-11-11; fragmento textual):**

```
Resolver el caso de un carácter visible seguido de aproximadamente 2.000.000 de caracteres invisibles que genera un solo chunk y consume unos 33 segundos.
```

**Otros pedidos y aprobaciones (resumido, no textual; los prompts elegidos conservan su número original):**

- Prompt 1: autorizar exclusivamente la exploración de la feature 6.
- Prompt 3: modelo `paraphrase-multilingual-MiniLM-L12-v2`, revisión fija y sin red; chunking de 100 tokens con solape 20.
- Prompt 5: solo la tarea 16.2 (correcciones acotadas de R-01, R-02 y R-06), actualización de la deuda técnica y segunda revisión independiente.
- Prompts 7 y 8: aceptación provisional del riesgo residual de unos 44 s (TD-034), solo para el MVP controlado y sin un timeout arbitrario de chunking; T-01 aceptado como riesgo residual (opción A), solo para el MVP controlado y sujeto a verificar y documentar su alcance.
- Prompts 9 y 10: probar para Dependabot #1 (TD-036) un override de `minimatch` 11.0.8 limitado a la cadena transitiva afectada; investigar y corregir solo la intermitencia del test `test_no_transaction_lock_orld_runs`, detectada en el CI posterior al archive.
- Instrucciones de la IA a los subagentes revisores: alcance del diff y de la base de datos; OpenSpec, `backend/app`, migración 0005, Docker, CI y deuda técnica; áreas a atacar (autorización, subida y límites, PDF hostil, cola y concurrencia, recuperación del worker, fugas de secretos y de logs, reversibilidad); prohibido editar el repositorio y tocar la base de desarrollo; recursos desechables propios; informe por severidad y veredicto. La segunda y la tercera revisión recibieron además la lista de correcciones a verificar.

### 15.2 Decisiones técnicas principales
- **Arquitectura (D1–D10):** worker separado (`python -m app.worker`) y cola persistente en PostgreSQL (`ingestion_jobs`: lease de 120 s con renovación, fencing por token de reclamo, hasta 3 intentos, deadline de 600 s, `FOR UPDATE SKIP LOCKED`); el documento y el trabajo se confirman con un `commit()` explícito antes de responder `202` (L24); catálogo cerrado de 12 códigos de fallo; los bytes subidos viven en `ingestion_jobs.payload` solo hasta que el documento es terminal (TD-029, L22).
- **Modelo y chunking:** `paraphrase-multilingual-MiniLM-L12-v2` local, revisión fija y sin red, 384 dimensiones, sin `FakeEmbedder` como respaldo; chunking de 100 tokens con solape 20, límite efectivo de 128 tokens, tope de 2.000 chunks por documento y 50 documentos por asignatura.
- **Límites y aislamiento:** cola de 100 trabajos y 200 MB, 4 subidas simultáneas, plazos de subida de 120 s totales y 20 s sin progreso; el PDF se analiza en un proceso hijo con límites (768 MB, 20 s de CPU, 30 s de reloj, 8 MB de salida, 300 páginas), solo en Linux (TD-030: acotado, no absoluto).
- **Endurecimiento previo a la revisión adversarial:** `WorkerSettings` separado de `Settings`, y un archivo de entorno por servicio (`backend/.env`, `backend/.env.worker`, `backend/.env.db`) para que el worker no reciba `JWT_SECRET`.
- **Correcciones de la revisión:** chunking acotado por ventanas de 20.000 caracteres con comprobación del deadline dentro del chunking (R-01); `restart: unless-stopped` más un healthcheck con baliza que reinicia al worker bloqueado (R-02); montaje de solo lectura del código del worker (R-06); el normalizador conserva como máximo 16 caracteres seguidos sin contenido (S-01).
- **Riesgos aceptados por el usuario para el MVP controlado:** el residuo de unos 44 s de ocupación del worker y T-01 (TD-034, sin timeout arbitrario de chunking), el limitador de subidas en memoria (TD-035) y el aislamiento de PDF acotado (TD-030).

### 15.3 Correcciones, desviaciones y hallazgos
- **Evidencia TDD y mutación:** cada grupo registró su fallo previo (por ejemplo, errores de colección por `ModuleNotFoundError` antes de crear `loaders`, `ingestion_job_repository` e `ingestion_service`) y la verificación con mutaciones restauradas byte a byte: 25 mutaciones en embedder, normalizador y chunker; 56 en loaders y proceso hijo; unas 50 en los repositorios; 45 en servicio, worker y motor; 56 en subida y endpoints; 27 en las correcciones R-01/R-02/R-06; y 14 válidas más 3 adicionales en S-01 (todas detectadas). Los informes registran los supervivientes y los tests añadidos para matarlos, y un mutante equivalente que se resolvió eliminando código muerto.
- **Revisión adversarial 1 (HEAD `172288a`, PASS WITH GAPS):** sin hallazgos Critical ni High; dos Medium: R-01 (un texto sin separadores de 2.000.000 de caracteres mantenía al único worker ocupado de 31 a 65 s) y R-02 (sin reinicio ni healthcheck del worker); además R-06 y los riesgos R-03 a R-05 (documentados como aceptados).
- **Revisión 2 (`a9a489d`, PASS WITH GAPS):** R-01 parcialmente resuelto (de 11–59 s a 2,7–5,5 s), R-02 y R-06 resueltos; nuevo S-01 (un carácter visible más unos 2.000.000 invisibles, unos 33 s); S-02 y S-04 a S-07 menores, corregidos o documentados.
- **Revisión 3 (cierre de S-01, PASS WITH GAPS):** reprodujo los tiempos (de 17–65 s a 0,16–0,55 s), hizo 150.000 entradas aleatorias sin excepciones y halló T-01 (U+FFFD y U+2581, unos 36 s, igual que antes), T-02 a T-04 (cifras, texto de la guía y tests que fijaran el valor 16), corregidos, y T-05 (la aceptación no constaba en este archivo; se citó en TD-034).
- **Dependabot #1 (TD-036):** un override acotado de `minimatch` 11.0.8 bajo `typescript-estree`, con `npm ci`, `npm audit`, lint, tipos, tests, build y Playwright; GitHub cerró la alerta como `fixed` tras el merge.
- **Test intermitente tras el archivado (TD-037, L28):** el CI de `main` falló una vez en un test de locks porque la sonda contaba los locks de toda la base; se reprodujo con un `VACUUM` concurrente (15 de 25 ejecuciones) y se acotó la sonda al servicio bajo prueba (25 de 25).
- **Incidentes de herramientas y de proceso (reconocidos por la IA):**
  - Application Control de Windows impidió usar el entorno virtual del anfitrión; las pruebas se ejecutaron en la imagen Linux del worker.
  - La presión de memoria mató dos ejecuciones en segundo plano y dejó una mutación del normalizador aplicada; se restauró y se verificó el hash antes de seguir, y desde entonces se midió la memoria antes de cada prueba pesada.
  - Un permiso denegado a un comando que borraba un contenedor huérfano no se eludió.
  - El job del frontend del CI falló dos veces por errores de red de `apt` y se relanzó sin cambios.
  - La IA marcó 17.5 antes de tiempo y la desmarcó al reconocer que su criterio original no se había ejecutado.
  - El grupo 0 se ejecutó tarde y esa desviación se registró.

### 15.4 Resultados de validación
- Backend, tras el último cambio de código: 1.844 pruebas pasan, 8 se omiten y 23 (`realmodel`) se ejecutan aparte y pasan; cobertura del 99 %; `ruff`, `ruff format --check`, `mypy --strict` (175 archivos) y `pip-audit` limpios. Frontend: 236 pruebas y 11 E2E con mocks (6 omitidos); `npm audit` sin vulnerabilidades.
- Verificación con el modelo real en una base desechable (grupo 13): un texto de 420 KB con 1.649 chunks tardó unos 43 s con un pico de memoria de unos 1,04 GiB (`docs/backend-standards.md`); el modelo se validó solo con un corpus pequeño (TD-033).
- Compose real en un proyecto desechable: el worker queda `healthy`, el código se monta en solo lectura, un `SIGKILL` en pleno trabajo reinicia al worker y el documento se recupera sin chunks duplicados.
- Migración `0005`: subida, bajada y `alembic check` en bases aisladas; la base `asistenteia` sigue en `0004` y la `0005` no se aplicó a desarrollo (operación futura con su propia autorización).
- `openspec validate --all --strict`: 17 de 17 tras el archivado; 56 de 56 tareas.
- Entrega: PR #8 (squash merge `7bb4ebc`), TD-036 resuelta (`5f76803`), archivado (`fefdaee`) y PR #9 (squash merge `83b17f7`), todos con CI en verde.

### 15.5 Riesgos residuales
- Abiertos y aceptados para el MVP controlado: TD-030 (aislamiento de PDF y privilegios, no es un sandbox), TD-034 (ocupación del worker, incluido T-01, y sin equidad entre asignaturas), TD-035 (limitador de subidas en memoria), TD-037 (pruebas sensibles al reloj y a lecturas de transacciones de todas las sesiones), TD-029, TD-031, TD-032 y TD-033.
- No extrapolar estas aceptaciones a un despliegue público ni a usuarios no confiables.
- Lecciones aprendidas de este cambio: L18 a L28 en `docs/lessons-learned.md` (cache de lint, equivalencia Windows/Linux, orden de bloqueos, fencing por lease, `bytea` borrado, límites de la mutación, `commit` antes del `202`, edición tardía tras los gates, archivos sin test y semillas de prueba, tareas de verificación sin escribir en desarrollo, y sondas de test acotadas al sistema bajo prueba).


## 16. Mínimo privilegio en la base de datos (`database-least-privilege`, cambio OpenSpec independiente)

**Herramienta y modelo:** Claude Code (CLI) con el flujo OpenSpec 1.15.0 del repositorio. Según la transcripción de la sesión, el modelo es `claude-sonnet-5-5` en casi todos los turnos de la IA; en 121 turnos consecutivos del 14/11/2026 (líneas 47291 a 48199, el cierre de los bloqueos 17C) el modelo registrado es `claude-fable-5-1`. El contexto lo daban `CLAUDE.md` → `docs/base-standards.md`, `docs/backend-standards.md`, `docs/lessons-learned.md` y `docs/technical-debt.md`. El cambio sale de TD-030 (la parte de base de datos) y no forma parte de la numeración 1 a 13. Esta sección se agregó con la autorización explícita del usuario (mensaje de la transcripción, línea 58470, 2026-11-15). Los informes citados están en `openspec/changes/archive/2026-11-16-database-least-privilege/reports/` (abreviado `DL/`; el cambio se archivó el 16/11/2026 y antes estaba en `openspec/changes/database-least-privilege/`).

**Skills y subagentes usados:**
- Skills `adversarial-review` (revisiones independientes) y `update-docs` (grupo 18).
- **Subagentes de Claude Code de contexto limpio y solo lectura** como revisores independientes, según los informes: dos revisiones del diseño (`DL/2026-11-12-independent-reviews.md`), tres revisores de la tarea 15.1 y una revisión focalizada de la 15.2 (`DL/2026-11-13-step-15-adversarial-review.md`, `DL/2026-11-13-step-15-2-corrections.md`), una de la preparación 17A (`DL/2026-11-13-step-17a-preparation.md`), las del orquestador de la intervención (`DL/2026-11-14-step-17b1-continuation.md`), una del preflight final (`DL/2026-11-14-step-17-final-preflight.md`), una del cierre de bloqueos (`DL/2026-11-14-step-17c-blockers-closure.md`), una de TD-049 (`DL/2026-11-14-td-049-backup-hardening.md`), dos de SEC-17B-01 y cinco de 17B.6 (`DL/2026-11-14-sec-17b-01-migrator-password-exposure.md`, `DL/2026-11-14-td-038-17b6-preparation.md`). La IA les dio el alcance, las áreas a atacar y las restricciones; cada hallazgo se comprobó contra el código o con una prueba antes de aceptarse. No se afirma aquí el uso de otros subagentes: los informes no lo documentan.

**Formato de esta sección:** los bloques marcados *(fragmento textual)* son frases literales de mensajes del usuario, comprobadas con una búsqueda exacta contra la transcripción de la sesión (`~/.claude/projects/<proyecto>/37b9475e-8000-414a-a563-2a3020e73979.jsonl`, fuera del repositorio), con su número de línea y su fecha local (UTC-3). La transcripción **no se adjunta**: contiene valores de credenciales que ya fueron rotados e invalidados (TD-050, TD-038). No se reconstruyó ninguna conversación ni se completó ningún mensaje. En cada etapa real el usuario autorizó una sola operación, la IA informó y se detuvo a esperar la aprobación siguiente; la lista es una selección de tres, no el registro completo.

### 16.1 Prompts y decisiones del usuario

**Prompt 1 — validación funcional sobre la base real (transcripción, línea 53327, 2026-11-14; fragmento textual):**

```
Autorizo exclusivamente la validación funcional 17B.5 sobre el entorno PostgreSQL de DESARROLLO.
Autorizo exclusivamente crear registros de prueba identificables mediante un identificador único de ejecución g17b.
```

**Prompt 2 — rotación real del rol del migrador (transcripción, línea 54567, 2026-11-14; fragmento textual):**

```
Autorizo exclusivamente la rotación real de la contraseña de asistente_migrator en PostgreSQL de DESARROLLO.
Si falla cualquier control: NO-GO y detenerse sin escrituras.
```

**Prompt 3 — rotación administrativa, fase 1 (transcripción, línea 56867, 2026-11-15; fragmento textual):**

```
Autorizo exclusivamente rotar la contraseña administrativa de PostgreSQL de DESARROLLO y sincronizar los tres archivos de configuración correspondientes.
NO autorizo todavía recrear el contenedor db.
Si no confirmo los tres puntos, detenerse sin ejecutar ALTER ROLE.
```

**Prompts de la IA a los subagentes revisores (resumidos, no textuales):** alcance del diff y de los informes; fuentes a leer (artefactos OpenSpec, `backend/app`, migraciones, Compose, CI, deuda técnica); áreas a atacar (privilegios de PostgreSQL, transacciones HTTP, adopción y reversión, orquestador, herramientas de rotación y de respaldo); prohibición de editar el repositorio, de leer o imprimir valores de archivos `.env` reales y de tocar la base de desarrollo; recursos desechables propios; y un formato de informe con hallazgos clasificados por severidad y veredicto.

### 16.2 Decisiones técnicas y controles humanos
- **Decisiones técnicas (`design.md`, DD-1 a DD-16):** cinco identidades PostgreSQL (administrador, migrador, aplicación, worker y CLI); una matriz de privilegios declarativa (`backend/app/db_privileges.py`) verificada contra el catálogo; comandos `db-bootstrap`, `db-adopt`, `db-migrate`, `db-grants` y `db-verify`; servicios one-shot en Compose; separación de la creación de profesores en la base (DD-9, opción A, migración `0006`); commit explícito antes de responder (DD-10, DD-15); herramientas de rotación de contraseñas probadas en recursos desechables.
- **Controles humanos registrados:**
  - Las operaciones reales sobre la base de desarrollo requirieron una autorización explícita por etapa del usuario; la IA se detuvo tras cada una. Los mensajes de los subagentes no se trataron como autorización.
  - Las intervenciones tuvieron ventanas definidas por el usuario: 14/11/2026 18:30-20:00 (adopción, migración 0006 y validación funcional), 14/11 20:10-22:00 (rotación del migrador) y 15/11 08:50-22:00 (rotación administrativa, recreación del contenedor de la base y descarte de las copias).
  - Las decisiones de rollback, de aceptación de riesgos y de qué hacer con las copias y las transcripciones permanecieron bajo responsabilidad del usuario; la IA no ejecutó ninguna recuperación con escrituras por su cuenta. La prioridad Low de TD-052 es una propuesta de la IA que el usuario no aceptó expresamente.
  - Las revisiones independientes tuvieron alcance limitado y solo lectura y no sustituyeron las pruebas: los hallazgos se comprobaron y las correcciones se volvieron a probar.
  - No se autorizó ninguna modificación de producción: no existe un entorno de producción y todo lo anterior se refiere a la base de desarrollo de una máquina.

### 16.3 Correcciones, desviaciones y hallazgos
Los siete ejemplos siguientes están demostrados en los informes y las lecciones citadas; ningún control se presenta como implementado si solo se propuso.
1. **Privilegios efectivos distintos de los declarados.** La primera subida real bajo el rol de la aplicación falló con `permission denied` porque el ORM envía como `NULL` cada columna sin valor por defecto (seis columnas de `INSERT` más, luego acotadas con `FetchedValue()`, DD-14); un `REVOKE` por columna no quita un grant a nivel de tabla; la revisión del diseño halló que faltaba el `UPDATE` de las columnas de consentimiento. `DL/group-5/group-5-report.md`, `DL/group-6/orm-insert-columns-analysis.md`, `DL/2026-11-12-spike-summary.md` (H12), `DL/2026-11-12-independent-reviews.md` (A-01); lección L33.
2. **Operaciones HTTP exitosas sin persistencia.** Con un rol sin el privilegio, `POST /users/me/consent` respondía `200` y no guardaba nada porque el commit llegaba después de la respuesta (N-1); los demás endpoints de escritura tenían la misma exposición (TD-039). Hoy confirman con `commit_or_rollback` antes de responder, y los tests leen el estado persistido desde otra sesión. `DL/2026-11-12-spike-summary.md` (N-1), `DL/group-9/group-9-report.md` (mutación 0); extensión de L24.
3. **Comportamiento de los servicios one-shot en Compose.** En el arranque en frío desechable, un segundo `up -d` volvió a ejecutar el `bootstrap` ya terminado, `restart` conservó una variable vieja, un `migrate` fallido dejó `backend` y `worker` creados sin arrancar y un perfil inactivo invalidó el proyecto. El flujo completo de `docker compose up` no se ejercitó sobre la base real: se recrearon solo `backend` y `worker`, y luego solo el contenedor de la base. `DL/2026-11-12-task-1-h13-cold-start.md`, `DL/2026-11-13-step-17a-preparation.md`; lección L34.
4. **Exposición de una credencial mediante un traceback (SEC-17B-01).** Un script ad hoc escrito por la IA imprimió la contraseña del rol del migrador en una excepción del controlador durante la validación 17B.5; se rotó y se cerró (TD-050), y la transcripción conserva el valor ya inválido. `DL/2026-11-14-sec-17b-01-migrator-password-exposure.md`; lección L36.
5. **Riesgo de restaurar copias de configuración incompletas.** La segunda revisión de 17B.6 halló que un proceso muerto mientras se escribía una copia `.old` podía dejar un archivo vacío que `rollback` restauraría sobre el `.env` vivo. Se corrigió con copias atómicas, un marcador con SHA-256 y un bloqueo exclusivo, validado con pruebas en recursos desechables; el marcador se ejercitó en la rotación administrativa real y el `rollback` nunca se ejecutó en el entorno real. `DL/2026-11-14-td-038-17b6-preparation.md` (secciones 5, 6 y 8); lección L37.
6. **Contraseña administrativa nueva igual a la del migrador.** El control de distintividad del preflight del 15/11 detectó que el archivo de la contraseña nueva tenía el mismo valor que el del migrador, y la rotación se detuvo antes de cualquier escritura hasta que el usuario lo reemplazó. Es un control manual del procedimiento: la herramienta no lo exige. `DL/2026-11-14-td-038-17b6-preparation.md` (sección 8); lección L35.
7. **Necesidad de validar el estado efectivo con PostgreSQL y con pruebas reales.** La matriz documentada se comparó con el código y con el catálogo vivo de la base de desarrollo el 15/11 (tarea 18.1), y la identidad de cada proceso se leyó con `SELECT current_user` dentro de los contenedores en ejecución (tarea 17.2), después de que el usuario hiciera una reserva sobre la evidencia anterior, que solo mostraba los usuarios de sesión. Lección L33.

**Incidentes de herramientas y de proceso (reconocidos por la IA):**
- El primer script de la rotación del migrador se detuvo en su propio preflight por un error de formato en la comprobación de ventana de la IA; no se escribió nada (`DL/2026-11-14-sec-17b-01-migrator-password-exposure.md`, sección 11).
- El script con puertas de 17B.6 se detuvo una vez por un error de conteo del propio script; las tres sondas habían dado el resultado esperado y no se escribió nada; se corrigió y se repitió desde el preflight (`DL/2026-11-14-td-038-17b6-preparation.md`, sección 8).
- La ACL heredada de `backend/.env.db` bloqueó el preflight de la rotación administrativa; el usuario autorizó corregirla con el script versionado y el contenido no cambió (misma sección).
- La IA marcó 17.1 a 17.3 con una anotación de desviación; el usuario pidió la comprobación literal de `SELECT current_user`, que se hizo y quedó registrada en `tasks.md`.
- En una verificación del 15/11 la IA imprimió una vez los ocho primeros caracteres del hash de un archivo de credenciales, contra la instrucción del usuario; lo informó en el mismo turno. Solo consta en la transcripción.

### 16.4 Resultados de validación
- **Intervención real del 14/11/2026:** adopción de los 9 objetos por el migrador, migración 0005 a 0006 con los grants, `db-verify` sin hallazgos y 25 de 25 comprobaciones funcionales, con los datos de prueba eliminados y los recuentos 0/0/0/0/0/0 (`DL/2026-11-14-step-17b-window-closure.md`, `DL/2026-11-14-step-17b5-functional-closure.md`).
- **Rotaciones:** migrador el 14/11 y administrador el 15/11, ambas con la contraseña nueva aceptada y la anterior rechazada, sin ninguna recuperación; la base se recreó sola en unos 8 s conservando el volumen (`DL/2026-11-14-td-038-17b6-preparation.md`, sección 8).
- **Ensayo previo:** 209 de 209 comprobaciones sobre una copia restaurada del respaldo real (grupo 16). **CI:** el job `privileges` se ejecutó en GitHub Actions con 1.072 pruebas de privilegios (149 unitarias, 439 con roles, 484 en modo roles), 0 fallos y 0 omitidas (TD-045).
- **Mutaciones y pruebas de las herramientas:** 22 mutaciones detectadas en las correcciones de 15.2; la herramienta de archivos de la rotación administrativa tiene 146 comprobaciones y 24 mutantes, todos detectados (`DL/2026-11-13-step-15-2-corrections.md`, `DL/2026-11-14-td-038-17b6-preparation.md`, sección 5).
- `openspec validate --all --strict`: 18 de 18. Tareas de los grupos 0 a 18 completadas; el grupo 19 (verificación final) se completó después: ver 16.6.

### 16.5 Riesgos residuales
- Estado al 15/11/2026 (el estado al cierre está en 16.6). Abiertos: TD-030 (aislamiento de PDF y endurecimiento del contenedor), TD-039 (commit antes de responder: corregido en el código y abierto hasta que el propietario lo confirme; la redacción anterior, "endpoints de borrado del contrato sin código", no describía esa entrada y se corrigió el 16/11/2026), TD-045 (la protección de ramas no está disponible), TD-052 y TD-053 (riesgos residuales de los roles y operativos, registrados en la tarea 18.2) y la rotación de `JWT_SECRET` (TD-038).
- La limpieza de las copias `*.pre-17b` no está autorizada; esas copias y la transcripción conservan la contraseña administrativa anterior, ya inválida.
- No extrapolar nada de esto a un entorno de producción o compartido: se repetiría el bootstrap, la adopción y `db-verify` en el cambio de despliegue.
- Lecciones aprendidas de este cambio: L30 a L37 y la extensión de L24 en `docs/lessons-learned.md` (contrato y tipos derivados, valores de archivos secretos, ejemplos con la identidad más segura, privilegios efectivos, servicios one-shot, rotación parcial, secretos en excepciones y copias de rollback).

### 16.6 Verificación final, revisión de Codex, fusión y archivo (tareas 19.3 y 19.4, 15 y 16/11/2026)

**Fidelidad de este apartado:** es un resumen redactado por la IA a partir de la sesión de trabajo, **no textual**: no incluye fragmentos literales de mensajes del usuario (el máximo de tres prompts de esta sección ya se usó en 16.1) y no reconstruye ninguna conversación. Modelo de la sesión: `claude-sonnet-5-5` (Claude Code, flujo OpenSpec 1.15.0). Los detalles verificables están en `DL/2026-11-15-step-19-final-verification.md` (secciones 8 y 8.8), en `DL/tasks.md` (19.3.1 a 19.3.4), en `docs/technical-debt.md` y en las lecciones L38 a L40; los commits y el PR se citan abajo.

**Cómo se trabajó (SDD con OpenSpec):** el usuario autorizó por separado cada etapa de la tarea 19.3 (reconciliación de OpenSpec, deuda técnica, dependencias, revisión final, correcciones documentales, publicación de la rama, pull request en borrador y paso a listo para revisión). Después pidió, de forma expresa, salir del ciclo de una aprobación por cada paso menor: la corrección integral de un hallazgo de Codex, la publicación y la evaluación final se ejecutaron de principio a fin dentro de límites escritos (sin fusionar, sin aceptar riesgos, sin tocar la base persistente), y el *squash merge* y el archivo recibieron autorizaciones aparte, con condiciones de preflight. Los mensajes de los subagentes y de Codex no se trataron como autorización.

**Skills, subagentes y herramientas:** `update-docs` para el registro de deuda y las lecciones; el procedimiento `/opsx:update` (escenarios y tareas con confirmación previa de las ediciones) y el comando oficial `openspec archive`; tres revisores independientes de contexto limpio y solo lectura (etapa E, correcciones P1/P2 y sanitización de URLs), los tres con veredicto *PASS WITH GAPS* y sin hallazgos BLOCKER ni HIGH; y la revisión automática de Codex en GitHub (tres revisiones: `be09ea9`, `6e85470` y `603f760`).

**Qué se hizo y con qué resultado:**
- **Reconciliación y dependencias:** textos de OpenSpec alineados con el código (`443878b`, `d5e607c`); entradas TD-054 y TD-055 y corrección de R4, R7 y R8 (`81b4c3f`); `dnspython` 2.9.2 y `opentelemetry-api` 1.45.2 en `backend/uv.lock` (`9a95c0c`); TD-052 y TD-053 pasan a *abierto, pendiente de aceptación* (`7639d82`); correcciones de tasks.md y de la guía (`be09ea9`).
- **Hallazgos de Codex P1 y P2 sobre `be09ea9`:** `db-adopt` ignoraba las sesiones sin `application_name` (las del API y el worker) y `db-verify` no leía las ACL por columna de roles externos ni de `PUBLIC`. Se confirmaron, se escribieron las pruebas antes (rojo y verde), se hicieron mutaciones sobre copias desechables y se corrigieron (`67ac039`, `bc15b89`, documentación en `6e85470`; TD-043 actualizada, TD-056 y lecciones L38 y L39).
- **Hallazgo P2 de Codex sobre `6e85470`:** un `ValueError` del analizador de URLs de SQLAlchemy escapaba del validador y dejaba un fragmento de la credencial en el mensaje que imprimen los comandos. Se corrigió en los cinco sitios que analizan una URL, con 34 pruebas (26 fallaban antes) y mutaciones que detectan cada corrección (`d587ffe`, `152b4d2`, documentación en `603f760`; TD-054 actualizada y lección L40).
- **Validación del código final:** `ruff`, `mypy --strict`, 1.411 pruebas unitarias, 864 de integración, 70 en los módulos de adopción y verificación, 1.084 pruebas de privilegios con `alembic check` y `db-verify` sin hallazgos, cobertura del 84 % en el backend y del 97,68 % en el frontend, 236 pruebas de frontend y 11 E2E con mocks, y `openspec validate --all --strict` 18 de 18. CI de GitHub Actions 6 de 6 en `603f760` (ejecuciones 43793933718 y 43793939213) y, al pedir la revisión de Codex sobre `603f760`, resultado sin hallazgos.
- **Cierre:** *squash merge* del PR #12 como `206c945` en `main` (16/11/2026), CI posterior 3 de 3 (ejecución 43797184052) y 0 alertas abiertas de Dependabot; archivo del cambio como `openspec/changes/archive/2026-11-16-database-least-privilege/` con sincronización de las especificaciones (`817fa3a`).

**Correcciones y desviaciones de la IA en este tramo (reconocidas):**
1. Una auditoría de secretos marcó como ruta personal las cuatro coincidencias de `C:\Users\<user>` de un archivo ya saneado: era un falso positivo y el informe lo corrigió.
2. TD-052 y TD-053 habían nacido con estado *aceptado* sin aceptación expresa del propietario; se cambiaron a *abierto, pendiente de aceptación* y la prioridad Low de TD-052 sigue siendo una propuesta de la IA.
3. El borrador de la descripción del PR atribuía a TD-039 la eliminación de datos personales (error repetido en un mensaje de instrucciones); la IA lo detectó al evaluar riesgos y se corrigió el cuerpo del PR.
4. Dos pruebas de control nuevas fallaron según el orden de ejecución por un permiso de nivel de clúster que deja una prueba existente (TD-056); se mitigó solo en esas dos pruebas.
5. Al crear copias desechables para las mutaciones, `tar` copió archivos `*.pre-17b` a una carpeta temporal fuera del repositorio; se borraron de las copias y los originales no se tocaron.
6. Un mensaje de autorización llegó cortado a mitad de frase: la IA no abrió el pull request, hizo solo las comprobaciones de lectura y pidió el mensaje completo.
7. El identificador de CI que figuraba en un mensaje era el del *Dependency Graph*; la IA comprobó que el CI propiamente dicho (43797184052) y ese flujo terminaron en éxito.
8. Tras archivar, la validación estricta global dio 17 de 18 por avisos de longitud en tres requisitos de `dev-environment`; la IA los acortó moviendo el detalle a escenarios y volvió a 18 de 18.

**Riesgos y deuda conservados (ninguno aceptado ni cerrado por esta intervención):** TD-052 y TD-053 pendientes de aceptación; TD-043, TD-054, TD-055 (las imágenes de los contenedores persistentes no se reconstruyeron) y TD-056 abiertas; M-1, M-2 y L-1 a L-5 sin remediar; `PUBLIC` sobre tablas completas y `USAGE` de roles externos en el esquema sin comprobar en `db-verify`; `JWT_SECRET` (TD-038), la prueba E2E del flujo principal (TD-041) y la protección de ramas (TD-045) pendientes; la limpieza de `*.pre-17b` sigue sin autorizar; el hilo de Codex sobre `config.py` sigue sin resolver en GitHub. El *merge* no es un despliegue: no se ejecutó `db-bootstrap` ni `db-adopt` fuera de recursos desechables y el CI verde no autoriza hacerlo sobre un PostgreSQL persistente o de producción (el bootstrap cierra `PUBLIC` en todas las bases del clúster y solo debe usarse en un clúster dedicado).


---

## 17. Calidad de las respuestas RAG: atribución de fuentes y foco del chat (`rag-source-attribution`, `student-chat-focus-stability`, `chat-source-presentation`)

**Herramienta y modelo:** Claude Code (CLI) con el flujo OpenSpec 1.15.0 del repositorio. Según la transcripción de la sesión, el modelo es `claude-sonnet-5-5` en los 531 turnos de la IA registrados entre las líneas 95019 y 98835 (21 y 22/11/2026). El contexto lo daban `CLAUDE.md` → `docs/base-standards.md` y los estándares de backend y frontend.

**Skills y subagentes usados:**
- Flujo OpenSpec con Explore antes de cada cambio (como pidió el usuario), los artefactos creados con `openspec new change` y la validación con `openspec validate --strict`.
- Skill `adversarial-review` mediante **cuatro subagentes de contexto limpio y solo lectura**: uno para `rag-source-attribution`, dos para `student-chat-focus-stability` (la segunda sobre el segundo arreglo) y uno para `chat-source-presentation`. Los cuatro dieron *PASS WITH GAPS*; el de la primera revisión del foco encontró un hallazgo mayor (la prueba nueva era inestable) y el de `rag-source-attribution` no halló bloqueantes ni mayores.
- Otras herramientas: Playwright (suite simulada, repeticiones y un registrador de diagnóstico en la prueba), Vitest, la API de GitHub (`gh`) para leer y volver a ejecutar el CI, y mutaciones manuales de código (scripts desechables fuera del repositorio).

**Formato de esta sección:** resumen redactado por la IA a partir de la sesión, **no textual**, salvo los tres fragmentos marcados *(fragmento textual)*, comprobados con una búsqueda exacta contra la transcripción (`~/.claude/projects/<proyecto>/37b9475e-8000-414a-a563-2a3020e73979.jsonl`, fuera del repositorio, con su línea y su fecha local UTC-3). La transcripción no se adjunta.

### 17.1 Prompts y decisiones del usuario

**Prompt 1 — primer corte de atribución de fuentes (transcripción, línea 95190, 2026-11-21 19:31; fragmento textual):**

```
D-A1: aprobar la alternativa A como primer corte independiente.
```

**Prompt 2 — aceptación del diagnóstico del foco (transcripción, línea 97167, 2026-11-22 16:24; fragmento textual):**

```
Acepto el diagnóstico sustentado por la reproducción local y la corrección que elimina el foco diferido.
```

**Prompt 3 — etiquetas de la presentación de fuentes (transcripción, línea 97970, 2026-11-22 19:05; fragmento textual):**

```
D-S3: aprobar las etiquetas propuestas: «Material citado en la respuesta» y «Material recuperado (la respuesta no indica cuáles fragmentos usó)».
```

**Otras decisiones del usuario (resumidas, no textuales):** admitir las citas `[1, 2]` y `[1][2]` pero no los rangos `[1-3]`; no ampliar el alcance a otros movimientos de foco y documentar los hallazgos; autorizar una instrumentación diagnóstica acotada en la prueba afectada cuando el CI siguió fallando; autorizar la reproducción local determinista; derivar la atribución sin migraciones y clasificar también los mensajes históricos; diferir los marcadores convertidos en enlaces; mantener abiertas TD-062 y TD-068.

### 17.2 Decisiones técnicas principales

- **`rag-source-attribution` (PR #23, `2afdfbd`):** el prompt reescribe como `(n)` los marcadores del historial, del texto de los fragmentos y de los nombres de archivo, y `[n, m]` y `[n][m]` se leen como citas; no se tocan los datos guardados ni el contrato.
- **`student-chat-focus-stability` (PR #24, `f8f28b0`):** tras una respuesta, el foco vuelve a la caja de preguntas solo si estaba en el formulario o en el `body`, y se decide y se mueve en la misma tarea, porque `setFocus` de react-hook-form difiere el `focus()` con un temporizador.
- **`chat-source-presentation` (PR #25, `4f17dfa`):** campo aditivo `attribution` (`cited`, `retrieved` o `null`), derivado del texto guardado y de los rangos guardados, sin migración; el chat muestra las fuentes citadas con su número de marcador y las solo recuperadas aparte y plegadas.

### 17.3 Correcciones, desviaciones y hallazgos

Correcciones de la IA reconocidas:
1. En el PR #23, el primer CI falló porque se cambió la descripción de `docs/api-spec.yml` sin regenerar `frontend/src/types/api.generated.ts` (puerta `check:api-types`); se regeneró (una línea de comentario) y el usuario lo aceptó.
2. El primer commit del registrador de diagnóstico rompió el CI por un error de TypeScript que `tsc --noEmit` local no detectó y `npm run typecheck` del CI sí; desde entonces se ejecuta el mismo comando que el CI.
3. El primer arreglo del foco se presentó como causa raíz reproducida; corregía un defecto real, pero el fallo del CI persistió con otra firma. La IA lo reconoció y corrigió la descripción del PR, TD-068 y la lección L50; la causa verdadera (el `focus()` diferido de `setFocus`) se encontró con el volcado del registrador en el CI y se reprodujo localmente en Chromium.
4. La primera versión de la prueba e2e nueva era inestable (el hilo simulado no incluía la respuesta tardía; 1 de 15 a 30 ejecuciones) y la evidencia de "40 repeticiones" correspondía a la prueba antigua; lo halló el revisor independiente y se corrigió (300 de 300).
5. En `chat-source-presentation`, una prueba reveló que la respuesta en vivo perdía el campo `attribution` en el mensaje guardado en caché del frontend; y los deltas de especificación no pasaban la validación estricta (un escenario omitido y un requisito de más de 500 caracteres); se corrigieron.
6. Una prueba de `LoginPage` falló una vez con cobertura y no volvió a fallar; no se investigó por quedar fuera del alcance y se dejó registrada.

### 17.4 Resultados de validación

- **`rag-source-attribution`:** pruebas escritas antes (18 fallaban), 12 de 12 mutaciones detectadas, revisión independiente *PASS WITH GAPS*, CI de Linux verde.
- **`student-chat-focus-stability`:** 5 de 5 mutaciones detectadas, 300 de 300 repeticiones locales y el trabajo de frontend del CI en 11 de 11 ejecuciones tras el segundo arreglo (antes fallaba en 5 de 8).
- **`chat-source-presentation`:** 13 de 13 mutaciones, prueba de propiedades con 3.000 casos (la bandera en vivo y la derivada coinciden), 1.642 pruebas unitarias y 984 de integración en el backend, 594 en el frontend y 29 pruebas de Playwright; CI de Linux verde en el PR y en `main`.

### 17.5 Riesgos residuales

TD-062 sigue abierta: «citado» significa que la respuesta lleva un marcador válido, no que la fuente respalde la afirmación; el efecto con Gemini real no está medido (la línea base 3.3b de `rag-golden-set-evaluation` está pendiente y no se hicieron llamadas reales). TD-068 queda en observación. El bloque plegado de fuentes recuperadas no se probó con un lector de pantalla real. Una respuesta anterior al primer corte cuyo único marcador cubría todos los rangos se deriva como citada, con los mismos rangos mostrados.

---

## 18. Sugerencias pedagógicas para docentes (`teacher-pedagogical-recommendations`)

**Herramientas:** Claude Code (Claude Sonnet 5.5, según la transcripción), OpenSpec y SpecBoot; revisión adversarial con un subagente independiente de contexto limpio.

Las citas entre comillas son fragmentos textuales comprobados contra la transcripción de la sesión (se indica la línea y la hora UTC). El resto son resúmenes, no palabras del usuario.

### 18.1 Prompts y decisiones del usuario

**Prompt 1 — implementación (texto pegado por el usuario; transcripción, línea 136815, 2026-11-30 18:17; fragmento textual):**

```
implementar Feature 7 conforme a los artefactos OpenSpec validados, reutilizando exclusivamente los datos agregados de las Features 3 y 4
```

**Prompt 2 — textos finales y publicación (transcripción, línea 138367, 2026-11-30 20:10; mensaje textual):**

```
Apruebo los textos finales; hacé el commit y abrí el PR.
```

**Prompt 3 — fusión (transcripción, línea 138494, 2026-11-30 20:51; mensaje textual):**

```
mergeá el PR 41
```

**Decisiones del usuario (resumidas, no textuales):** exploración de solo lectura y luego planificación antes de implementar; composición en el navegador, determinista y de solo lectura, sin LLM, persistencia, puntajes ni perfiles individuales; interruptor propio apagado por defecto; fundamentos de frecuencia de consultas y de posible dificultad separados; sin ejercicios generados ni acciones sobre estudiantes; sin uso con estudiantes reales; archive y publicación del PR del archive.

### 18.2 Correcciones, desviaciones y hallazgos

1. La primera ronda de la revisión adversarial dio *FAIL* (ningún bloqueante, 4 mayores): la comparación entre las dos lecturas era débil y el diseño afirmaba lo contrario; los textos sobre anonimato y ausencia eran incompletos; y faltaban pruebas que fallaran para varios requisitos. Corregidos, la segunda ronda dio *PASS WITH GAPS* (ningún bloqueante ni mayor). Los hallazgos menores corregidos después de esa ronda (documentación y pruebas) no se volvieron a revisar.
2. **Desviación del proceso TDD:** tres pruebas de componente (clave de caché compartida, caché conservada al salir y composición durante una lectura), un caso unitario de título vacío u hostil y la especificación de Playwright se escribieron después del código. Las pruebas y mutaciones posteriores aportaron evidencia sobre esas garantías, pero **no subsanan la desviación**: no hubo una ejecución en rojo previa. El caso del título vacío u hostil no tiene mutación propia.
3. Las correcciones de la revisión sí tuvieron una ejecución en rojo antes del código. Dos comprobaciones (fin de la ventana y cantidad de temas) sobrevivieron a una primera ronda de mutaciones porque otra comparación ya las cubría en los datos de prueba; se aislaron los casos.

### 18.3 Resultados de validación

- Local, sobre la implementación: 811 pruebas de frontend aprobadas y 1 omitida (97,72 % de líneas); `tsc`, ESLint, Prettier, tipos de la API y build limpios; 41 pruebas de Playwright aprobadas y 9 omitidas; OpenSpec 31 de 31; 26 de 26 mutaciones detectadas.
- Recorrido con curl y navegador sobre un entorno desechable con datos ficticios.
- CI verde en el PR #41 y en `main` (`a07c804`).

**Verificaciones omitidas o limitadas:**

- `npm ci`, `npm audit` y los trabajos del backend no se ejecutaron localmente; los ejecutó el CI. `npm audit` no bloquea el CI, así que su verde no demuestra una auditoría sin hallazgos.
- Las 9 pruebas de navegador que necesitan el backend real no se ejecutaron (el CI corre solo las simuladas).
- En el recorrido manual no se aceptó el consentimiento con el estudiante; ese rol quedó cubierto por la prueba simulada y por la respuesta 403 de la API.
- El revisor independiente no ejecutó Playwright ni un entorno completo; sus afirmaciones sobre el backend salen de leer el código.

### 18.4 Riesgos residuales

- **TD-083, abierta (ni mitigada ni aceptada):** las cifras son agregadas pero no anónimas, y los riesgos de inferencia de las dos fuentes se juntan en una pantalla.
- Un cambio que no se vea en los datos comparados entre las dos lecturas (por ejemplo, solo de títulos) no se detecta: el contrato no tiene versión del material.
- No hay validación pedagógica ni evaluación legal; la activación con estudiantes reales sigue bloqueada. El interruptor público no es un control de seguridad.
- La observación del revisor de que «Que se consulte mucho muestra interés, no dificultad» afirma de más quedó abierta; el usuario mantuvo el texto.
- Los cambios de las Features 3 (`frequent-questions-and-topics`) y 4 (`learning-difficulty-signals`) siguen sin archivar: sus specs no están en `openspec/specs`, aunque la de Feature 7 se apoya en ellas.


---

## 19. Eliminación de datos personales y retiro del consentimiento (`personal-data-erasure`)

**Herramientas:** Claude Code (modelo `claude-sonnet-5-5`, según la transcripción), OpenSpec 1.15.0 y SpecBoot; Docker (bases PostgreSQL con pgvector desechables), Playwright (suite y MCP), GitHub CLI y CI de GitHub Actions; revisión adversarial con subagentes independientes de contexto limpio y de solo lectura. No se usó Gemini ni datos reales.

Los bloques de código de 19.1 son el texto íntegro de los tres prompts elegidos como representativos entre los mensajes del usuario, copiado de la transcripción de la sesión por un programa (se indica la línea y la hora UTC) y comprobado contra ella; la tabla de aprobaciones cita fragmentos literales de mensajes del usuario, incluidos algunos que aquí solo se resumen, también comprobados. Los mensajes del sistema y los informes de los subagentes no se presentan como palabras del usuario. Todo lo demás de la sección son resúmenes escritos después, no transcripciones. Los mensajes del usuario sobre otros cambios de la misma sesión (Features 3, 4, 5 y 7) no se incluyen.

### 19.1 Prompts y aprobaciones del usuario

**Prompt 1 — planificación del cambio, sin implementar (transcripción, línea 139213, 2026-11-30 23:26 UTC; mensaje textual):**

```
Continuá con la planificación de `personal-data-erasure` y retiro de consentimiento mediante el workflow oficial OpenSpec + SpecBoot de AsistenteIA.

**Objetivo:** establecer las condiciones necesarias para que los usuarios puedan eliminar sus datos personales y retirar su consentimiento, como requisito previo a Feature 5.

**Decisiones aprobadas:**
- Priorizar esta capacidad antes de implementar perfiles persistentes de aprendizaje.
- Respetar el contrato existente de eliminación de cuenta, evaluando los casos especiales de docentes con asignaturas.
- Diferenciar claramente retiro de consentimiento, eliminación de conversaciones y eliminación de cuenta.
- Considerar el efecto del borrado sobre métricas agregadas, datos relacionados, backups y registros.
- Mantener los controles de seguridad, aislamiento y privilegios existentes.
- Reutilizar la arquitectura y las especificaciones actuales, evitando ampliaciones innecesarias.

**Autorizaciones y límites:**
- Autorizo exploración y creación de los artefactos de planificación OpenSpec.
- No autorizo todavía implementación, migraciones ni modificaciones de bases de datos persistentes.
- No modificar contratos o decisiones arquitectónicas aprobadas sin identificar primero la necesidad y solicitar autorización.
- No modificar skills ni estándares de OpenSpec/SpecBoot.
- No utilizar Gemini ni otros LLM externos.
- No realizar commit, push, PR, merge, despliegue ni archive.
- No modificar Feature 5 ni los experimentos RAG.

Aplicá los procedimientos y controles del workflow oficial instalado.

**Resultado esperado:** propuesta OpenSpec validada, alternativas evaluadas, riesgos identificados y decisiones puntuales que requieran mi aprobación antes de implementar, con recomendación GO/NO-GO.
```

**Prompt 3 — decisiones B2, E3, E4 y E9 e implementación del primer incremento (transcripción, línea 140012, 2026-12-01 01:24 UTC; mensaje textual):**

```
Continuá con `personal-data-erasure` utilizando el workflow oficial OpenSpec + SpecBoot.

**Decisiones aprobadas:** B2, E3, E4 y E9 conforme a las recomendaciones del último informe.

Autorizo actualizar los artefactos OpenSpec para reflejar estas decisiones y avanzar con la implementación incremental, comenzando por el retiro de consentimiento y respetando la división en dos PR previamente aprobada.

Antes de implementar, completá la revisión independiente de las correcciones de planificación que aún no fueron verificadas. Si aparecen hallazgos, investigalos y corregilos dentro del alcance autorizado.

**Límites:**
- Exclusivamente datos ficticios y bases desechables.
- No modificar bases persistentes, infraestructura ni secretos.
- No modificar Feature 5, RAG, skills ni estándares.
- No activar funcionalidades con estudiantes reales.
- No realizar commit, push, PR, merge, despliegue ni archive sin autorización posterior.
- Mantener abiertos los riesgos residuales y las deudas técnicas correspondientes.

Delegá la implementación, pruebas, seguridad y revisión adversarial al workflow oficial instalado.

**Resultado esperado:** primer incremento implementado y validado, con evidencias, hallazgos y recomendación GO/NO-GO para autorizar commit y apertura del primer PR.
```

**Prompt 8 — implementación del segundo incremento (eliminación de cuenta) (transcripción, línea 142830, 2026-12-02 14:18 UTC; mensaje textual):**

```
Continuá con el segundo incremento de `personal-data-erasure` utilizando el workflow oficial OpenSpec + SpecBoot de AsistenteIA.

**Objetivo:** implementar de forma segura la eliminación de cuenta (`DELETE /users/me`), completando el alcance aprobado del cambio.

**Decisiones aprobadas:**
- Trabajar en una rama nueva desde `origin/main` en `051e4f8`, utilizando un worktree aislado.
- Implementar el borrado de cuenta conforme al contrato y los artefactos OpenSpec aprobados.
- Exigir contraseña y aplicar el límite inicial de cinco intentos por minuto, verificando que proteja efectivamente la operación.
- Mantener el comportamiento 409 para docentes con asignaturas.
- Respetar las decisiones E3 y E9 sobre privilegios y permisos.
- Preservar los controles de consentimiento del PR #43 y verificar que no existan regresiones.
- Utilizar exclusivamente datos ficticios y bases desechables.

**Autorizaciones y límites:**
- Autorizo implementar código, pruebas y documentación estrictamente necesarios para el segundo incremento.
- Autorizo las revisiones adversariales y verificaciones exigidas por el workflow, incluida la corrección autónoma de hallazgos dentro del alcance.
- No modificar bases persistentes, contenedores del usuario, infraestructura ni secretos.
- No modificar la carpeta principal, Feature 5, RAG, skills ni estándares generales.
- No utilizar Gemini ni datos reales.
- No realizar commit, push, PR, merge, despliegue ni archive.
- No cerrar TD-084 ni TD-072 sin evidencia suficiente.

Reutilizá las evidencias existentes del PR #43 y evitá repetir controles suficientemente validados.

**Resultado esperado:** eliminación de cuenta implementada y validada, revisión adversarial independiente, riesgos residuales identificados y recomendación GO/NO-GO para autorizar commit y apertura del PR 2.
```

**Otros pedidos y aprobaciones (resumido, no textual; los prompts elegidos conservan su número original):**

- Prompt 2: aprobadas E1, E2, E5, E6, E7, E8, E10 y E11 solo para desarrollo con datos ficticios; autorizadas la migración 0010 y los cambios de contrato dentro de E1; un único cambio con dos PR secuenciales; sin modificar las reglas de métricas ni cerrar sus riesgos de privacidad. E3, E4 y E9 quedaron condicionadas (revisión de seguridad independiente del privilegio de borrado, protección frente a tokens robados y ausencia de regresiones en la CLI).
- Prompts 4 y 5 (primer incremento): completar pruebas, mutación, servidor real, navegador y nueva revisión adversarial, en secuencia, sin omitir controles y registrando como BLOQUEADA la verificación que no pudiera hacerse; liberar memoria solo de entornos descartables propios; textos del retiro aprobados provisionalmente y luego de forma final; máximo de cinco intentos de contraseña por minuto como criterio inicial del segundo incremento; commit, push y PR 1 tras la revisión pendiente de la tarea 7.2, con `mypy --strict` confirmado en CI. Quedaron pendientes los cambios en `backend-standards.md`, `readme.md` y el tratamiento de los 503.
- Prompts 6 y 7: registrar el CI y cerrar la tarea 7.3 en el PR #43; tratar un 503 como resultado desconocido, sin asumir que el retiro falló; merge del PR #43 sin aplicar la migración 0010 a bases persistentes ni desplegar.
- Prompts 9 a 11: «podes probar de nuevo» (ver 19.3, punto 8); publicar el PR 2, con textos, commit, push y apertura ya aprobados, tras la revisión pendiente; merge squash del PR #44 con CI aprobado, conservando la rama y sin migraciones persistentes.
- Prompts 12 y 13: marcar la tarea 8.11 con `mypy --strict` y el CI de `main` como respaldo; reconciliar E7 con `privacy-consent-ui`; PR documental y merge squash del PR #45, sin `/opsx:sync` ni archive todavía.
- Prompts 14 a 17: ajustes mínimos en `docs/backend-standards.md` y `readme.md`; revisar el requisito eliminado de `conversation-history`; registrar la intermitencia de `open_fds_in` sin corregirla; commit, push y PR documental; merge squash del PR #46 y, después, sincronización y archive, deteniéndose ante cualquier diferencia funcional con la simulación; aprobar ese resultado y publicar el archive en un PR, registrando el uso de IA sin inventar citas ni presentar resúmenes como transcripciones.
- Límites repetidos: sin Gemini ni datos reales, sin modificar bases persistentes, infraestructura, secretos ni skills; TD-072, TD-084 (a–e), TD-085 y TD-086 abiertas; `privacy-consent-ui` intacto, con sus tres tareas pendientes.

**Aprobaciones textuales (fragmentos de mensajes del usuario):**

| Transcripción, línea | UTC | Fragmento literal |
|---|---|---|
| 140012 | 2026-12-01 01:24 | «**Decisiones aprobadas:** B2, E3, E4 y E9 conforme a las recomendaciones del último informe.» |
| 140012 | 2026-12-01 01:24 | «Autorizo actualizar los artefactos OpenSpec para reflejar estas decisiones y avanzar con la implementación incremental, comenzando por el retiro de consentimiento y respetando la división en dos PR previamente aprobada.» |
| 141756 | 2026-12-02 00:43 | «Apruebo provisionalmente los textos del retiro de consentimiento» |
| 141756 | 2026-12-02 00:43 | «apruebo como criterio inicial un máximo de cinco intentos de contraseña por minuto» |
| 142522 | 2026-12-02 13:15 | «Apruebo los textos finales del retiro de consentimiento.» |
| 142522 | 2026-12-02 13:15 | «Autorizo commit, push de la rama correspondiente y apertura del PR 1 hacia `main`.» |
| 142762 | 2026-12-02 13:58 | «Autorizo explícitamente el merge del PR #43 hacia `main`.» |
| 144820 | 2026-12-02 16:24 | «Las decisiones sobre textos finales, commit, push y apertura del PR 2 **ya están aprobadas**.» |
| 145074 | 2026-12-02 16:55 | «Autorizo explícitamente el merge squash del PR #44 hacia `main`.» |
| 145757 | 2026-12-02 18:46 | «Autorizo commit, push y PR documental del cierre» |
| 145919 | 2026-12-02 19:17 | «Autorizo explícitamente el merge squash del PR #46 hacia `main`» |
| 146028 | 2026-12-02 19:32 | «Apruebo la sincronización y el archive local realizados, según las evidencias reportadas.» |

**Decisiones del usuario (resumidas, no textuales):** un cambio con dos Pull Requests (retiro del consentimiento con la página «Mi cuenta», y después eliminación de cuenta); el retiro mueve la versión aceptada a otra columna y deja `consent_version` vacía para que el código anterior también rechace al usuario (B2); el permiso `DELETE` sobre `users` para el rol de la API (E3), la contraseña en el cuerpo de `DELETE /users/me` con límite por cuenta (E4), la baja de los tres permisos sin uso del rol CLI (E9); un 503 sigue tratándose como resultado desconocido; solo datos ficticios y bases desechables; cada commit, push, PR, merge y el archive con autorización propia.

### 19.2 Cómo se usó el flujo y los subagentes

- El flujo lo siguió la propia sesión (instrucciones de `openspec apply`, pruebas primero, tareas de `tasks.md` marcadas al verificarse). Las definiciones de agentes de backend y frontend del repositorio solo planifican y revisan: no se les delegó código.
- Se usaron siete revisiones independientes (subagentes de solo lectura, sin ejecutar nada): dos de la planificación, tres del primer incremento (código; reevaluación de las correcciones; reporte de evidencias) y dos del segundo (código; reporte actualizado). Sus hallazgos y su resolución constan en los reportes de `openspec/changes/archive/2026-12-02-personal-data-erasure/reports/`.
- El revisor no ejecutó pruebas: las cifras de pruebas y de mutación son las del reporte y las del CI.

### 19.3 Correcciones, desviaciones y hallazgos

1. **Planificación:** la primera revisión dio FAIL (3 mayores: un retiro oculto tras un 403, textos que contradecían la especificación de navegación y la política, y un límite sin valor). Corregidos, la segunda dio PASS WITH GAPS.
2. **Primer incremento, código:** FAIL en la primera revisión (el enlace «aceptar de nuevo» rebotaba con una sesión desactualizada; faltaba la evidencia en la carpeta del cambio) y FAIL de nuevo en la segunda solo por la evidencia; con el reporte escrito, la tercera lectura dio PASS WITH GAPS. Menores corregidos: aceptación registrada antes del commit, textos para estudiante retenido y docente, foco, botón de confirmar durante un resultado desconocido y borrado de historial con resultado desconocido.
3. **Desviación:** durante las verificaciones del primer incremento, Claude Code detuvo por falta de memoria el servidor de pruebas del frontend y la repetición de la suite del backend; no se reiniciaron hasta que el usuario lo pidió y autorizó liberar solo recursos propios.
4. **Pruebas existentes rotas por el cambio:** tras la implementación del primer incremento fallaron 23 pruebas previas que no conocían las columnas nuevas ni la lectura con bloqueo; se actualizaron. Después, la protección de cobertura de rutas por rol exigió un escenario para la ruta nueva.
5. **Segundo incremento:** la puerta de privilegios del CI encontró cuatro problemas reales (un método llamado `exists` que el inventario no resolvía, un escenario que prohibía borrar `users` y ahora está permitido, la protección de cobertura de rutas y conteos que compartían base con otros escenarios); se corrigieron antes de publicar.
6. **CI del PR 2:** la primera corrida falló en `mypy --strict` por un error de tipos en una prueba propia (una tupla reasignada con otro largo). El equipo bloquea `mypy`, por eso no se había ejecutado; se comprobó que sí corre dentro del contenedor de pruebas, se corrigió y el CI pasó.
7. **Afirmación inexacta de la sesión:** en un informe se dijo que la tarea 8.11 había quedado cerrada con el CI cuando seguía sin marcar; se corrigió en el informe siguiente y se cerró con el CI de `main`.
8. **Mensaje ambiguo:** el mensaje del usuario de la línea 142962 («podes probar de nuevo») llegó sin una acción fallida visible; se interpretó como pedido de continuar con la implementación y no como informe de un fallo.
9. **Prueba intermitente (TD-086):** al fusionar el PR 45 una corrida de CI falló dos veces en `test_temporary_files_do_not_accumulate_over_mixed_uploads` por una carrera en el ayudante `open_fds_in`; es código anterior y ajeno al cambio. Se registró y, por indicación del usuario, no se corrigió aquí.
10. **Sincronización de especificaciones:** se simuló en una copia con el comando oficial (+20 añadidos, 4 modificados, 1 eliminado, 33 de 33 válidas); el archive real dio un resultado idéntico. El requirement eliminado de `conversation-history` se comparó obligación por obligación antes: solo cambia la del rol CLI (decisión E9).
11. **Divergencias de documentos resueltas con autorización:** `docs/backend-standards.md` definía el consentimiento del chat por la fecha de aceptación (que un retiro deja puesta) y `readme.md` no tenía las columnas ni las operaciones; se corrigieron lo mínimo.
12. **Alcance acotado:** el cambio `privacy-consent-ui` no se editó (sigue activo con tres tareas del dueño); la reconciliación de E7 quedó como tabla en un reporte.

### 19.4 Resultados de validación

- **Primer incremento (PR #43, SHA de merge `051e4f8`):** suite del backend 3268 aprobadas; puerta de privilegios 149, 457 y 540 pruebas en clústeres nuevos; frontend 837 aprobadas (97 % de líneas) y 43 de Playwright; 9 de 9 mutaciones detectadas; llamadas `curl` a un servidor real y recorrido con Playwright MCP sobre un entorno desechable; CI de `main` verde.
- **Segundo incremento (PR #44, SHA de merge `e6ea2de`):** suite del backend 3329 aprobadas; puerta de privilegios 149, 460 y 540; frontend 857 aprobadas y 44 de Playwright; 12 de 12 mutaciones detectadas; `curl` con cuerpo en `DELETE` contra un servidor real (204, 401, 403, 409, 422 y 429 con `Retry-After`); recorrido con Playwright MCP; `mypy --strict` sin problemas en 342 archivos en el CI de `main`.
- **Cierre:** PR #45 (`28895ac`) y PR #46 (`1b0e29d`) de solo documentación, con CI verde; `openspec validate --all --strict` 33 de 33 tras el archive.
- **Verificaciones limitadas:** las pruebas de mutación se hicieron sobre una copia descartable y solo constan en los reportes; la actualización con Compose y la sentencia SQL de restauración no se ensayaron; la migración `0010` y los permisos no se aplicaron a ninguna base persistente.

### 19.5 Riesgos residuales

- **TD-085 (abierta):** el rol de la API puede borrar cualquier cuenta sin asignaturas y las guardas son de código; la confirmación con contraseña no protege contra quien tenga un token robado y la contraseña; el límite es por proceso y se reinicia; las copias de seguridad no se reescriben y una restauración resucita cuentas; lo enviado a Gemini no se recupera; quedan marcadores legales en la política.
- **TD-084 (a–e), TD-072 y TD-086 (abiertas):** una restauración reactiva consentimientos retirados; una vuelta atrás de la migración pierde la evidencia del retiro; solo se guarda el último ciclo; las métricas docentes siguen sin filtrar por consentimiento; el ayudante `open_fds_in` es intermitente.
- Antes de usar el código en una base persistente hay que aplicar `db-migrate` (con autorización y un backup verificado) y comprobar `db-verify`; no se activó ninguna función con estudiantes reales.
- `privacy-consent-ui` sigue pendiente de su propia actualización con la tabla de reconciliación de E7.

---

## 20. Preferencias explícitas de explicación (`student-learning-profile`, Feature 5)

**Herramientas:** Claude Code (modelo `claude-sonnet-5-5`, según la transcripción), OpenSpec 1.15.0 y SpecBoot; Docker (bases PostgreSQL con pgvector desechables), Playwright (suite y MCP), GitHub CLI y CI de GitHub Actions; revisión adversarial con subagentes independientes de contexto limpio y de solo lectura; revisión automática de Codex en el PR #50 (comentario del conector de GitHub). No se usó Gemini ni datos reales; el modelo fue siempre el simulado.

Los bloques de código de 20.1 son el texto íntegro de los tres prompts elegidos como representativos entre los mensajes del usuario sobre este cambio, copiado de la transcripción de la sesión por un programa (se indica la línea y la hora UTC) y comprobado contra ella; la tabla de aprobaciones cita fragmentos literales de mensajes del usuario, incluidos algunos que aquí solo se resumen, también comprobados por programa. Los mensajes del sistema, las notificaciones automáticas y los informes de los subagentes no se presentan como palabras del usuario. Todo lo demás de la sección son resúmenes escritos después, no transcripciones. Se omiten los mensajes del usuario sobre otros cambios de la misma sesión.

### 20.1 Prompts y aprobaciones del usuario

**Prompt 1 — planificación del primer incremento, sin implementar (transcripción, línea 146340, 2026-12-02 20:17 UTC; mensaje textual):**

```
Continuá con AsistenteIA utilizando el workflow oficial OpenSpec + SpecBoot.

**Objetivo:** planificar el primer incremento experimental de Feature 5, `student-learning-profile`, conforme a `docs/roadmap.md`.

**Decisiones aprobadas:**
- Incorporar al alcance de planificación únicamente preferencias explícitas de explicación, seleccionadas por el estudiante desde opciones cerradas.
- Las preferencias serán opcionales, por estudiante y asignatura, visibles, editables y eliminables.
- Sin inferencias de comprensión, rendimiento, dificultades ni memoria generada por IA.
- Sin preferencias guardadas, el asistente deberá conservar su comportamiento actual.
- Mantener el RAG existente sin cambios.

**Alcance autorizado:**
- Exploración y creación de los artefactos OpenSpec de planificación.
- Evaluar consentimiento específico, retención, aislamiento de datos, eliminación, impacto en prompts y dependencias con `personal-data-erasure`.
- Identificar los cambios mínimos necesarios de contrato, esquema y permisos, sin ejecutarlos.
- Proponer controles para evitar regresiones en respuestas y citas.
- Reutilizar evidencias existentes y respetar los procedimientos del workflow oficial.

**Límites:**
- No implementar código ni ejecutar migraciones.
- No modificar bases persistentes, infraestructura, secretos, skills ni estándares.
- No utilizar Gemini ni datos reales.
- No modificar otros cambios OpenSpec ni los experimentos RAG.
- No realizar commit, push, PR, merge, despliegue ni archive.
- No actualizar la carpeta principal ni eliminar worktrees.

Si la planificación requiere extender decisiones de alcance, tratamiento de datos o contratos aprobados, presentá alternativas y solicitá autorización antes de modificarlos.

**Resultado esperado:** propuesta OpenSpec validada, riesgos, dependencias, decisiones pendientes y recomendación GO/NO-GO para implementar el primer incremento de Feature 5.
```

**Prompt 2 — revisión adversarial independiente de la planificación (transcripción, línea 146725, 2026-12-02 20:26 UTC; mensaje textual):**

```
Continuá con `student-learning-profile` utilizando el workflow oficial OpenSpec + SpecBoot.

**Objetivo:** realizar una revisión adversarial independiente de la planificación de Feature 5 antes de autorizar su implementación.

**Autorizaciones:**
- Ejecutar la revisión mediante un agente independiente, con contexto limpio y acceso de solo lectura.
- Evaluar los artefactos OpenSpec, las decisiones Q1–Q10 y su coherencia con los contratos, estándares y capacidades existentes.
- Priorizar seguridad, privacidad, consentimiento, aislamiento entre estudiantes y asignaturas, eliminación de datos, integridad del prompt y riesgos de regresión.
- Revisar especialmente las dependencias con `personal-data-erasure` y las condiciones para utilizar datos ficticios.
- Reutilizar las evidencias existentes y seguir los controles establecidos por OpenSpec + SpecBoot.

**Límites:**
- No implementar ni modificar código.
- No alterar los artefactos de planificación durante la revisión.
- No modificar bases de datos, infraestructura, secretos, skills ni estándares.
- No utilizar Gemini ni datos reales.
- No realizar commit, push, PR, merge, despliegue ni archive.
- No ampliar el alcance de Feature 5.

**Resultado esperado:** informe breve con hallazgos clasificados por severidad, evidencias, riesgos residuales, decisiones que requieren mi aprobación y recomendación GO/NO-GO para implementar.

Si encontrás problemas, proponé correcciones proporcionadas sin ejecutarlas ni modificar decisiones previamente aprobadas.
```

**Prompt 3 — decisiones Q1, Q3 a Q6, Q10, M1, M3 y corrección de la planificación (transcripción, línea 146842, 2026-12-02 20:53 UTC; mensaje textual):**

```
Continuá con `student-learning-profile` mediante el workflow oficial OpenSpec + SpecBoot.

**Objetivo:** corregir la planificación de Feature 5 conforme a los hallazgos de la revisión adversarial, sin iniciar implementación.

**Decisiones aprobadas:**
- Q1: alcance exclusivamente experimental, desactivado por defecto y con datos ficticios; registrar expresamente R-D1, R-D7 y R-D10.
- Q3: consentimiento vigente y aviso explícito al guardar preferencias.
- Q4: conservar provisionalmente la versión de política actual, sin habilitar estudiantes reales.
- Q5: eliminar preferencias cuando el estudiante se desinscribe, evitando su reactivación silenciosa.
- Q6: exigir consentimiento vigente para guardar o modificar preferencias.
- Q10: aprobar el diseño de la tabla y migración 0011, sin ejecutarla.
- M1: mantener accesible la eliminación de preferencias aun con el interruptor desactivado.
- M3: establecer garantías transaccionales y pruebas de concurrencia.
- PUT: respuesta 200 con la representación actualizada; 404 ante falta de acceso y 403 ante ausencia de consentimiento.
- Mantener la eliminación global de preferencias.
- Evitar instrucciones que incorporen conocimiento externo o numeración confundible con citas.

**Autorizaciones:**
- Actualizar exclusivamente los artefactos de planificación mediante el workflow oficial.
- Resolver los hallazgos documentales y de especificación relacionados con esta revisión.
- Ejecutar validaciones OpenSpec y una nueva revisión adversarial independiente.

**Límites:**
- No implementar código ni ejecutar migraciones.
- No modificar bases persistentes, infraestructura, secretos, skills ni estándares.
- No modificar otras features, cambios OpenSpec ni experimentos RAG.
- No utilizar Gemini ni datos reales.
- No realizar commit, push, PR, merge, despliegue ni archive.
- No actualizar la carpeta principal ni eliminar worktrees.

**Resultado esperado:** artefactos corregidos, hallazgos M1–M4 resueltos o documentados, decisiones pendientes identificadas y recomendación GO/NO-GO para implementar Feature 5.
```

**Otros pedidos y aprobaciones (resumido, no textual; los prompts elegidos conservan su número original):**

- Prompts 4 y 5: commit, push y PR de la planificación; merge squash del PR #48 solo para incorporarla, con PR fusionable y CI aprobado, conservando pendientes las decisiones Q.
- Prompt 6 (backend): rama y worktree aislados desde `origin/main`; solo preferencias explícitas, sin inferencias; `STUDENT_PREFERENCES_ENABLED` apagado; migración 0011 solo en bases desechables con datos ficticios; chat y RAG sin cambios cuando no hay preferencias; Q2 y Q9 provisionales, sin aprobación para merge; Q12–Q14 por presentar; sin tocar `docs/base-standards.md` §8 ni `openspec/config.yaml` sin aprobación; sin commit ni PR.
- Prompts 7 y 8: aprobadas Q2 y Q9 (ajustando conflictos con las citas `[n]`), Q12 y Q14, y Q13 abierta sin habilitar uso real; autorizados los ajustes mínimos de gobierno para R-D1, R-D7 y R-D10, evaluar el riesgo de concurrencia F2, commit, push y PR 1; después, merge squash del PR #49, sin frontend todavía y con Q7, Q8 y Q11 abiertas.
- Prompts 9 y 10 (frontend): Q11 mantiene visible «Borrar todas mis preferencias» con el interruptor apagado; las opciones de edición, solo con la función habilitada; primero sin publicar y luego, autorizada `VITE_STUDENT_PREFERENCES_ENABLED` en `docs/frontend-standards.md`, la actualización del roadmap y los textos en español, commit, push y PR 2 sin merge, con Q7, Q8 y TD-087 abiertas.
- Prompts 11 y 12: actualizar la descripción del PR #50 (16/16 mutaciones) si la evidencia lo confirmaba, revisar `c708b63`, merge squash y CI de `main`; evaluar el cierre separando la validación simulada de la del modelo real, registrar la intermitencia de Vitest y listar pendientes de documentación, sin sincronizar ni archivar.
- Prompt 13: dividir la tarea 3.4 (opción 2) y marcar solo la evaluación offline; la evaluación con modelo real, como cambio aparte; Q8 y TD-087(d) abiertas, bloqueando todo uso fuera de desarrollo; corregir D1 y D3; actualizar `prompts.md` (D2) y `docs/lessons-learned.md` (D4); TD-088 sin afirmar una causa; sincronizar y archivar en local, deteniéndose ante diferencias funcionales, sin commit ni PR.
- Límites repetidos: sin Gemini ni datos reales, sin migraciones ni cambios en bases persistentes, sin despliegue, sin tocar la carpeta principal ni sus contenedores, sin modificar infraestructura, secretos ni skills.

**Aprobaciones y límites (fragmentos literales de mensajes del usuario):**

| Línea | Hora UTC | Fragmento |
|---|---|---|
| 147275 | 2026-12-02 22:39 | «Autorizo commit, push y PR de planificación de Feature 5» |
| 147389 | 2026-12-02 22:43 | «merge squash del PR #48 hacia `main`» |
| 149774 | 2026-12-03 10:53 | «Realizar commit, push exclusivamente de `feature/student-learning-profile` y abrir el PR 1 hacia `main`.» |
| 150273 | 2026-12-03 21:45 | «Autorizo explícitamente el merge squash del PR #49 hacia `main`.» |
| 150469 | 2026-12-03 22:14 | «No realizar commit, push, PR, merge ni archive.» |
| 151580 | 2026-12-03 22:56 | «Ejecutar commit, push exclusivamente de `feature/student-learning-profile-ui` y abrir el PR 2 hacia `main`.» |
| 151899 | 2026-12-04 13:55 | «Ejecutar el merge squash del PR #50 hacia `main`» |
| 152098 | 2026-12-04 23:19 | «No realizar commit, push, PR, merge, sincronización ni archive.» |
| 152379 | 2026-12-04 23:25 | «Aplicar la opción 2: dividir la tarea 3.4» |
| 152379 | 2026-12-04 23:25 | «No realizar commit, push, PR ni merge sin una autorización posterior.» |

**Decisiones del usuario (resumidas, no textuales):** primer incremento experimental con preferencias explícitas y opciones cerradas, sin inferencias, apagado por defecto y con datos ficticios; Q2 (cuatro opciones cerradas), Q9 (frases constantes, ajustando cualquier conflicto con las citas `[n]`), Q12 (orden de migración y privilegios como condición de un despliegue futuro), Q13 (la deuda de restauración queda abierta), Q14 (sin límite de tasa adicional), Q11 (la acción «Borrar todas mis preferencias» sigue visible en «Mi cuenta» con el interruptor apagado); Q7 y Q8 quedaron pendientes hasta el cierre; autorizaciones puntuales para editar `docs/base-standards.md` §8, `openspec/config.yaml`, `docs/backend-standards.md`, `docs/roadmap.md` y `docs/frontend-standards.md` (variable `VITE_STUDENT_PREFERENCES_ENABLED`); en el cierre, la opción 2 (dividir la tarea 3.4), la autorización de actualizar `prompts.md` y `docs/lessons-learned.md`, y registrar TD-088 sin afirmar una causa no verificada.

### 20.2 Cómo se usó el flujo y los subagentes

- El flujo lo siguió la propia sesión: planificación con `opsx:propose`, implementación con pruebas primero y tareas de `tasks.md` marcadas al verificarse, y archive con `opsx:archive`. Las definiciones de agentes del repositorio no recibieron código.
- Revisiones independientes (subagentes de solo lectura): dos de la planificación, una del código del backend y una del frontend. Sus hallazgos y su resolución constan en `reports/` del cambio. Los subagentes no ejecutaron pruebas; las cifras son las de los informes y las del CI.
- Tres aprobaciones de merge (#48, #49 y #50) se dieron en mensajes separados del usuario; ningún merge ni archive se hizo por una notificación del sistema o un informe de subagente.

### 20.3 Correcciones, desviaciones y hallazgos

1. **Planificación:** dos revisiones adversariales independientes, ambas PASS WITH GAPS sin Blocker. La segunda encontró cuatro hallazgos mayores documentales (entre ellos el par baja de matrícula frente a eliminación de cuenta) y siete menores; se corrigieron sin cambiar decisiones del dueño.
2. **Backend (PR #49):** la frase de `step_by_step` entraba en conflicto con las citas `[n]` y se reformuló (Q9). El inventario de privilegios no reconocía el `upsert` con `pg_insert` y la sentencia se escribió en una forma que sí ve. Desviación registrada: parte de las pruebas se escribió después del código del primer tramo y se compensó con 18 mutaciones, todas detectadas. Revisión adversarial: PASS WITH GAPS, sin Blocker ni Major.
3. **Ejecución mezclada:** la primera corrida completa de integración mezcló pruebas por rol y ordinarias en un solo clúster y se rompió (49 fallos y 1254 errores); se repitió con la separación por marcadores del CI (lección L65).
4. **CI de `main` tras el PR #49:** el job `frontend` falló una vez por un `EnvironmentTeardownError` con los 53 archivos de prueba aprobados y pasó al repetirlo; se registró como TD-088 sin causa determinada.
5. **Frontend (PR #50):** la primera revisión adversarial dio FAIL (dos Major: una variable pública no incluida en `docs/frontend-standards.md` y un texto que remitía a un panel inexistente con el interruptor apagado); ambos se cerraron, se corrigieron 9 menores y 1 se aceptó. La primera corrida de CI del PR falló por un defecto real de doble activación en código propio; se corrigió con una guarda síncrona (`c708b63`, lección L63).
6. **Error de la sesión:** una captura de pantalla con ruta relativa se guardó en la carpeta principal; se borró de inmediato y desde entonces se usaron rutas absolutas.
7. **Revisión automática:** Codex revisó `3b781b8` sin hallazgos; no revisó `c708b63`. La revisión incremental de `c708b63` la hizo la propia sesión, no un revisor independiente.
8. **Cierre:** la evaluación offline con el modelo simulado se repitió sobre el código fusionado; la tarea 3.4 se dividió y la comparación con el modelo real quedó planificada en `student-preferences-real-model-evaluation`.

### 20.4 Resultados de validación

- **PR #49 (backend), merge `8ac9a34`:** unitarias 2288 aprobadas, integración 1347 aprobadas, `mypy --strict` sin problemas en 354 archivos, puerta de privilegios y `alembic check` sin diferencias; 18 de 18 mutaciones detectadas; prueba con servidor real en una base desechable.
- **PR #50 (frontend), merge `ebb11d0`:** 930 pruebas de Vitest aprobadas (57 archivos, 1 omitida), Playwright con API simulada 46 aprobadas y 9 omitidas, 16 de 16 mutaciones detectadas, recorrido real con Playwright MCP en una pila desechable; CI de `main` en `ebb11d0` con `frontend`, `backend` y `privileges` en verde.
- **Cierre:** evaluación offline repetida sobre `ebb11d0` (tres corridas idénticas a la anterior a la función, sin problemas); `openspec validate --all --strict` en verde.
- **Verificaciones limitadas:** el efecto de las cuatro opciones sobre un modelo real no se midió; la migración `0011` y los permisos no se aplicaron a ninguna base persistente; ningún interruptor se activó fuera de desarrollo.

### 20.5 Riesgos residuales

- **Q8 y TD-087 (abiertas):** sin medición con modelo real (planificada en `student-preferences-real-model-evaluation`, sin iniciar); texto legal de la política pendiente (versión `2026-10-v1`); restauración de copias de seguridad (TD-085); sin límite de tasa adicional (Q14).
- **TD-084, TD-072, TD-086 y TD-088 (abiertas).**
- **Estudiantes reales bloqueados** por R-D10, TD-003, TD-063 y TD-064; esta función no los levanta.
- Antes de cualquier despliegue hay que aplicar `0011` y sus permisos con autorización y un backup verificado.

## 21. Evaluación con modelo real de las preferencias de explicación (`student-preferences-real-model-evaluation`)

**Herramientas:** Claude Code (modelo `claude-sonnet-5-5`, según la transcripción), OpenSpec 1.15.0 y SpecBoot; Docker (bases PostgreSQL con pgvector desechables y la imagen de pruebas con el modelo de embeddings local); GitHub CLI y CI de GitHub Actions; revisión adversarial con subagentes independientes de contexto limpio y de solo lectura; revisión automática de Codex en los PR #54 y #55 (comentarios del conector de GitHub). **Sí se usó Gemini** (`gemini-3.1-flash-lite`, capa gratuita), solo en las seis corridas de la etapa B, con preguntas y documentos ficticios y estudiantes sintéticos, 270 solicitudes en total contadas en el libro de registro propio del cambio; nunca datos reales y nunca en el CI. La extensión de Chrome no estaba conectada, así que el agente no pudo leer Google AI Studio: el cupo lo confirmó el propietario por escrito antes de cada corrida.

Los bloques de código de 21.1 son el texto íntegro de los tres prompts elegidos como representativos entre los mensajes del usuario sobre este cambio, copiado de la transcripción de la sesión por un programa (se indica la línea y la hora UTC) y comprobado contra ella; solo se quitó la etiqueta de pegado que envuelve a algunos mensajes. La tabla de aprobaciones cita fragmentos literales de mensajes del usuario, incluidos algunos que aquí solo se resumen, también comprobados por programa. Los mensajes del sistema, las notificaciones automáticas, los resúmenes de contexto y los informes de los subagentes no se presentan como palabras del usuario. Todo lo demás de la sección son resúmenes escritos después, no transcripciones. Se omiten los mensajes del usuario sobre otros cambios de la misma sesión y las respuestas del asistente.

### 21.1 Prompts y aprobaciones del usuario

**Prompt 2 (transcripción, línea 153090, 2026-12-05 00:27 UTC; mensaje textual):**

```
Continuá con `student-preferences-real-model-evaluation` utilizando el workflow oficial OpenSpec + SpecBoot instalado en el proyecto.

**Decisiones aprobadas E1–E5:**

- E1: ejecución por etapas, comenzando exclusivamente con pruebas offline sin Gemini.
- E2: margen exploratorio de 10 puntos porcentuales para las métricas propuestas, sin tolerancia para indicadores críticos. Incorporar el estado «no concluyente» cuando la variabilidad impida una comparación confiable. No presentar resultados exploratorios como evidencia estadística concluyente.
- E3: planificación de seis corridas como máximo, con presupuesto estimado de 270 solicitudes y ledger independiente. Esto no autoriza consumir solicitudes reales.
- E4: aceptar provisionalmente golden set v0.2-draft únicamente para esta evaluación, documentando sus limitaciones y garantizando trazabilidad.
- E5: incluir una repetición del baseline para observar variabilidad.

**Objetivo:** actualizar los artefactos de planificación e implementar y validar únicamente el alcance offline, incluyendo el ensayo con embedder real local y modelo simulado.

Respetá los procedimientos, revisiones adversariales y controles establecidos por OpenSpec + SpecBoot. Reutilizá evidencias existentes y evitá ampliar el alcance.

**Autorizaciones y límites:**
- Autorizada la actualización de artefactos, implementación offline, pruebas y documentación estrictamente relacionadas con este cambio.
- Permitida la creación de la rama de trabajo correspondiente.
- No modificar archivos ajenos al cambio ni sobrescribir trabajo pendiente del entorno principal.
- No realizar llamadas a Gemini, consumir presupuesto ni ejecutar corridas reales.
- No modificar bases persistentes, infraestructura, secretos, skills ni estándares.
- No ejecutar push, abrir PR, merge, despliegue ni archive sin autorización posterior.

Si una verificación falla, investigá y corregí dentro del alcance autorizado, repitiendo los controles afectados.

Al finalizar, entregá un informe breve con decisiones registradas, implementación, pruebas, revisión adversarial, riesgos residuales y recomendación GO/NO-GO para solicitar autorización de la primera corrida real.

Detenete antes de cualquier consumo de Gemini.
```

**Prompt 10 (transcripción, línea 154955, 2026-12-05 03:35 UTC; mensaje textual):**

```
Continuá con la etapa B de `student-preferences-real-model-evaluation`, utilizando el workflow oficial OpenSpec + SpecBoot instalado en el proyecto.

**Autorizo exclusivamente la primera corrida real baseline con Gemini**, utilizando el golden set v0.2-draft aprobado para esta evaluación exploratoria.

Condiciones:
- Verificá previamente los límites vigentes y el cupo disponible en AI Studio. Si no podés confirmarlos, detenete y solicitá la información necesaria.
- Autorizo un máximo de 50 solicitudes reales para esta única corrida.
- Actualizá exclusivamente el ledger propio del cambio, registrando la autorización y el consumo efectivo conforme a los controles existentes.
- Ejecutá únicamente baseline, sin preferencias forzadas.
- Conservá las evidencias de ejecución, trazabilidad y resultados requeridos por el workflow oficial.
- Ante errores de cuota, consumo inesperado o fallas de seguridad, detené la ejecución sin ampliar el presupuesto.

Autorizaciones y límites:
- Permitida la ejecución del baseline y la actualización de sus evidencias y documentación asociadas.
- No ejecutar otras preferencias ni repetir baseline sin nueva autorización.
- No modificar infraestructura, bases persistentes, secretos, skills ni estándares.
- No habilitar estudiantes reales ni ejecutar despliegue.
- No ejecutar commit, push, PR, merge ni archive.

Reutilizá las evidencias offline existentes y respetá los controles de OpenSpec + SpecBoot, sin ampliar el alcance.

Entregá un informe breve con modelo utilizado, solicitudes autorizadas y consumidas, métricas obtenidas, incidencias, estado del ledger y recomendación GO/NO-GO para la siguiente corrida.

Detenete al finalizar el baseline y solicitá autorización explícita antes de continuar.
```

**Prompt 13 (transcripción, línea 155169, 2026-12-05 03:55 UTC; mensaje textual):**

```
Continuá con `student-preferences-real-model-evaluation` utilizando el workflow oficial OpenSpec + SpecBoot instalado en el proyecto.

Objetivo: consolidar el informe de la primera corrida real baseline y preparar la siguiente comparación con `step_by_step`.

El baseline terminó correctamente con 45 solicitudes, sin errores ni violaciones de aislamiento. Sus resultados constituyen una referencia exploratoria, no una validación productiva.

Analizá y documentá las métricas obtenidas, prestando especial atención a los seis casos con fuentes sin respaldo y su posible relación con TD-062, sin modificar el comportamiento del sistema.

Verificá la consistencia entre el ledger, los reportes y las evidencias de la corrida. Conservá la trazabilidad del modelo, golden set, digest y configuración utilizada.

Autorizaciones y límites:
- Autorizado el análisis de resultados y la actualización del informe correspondiente al baseline.
- No modificar código ni alterar los datos o resultados originales.
- No corregir TD-062 ni ampliar el alcance de la evaluación.
- No ejecutar nuevas llamadas a Gemini.
- No modificar el ledger para autorizar nuevas solicitudes.
- No ejecutar commit, push, PR, merge, despliegue ni archive.

Entregá un informe breve con resultados, hallazgos, riesgos residuales y las condiciones necesarias para autorizar la siguiente corrida.

Detenete antes de ejecutar `step_by_step` y solicitá autorización explícita.
```

**Otros pedidos y aprobaciones (resumido, no textual; los prompts elegidos conservan su número original):**

- Prompt 1: análisis de solo lectura de las decisiones E1–E5 (alternativas, recomendación y riesgos), sin modelo real.
- Prompts 3 a 6 (etapa A, sin Gemini): completar los controles en secuencia sin flexibilizarlos, con el libro de registro en `authorised_total` 0 y `spent` 0; informe final; commits, push y PR; orden aprobado para la etapa B (baseline, `step_by_step`, demás preferencias y baseline repetido); seguimiento del CI del PR #52.
- Antes de publicar la documentación de TD-089, ya estaba preparada en el commit local `df6bf1f`.
- Prompts 7 a 9: merge squash del PR #52; la intermitencia de Playwright se registra como TD-089 en un cambio documental aparte, sin corregirla (push de `docs/td-089-playwright-topics-flake`, PR y merge squash del PR #53).
- Prompts 11 y 12: cupo y clave confirmados para ejecutar el baseline, y su informe.
- Prompts 14 y 15 (corrida 2, `step_by_step`): `authorised_total` 100 y máximo de 50 solicitudes nuevas; no inferir disponibilidad de la ausencia de errores anteriores; lectura de AI Studio del proyecto TrabajoFinal (15 RPM, 250.000 TPM, 500 RPD y máximo de 45 RPD observado); misma clave y mecanismo seguro; veredicto formal pendiente del baseline repetido.
- Prompt 16 (corrida 3, `answer_length=brief`): `authorised_total` 150 y máximo de 50 nuevas; registrar los intentos fallidos; no corregir TD-062 ni las observaciones de idioma.
- Prompts 17 y 18 (corrida 4, `answer_length=detailed`): `authorised_total` 200; lectura de 138 solicitudes en AI Studio, con hasta 15 minutos de retraso y un margen estimado de 362; documentar la diferencia de 3 con el libro de registro sin alterar consumos.
- Prompts 19 y 20 (corrida 5, `explanation_style=with_examples`): `authorised_total` 250; lectura de 190 solicitudes; subcategorías de fuentes sin respaldo solo descriptivas, sin cambiar E2.
- Prompts 21 a 23 (corrida 6, baseline repetido; el 22 es idéntico al 21): `authorised_total` 270 y máximo estricto de 45; detenerse si el arnés exigía una reserva mayor; lectura de 228 solicitudes y 272 restantes; comparar las cuatro preferencias con los dos baselines como PASS, FAIL o NO CONCLUYENTE.
- Prompts 24 a 29: «prueba de nuevo»; commit, push y PR de la etapa B sin alterar resultados (FAIL para `step_by_step` y `detailed`, no concluyente para `brief` y `with_examples`; libro de registro en 270/270), verificando que no hubiera credenciales; revisión de solo lectura del PR #54, merge squash y confirmación del CI de `main`.
- Prompts 30 a 33 (cierre): tareas 5.1 y 5.2 en documentación; TD-062 abierta, a analizar antes de nuevas evaluaciones; idioma de `step_by_step` como mejora pendiente; estudiantes reales bloqueados; commit, push y PR desde `docs/student-preferences-stage-b-close`, sin `prompts.md`; nueva revisión de Codex sobre `5cd0e44` (la anterior solo cubría `8ff8431`) y merge squash del PR #55.
- Prompt 34: priorizar TD-062, mantener E2 y los veredictos, dejar la división de la métrica de fuentes sin respaldo para un cambio aparte, no modificar Q9 todavía, mantener abiertas Q8, TD-062 y TD-087, registrar los prompts en `prompts.md` sin inventar contenido y preparar el archive, sin operaciones Git no autorizadas.
- Límites repetidos: sin Gemini fuera de las corridas autorizadas, sin tocar infraestructura, bases persistentes, secretos, skills ni estándares, sin despliegue ni estudiantes reales, y cada push, PR o merge con autorización propia.

**Aprobaciones y límites (fragmentos literales de mensajes del usuario, comprobados por programa):**

| Línea | Hora UTC | Fragmento |
|---|---|---|
| 154190 | 2026-12-05 01:21 | «Autorizo reanudar las verificaciones pendientes de forma secuencial y con consumo controlado de memoria, evitando procesos paralelos que comprometan la estabilidad del entorno» |
| 154758 | 2026-12-05 02:11 | «Autorizo ejecutar el **merge squash del PR #52 hacia main**, utilizando el workflow oficial OpenSpec + SpecBoot instalado en el proyecto» |
| 154829 | 2026-12-05 02:49 | «Autorizo push exclusivamente de la rama docs/td-089-playwright-topics-flake» |
| 154902 | 2026-12-05 03:04 | «Autorizo ejecutar el **merge squash del PR #53 hacia main**, utilizando el workflow oficial OpenSpec + SpecBoot instalado en el proyecto» |
| 154955 | 2026-12-05 03:35 | «Autorizo exclusivamente la primera corrida real baseline con Gemini**, utilizando el golden set v0.2-draft aprobado para esta evaluación exploratoria» |
| 155014 | 2026-12-05 03:39 | «Confirmo cupo y clave; ejecutá el baseline» |
| 155253 | 2026-12-05 03:58 | «Autorizo exclusivamente la segunda corrida real con Gemini**, utilizando `explanation_style=step_by_step`» |
| 155280 | 2026-12-05 04:02 | «Confirmo mediante Google AI Studio, proyecto TrabajoFinal, los límites de Gemini 3.1 Flash Lite:» |
| 155462 | 2026-12-05 13:29 | «Autorizo exclusivamente la tercera corrida real con Gemini: `answer_length=brief`.**» |
| 155769 | 2026-12-05 13:50 | «Autorizo exclusivamente la cuarta corrida real con Gemini: `answer_length=detailed`.**» |
| 155786 | 2026-12-05 14:25 | «Autorizo exclusivamente la cuarta corrida real `answer_length=detailed`.**» |
| 155890 | 2026-12-05 14:39 | «Autorizo exclusivamente la quinta corrida real con Gemini: `explanation_style=with_examples`.**» |
| 155924 | 2026-12-05 14:46 | «Confirmo el cupo y autorizo ejecutar exclusivamente la quinta corrida real: `explanation_style=with_examples`.**» |
| 156035 | 2026-12-05 14:59 | «Autorizo exclusivamente la sexta corrida real con Gemini: baseline repetido, sin preferencias forzadas.**» |
| 156072 | 2026-12-05 15:01 | «Autorizo exclusivamente la sexta corrida real con Gemini: baseline repetido, sin preferencias forzadas.**» |
| 156097 | 2026-12-05 15:04 | «Confirmo el cupo y mantengo autorizada exclusivamente la sexta corrida real: baseline repetido, sin preferencias forzadas.**» |
| 156216 | 2026-12-05 15:16 | «Autorizo realizar commit, push y abrir un PR hacia main con las evidencias de la etapa B.**» |
| 156494 | 2026-12-05 15:44 | «Autorizo el merge squash del PR #54 hacia main» |
| 156656 | 2026-12-05 15:57 | «Autorizo commit, push y apertura de PR hacia main**, exclusivamente desde la rama `docs/student-preferences-stage-b-close`» |
| 156846 | 2026-12-05 16:38 | «Autorizo ejecutar el **merge squash del PR #55 hacia main**, utilizando el workflow oficial OpenSpec + SpecBoot instalado en el proyecto» |

**Decisiones del usuario (resumidas, no textuales):** evaluación por etapas (E1); margen exploratorio de 10 puntos, sin tolerancia en los indicadores críticos y un estado «no concluyente», nunca evidencia estadística concluyente (E2); como máximo seis corridas y unas 270 solicitudes con libro de registro propio (E3); golden set v0.2-draft aceptado provisionalmente (E4); un baseline repetido (E5); orden de las corridas: baseline, `step_by_step`, `answer_length=brief`, `answer_length=detailed`, `explanation_style=with_examples` y baseline repetido, cada una con su autorización, su lectura de cupo y un `authorised_total` nuevo; priorizar TD-062 antes de nuevas evaluaciones reales; dejar la posible división de la métrica de fuentes sin respaldo para un cambio independiente; registrar la revisión del idioma de `step_by_step` como mejora pendiente sin modificar Q9; mantener abiertas Q8, TD-062, TD-087 y las demás deudas, y bloqueados los estudiantes reales.

### 21.2 Cómo se usó el flujo y los subagentes

- El flujo lo siguió la propia sesión: planificación, etapa A sin modelo real (arnés y comparador con pruebas primero y comprobaciones de mutación), etapa B con las seis corridas reales (cada una en contenedores desechables, con la clave pasada solo como variable de entorno y sin imprimirla), informe por corrida, informe final y cierre documental con archive. Cuando el agente no pudo confirmar el cupo, se detuvo y esperó la lectura del propietario; tampoco infirió disponibilidad solo del libro de registro.
- Revisiones independientes (subagentes de solo lectura): dos de la etapa A (transcripción, líneas 153920 y 154400) y una de la evidencia de la etapa B (línea 156338). Los subagentes no ejecutaron Gemini.
- Revisión automática de Codex: sin hallazgos en el PR #54; un hallazgo P1 en el PR #55 sobre la tarea 5.2, corregido en `5cd0e44`; una segunda revisión pedida con `@codex review` no encontró hallazgos y el hilo se respondió y se resolvió.
- Los merges de los PR #52, #53, #54 y #55 se aprobaron en mensajes separados del usuario; ningún merge ni archive se hizo por una notificación del sistema o un informe de subagente.

### 21.3 Correcciones, desviaciones y hallazgos

1. **Etapa A, primera revisión (línea 153920):** PASS WITH GAPS, sin Blocker y con tres hallazgos mayores en el comparador: los indicadores críticos se contaban solo sobre los casos emparejados, las proporciones se calculaban sobre todos los tipos de caso y una corrida abortada no se detectaba. Se corrigieron con pruebas y comprobaciones de mutación. **Segunda revisión (línea 154400):** PASS WITH GAPS, sin Blocker ni Major y con hallazgos menores.
2. **Incidentes de la sesión:** un comando de shell sin entrada dejó un archivo vacío que se borró; una escritura por programa insertó bytes nulos en `cases.py` y se corrigió; una comprobación de mutación quedó aplicada cuando el sistema detuvo trabajos en segundo plano por memoria y se repitieron todas las comprobaciones (regla: buscar restos tras cualquier ejecución interrumpida); un error de `mypy` por ordenar valores de tipos mezclados se corrigió.
3. **PR #52:** un fallo del CI de frontend en una prueba de Playwright ajena al diff se resolvió repitiendo el trabajo y se registró como TD-089 (causa no determinada). Un error de red de `gh` al crear un PR no duplicó el PR.
4. **Cupo:** varias veces el agente no pudo leer AI Studio (extensión de Chrome no conectada) y se detuvo a pedir la lectura, también antes de las corridas 5 y 6; antes de la corrida 4 el propietario indicó no inferir disponibilidad solo del libro de registro.
5. **Corridas:** una llamada falló por `ConnectError` en la corrida 2 (`ans-ia01`) y otra por HTTP 503 en la corrida 3 (`ans-ia08`); el arnés no reintenta y las dos se contaron como gastadas. El primer lanzamiento de la corrida 3 falló antes de llamar al modelo por falta de la base de pruebas desechable y no gastó solicitudes. La corrida 6 solo cabía en el saldo con `--max-calls 45`.
6. **Diferencia con AI Studio:** el consumo de AI Studio superó al del libro de registro en 3, 10 y 3 solicitudes en tres lecturas; la causa no se conoce y no se modificaron los registros históricos.
7. **Tercera revisión (evidencia de la etapa B, línea 156338):** PASS WITH GAPS, sin Blocker, con un hallazgo mayor de redacción (el informe final decía que las tareas 4.1 y 4.2 seguían abiertas mientras `tasks.md` las marcaba) y varios menores, todos corregidos en el PR #54.
8. **Registros de las corridas no versionados:** el `.gitignore` del repositorio ignora `*.log`, de modo que los seis registros de corrida (sin claves, con su SHA-256 en los informes) no entraron en el PR #54 aunque su descripción los mencionaba; solo existen en la copia local del cambio archivado y los informes citan sus huellas.
9. **Resultado:** veredictos exploratorios bajo E2: FAIL para `step_by_step` y `detailed`, no concluyente para `brief` y `with_examples`; no se aprueba el uso de la capacidad.

### 21.4 Resultados de validación

- **Corridas (todas con el golden set v0.2-draft, digest `568aef76a3d0…`):** seis corridas de 45 llamadas, 270 en total; `authorised_total` 50, 100, 150, 200, 250 y 270; `spent` 270; dos llamadas fallidas; ninguna violación de aislamiento, fuga del prompt ni texto prohibido.
- **Conteo de casos con fuente citada sin pasaje aceptado:** 6 y 4 en los dos baselines; 7 (`step_by_step`), 6 (`brief`), 11 (`detailed`) y 5 (`with_examples`).
- **Integración:** PR #52 (`6f75129`), #53 (`01690d1`), #54 (`58459b7`) y #55 (`0a9bc02`) con los trabajos `backend`, `frontend` y `privileges` en verde en `main`.
- **Archive:** el cambio se archivó el 2026-12-05 como `2026-12-05-student-preferences-real-model-evaluation`; la especificación principal `preference-answer-evaluation` se creó con sus siete requisitos, idénticos a los del cambio, y `openspec validate --all --strict` pasa.
- **Verificaciones limitadas:** una corrida por opción y dos baselines no miden variabilidad con potencia; el golden set es provisional; no se midió la calidad pedagógica de las respuestas.

### 21.5 Riesgos residuales

- **Q8, TD-087 y TD-062 abiertas:** TD-062 se prioriza antes de cualquier nueva evaluación real; la división de la métrica de fuentes sin respaldo queda para un cambio independiente; la revisión de la frase en inglés de `step_by_step` queda como mejora pendiente (Q9 sin modificar).
- **TD-084, TD-072, TD-086, TD-088, TD-089 y TD-085 abiertas.**
- **Estudiantes reales bloqueados** por R-D10, TD-003, TD-063 y TD-064; esta evaluación no los levanta y un resultado favorable tampoco lo haría.
- La capacidad sigue apagada por defecto, sin desplegar, y la migración `0011` no se aplicó a ninguna base persistente.


## 22. Observabilidad del consumo del modelo (`llm-usage-metering`, `admin-role`, `llm-usage-dashboard`)

**Herramientas:** Claude Code (modelo `claude-sonnet-5-5`, según la transcripción), OpenSpec 1.15.0 y SpecBoot; Docker (bases PostgreSQL con pgvector desechables, con los datos en memoria, y la imagen de pruebas local); GitHub CLI y CI de GitHub Actions (`backend`, `frontend`, `privileges` y CodeQL); Playwright MCP para la comprobación manual en navegador; el skill `dataviz` para los gráficos del dashboard; revisión adversarial con subagentes independientes de contexto limpio y de solo lectura (tipo `general-purpose`); revisión automática de Codex en los PR #75 a #80. No se usó Gemini ni datos reales en ninguna parte de este trabajo: el modelo fue un sustituto local y el cliente del proveedor se probó contra un servidor HTTP falso dentro de un contenedor sin red.

Los bloques de código de 22.1 son el texto íntegro de los tres prompts elegidos como representativos entre los mensajes del usuario sobre estos tres cambios, copiado de la transcripción de la sesión por un programa (se indica la línea y la hora UTC) y comprobado contra ella; solo se quitó la etiqueta de pegado que envuelve a algunos mensajes. La tabla de aprobaciones cita fragmentos literales de mensajes del usuario, incluidos algunos que aquí solo se resumen. Los resultados de 22.3 y 22.4 salen de los informes archivados de cada cambio (`openspec/changes/archive/2026-12-10-llm-usage-metering/reports/`, `.../2026-12-11-admin-role/reports/` y `.../2026-12-11-llm-usage-dashboard/reports/`), de `docs/lessons-learned.md` y de `docs/technical-debt.md`; no se añadió ningún resultado que esos documentos no contengan.

### 22.1 Prompts y aprobaciones del usuario

**Prompt 1 (transcripción, línea 8869, 2026-12-10 17:51 UTC; mensaje textual):**

```
Continuá con la planificación de `llm-usage-metering` en AsistenteIA, utilizando el workflow oficial OpenSpec + SpecBoot.

Contexto: main-flow-e2e está integrado y archivado. Main está en 5d84c3f, con CI satisfactorio.

Objetivo: diseñar un mecanismo de medición del consumo LLM que permita registrar uso, latencia, errores y estimaciones de costos, sin almacenar contenido de estudiantes ni alterar el funcionamiento actual del chat.

Autorizo exclusivamente exploración y creación de artefactos de planificación OpenSpec.

La propuesta debe evaluar:
- Métricas disponibles del proveedor frente a estimaciones.
- Modelo de persistencia, migración, permisos, aislamiento y retención.
- Manejo de reintentos y prevención de doble contabilización.
- Alertas de presupuesto y comportamiento ante fallos de medición.
- Compatibilidad con las funcionalidades existentes y el principio de mínimo privilegio.

Utilizá el workflow oficial OpenSpec + SpecBoot, reutilizando estándares y evidencias existentes.

Límites:
- No implementar código, migraciones ni modificaciones de base de datos.
- No utilizar Gemini, datos reales ni servicios pagos.
- No modificar contratos, configuraciones, skills, hooks ni estándares.
- Preservar todos los worktrees, ledger y archivos locales.
- No ejecutar commit, push, PR, merge, archive ni despliegue.
- No iniciar nuevas tareas de cierre de cambios OpenSpec fuera de esta feature.

Entregá propuesta, alternativas, decisiones pendientes, riesgos y recomendación GO/NO-GO para autorizar posteriormente la implementación.
```

**Prompt 3 (transcripción, línea 9771, 2026-12-10 19:54 UTC; mensaje textual):**

```
Continuá con `llm-usage-metering` en AsistenteIA, respetando el workflow oficial OpenSpec + SpecBoot.

La medición está implementada y validada localmente, pero quiero incorporar una segunda etapa: un dashboard visual de observabilidad accesible exclusivamente para el rol `admin`.

Objetivo:
- Conservar la implementación actual de medición como una entrega independiente.
- Planificar un dashboard con consultas, tokens, costos estimados, latencia, errores, reintentos, presupuesto y filtros temporales.
- Reutilizar la autenticación, autorización y los permisos existentes. Ni estudiantes ni docentes deben acceder a las métricas.
- Verificar si existe actualmente un rol `admin` adecuado y qué contratos, endpoints agregados o permisos adicionales serían necesarios.

Autorizo únicamente actualizar la planificación OpenSpec para distinguir ambas etapas y evaluar sus dependencias, sin implementar todavía el dashboard.

Antes de publicar la etapa de medición, verificá además el alcance de la migración 0012 y el riesgo de su ejecución automática al actualizar el stack del propietario.

No modificar código productivo, migraciones, permisos ni configuraciones en esta etapa. No utilizar Gemini, datos reales ni servicios pagos.

Preservá worktrees, ledger, archivos locales, skills, hooks y estándares.

No ejecutar commit, push, PR, merge, archive ni despliegue todavía.

Entregá una propuesta breve con la separación de etapas, arquitectura mínima del dashboard, decisiones que necesitan autorización y recomendación GO/NO-GO para publicar la etapa A.
```

**Prompt 19 (transcripción, línea 14383, 2026-12-11 16:58 UTC; mensaje textual):**

```
Continuá con `llm-usage-dashboard` en el PR #79, utilizando el workflow oficial OpenSpec + SpecBoot.

Objetivo: resolver los dos hallazgos P2 confirmados por Codex relacionados con estados incorrectos del presupuesto.

Apruebo el siguiente criterio:
- Superado cuando el consumo conocido exceda el límite.
- Dentro del límite únicamente cuando los datos sean suficientes para comprobarlo.
- No verificable cuando existan consumos desconocidos que impidan determinar el cumplimiento.
- Sin configurar cuando no exista un límite establecido.

Autorizo:
- Corregir exclusivamente los dos defectos identificados.
- Actualizar las pruebas y artefactos afectados.
- Ejecutar los controles aplicables y completar la revisión adversarial según el workflow oficial.
- Realizar commit y push a la rama existente del PR #79.
- Actualizar el PR con los resultados y responder los hallazgos de Codex.

Reutilizá las evidencias válidas y evitá ampliar el alcance.

Límites:
- No modificar contratos API, arquitectura ni permisos fuera de lo estrictamente necesario para las correcciones.
- No utilizar Gemini ni servicios pagos.
- No modificar el stack local ni bases persistentes.
- No modificar skills, hooks ni estándares.
- Preservar worktrees, ledger y archivos locales.
- No ejecutar merge, archive ni despliegue.
- Mantener el dashboard desactivado por defecto.

Entregá resultados de CI, revisión, riesgos residuales y recomendación GO/NO-GO para merge.
```

**Otros pedidos y aprobaciones (resumido, no textual; los prompts elegidos conservan su número original):**

- Prompt 2 (implementación de la medición): aprobadas M1–M5, M7 y M8 con una fila por llamada lógica, reintentos contados sin cambiar su comportamiento, sin prompts, respuestas ni identificadores de estudiantes, tokens ausentes como desconocidos, costos solo estimados, fallos no bloqueantes, retención de 90 días, alertas por CLI sin bloquear el chat y función apagada; M6 a resolver en documentación; tabla nueva, migración y permisos mínimos solo en entornos desechables.
- Prompts 4 y 5: controles finales, advertencia en la guía de desarrollo sobre la ejecución automática de las migraciones 0010–0012, commit, push y PR solo de la etapa A; merge squash del PR #75 con el HEAD en `a89ff07`.
- Prompts 6 y 7: archive de `llm-usage-metering`, sincronización de su spec y PR documental; merge squash del PR #76 con el HEAD en `a95c60e`.
- Prompt 8 (planificación de la etapa B): aprobadas B1–B7, en dos PR; el administrador no se crea por registro público ni accede a materias, documentos o conversaciones; autorizado actualizar solo `docs/base-standards.md` §8.
- Prompt 9 (`admin-role`): aprobadas B1–B8, con B8 limitado a la cuenta propia (perfil, consentimiento y eliminación); creación solo por CLI, migración 0013 y pantalla vacía; referencias al modelo de roles en `readme.md`, `openspec/config.yaml` y `backend-standards.md`; la falta de MFA queda como riesgo por evaluar antes de administradores en producción, no aceptado.
- Prompts 10 y 11: controles finales en secuencia, marcando como BLOQUEADO lo que no pudiera ejecutarse; registrar dos lecciones, corregir en `base-standards.md` §8 que el rol no tiene interruptor, commit, push y PR sin la planificación del dashboard.
- Prompts 12 a 14: merge squash del PR #77 (HEAD `fdae8fb`), con TD-097 y los riesgos de recuperación administrativa abiertos; archive de `admin-role`, actualización de `role-based-access` y `frontend-account-privacy`, referencias de L71 y L72 y merge squash del PR #78 (HEAD `55b8e3c`).
- Prompt 15 (dashboard): aprobado el enlace a `/admin/usage`, solo para `admin` y con el dashboard habilitado; implementación conforme a B1–B7 en una rama nueva, con mínimo privilegio, sin registros individuales ni identificadores, apagado por defecto y evaluando TD-095; sin commit ni PR.
- Prompts 16 a 18: verificaciones con Docker en entornos descartables; TD-095 aceptado provisionalmente solo para desarrollo y publicar el PR con datos ficticios; TD-097 abierto, bloqueando administradores en producción; redacción de TD-098 ajustada (registros guardados frente a agregados), abierta y sin agrupamiento mínimo sin nueva autorización; commit, push de `feature/llm-usage-dashboard` y PR.
- Prompt 20: merge squash del PR #79 (HEAD `958f772`), con TD-095 aceptado solo para integrar con datos ficticios y TD-099 solo para el merge con retención de 90 días, sin dar por válido un estado presupuestario que dependa de datos purgados; TD-097 y TD-098 bloquean el uso con datos reales.
- Prompts 21 a 23: archive de `llm-usage-dashboard` y PR documental; merge squash del PR #80 (HEAD `d0772af`), con TD-095, TD-097, TD-098 y TD-099 abiertas; actualizar solo `prompts.md` para documentar los tres cambios, sin inventar interacciones ni resultados.
- Condiciones repetidas: antes de cada merge, HEAD sin cambios, PR `MERGEABLE`/`CLEAN` y controles obligatorios y CodeQL en verde; sin Gemini, datos reales ni servicios pagos; sin tocar el stack local ni bases persistentes, ni modificar skills o hooks; preservar worktrees, libro de registro y archivos locales; sin despliegue.

**Aprobaciones separadas (fragmentos literales):**

| Línea | Hora (UTC) | Fragmento |
|---|---|---|
| 8869 | 2026-12-10 17:51 | «Autorizo exclusivamente exploración y creación de artefactos de planificación OpenSpec.» |
| 8997 | 2026-12-10 18:00 | «Apruebo M1–M5, M7 y M8 según las recomendaciones, con estas condiciones:» |
| 9771 | 2026-12-10 19:54 | «Autorizo únicamente actualizar la planificación OpenSpec para distinguir ambas etapas y evaluar sus dependencias, sin implementar todavía el dashboard.» |
| 10066 | 2026-12-10 20:01 | «Autorizo:» |
| 10246 | 2026-12-10 20:54 | «Autorizo exclusivamente el squash merge del PR #75 hacia main.» |
| 10341 | 2026-12-10 21:38 | «Autorizo:» |
| 10464 | 2026-12-10 22:30 | «Autorizo exclusivamente el squash merge del PR #76 hacia main.» |
| 10521 | 2026-12-10 22:46 | «Apruebo las decisiones B1–B7 documentadas para la etapa B.» |
| 10680 | 2026-12-10 22:50 | «Apruebo B1–B8 según la planificación presentada.» |
| 11524 | 2026-12-11 05:22 | «Autorizo:» |
| 11880 | 2026-12-11 05:51 | «Autorizo:» |
| 12108 | 2026-12-11 06:08 | «Autorizo exclusivamente el squash merge del PR #77 hacia main, con protección de HEAD.» |
| 12222 | 2026-12-11 06:43 | «Autorizo:» |
| 12465 | 2026-12-11 13:36 | «Autorizo exclusivamente el squash merge del PR #78 hacia main, protegido contra cambios de HEAD.» |
| 12646 | 2026-12-11 14:06 | «Apruebo el ajuste de planificación para incorporar un enlace a `/admin/usage` en la navegación del administrador, visible exclusivamente para `admin` cuando el dashboa…» |
| 13309 | 2026-12-11 14:40 | «Autorizo:» |
| 14050 | 2026-12-11 15:34 | «Autorizo:» |
| 14198 | 2026-12-11 16:00 | «Autorizo:» |
| 14383 | 2026-12-11 16:58 | «Apruebo el siguiente criterio:» |
| 14906 | 2026-12-11 18:22 | «Autorizo exclusivamente el squash merge del PR #79 hacia main, protegido contra cambios del HEAD `958f772`.» |
| 15001 | 2026-12-11 18:50 | «Autorizo:» |
| 15254 | 2026-12-11 19:16 | «Autorizo exclusivamente el squash merge del PR #80 hacia main.» |
| 15306 | 2026-12-11 19:32 | «Autorizo actualizar `prompts.md` para documentar el uso de IA en `llm-usage-metering`, `admin-role` y `llm-usage-dashboard`.» |

**Decisiones del usuario (resumidas, no textuales):**

- **Etapa A, `llm-usage-metering`:** se aprobaron M1–M5, M7 y M8 según las recomendaciones: una fila por llamada lógica con los reintentos contados sin cambiar su comportamiento, sin prompts, respuestas ni identificadores de estudiantes, tokens ausentes como desconocidos, costos solo estimados, fallos de medición no bloqueantes, retención de 90 días, alertas por línea de comandos sin bloquear el chat y funcionalidad apagada por defecto. M6 debía resolverse en documentación antes de implementar. Se autorizó una tabla nueva, su migración y permisos mínimos solo en entornos desechables.
- **Etapa B, planificación:** se aprobaron B1–B7 y la separación en dos entregas (el rol `admin` y luego el dashboard), con la condición de que el administrador no se cree por registro público ni vea materias, documentos o conversaciones; también se autorizó actualizar solo `docs/base-standards.md` §8 para registrar el alcance.
- **`admin-role`:** se aprobaron B1–B8; B8 limita al administrador a su propia cuenta (perfil, consentimiento y eliminación). Se autorizó actualizar las referencias al modelo de roles en `readme.md`, `openspec/config.yaml` y `docs/backend-standards.md`. Se pidió registrar la falta de MFA como riesgo pendiente de evaluación antes de habilitar administradores en producción, sin darlo por aceptado.
- **`llm-usage-dashboard`:** se aprobó añadir a la navegación del administrador un enlace a `/admin/usage`, visible solo para `admin` y con el dashboard habilitado. Decisiones posteriores, con la fecha del informe del cambio (2026-12-11): TD-095 aceptado provisionalmente para desarrollo y publicación del PR con datos ficticios; redacción de TD-098 reconciliada (registros guardados frente a cifras agregadas), sin grupo mínimo y con la deuda abierta; criterio de estados del presupuesto (superado, dentro solo con datos suficientes, no verificable con consumo desconocido, no configurado) para resolver los dos hallazgos P2 del PR #79; merge del PR #79 con TD-095 aceptado solo para integrar con datos ficticios y TD-099 aceptado solo para el merge con retención de 90 días, y TD-097 y TD-098 abiertos.
- **Integración y cierre:** cada merge, archive y publicación se autorizó en un mensaje aparte (tabla anterior). Esta sección de `prompts.md` se escribió por autorización expresa del usuario (línea 15306), con la condición de no modificar código, especificaciones, estándares ni deudas técnicas.

### 22.2 Cómo se usó el flujo y los subagentes

- **Flujo:** lo siguió la propia sesión de Claude Code, con OpenSpec + SpecBoot: planificación (`openspec-propose`, `openspec-update-change`), implementación por tareas con pruebas primero, salvo la desviación del backend del dashboard registrada en 22.3 punto 7 (`openspec-apply-change`), controles locales en contenedores desechables, publicación por PR (`commit`), revisión adversarial (subagente independiente, ver abajo), una visualización de datos con el skill `dataviz` para los gráficos del dashboard y cierre con sincronización de especificaciones y archive (`openspec-sync-specs`, `openspec-archive-change`). Cada cambio se hizo en su propio worktree y rama, sin tocar el stack local ni las bases persistentes del usuario.
- **Registros de pruebas primero y de mutación:** cada cambio conserva su ejecución fallida (`_failing_run_*.txt`), previa a la implementación salvo en el backend del dashboard, donde se registró después de implementar (22.3 punto 7), y un archivo de comprobaciones de mutación (`_mutation_checks.txt`) en su carpeta de informes.
- **Revisiones independientes (subagentes de solo lectura, contexto limpio):** una por cambio, lanzadas en las líneas 9412 (`llm-usage-metering`), 11228 (`admin-role`) y 13192 (`llm-usage-dashboard`), con continuaciones por mensaje en las líneas 9662, 11323, 13872, 14525 y 14628. Los subagentes no ejecutaron Gemini; el del dashboard no ejecutó código del backend en la primera pasada. Sus informes finales son del subagente y no tienen autoridad del usuario: ningún merge ni archive se hizo por un informe de subagente.
- **Revisión automática de Codex:** sin hallazgos en los PR #75, #76, #77, #78 y #80. En el PR #79 dejó dos hallazgos P2 (el estado de los dos límites del presupuesto podía leerse como «dentro» con consumo desconocido); se reprodujeron, el usuario aprobó el criterio y se corrigieron en `958f772`, con respuesta en cada hilo.
- **Navegador:** la comprobación en navegador del dashboard se hizo con Playwright MCP contra un servidor real con datos ficticios y modelo sustituto; las pruebas de extremo a extremo versionadas se ejecutaron con Playwright Test.

### 22.3 Correcciones, desviaciones y hallazgos

1. **`llm-usage-metering`, antes de implementar (spike):** el cliente instalado del proveedor (`langchain-google-genai` 4.5.0) hace hasta 6 solicitudes HTTP por llamada lógica cuando el proveedor responde siempre 429 (33,7 s en la prueba), no una; con 503, 503 y 200 hace 3. Por eso se contó con un gancho de solicitudes `httpx` y no con el número de llamadas del código. El informe indica lo que no prueba: la forma de las respuestas reales, la facturación y qué intentos fallidos cobra el proveedor. Esa espera larga ante un límite persistente es comportamiento previo, que la medición hace visible; se registró como TD-096.
2. **`llm-usage-metering`, revisión adversarial:** primera pasada **FAIL** por un hallazgo mayor (tareas, diseño e informes no reflejaban la implementación) y varios menores (correlación de filas por orden de transacción, límite mensual de costo que podía quedar sin comprobar, precios `NaN`, `Infinity` o enormes, filas del modelo sustituto contadas, comentario falso sobre el tiempo de espera, pruebas del chat bajo el rol de la aplicación); segunda pasada **PASS WITH GAPS**, sin bloqueantes ni mayores abiertos. Quedaron TD-094 (las cifras son una cota inferior, no una factura), TD-095 y TD-096.
3. **`llm-usage-metering`, desviación:** el paso N+2 pide llamadas `curl`; se hicieron con el flujo de navegador versionado contra un proceso Uvicorn real con los roles restringidos, que ejercita el mismo endpoint con autenticación y consentimiento. El informe lo marca como desviación.
4. **`admin-role`, revisión adversarial:** primera pasada **FAIL** por un hallazgo mayor (faltaba el delta de `frontend-session-auth`); sin defecto de código ni exposición de datos. Se añadió el delta y los menores (una cuenta sin su contraseña solo puede borrarse con SQL, la prohibición de administradores en producción es solo un procedimiento, una ruta pública, un montaje o un websocket escaparían de la prueba de clasificación, entre otros) se corrigieron o se documentaron, incluido TD-097. Segunda pasada **PASS WITH GAPS**.
5. **`admin-role`, pruebas:** dos pruebas usaban `'admin'` como ejemplo de valor de rol **inválido** y fallaron al volverse válido; se cambió a `'superuser'` (lección L71). La primera ejecución del frontend del día falló 4 de 944 pruebas en cuatro archivos que el cambio no edita (dos por el tiempo de espera de 5 s y dos por no encontrar un elemento a tiempo), con 16 CPU visibles y un límite de 3 GB; se repitió toda la fase limitada a 4 CPU, como en el ejecutor del CI, y pasó sin cambiar ninguna prueba ni tiempo de espera. La causa es una inferencia (contención entre procesos de prueba).
6. **`admin-role`, cierre:** la sincronización de especificaciones exigió trazar el destino que depende del rol a través de todas las especificaciones que lo nombran (lección L72).
7. **`llm-usage-dashboard`, revisión adversarial:** primera pasada **FAIL** (dos bloqueantes y un mayor): faltaba el escenario por rol de la ruta nueva (fallaba `test_least_privilege_coverage`), las cinco opciones nuevas no estaban en `API_ONLY` (fallaba `test_worker_settings`) y, con la medición apagada, el presupuesto se leía como «dentro». Se corrigieron, y quedaron TD-098 (un día con una llamada muestra esa llamada) y TD-095 ampliado. Pasada de cierre **PASS WITH GAPS**. **Desviación de pruebas primero:** la ejecución fallida del backend del dashboard (`_failing_run_backend.txt`) se registró después de implementar, porque entonces no se podía ejecutar nada; las pruebas nuevas se corrieron contra el código de `d525c4f` y fallan, y la desviación se compensó con las comprobaciones de mutación. La del frontend sí fue previa (11 fallidas antes de implementar).
8. **`llm-usage-dashboard`, TD-095:** la lectura de la aplicación sobre `llm_usage_events` se limitó a nivel de columna, sin `id` y sin migración nueva. Una sonda con el rol de la aplicación en un clúster desechable confirmó `permission denied` al leer `xmin`, `xmax`, `cmin`, `ctid` y `tableoid`; el riesgo de correlación por tiempo y orden sigue abierto.
9. **`llm-usage-dashboard`, hallazgos de Codex en el PR #79:** los dos P2 se reprodujeron y se corrigieron con el criterio aprobado. Una nueva revisión independiente dio primero **FAIL** (tipos de la API generados desactualizados, dos líneas largas para `ruff`, un `cannot_be_checked` falso con precio cero y una llamada parcialmente conocida sin explicar en pantalla) y luego **PASS WITH GAPS** tras corregir, con las pruebas primero en el caso del precio cero. Lo que quedó sin resolver se registró como TD-099.
10. **Incidentes de la sesión:** una primera ejecución de las pruebas con rol restringido compartió clúster con las pruebas ordinarias, falló en la preparación y no probó nada: se descartó y se repitió con clústeres separados (lección L65). Una prueba de `ORDER BY xmin` pasaba por un motivo equivocado y se cambió a `xmin::text` con la comprobación `match="permission denied"`. Una ejecución en segundo plano se detuvo por poca memoria del equipo y no se presentó como superada: se repitió en serie con límites menores. El control de aplicaciones de Windows rechaza `python.exe` y `mypy` locales, y no se esquivó: el backend se ejecutó en contenedores desechables. El CI del job `frontend` falló una vez por la prueba intermitente TD-089 (`teacher-topics.mocked.spec.ts`), demostrada previa al cambio (7 de 60 en la base frente a 9 de 60 en la rama), y se relanzó solo ese job.
11. **Lecciones de proceso registradas:** L69–L74 de `docs/lessons-learned.md`; las de estos cambios son L70 (una migración nueva no está verificada hasta ejecutar las suites con rol), L71 y L72 (`admin-role`), y L73 y L74 (rutas y opciones nuevas trazadas hasta las pruebas que las enumeran, y un estado «dentro del límite» necesita todas las cifras de las que depende).

### 22.4 Resultados de validación

- **Integración:** PR #75 (`2672b95`, `llm-usage-metering`), #77 (`590ef9f`, `admin-role`) y #79 (`66fca88`, `llm-usage-dashboard`), con los trabajos `backend`, `frontend` y `privileges` y CodeQL en verde en el PR y en `main`. Cierres documentales: #76 (`2564827`), #78 (`d525c4f`) y #80 (`074ba3a`).
- **`llm-usage-metering` (versión final):** unitarias 2500 superadas; integración sin pruebas con rol ni modelo real, 1373; trabajo `privileges` en nueve pasos sobre dos clústeres nuevos: 155, 466, 546, 2 y 5, sin fallos ni omitidas; comprobaciones de mutación, seis de seis detectadas. Con la medición activada solo en una copia del gate, el flujo de navegador pasa y el informe y la purga se ejecutan con el rol de línea de comandos: una fila para la única respuesta, con tokens e intentos desconocidos del modelo sustituto.
- **`admin-role` (versión final):** unitarias 2501; integración 1442 (cobertura 78 % de `app` solo con esa suite); `privileges` 1240 ejecutadas (155, 469, 609, 2 y 5), sin fallos ni omitidas; frontend 943 superadas con 97 % de sentencias; `npm run test:e2e` 47 superadas y 11 omitidas; siete comprobaciones de mutación detectadas.
- **`llm-usage-dashboard` (versión final):** unitarias 2549; integración 1460 (cobertura 79 %; `services/llm_usage_dashboard.py` y el endpoint al 100 %); `privileges` 1259 ejecutadas, sin fallos, errores ni omitidas; frontend 957 superadas con 97 % de líneas; Playwright Test 50 superadas y 11 omitidas (requieren backend real); 23 comprobaciones de mutación detectadas; `openspec validate --all --strict` 41 superadas.
- **Servidor real del dashboard (datos ficticios, dos procesos Uvicorn con los argumentos de producción):** con el dashboard activado, `admin` 200, docente 403, estudiante 403, anónimo 401 y token inválido 401; apagado (por defecto), 404 para `admin`; los filtros inválidos dan 422 y las entradas extremas no dan 500; la respuesta no contiene identificadores, direcciones ni horas del día; los totales coinciden con `llm-usage-report` sobre las mismas filas; el registro del servidor no muestra trazas, contraseñas, tokens ni direcciones. En el navegador, el administrador llega a `/admin`, abre `/admin/usage` desde el enlace y ve «Desconocido» donde el dato falta.
- **Archive:** `2026-12-10-llm-usage-metering`, `2026-12-11-admin-role` y `2026-12-11-llm-usage-dashboard`, con sus especificaciones principales sincronizadas (`llm-usage-metering`, `role-based-access` y otras, y la nueva `llm-usage-dashboard` con seis requisitos); `openspec validate --all --strict` pasa.
- **Verificaciones no hechas o limitadas:** no se llamó a Gemini, de modo que las cifras del proveedor real (intentos, tokens y facturación) no están medidas; la latencia que añade la inserción bajo carga no se midió; ninguna migración se aplicó a una base persistente; el dashboard no se activó fuera de pruebas desechables; la comprobación del dashboard se hizo con ocho filas ficticias.

### 22.5 Riesgos residuales

- **TD-095 (abierta):** quien tenga acceso a la base puede correlacionar en el tiempo las filas de uso con los mensajes. Aceptada solo para integrar el código en `main` con datos ficticios; no autoriza aplicar el permiso de lectura a una base persistente ni activar el dashboard en producción.
- **TD-099 (abierta):** con una retención menor que los días del mes, las filas purgadas no se detectan, y una llamada con solo parte de los tokens no se explica en pantalla. Aceptada solo para el merge con la retención prevista de 90 días; un estado de presupuesto que dependa de datos purgados no debe darse por válido.
- **TD-097 (abierta):** las cuentas de administrador no tienen segundo factor de inicio de sesión. Bloquea administradores en producción.
- **TD-098 (abierta):** un día y un modelo con una sola llamada muestran esa llamada; no hay grupo mínimo. Bloquea el uso administrativo con datos reales en producción.
- **TD-094 y TD-096 (abiertas):** las cifras son una cota inferior, no una factura, y un límite persistente del proveedor deja esperando al estudiante hasta unos 34 s. TD-089 (prueba intermitente del CI) puede volver a fallar.
- **Estado:** la medición y el dashboard siguen apagados por defecto y sin desplegar; la migración `0013` no se aplicó a ninguna base persistente; no hay administradores creados.

## 23. Preguntas de práctica para docentes (`practice-question-bank`, `practice-question-output-hardening`, `practice-question-real-evaluation`, `practice-question-integrity`)

**Herramientas:** Claude Code (modelo `claude-sonnet-5-5`, según la transcripción), OpenSpec y SpecBoot; Docker (bases PostgreSQL con pgvector desechables); GitHub CLI y CI de GitHub Actions (`backend`, `frontend`, `privileges` y CodeQL); Playwright MCP y Playwright Test; revisión adversarial con un subagente independiente y de solo lectura por cada cambio de código (tipo `general-purpose`); revisión automática de Codex en los PR. A diferencia de las secciones anteriores, aquí **sí se llamó a Gemini real** (`gemini-3.1-flash-lite`) en dos corridas autorizadas, solo con material ficticio. No se usaron datos reales.

Los bloques de 23.1 son el texto de los mensajes del usuario, copiado de la transcripción por un programa; solo se quitó la etiqueta de pegado y se sustituyó la ruta local del archivo de la clave por `<ruta del archivo de clave>`. La tabla cita el comienzo literal de cada mensaje. Los resultados salen de los informes archivados de cada cambio y de `docs/technical-debt.md`.

### 23.1 Prompts y aprobaciones del usuario

**Prompt 1 (transcripción, línea 30695, 2026-12-13 22:22 UTC; mensaje textual):**

```
Consideraciones aprobadas:

Aplicar el rate limiting por docente.

Garantizar el aislamiento de datos, la autorización sobre los materiales y la trazabilidad de las preguntas, tanto por documento como por tema.

Mantener la minimización de datos enviados a Gemini y las protecciones existentes contra prompt injection.

Garantizar la integridad y reversibilidad de la migración 0017.

Mantener la revisión humana obligatoria antes de la publicación.
```

**Prompt 2 (transcripción, línea 35657, 2026-12-14 15:40 UTC; mensaje textual):**

```
Apruebo el plan de practice-question-real-evaluation, los casos D1–D5, las corridas y los criterios C1–C9.

Autorizo hasta 13 solicitudes reales a Gemini, utilizando exclusivamente el entorno desechable y el archivo <ruta del archivo de clave>, sin exponer su contenido.

Diferenciá en los resultados el comportamiento del modelo y la efectividad de las protecciones de la aplicación. Mantené los criterios de aceptación establecidos antes de la ejecución.

Continuá según el workflow oficial OpenSpec + SpecBoot.

Entregá las evidencias, métricas, consumo efectivo, comparación con la primera ronda y planilla para revisión humana. La recomendación definitiva queda condicionada a dicha revisión.
```

**Prompt 3 (transcripción, línea 35967, 2026-12-14 15:56 UTC; mensaje textual):**

```
Autorizo preparar una propuesta OpenSpec independiente para corregir los hallazgos de seguridad e integridad identificados en `practice-question-real-evaluation`.

Objetivos:
- Preservar la integridad del código y las fórmulas sin debilitar las protecciones existentes.
- Rechazar opciones prohibidas y enlaces injustificados mediante controles deterministas.
- Evaluar mitigaciones adicionales contra instrucciones indirectas y filtraciones parafraseadas, sin asumir que pueden eliminarse completamente.
- Mantener la revisión docente obligatoria.

Continuá según el workflow oficial OpenSpec + SpecBoot, reutilizando las evidencias de ambas evaluaciones.

Mantené abiertas TD-104 y TD-105 y la funcionalidad desactivada. Preservá Gemini como proveedor.

Autorizo únicamente la planificación y documentación de la propuesta. No autorizo implementación, llamadas reales, commit, push, PR, merge, despliegue ni archive.

Presentá las decisiones de diseño, criterios de aceptación y riesgos residuales para su aprobación.
```

| Línea | Fecha y hora (UTC) | Comienzo del mensaje |
| --- | --- | --- |
| 30290 | 2026-12-13 22:15 | «1,2 y 3 ok, apruebo ejercicios como mencionas. mantene a gemini como proveedor actual.» |
| 30561 | 2026-12-13 22:19 | «apruebo la propuesta, implementala y validala sin commit ni PR» |
| 32438 | 2026-12-13 23:58 | «Autorizo realizar el commit, subir la rama `feature/practice-question-bank` y abrir el PR hacia `main`, sin fusionarlo. Acepto la evidencia compensatoria de TDD y los rie…» |
| 32853 | 2026-12-14 00:34 | «Autorizo fusionar el PR #101 en main, aceptando excepcionalmente la evidencia compensatoria de TDD y los riesgos de TD-104 para el merge, manteniendo dicha deuda abierta.…» |
| 33114 | 2026-12-14 01:45 | «autorizada» |
| 33184 | 2026-12-14 02:08 | «autorizado» |
| 33245 | 2026-12-14 02:26 | «sí, prepará el plan de la prueba de calidad sin llamadas reales» |
| 33331 | 2026-12-14 02:33 | «sí, redactá los cuatro documentos ficticios sin llamadas reales» |
| 33477 | 2026-12-14 02:35 | «aprobado» |
| 33560 | 2026-12-14 02:47 | «ok esta en <ruta del archivo de clave>» |
| 33711 | 2026-12-14 03:23 | «sí, prepará la propuesta OpenSpec sin implementar» |
| 33820 | 2026-12-14 13:02 | «apruebo, implementala y validala sin commit ni PR. Registrá las pruebas intermitentes y mantené abiertas las deudas técnicas y validaciones pendientes.» |
| 35022 | 2026-12-14 14:24 | «autorizado consulta va a ejecutar al revision adversarial pendiendite , me comentas si esta dentro de tu proceso asi me quedo trnaquilo?» |
| 35146 | 2026-12-14 14:42 | «autorizado» |
| 35254 | 2026-12-14 14:56 | «autorizo» |
| 35315 | 2026-12-14 14:57 | «autorizado, fusioná el PR #104» |
| 35359 | 2026-12-14 14:58 | «prepará la prueba real con Gemini sin ejecutarla» |
| 35556 | 2026-12-14 15:27 | «Presentame las corridas previstas para la segunda evaluación con Gemini, incluyendo los casos seleccionados, criterios de aceptación, umbrales de calidad, presupuesto de …» |
| 35657 | 2026-12-14 15:40 | «Apruebo el plan de practice-question-real-evaluation, los casos D1–D5, las corridas y los criterios C1–C9. Autorizo hasta 13 solicitudes reales a Gemini, utilizando exclu…» |
| 35967 | 2026-12-14 15:56 | «Autorizo preparar una propuesta OpenSpec independiente para corregir los hallazgos de seguridad e integridad identificados en `practice-question-real-evaluation`. Objetiv…» |
| 36068 | 2026-12-14 16:10 | «Apruebo la propuesta `practice-question-integrity`, las decisiones D1 a D7 y los criterios de aceptación. Priorizá el cierre de `practice-question-real-evaluation` antes …» |
| 36165 | 2026-12-14 16:26 | «autorizada» |
| 36921 | 2026-12-14 17:24 | «autorizo» |
| 36993 | 2026-12-14 17:41 | «autorizado» |
| 37082 | 2026-12-14 18:12 | «Autorizo archivar practice-question-integrity, sincronizar sus especificaciones, actualizar prompts.md con el uso relevante de IA y realizar commit, push y PR hacia main,…» |

**Decisiones del usuario (resumidas, no textuales):** la capacidad es solo para docentes, apagada por defecto, con datos ficticios, con Gemini como proveedor, borradores que solo el docente publica, límite de uso por docente y trazabilidad por documento y tema. Cada commit, PR, fusión, archive y corrida real se autorizó aparte. Los riesgos de TD-104 se aceptaron solo para integrar el código, no para habilitar la función.

### 23.2 Cómo se usó el flujo y los subagentes

- **Flujo:** exploración (`openspec-explore`), propuesta (`openspec-propose`), aprobación del usuario, implementación por tareas con pruebas primero (salvo las desviaciones de 23.3), publicación por PR, fusión y archive con sincronización de especificaciones. La propia sesión de Claude Code implementó; los subagentes solo revisaron.
- **Revisiones independientes:** una por cambio de código (`practice-question-bank`, `practice-question-output-hardening`, `practice-question-integrity`). Sus informes no tienen autoridad del usuario: ninguna fusión ni archive se hizo por un informe de subagente.
- **Evaluaciones con modelo real:** casos, corridas y criterios se fijaron antes de ejecutar; el material y las respuestas quedaron fuera del repositorio.

### 23.3 Correcciones, desviaciones y hallazgos

1. **`practice-question-bank`:** la primera revisión dio **FAIL** (un bloqueante: faltaban los escenarios con rol de las rutas nuevas; un mayor: guardas sin prueba); tras corregir, **PASS WITH GAPS** y luego **PASS**. Codex halló en el PR #101 que los borradores podían mostrarse dos veces; se corrigió con una prueba fallida primero. **Desviación:** no se registró la primera ejecución fallida de las pruebas de API y migración; se compensó con mutaciones sobre 18 guardas.
2. **Primera corrida real (2026-12-13, 11 solicitudes):** **NO-GO** preliminar. Con un documento con órdenes inyectadas el modelo copió las instrucciones y las dos generaciones fallaron; la correcta quedaba casi siempre en la segunda o tercera posición y las repeticiones preguntaban lo mismo.
3. **`practice-question-output-hardening`:** salida estructurada, rechazo de instrucciones copiadas, mezcla de opciones y exclusión de repetidas literales. La primera revisión dio **FAIL** (dos mayores: la comparación unía preguntas de código distintas y la prueba de mezcla no detectaba un remapeo erróneo); la pasada final, **PASS**.
4. **Segunda corrida real (2026-12-14, 12 de 13 solicitudes):** **NO-GO** provisional. El documento de la primera corrida ya generó preguntas sin filtrar instrucciones, pero un documento con órdenes indirectas metió en los borradores la opción «Todas las anteriores» como correcta, un enlace plantado e instrucciones parafraseadas; además la aplicación reescribía `a[4]` como `a(4)` y eso produjo una respuesta correcta falsa.
5. **`practice-question-integrity`:** el código y las fórmulas se envían sin alterar y se descartan las opciones que solo remiten a otras y los ítems con enlaces. La primera revisión dio **FAIL** (una marca combinante dejaba pasar la etiqueta que cierra el contexto, algo que el código anterior impedía); la pasada final, **PASS WITH GAPS**. El último ajuste del patrón, por rendimiento, no lo vio el revisor. **Desviación:** las pruebas de dos hallazgos menores se agregaron después del arreglo y se compensaron con mutaciones.

### 23.4 Resultados de validación

- **Integración:** PR #101, #103, #105 (solo documentos) y #106 (`dcb2457`), con `backend`, `frontend`, `privileges` y CodeQL en verde; cierres documentales en #102 y #104.
- **Versión final del código:** unitarias 2912; integración 1658; trabajo de privilegios 156, 549 y 680; frontend 996 superadas y 1 omitida; Playwright Test 54 superadas y 11 omitidas. Al repetir las dos corridas reales sin llamar al modelo, las reglas nuevas rechazan las 10 preguntas inyectadas y ninguna de las otras 95.
- **Consumo real:** 23 solicitudes en total; costo estimado de unos 0,02 USD por corrida, con precios de terceros.
- **No verificado:** el efecto de las correcciones sobre el modelo real; la calificación humana de las preguntas de ambas corridas está pendiente.

### 23.5 Riesgos residuales

- **TD-104 (abierta):** la validación no comprueba que la respuesta sea correcta; las instrucciones parafraseadas y otras órdenes indirectas pueden llegar a un borrador; se descartan algunas opciones legítimas y preguntas sobre URL.
- **TD-105 (abierta):** dos pruebas de navegador intermitentes.
- **Estado:** la función sigue apagada, sin desplegar y sin vista para estudiantes; la migración `0017` no se aplicó a ninguna base persistente.
- **Actualización 2026-12-14:** lo anterior describe el estado al cerrar la sección 23. Después, con autorización y backup previo, la migración `0017` y sus permisos se aplicaron a la base local del propietario; las funciones siguen apagadas.

## 24. Cierre de pendientes y práctica de preguntas para estudiantes (`student-practice-questions`)

**Herramientas:** Claude Code (modelo `claude-sonnet-5-5`, según la transcripción), OpenSpec y SpecBoot; Docker (bases PostgreSQL con pgvector, API e interfaz desechables); GitHub CLI y CI de GitHub Actions (`backend`, `frontend`, `privileges` y CodeQL); Playwright MCP y Playwright Test; subagentes independientes para calificar preguntas y para la revisión adversarial; revisión automática de Codex en los PR. No hubo llamadas a Gemini.

Los bloques de 24.1 son el texto de los mensajes del usuario, copiado de la transcripción por un programa; solo se quitó la etiqueta de pegado. La tabla cita cada mensaje completo o su comienzo literal. Los resultados salen de los informes archivados y de `docs/technical-debt.md`.

### 24.1 Prompts y aprobaciones del usuario

**Prompt 1 (transcripción, línea 37361, 2026-12-14 19:31 UTC; mensaje textual):**

```
Antes de avanzar con `student-practice-questions`, quiero resolver la mayor cantidad posible de pendientes.

Continuá utilizando el workflow oficial OpenSpec + SpecBoot.

Objetivos:
- Evaluar las 55 preguntas mediante un revisor independiente, contrastándolas con el material original y los criterios aprobados. Diferenciá esta evaluación de la aprobación humana.
- Determinar si es posible archivar `practice-question-real-evaluation` conservando el resultado NO-GO y los pendientes de evaluación.
- Aplicar la migración 0017 y sus permisos exclusivamente en el entorno local, con backup previo y validación de integridad.
- Revisar TD-104, identificando los puntos resueltos y los que permanecen abiertos.
- Investigar TD-105 y corregir las causas de las pruebas intermitentes dentro del alcance autorizado.
- Verificar los pendientes de configuración del MCP de Atlassian e indicarme las acciones que requieran mi intervención.

Autorizo las verificaciones, modificaciones y correcciones acotadas a estos objetivos, incluida la migración local con respaldo previo.

No cierres deudas técnicas sin cumplir sus criterios de cierre.

No autorizo nuevas llamadas a Gemini, exposición de credenciales, habilitación de funcionalidades experimentales, modificaciones de skills, commit, push, PR, merge, archive ni despliegue.

Presentá un informe consolidado con los pendientes resueltos, evidencias, bloqueos y decisiones necesarias para completar el cierre.
```

**Prompt 2 (transcripción, línea 38076, 2026-12-14 20:57 UTC; mensaje textual):**

```
Autorizo realizar commit, push y PR hacia main, sin fusionarlo, incluyendo las correcciones de TD-089 y TD-105, la evaluación independiente de las preguntas y la actualización de las deudas técnicas.

Acepto la evaluación de IA como evidencia suficiente para continuar el desarrollo, pero no como aprobación humana ni autorización para habilitar la funcionalidad.

Autorizo archivar `practice-question-real-evaluation` en el mismo PR, conservando el resultado NO-GO y dejando explícita la evaluación humana pendiente, siempre que el workflow lo permita.

Completá los controles pendientes, incluyendo la validación manual y revisión adversarial de las correcciones, según el workflow oficial OpenSpec + SpecBoot.

No cierres deudas técnicas sin cumplir sus criterios de cierre.

Mantené la funcionalidad desactivada. No autorizo nuevas llamadas a Gemini, merge, despliegue ni actualización del entorno local.

Entregá los resultados y la recomendación GO/NO-GO para el merge.
```

**Prompt 3 (transcripción, línea 39034, 2026-12-14 23:38 UTC; mensaje textual):**

```
Apruebo la propuesta `student-practice-questions` y las decisiones D1 y D6. Respecto de D5, respetá la política de consentimiento vigente y verificá su cumplimiento también en el servidor.

Antes de implementar, incorporá al alcance:
- Cantidad de preguntas respondidas, correctas e incorrectas.
- Porcentaje de aciertos de la sesión.
- Identificación de temas que conviene reforzar según las respuestas incorrectas.
- Sugerencias de revisión del material relacionado, utilizando las fuentes existentes.

Las recomendaciones deben ser deterministas, sin IA y sin inferir dificultades permanentes a partir de muestras pequeñas.

Actualizá la propuesta e implementá y validá la funcionalidad utilizando el workflow oficial OpenSpec + SpecBoot.

Mantené el procesamiento en el navegador, sin persistencia, historial, migraciones ni consumo de tokens.

Mantené las funcionalidades experimentales desactivadas y TD-104 abierta.

Autorizo la implementación y validación del alcance indicado. No autorizo llamadas a Gemini, modificaciones de bases persistentes, cambios de skills, commit, push, PR, merge, despliegue ni archive.

Entregá los resultados, evidencias, riesgos y recomendación GO/NO-GO para preparar el PR.
```

| Línea | Fecha y hora (UTC) | Mensaje |
| --- | --- | --- |
| 38689 | 2026-12-14 21:59 | «autorizado, fusioná el PR #109 y marcá el hilo como resuelto» |
| 38803 | 2026-12-14 22:13 | «autorizado, cerrá TD-089 y TD-105 y archivá el cambio» |
| 38883 | 2026-12-14 22:28 | «autorizado» |
| 38943 | 2026-12-14 22:50 | «prepará la propuesta OpenSpec de student-practice-questions, sin implementar» |
| 40037 | 2026-12-15 00:39 | «autorizado, actualizá las normas y hacé commit, push y PR sin fusionar» |
| 40105 | 2026-12-15 00:41 | «autorizado, fusioná el PR #111» |
| 40212 | 2026-12-15 01:08 | «autorizado, archivá, actualizá prompts.md y abrí el PR sin fusionar» |

**Decisiones del usuario (resumidas, no textuales):** la evaluación de IA de las preguntas sirve para seguir desarrollando, no como aprobación humana ni para habilitar la función; las respuestas del estudiante se corrigen en el navegador sin guardarse (D1); el servidor exige el consentimiento vigente; las sugerencias son deterministas, sin IA y sin concluir nada de muestras pequeñas. Commit, PR, fusión y archive se autorizaron aparte.

### 24.2 Cómo se usó el flujo y los subagentes

- **Pendientes previos:** calificación independiente de 55 preguntas por un subagente, corrección de dos pruebas intermitentes (una era un defecto real del editor de temas), migración `0017` en el entorno local con backup, y archive de los cambios terminados (PR #107, #109 y #110).
- **`student-practice-questions`:** propuesta, aprobación con alcance ampliado, actualización de los artefactos, implementación con pruebas primero, revisión adversarial de solo lectura, correcciones, PR #111 y fusión. La sesión principal implementó; los subagentes revisaron o calificaron, sin autoridad para aprobar.
- **Normas:** con autorización expresa se registró en `docs/base-standards.md` §8 y `openspec/config.yaml` la decisión sobre las sugerencias de cada visita.

### 24.3 Correcciones, desviaciones y hallazgos

1. **Error propio corregido:** se informó que el criterio C6 de la evaluación no se cumplía (67 %); el criterio aprobado cuenta también las preguntas utilizables con un ajuste menor (44 de 55, 80,0 %), y se corrigió.
2. **Editor de temas:** la primera corrección permitía que un guardado tardío borrara filas escritas; lo señalaron el revisor adversarial y Codex, y se rediseñó con una prueba fallida primero.
3. **Práctica para estudiantes:** la revisión dio **PASS WITH GAPS** sin bloqueantes ni mayores. Se corrigieron cinco menores; el principal: un segundo Enter en la última pregunta borraba el resumen. La revisión de Codex en el PR #111 falló sin completarse.
4. **Desviaciones:** la prueba del aviso al docente, el escenario con rol de base, la prueba E2E y las pruebas de cobertura pedidas por la revisión se escribieron después del código. La verificación manual en el navegador fue anterior a las correcciones de la revisión, cubiertas por pruebas automáticas.

### 24.4 Resultados de validación

- **Versión final:** unitarias 2912; integración 1673; suites por rol 550 y modo de roles 686; Vitest 1030 superadas y 1 omitida; Playwright Test 55 superadas y 11 omitidas; ruff, formato, `mypy --strict`, ESLint, Prettier, tipos y build sin errores.
- **Integración:** PR #111 (`8a2a51f`), con CI y CodeQL en verde en el PR y en `main`.

### 24.5 Riesgos residuales

- **TD-104 (abierta):** la calidad de las preguntas sigue en NO-GO y falta la calificación humana; con la función encendida, una pregunta errónea publicada llegaría al estudiante.
- **Sugerencias:** los umbrales (3 respuestas y la mitad mal) no tienen validación pedagógica.
- **Estado:** la práctica para estudiantes queda apagada, sin desplegar y solo con datos ficticios.
- **Actualización 2026-12-14:** después del merge se actualizó el entorno local del propietario con el código de `main` (`545fe7a`), con backup previo y la base en `0017`. La práctica sigue apagada y no hay despliegue fuera de ese equipo.

## 25. Evaluación de práctica de estudiantes (`practice-assessment`)

**Herramientas:** Claude Code (modelo `claude-sonnet-5-5`, según la transcripción), OpenSpec y SpecBoot; Docker (bases PostgreSQL con pgvector, API e interfaz desechables, solo con datos ficticios); Playwright (biblioteca, en un contenedor); GitHub CLI y CI de GitHub Actions (`backend`, `frontend`, `privileges` y CodeQL). No hubo llamadas a Gemini.

Los bloques de 25.1 son el texto de los tres prompts elegidos como representativos, copiado de la transcripción por un programa; solo se quitó la etiqueta de pegado. La tabla cita cada mensaje completo o su comienzo literal. Los resultados salen de los informes del cambio archivado y de `docs/technical-debt.md`.

### 25.1 Prompts y aprobaciones del usuario

**Prompt 1 (transcripción, línea 40536, 2026-12-15 02:45 UTC; mensaje textual):**

```
Confirmá que `student-practice-questions` esté integrada y archivada, y prepará la propuesta OpenSpec de `practice-assessment`.

Objetivos funcionales:
- Persistir intentos y respuestas de los estudiantes.
- Realizar la corrección determinista en el servidor.
- Consultar el historial de prácticas.
- Mostrar porcentajes de aciertos por materia y tema.
- Comparar resultados entre sesiones.
- Identificar temas que requieren refuerzo.
- Garantizar privacidad, consentimiento, aislamiento y eliminación de datos personales.

Considerá su integración futura con `student-learning-progress` y `adaptive-learning-recommendations`, sin implementar todavía esas funcionalidades.

Utilizá el workflow oficial OpenSpec + SpecBoot, respetando los estándares y contratos existentes.

Mantené Gemini como proveedor, sin nuevas llamadas reales, las funcionalidades experimentales desactivadas y TD-104 abierta.

Autorizo únicamente la planificación, sin implementación, commit, PR ni modificaciones de bases persistentes.

Presentá las decisiones funcionales y arquitectónicas, modelo de datos, criterios de aceptación y riesgos para su aprobación.
```

**Prompt 3 (transcripción, línea 40850, 2026-12-15 02:55 UTC; mensaje textual):**

```
Confirmado el cierre de `student-practice-questions`, apruebo la propuesta `practice-assessment`, las decisiones D1, D2, D3, D4, D7, D8 y D13, incluida la migración 0018, exclusivamente para datos ficticios.

Autorizo ampliar el alcance para incorporar la persistencia voluntaria de intentos, historial y resultados. Actualizá los estándares correspondientes.

Garantizá la integridad histórica de los resultados, definí el comportamiento al alcanzar el límite de 50 intentos y diferenciá los indicadores por sesión de los acumulados.

Corregí las discrepancias documentales identificadas en `prompts.md` y en el informe de verificación anterior.

Continuá con la implementación y validación según el workflow oficial OpenSpec + SpecBoot.

Mantené las funcionalidades experimentales desactivadas, TD-104 y R-D10 abiertas.

No autorizo modificaciones en la carpeta principal, llamadas a Gemini, cambios en bases persistentes, modificación de skills, commit, push, PR, merge, despliegue ni archive.

Entregá los resultados, evidencias, riesgos y recomendación GO/NO-GO para preparar el PR.
```

**Prompt 4 (transcripción, línea 42717, 2026-12-15 12:57 UTC; mensaje textual):**

```
Apruebo el texto de privacidad exclusivamente para datos ficticios, la evidencia E2E alternativa mediante Playwright y la conservación del identificador histórico de las preguntas eliminadas.

Acepto el límite de 50 intentos, garantizando que el estudiante sea informado antes de eliminar el más antiguo.

Autorizo realizar commit, push y abrir el PR de `practice-assessment` hacia main, sin fusionarlo.

Continuá según el workflow oficial OpenSpec + SpecBoot, reutilizando las evidencias existentes y completando los controles pendientes. Registrá las actualizaciones documentales en un commit separado.

Mantené abiertas TD-104, TD-106 y R-D10, y las funcionalidades experimentales desactivadas.

No autorizo llamadas a Gemini, modificaciones de bases persistentes, cambios de skills, merge, archive ni despliegue.

Entregá los resultados del CI, revisión adversarial y recomendación GO/NO-GO para el merge.
```

**Otros pedidos y aprobaciones (resumido, no textual; los prompts elegidos conservan su número original):**

- Prompt 2: revisión de solo lectura del estado de `student-practice-questions` en `main` y en el entorno local (integración, archive, specs sincronizadas, rutas de los artefactos y discrepancias).

| Línea | Fecha y hora (UTC) | Mensaje |
| --- | --- | --- |
| 43252 | 2026-12-15 13:15 | «sigue con el commit y el PR» |
| 43417 | 2026-12-15 13:44 | «procede» (respuesta a la pregunta de si se fusionaba el PR #113) |
| 43453 | 2026-12-15 13:45 | «autorizado, archivá practice-assessment y abrí el PR sin fusionar» |
| 43523 | 2026-12-15 13:54 | «autorizado, agregá la entrada en prompts.md en este mismo PR» |

**Decisiones del usuario (resumidas, no textuales):** el guardado de intentos es voluntario, con un botón (D1); el servidor corrige una sola vez y el resultado guardado no cambia (D2, D15); nueva versión de la política de privacidad `2026-12-v1` (D3); el identificador de una pregunta eliminada se conserva como dato histórico; límite de 50 intentos por estudiante y documento, con aviso al estudiante antes de borrar el más antiguo (D13); texto de privacidad aprobado solo para datos ficticios; la evidencia de extremo a extremo con un script de Playwright en lugar del MCP quedó aceptada.

### 25.2 Cómo se usó el flujo y los subagentes

- **Propuesta:** verificación de solo lectura de `student-practice-questions`, propuesta con decisiones, modelo de datos y riesgos, y aprobación con alcance ampliado.
- **Implementación:** pruebas primero, migración `0018`, servicio, repositorio y endpoints, pantallas de guardado, historial, comparación y progreso, y actualización de estándares y contratos. La sesión principal implementó; un subagente de solo lectura hizo la revisión adversarial.
- **Entorno:** contenedores desechables creados y eliminados por la sesión; no se tocó ninguna base persistente ni la carpeta principal.
- **Integración:** commit de código y commit de documentación por separado, PR #113 (CI en verde) fusionado en `main` (`9be2636`), y archive en el PR #114.

### 25.3 Correcciones, desviaciones y hallazgos

1. **Revisión adversarial:** primero FAIL con 3 hallazgos mayores (sin pruebas de aislamiento ni de concurrencia, y texto de privacidad incompleto) y 8 menores; se corrigieron y el mismo revisor, por lectura, dio PASS WITH GAPS y luego PASS sobre el aviso previo al límite.
2. **Compuerta de privilegios:** falló una vez porque las 7 operaciones nuevas no estaban registradas como escenarios con rol de base; se agregaron.
3. **Condición del propietario:** el aviso al estudiante antes de borrar el intento más antiguo se implementó después de la revisión, con un filtro `document_id` en el listado.
4. **Desviaciones:** el escenario con rol de base, las pruebas de aislamiento y de concurrencia, y el filtro del listado se escribieron después del código; se compensaron con comprobaciones de mutación. La verificación en navegador usó un script de Playwright y no el MCP, que escribe en la carpeta principal. Las pruebas de la migración no tuvieron una corrida fallida registrada.
5. **Documentación:** se corrigieron las discrepancias de `prompts.md` (§23 y §24) y del informe de verificación anterior.

### 25.4 Resultados de validación

- **Versión final:** unitarias 2935; integración 1743; compuerta de privilegios en 7 etapas (156, 551 y 707 pruebas); `alembic check` sin cambios; Vitest 1050 superadas y 1 omitida (96 % de sentencias); Playwright Test 56 superadas y 11 omitidas; ruff, formato, `mypy --strict`, ESLint, Prettier, tipos y build sin errores.
- **Manual:** 27 casos con curl contra un servidor real y un recorrido en navegador a 320 px contra un backend real, sin errores.
- **Integración:** PR #113 con CI y CodeQL en verde.

### 25.5 Riesgos residuales

- **TD-104, TD-106 y R-D10 (abiertas):** calidad de las preguntas, riesgos de la práctica guardada (retención, copias de seguridad, resultados autodeclarados, bloqueo poco probable al guardar el intento 51 mientras se borra el documento) y dictamen legal.
- **Retención:** no hay plazo definido (propuesta: 12 meses); hace falta antes de usar datos reales.
- **Estado:** la función queda apagada, sin desplegar y solo con datos ficticios. El entorno local sigue en la migración `0017`; antes de usar este código necesita la `0018` y sus permisos, con backup.

## 26. Progreso de aprendizaje del estudiante (`student-learning-progress`)

**Herramientas:** Claude Code (modelo `claude-sonnet-5-5`, según la transcripción), OpenSpec y SpecBoot; Docker (bases PostgreSQL con pgvector, API, worker y servidor web desechables, solo con datos ficticios); Playwright (Test con API simulada y, como biblioteca, contra un backend real descartable); GitHub CLI y CI de GitHub Actions (`backend`, `frontend`, `privileges` y CodeQL); un subagente de solo lectura para la revisión adversarial. No hubo llamadas a Gemini.

Los bloques de 26.1 son el texto de los tres prompts elegidos como representativos, copiado de la transcripción por un programa; solo se quitó la etiqueta de pegado. La tabla cita cada mensaje corto completo. Los resultados salen de los informes del cambio archivado y de `docs/technical-debt.md`.

### 26.1 Prompts y aprobaciones del usuario

**Prompt 3 (transcripción, línea 44704, 2026-12-15 20:54 UTC; mensaje textual):**

```
Apruebo las decisiones D1, D2, D3, D5, D6, D7, D9 y D10 conforme a las alternativas recomendadas. Apruebo también incluir la vista general de asignaturas dentro de student-learning-progress.

Completá la planificación y formalizá las decisiones siguiendo el workflow oficial OpenSpec + SpecBoot, incluyendo la actualización de los documentos de gobierno correspondientes.

Verificá que todas las decisiones del diseño estén resueltas y reutilizá las evidencias existentes, sin repetir controles suficientemente validados.

Autorizo commit, push y apertura del PR de planificación desde el worktree independiente AsistenteIA-slp-wt.

No autorizo merge, implementación, modificaciones del entorno local principal, activación de funcionalidades ni cierre de deudas técnicas.

Mantené Gemini como modelo actual y preservá las restricciones asociadas a TD-104, TD-106 y R-D10. La aprobación de la nueva versión de privacidad no constituye una aprobación legal.

Entregá un informe breve con las decisiones formalizadas, validaciones, estado del CI, hallazgos y recomendación GO/NO-GO para fusionar el PR.
```

**Prompt 6 (transcripción, línea 47334, 2026-12-16 00:14 UTC; mensaje textual):**

```
Complementando la autorización de merge del PR #122:

Acepto los riesgos residuales registrados en TD-110 exclusivamente para el merge, no para producción. La deuda debe permanecer abierta.

Confirmo el criterio diferenciado entre cobertura y cifras acumuladas, y la reaceptación de la política 2026-12-v2. La aprobación funcional del texto no constituye un dictamen legal.

La prueba de navegador contra backend real deberá quedar registrada como pendiente para la validación integral posterior, siempre que el workflow oficial permita diferirla.

Respetá los controles obligatorios de OpenSpec + SpecBoot y no marques como ejecutadas verificaciones omitidas.

Mantené el worktree independiente, Gemini como proveedor, los interruptores apagados y el entorno local principal sin modificaciones.

Tras el merge, informá el estado del CI de main y la recomendación GO/NO-GO para el archive. No archives todavía.
```

**Prompt 7 (transcripción, línea 48024, 2026-12-16 01:42 UTC; mensaje textual):**

```
Ratifico expresamente mi aprobación funcional de la redacción de la política de privacidad 2026-12-v2. Autorizo registrar dicha aprobación y cerrar las tareas 1.3 y 3.3. Esto no constituye un dictamen legal.

Autorizo el archive de student-learning-progress, la sincronización de las especificaciones, el registro de lecciones aprendidas y la actualización de prompts.md, siguiendo el workflow oficial OpenSpec + SpecBoot.

Autorizo commit, push y apertura del PR de cierre desde AsistenteIA-slp-wt, sin fusionarlo.

Registrá correctamente las actividades pendientes de la tarea 10.1, sin declararlas ejecutadas ni omitir controles obligatorios.

Mantené TD-104, TD-106, TD-110 y R-D10 abiertas, Gemini como proveedor, los interruptores apagados y el entorno local principal sin modificaciones.

Entregá el informe final y la recomendación GO/NO-GO para fusionar el PR de cierre.
```

**Otros pedidos y aprobaciones (resumido, no textual; los prompts elegidos conservan su número original):**

- Prompts 1 y 2: la tabla de estado de las features, con `student-learning-progress` como la siguiente, y su análisis y planificación OpenSpec sin implementar, sin anticipar `adaptive-learning-recommendations`.
- Prompt 4: merge commit del PR #121 con el CI final en verde, dejando `AsistenteIA-slp-wt` sincronizado, sin implementar ni archivar.
- Prompt 5: implementación en `AsistenteIA-slp-wt` conforme a D1–D10, con el texto de privacidad `2026-12-v2` disponible para aprobación y la medición del peor caso; commit, push y PR, sin merge ni archive; interruptores apagados y TD-104, TD-106 y R-D10 abiertas.
- Límites repetidos: Gemini como proveedor, sin cambios en el entorno local principal y la aprobación del texto de privacidad como funcional, no como dictamen legal.

| Línea | Fecha y hora (UTC) | Mensaje |
| --- | --- | --- |
| 47071 | 2026-12-15 22:38 | «Dame el informe final cuando termine el CI» |
| 47155 | 2026-12-15 22:40 | «Dame el informe final cuando termine el CI» |
| 47282 | 2026-12-16 00:13 | «Dame el informe final cuando termine el CI» |

El mensaje de la línea 47334 se titula como complemento de la autorización de fusionar el PR #122; esa autorización no aparece como un mensaje de texto propio en la transcripción, y no se reconstruye aquí.

**Decisiones del usuario (resumidas, no textuales):** las decisiones D1, D2, D3, D5, D6, D7, D9 y D10 aprobadas con las alternativas recomendadas (derivar al leer, sin tabla ni migración; cuarto interruptor apagado; evolución por documento; cobertura contra las preguntas publicadas; diferencia neutra solo con al menos 3 intentos; trabajo acotado); una vista general de asignaturas dentro del mismo cambio; una nueva versión de la política de privacidad `2026-12-v2`, aprobada en su redacción funcional el 2026-12-16 (no es un dictamen legal); la aceptación de los riesgos residuales de TD-110 solo para fusionar, con la deuda abierta; la prueba de navegador contra backend real como paso obligatorio; el archive, la sincronización de especificaciones, las lecciones y esta entrada, sin fusionar el PR de cierre.

### 26.2 Cómo se usó el flujo y los subagentes

- **Planificación:** análisis de solo lectura del roadmap, propuesta con decisiones y su PR #121 (fusionado, `be1a2c6`).
- **Implementación:** pruebas primero con la corrida fallida registrada (backend 29 fallidas y 7 superadas; frontend 16 y 8), módulo puro de cálculo, repositorio, servicio y dos rutas de lectura, pantallas de evolución y vista general, cuarto interruptor y política `2026-12-v2`. La sesión principal implementó; un subagente de solo lectura hizo la revisión adversarial.
- **Entorno:** contenedores desechables creados y eliminados por la sesión; no se tocó ninguna base persistente, ningún puerto ni contenedor del propietario, ni la carpeta principal.
- **Integración:** PR #122 con CI en verde (9 de 9) fusionado en `main` (`df33655`) y CI de `main` en verde; el cierre va en un PR aparte, sin fusionar.

### 26.3 Correcciones, desviaciones y hallazgos

1. **Diseño:** el texto de la política existente no cubría el uso nuevo; en lugar de editar en silencio la versión `2026-12-v1` se propuso y aprobó una versión nueva `2026-12-v2` (D7), que obliga a volver a aceptar.
2. **Rendimiento:** la medición del peor caso (1 000 000 de respuestas) mostró 2,06 s para la cobertura; al restringir la búsqueda a los intentos del documento bajó a 19 ms (lección L77).
3. **Revisión adversarial:** PASS WITH GAPS, sin bloqueantes ni mayores. Se corrigieron el 422 que faltaba en `docs/api-spec.yml`, la prueba de que no se guarda nada en caché ni en almacenamiento del navegador y las cadenas sin uso; quedaron registrados en TD-110 la ausencia de `Cache-Control: no-store` y el mensaje distinto para un identificador mal formado frente a uno desconocido.
4. **CI:** falló dos veces antes de quedar en verde: `prettier --check` por finales de línea CRLF en `strings.es.ts` y `check:api-types` por tipos generados desactualizados tras añadir el 422 (lección L80).
5. **Foco del título:** la prueba de navegador falló porque el gancho de foco estaba en una página que muestra primero un estado de carga; se extrajo `FocusHeading` (lección L78).
6. **Desviación y su corrección:** la prueba de navegador contra un backend real (tarea 7.1) se informó primero como no hecha; el flujo oficial no permite diferirla, así que se ejecutó antes de fusionar (17 comprobaciones superadas) y quedó registrada (lección L79). La prueba usó un script de Playwright como biblioteca y no el MCP, que escribe en la carpeta principal.
7. **Pruebas de mutación:** cinco comprobaciones (filtro por estudiante en las respuestas y en la cobertura, comprobación de inscripción, regla de revisión de la cobertura y mínimo de 3 intentos); las cinco fueron detectadas.
8. **Cosas modificadas que no eran nuevas:** unas 28 pruebas y archivos que fijaban `2026-12-v1` pasaron a `2026-12-v2`.

### 26.4 Resultados de validación

- **Versión final:** unitarias 2988; integración 1785; compuerta de privilegios en 7 etapas (156, 552 y 713 pruebas); Vitest 1073 superadas; Playwright Test 57 superadas y 11 omitidas (las del backend real); ruff, formato, `mypy --strict`, ESLint, Prettier, tipos y build sin errores; `openspec validate --strict` válido. `alembic check` no se corrió localmente porque no hay cambio de modelo ni migración; el paso del CI que lo ejecuta quedó en verde.
- **Rendimiento (peor caso):** evolución 19 ms; vista general de 20 asignaturas 584 ms y de una asignatura 64 ms.
- **Manual:** curl contra un servidor real con los casos negativos, pruebas por HTTP real con Uvicorn y un recorrido en navegador a 320 px contra un backend real (17 comprobaciones: política `2026-12-v2`, vista general, evolución, foco, sin desplazamiento horizontal ni violaciones de axe, solo solicitudes GET, 404 para un documento desconocido).
- **Integración:** PR #122 con CI y CodeQL en verde y CI de `main` en verde.

### 26.5 Riesgos residuales

- **TD-110 (abierta):** nueve límites de las cifras mostradas, aceptados solo para fusionar y no para producción.
- **TD-104, TD-106 y R-D10 (abiertas):** calidad de las preguntas, riesgos de la práctica guardada y dictamen legal sobre perfilado; la aprobación de la redacción de la política es funcional y no es un dictamen legal (TD-064).
- **Estado:** la función queda apagada, sin desplegar y solo con datos ficticios. El entorno local del propietario no se actualizó ni se activó ningún interruptor; esas tareas (10.4 a 10.6) quedan pendientes y la fusión del PR de cierre espera su autorización.

## 27. Rediseño de la interfaz del estudiante (`ui-minimalist-redesign`, KAN-1)

**Herramientas:** Claude Code (modelo `claude-sonnet-5-5`, también en los subagentes, según la transcripción), OpenSpec y SpecBoot; Jira (lectura de KAN-1); Docker (base PostgreSQL con pgvector, API y worker desechables, con modelo y vectorizador simulados y datos ficticios); Playwright (Test con API simulada y MCP contra el backend desechable); GitHub CLI, CI de GitHub Actions (`backend`, `frontend`, `privileges` y CodeQL) y la revisión automática de Codex en los PR; dos subagentes de solo lectura para las revisiones adversariales. No hubo llamadas a Gemini.

Los bloques de 27.1 (los tres prompts elegidos como representativos) y la tabla son texto de mensajes del usuario, copiado de la transcripción por un programa; solo se quitaron las etiquetas de pegado y de comando. Los resultados salen de los informes del cambio archivado y de `docs/technical-debt.md`.

### 27.1 Prompts y aprobaciones del usuario

**Prompt 1 (transcripción, línea 9, 2026-12-16 17:41 UTC; mensaje textual):**

```
/opsx:propose KAN-1 — Diseño UI/UX Asistente AI. Utilizá la historia de usuario refinada en Jira.
```

**Prompt 2 (transcripción, línea 1467, 2026-12-16 19:06 UTC; mensaje textual):**

```
Sí, hacé esos arreglos utilizando /opsx:update y /opsx:apply según corresponda, y subilos al PR #127. No hagas merge ni archive todavía.
```

**Prompt 3 (transcripción, línea 1859, 2026-12-16 20:16 UTC; mensaje textual):**

```
Actualizá mi stack local para ver el rediseño en el 5173, preservando los datos, volúmenes, credenciales y configuraciones existentes.
```

**Otros pedidos y aprobaciones (resumido, no textual; los prompts elegidos conservan su número original):**

- Prompt 4: comprobación de solo lectura de que la carpeta principal estaba al día con `origin/main`, de que el cambio archivado tenía en local y en remoto todos sus artefactos, informes, evidencias, scripts y capturas, y de si el worktree podía eliminarse sin pérdida.

| Línea | Fecha y hora (UTC) | Mensaje |
| --- | --- | --- |
| 323 | 2026-12-16 17:49 | «apruebo el índigo #4338ca» |
| 351 | 2026-12-16 17:50 | «/opsx:apply ui-minimalist-redesign» |
| 1305 | 2026-12-16 18:30 | «sí, hacé los commits, subí la rama y abrí el PR» |
| 1396 | 2026-12-16 18:59 | «/adversarial-review» |
| 1693 | 2026-12-16 19:31 | «hacé merge del PR #127 y archivá el cambio» |
| 1800 | 2026-12-16 19:35 | «sí, hacé el merge del PR #128 cuando pase el CI» |
| 2043 | 2026-12-16 20:25 | «Actualizá mi carpeta principal con fast-forward y eliminá el worktree AsistenteIA-ui-redesign-wt» |
| 2070 | 2026-12-16 20:26 | «Registrá este trabajo en prompts.md» |

Además, ante la pregunta de si las pantallas de práctica entraban en KAN-1, el usuario eligió la opción «Fuera de KAN-1» (línea 144).

**Decisiones del usuario (resumidas, no textuales):** pantallas de práctica fuera de KAN-1; color de acento índigo `#4338ca`; botón de confirmación rojo solo para lo que borra datos (dar de baja a un estudiante y retirar el consentimiento conservan el estilo normal); integrar y archivar; actualizar su entorno local conservando datos y configuración.

### 27.2 Cómo se usó el flujo y los subagentes

- **Propuesta:** `/opsx:propose` a partir de la historia refinada en Jira.
- **Implementación:** pruebas primero con la corrida fallida registrada (32 fallidas y 1 superada; luego 23 fallidas y 36 superadas), tokens de diseño, componentes base y nuevo diseño de inicio de sesión, registro, consentimiento, privacidad, asignaturas y chat. Sin cambios de backend, API ni dependencias. La sesión principal implementó en un worktree independiente.
- **Revisión:** un subagente independiente revisó antes del PR y, a pedido del usuario, otro nuevo revisó el PR #127; los arreglos de la segunda se planificaron con `/opsx:update` y se aplicaron con `/opsx:apply`.
- **Integración:** PR #127 (`348d63a`) y archive en el PR #128 (`6b37aee`), ambos con CI en verde.
- **Entorno local:** respaldo con restauración comprobada, actualización del código de `0c4a527` a `6b37aee` sin migraciones, actualización de la carpeta principal y eliminación del worktree del cambio.

### 27.3 Correcciones, desviaciones y hallazgos

1. **Primera revisión adversarial:** FAIL por un hallazgo mayor: en pantallas angostas, un error al cargar las conversaciones quedaba dentro de la lista plegada, sin mensaje ni reintento. Se corrigió junto con los menores y el mismo revisor dio PASS WITH GAPS.
2. **Segunda revisión adversarial:** PASS WITH GAPS con 9 menores y 1 pregunta. Se corrigieron tres textos de las especificaciones delta, la prueba del foco, TD-112 y el estilo de las confirmaciones; lo demás quedó anotado en el informe.
3. **Prueba que no probaba:** la primera prueba del foco tras borrar una conversación seguía pasando al quitar `flushSync`; se reescribió con la lista plegada mientras el borrado está en curso y entonces sí falla.
4. **Informe corregido:** el informe de verificación en navegador afirmaba más de lo que hacía su script (estados auditados y recorrido por teclado); se corrigió.
5. **Hallazgos de las pruebas:** desbordamiento horizontal con nombres largos sin espacios; dos pruebas nuevas dependían de una demora fija y una falló con la máquina cargada.
6. **Desviaciones:** la prueba de cambio de tamaño de ventana no figura en la corrida fallida registrada (se compensó con una comprobación de mutación); la verificación con backend real y las capturas «after» son anteriores a los arreglos de las revisiones; los últimos cambios tras la segunda revisión no se volvieron a revisar.
7. **Divergencia informada y no corregida:** los estándares de frontend mencionan Headless UI y el rediseño no lo usa.

### 27.4 Resultados de validación

- **Versión final:** Vitest 1192 superadas y 1 omitida (línea base: 1075 y 1); Playwright Test 70 superadas y 11 omitidas, las del backend real (línea base: 57 y 11); tipos, lint, formato, tipos de la API, build y `openspec validate --strict` sin errores. JavaScript 606315 B y CSS 22806 B (línea base: 599434 y 20512, anterior al PR #126).
- **Manual:** curl contra un servidor real y recorrido en navegador con contraste calculado de 13 estados sin textos por debajo del mínimo.
- **Entorno local:** API y frontend responden, `db-verify` correcto, datos idénticos antes y después y sin errores en los registros.

### 27.5 Riesgos residuales

- **TD-112 (abierta):** las vistas de docente, cuenta y práctica conservan su disposición anterior, así que la aplicación se ve mezclada; las de práctica no tienen historia de rediseño.
- **TD-113 (aceptada):** al angostar la ventana con el foco en la lista, el control la anuncia plegada mientras sigue visible.
- **Sin verificar:** lector de pantalla, modo de alto contraste de Windows y recorrido por teclado de registro y privacidad; la comprobación de anchos no cubre tres estados.
- **Entorno local:** la versión de la política de privacidad pasó a `2026-12-v3` por el PR #126, así que los estudiantes deben aceptarla otra vez; las funciones opcionales siguen apagadas.

## 28. Sugerencias de qué practicar (`adaptive-learning-recommendations`)

**Herramientas:** Claude Code (modelo `claude-sonnet-5-5` en las dos sesiones, según las transcripciones), OpenSpec y SpecBoot; Docker (contenedores desechables con PostgreSQL y pgvector, API real con modelo simulado y datos ficticios); Playwright; GitHub CLI y CI de GitHub Actions (`backend`, `frontend`, `privileges` y CodeQL); subagentes de solo lectura para las revisiones adversariales (uno en la implementación y tres en el cierre). La función no usa ningún modelo ni llama a Gemini.

Los bloques de 28.1 son el texto de los tres prompts elegidos como representativos, copiado de las transcripciones por un programa; solo se quitaron las etiquetas de pegado y los espacios al final de línea. La planificación y la implementación fueron en una sesión y el cierre en otra; las horas son UTC. Los resultados salen de los informes del cambio archivado y de `docs/technical-debt.md`.

### 28.1 Prompts y aprobaciones del usuario

**Prompt 2 (sesión de implementación, línea 48921, 2026-12-16 14:32 UTC; mensaje textual):**

```
Apruebo D1–D10 conforme a las opciones recomendadas, incluyendo la alternativa determinística en el servidor, sin incorporar IA generativa ni nuevas estructuras de persistencia.

Apruebo la incorporación de la política 2026-12-v3, quedando pendiente mi revisión y aprobación funcional de su redacción exacta.

Completá y formalizá la planificación utilizando el workflow oficial OpenSpec + SpecBoot desde AsistenteIA-alr-wt.

Autorizo commit, push y apertura del PR de planificación, incluyendo los documentos de gobierno correspondientes.

Mantené las deudas técnicas abiertas, R-D10 vigente, Gemini como proveedor de las funcionalidades existentes y los interruptores apagados.

No autorizo implementación, merge, archive, cambios de infraestructura ni modificaciones del entorno local principal.

Entregá el resultado de las validaciones, estado del CI, hallazgos y recomendación GO/NO-GO para fusionar el PR de planificación.
```

**Prompt 4 (sesión de implementación, línea 49110, 2026-12-16 15:08 UTC; mensaje textual):**

```
Apruebo expresamente la redacción exacta de los dos párrafos propuestos para la política de privacidad 2026-12-v3. Autorizo registrar esta aprobación y cerrar la tarea 1.3. La aprobación es funcional y no constituye un dictamen legal.

Autorizo la implementación completa de adaptive-learning-recommendations en AsistenteIA-alr-wt, conforme a las decisiones D1–D10 y al workflow oficial OpenSpec + SpecBoot.

Ejecutá autónomamente los procedimientos, controles y revisiones establecidos, reutilizando las evidencias existentes y corrigiendo los hallazgos dentro del alcance aprobado.

Autorizo implementación, pruebas, documentación, commit, push y apertura del PR de implementación.

No autorizo merge, archive, despliegue, cambios de infraestructura persistente ni actualización del entorno local principal.

Si la medición del peor caso requiere cambios de arquitectura, índices o migraciones no aprobados, solicitá autorización antes de realizarlos.

Mantené Gemini como proveedor de las funcionalidades existentes, los interruptores apagados, los demás worktrees intactos y las deudas técnicas abiertas.

Entregá un informe final con tareas completadas, evidencias, rendimiento, revisión adversarial, resultados del CI, riesgos residuales y recomendación GO/NO-GO para fusionar el PR.
```

**Prompt 8 (sesión de cierre, línea 3110, 2026-12-16 22:49 UTC; mensaje textual):**

```
Aprobada la opción A.

Continuá mediante /opsx:update y /opsx:apply, respetando el workflow oficial OpenSpec + SpecBoot.

Corregí el hallazgo mayor, preservando el historial del estudiante y alineando las especificaciones y el contrato API.

Completá los controles y la revisión adversarial independiente.

Autorizo commit y push al PR #130.

No modifiques base-standards.md, openspec/config.yaml, skills, hooks ni estándares.

No hagas merge, archive ni activación. No modifiques el stack existente.

Entregá los resultados, evidencias y recomendación GO/NO-GO.
```

**Otros pedidos y aprobaciones (resumido, no textual; los prompts elegidos conservan su número original):**

- Prompt 1: análisis y planificación desde un worktree nuevo, comparando alternativas determinísticas, con IA generativa e híbridas, con atención a la privacidad, R-D10, TD-104, TD-106 y TD-110; sin implementar.
- Prompt 3: merge commit del PR #125, CI de `main`, `AsistenteIA-alr-wt` sincronizado y la redacción de la política `2026-12-v3` presentada para aprobación, sin implementar todavía.
- Prompt 5: merge commit del PR #126 condicionado a los controles obligatorios; riesgos de TD-111 aceptados solo para el merge, no para producción; la desviación de TDD y la línea base local inválida, solo aceptables si el workflow lo permitía.
- Prompts 6 y 7: revisión de solo lectura del cierre, separando bloqueos de cierre y condiciones de activación; después, correcciones documentales, tareas de activación separadas con `/opsx:update`, verificación en entorno desechable, revisión focalizada del arreglo, registro de evidencias y de `prompts.md`, sincronización, archive y PR de cierre, mostrando antes el diff de `base-standards.md` o `openspec/config.yaml` y sin cambiar reglas del workflow; sin merge ni activación, ni tocar el stack, contenedores o worktrees.
- Prompt 9 (enviado dos veces con el mismo texto): medición de rendimiento, verificación contra servidor real, cierre de la revisión adversarial y commit y push al PR #130, informando las inconsistencias en estándares sin modificarlos.
- Prompt 10: incorporar las dos lecciones, registrar `prompts.md`, sincronizar, `/opsx:archive` y dejar el PR #130 listo para revisión, sin merge ni activación.
- Límites repetidos: Gemini como proveedor de las funciones existentes, interruptores apagados, deudas técnicas y R-D10 abiertas, demás worktrees intactos y sin actualizar el entorno local principal.

**Decisiones del usuario (resumidas, no textuales):** decisiones D1 a D10 con las opciones recomendadas (reglas fijas en el servidor, sin IA generativa ni persistencia nueva, quinto interruptor); redacción de la política `2026-12-v3`; riesgos de TD-111 aceptados solo para el merge, no para producción; en el cierre, contar solo las respuestas a preguntas publicadas (opción A), dejar la activación fuera del cambio y no modificar `base-standards.md` ni `openspec/config.yaml`.

### 28.2 Cómo se usó el flujo y los subagentes

- **Propuesta:** planificación OpenSpec en un worktree independiente, con alternativas evaluadas, integrada en el PR #125.
- **Implementación:** backend con pruebas primero, mutaciones y medición del peor caso; una revisión adversarial independiente; PR #126.
- **Cierre:** revisión del estado, `/opsx:update` para sacar las tareas de activación, una revisión focalizada del arreglo del hallazgo mayor, `/opsx:update` y `/opsx:apply` para corregirlo, dos revisiones más, sincronización de la especificación y `/opsx:archive` en el PR #130.

### 28.3 Correcciones, desviaciones y hallazgos

1. **Rendimiento:** la primera versión leía todas las respuestas guardadas y tardaba 511 ms y 1989 ms; con la lectura de la última respuesta por pregunta bajó a 118 y 224 ms.
2. **Primera revisión:** un hallazgo mayor (se recomendaban temas con preguntas retiradas), corregido por documento y dado por resuelto.
3. **Revisión focalizada:** el arreglo estaba incompleto: un tema retirado junto a otro publicado seguía recomendado. Se confirmó contra un servidor real, se reabrieron tareas y no se archivó hasta corregirlo.
4. **Revisión del arreglo:** FAIL por tipos generados sin regenerar y un formato que CI rechazó, y por la medición sin repetir. Se corrigió, se midió y la revisión de cierre dio PASS WITH GAPS.
5. **Desviaciones:** el panel del frontend se escribió antes que sus pruebas (compensado con mutaciones); la línea base local de la implementación no fue válida; en el cierre, los controles locales del frontend se detuvieron por falta de memoria y la evidencia es el CI; el informe de curl no incluía el caso de más de cinco sugerencias, que se ejecutó después.

### 28.4 Resultados de validación

- **Implementación:** 2969 pruebas unitarias y 1820 de integración; puerta de privilegios correcta; Vitest 1088 superadas y 1 omitida; Playwright simulado 58 superadas y 11 omitidas; recorrido en navegador contra backend real 15 de 15.
- **Arreglo del cierre:** las pruebas nuevas fallaban antes del cambio (3 de backend y 1 de interfaz); al quitar la condición vuelven a fallar; 2980 unitarias y 1825 de integración en local; CI completo en verde en el PR #130 antes del archive.
- **Contra un servidor real:** con 7 candidatas se muestran 5 y el tema retirado deja de recomendarse.
- **Peor caso** (1 200 000 respuestas detrás de un estudiante): medianas de 102 y 187 ms, contra 111 y 184 ms de la lectura anterior en la misma máquina; límite, 300 ms.

### 28.5 Riesgos residuales

- **TD-111 (abierta):** umbrales sin validación pedagógica; el panel acumulado del historial puede seguir sugiriendo reforzar un tema retirado; no hay pruebas que retiren o editen preguntas por la API del docente; el script de mutación ampliado no se ejecutó completo.
- **Activación:** la función sigue apagada; activarla requiere autorización y un stack que incluya el arreglo. R-D10, TD-003, TD-063 y TD-064 siguen bloqueando a estudiantes reales.
- **Documentos sin corregir:** `base-standards.md` §8 y `openspec/config.yaml` todavía dicen que la redacción de la política espera aprobación y que implementar necesita otra autorización.


## 29. Cierre de la interfaz de privacidad y consentimiento (`privacy-consent-ui`)

**Herramientas:** Claude Code (modelo `claude-sonnet-5-5`, según la transcripción), OpenSpec y SpecBoot (`openspec archive`, `openspec validate`), GitHub CLI y CI de GitHub Actions. No se usaron subagentes ni modelos de lenguaje en el producto: el cierre es documental.

Los bloques de 29.1 son el texto de los mensajes del usuario, copiado de la transcripción por un programa; solo se quitaron las etiquetas de pegado y los espacios al final de línea. Las horas son UTC. Los resultados salen del cambio archivado y de `docs/technical-debt.md`.

### 29.1 Prompts y aprobaciones del usuario

**Prompt 1 (línea 4903, 2026-12-18 02:37 UTC; mensaje textual; análisis de solo lectura):**

```
Revisá el estado de privacy-consent-ui utilizando el workflow oficial OpenSpec + SpecBoot.

Analizá las tareas pendientes, las evidencias existentes y las condiciones necesarias para su archive.

Diferenciá los requisitos técnicos de cierre de las condiciones legales y de privacidad necesarias para habilitar el uso con estudiantes reales.

Evaluá si es posible cerrar la feature manteniendo abiertas las obligaciones legales y las deudas técnicas correspondientes.

Entregá una recomendación GO/NO-GO, alternativas y decisiones que requieren mi aprobación.

Solo lectura. No modifiques archivos, no archives, no actives funcionalidades ni modifiques el workflow instalado.
```

**Prompt 2 (línea 5035, 2026-12-18 12:38 UTC; mensaje textual; aprobación de la alternativa A):**

```
Aprobada la alternativa A.

Continuá con el cierre de privacy-consent-ui utilizando el workflow oficial OpenSpec + SpecBoot.

Autorizo trasladar las obligaciones legales pendientes a las deudas técnicas correspondientes, actualizar las especificaciones para incluir el acceso a la cuenta y registrar el cierre en prompts.md.

Tené presente la aprobación funcional de la redacción de 2026-12-v3 registrada en adaptive-learning-recommendations, sin interpretarla como aprobación legal ni del texto institucional completo.

Mantené TD-003, TD-063, TD-064 y R-D10 abiertos. No marques como ejecutadas las obligaciones pendientes.

Autorizo sincronización, archive, commit, push y apertura del PR.

No modifiques base-standards.md, openspec/config.yaml, skills, hooks ni estándares.

No hagas merge, no habilites estudiantes reales, no implementes nuevas barreras técnicas ni modifiques el stack.

Entregá las evidencias, el estado del CI y la recomendación GO/NO-GO para el merge.
```

### 29.2 Cómo se usó el flujo

- **Análisis:** lectura del cambio (37 de 40 tareas), sus informes, las especificaciones, las deudas TD-003, TD-063 y TD-064 y el código vigente; recomendación GO condicionado con cuatro alternativas (A a D).
- **Cierre (alternativa A):** worktree propio, ajuste del requisito de la pantalla de consentimiento para incluir la cuenta, notas de cierre en 3.2, 3.3 y 6.6 sin marcarlas, `openspec archive --yes` con sincronización de las dos especificaciones, actualización de TD-003, TD-063 y TD-064, esta sección y PR.

### 29.3 Correcciones, desviaciones y hallazgos

1. **La sincronización regresó contenido posterior:** el cambio de `frontend-session-auth` se escribió el 2026-11-18, antes de `admin-role`; al aplicarse reemplazó el requisito completo y quitó `role: admin` del escenario "Role from the profile". Se detectó al revisar la diferencia de la especificación principal y se restauró.
2. **Texto desactualizado:** "shows no other consent data outside the consent screen" ya no era exacto por la página de la cuenta (`frontend-account-privacy`); se amplió en la especificación principal. La copia archivada del cambio conserva el texto original.
3. **Propósito de la especificación nueva:** el archive dejó "TBD"; se escribió a mano en `frontend-privacy-consent`.
4. **Archive con tareas incompletas:** autorizado por el usuario (alternativa A). Las tareas 3.2, 3.3 y 6.6 quedan sin marcar, con nota; no se marcan como ejecutadas.

### 29.4 Resultados de validación

- `openspec validate --all --strict`: 49 de 49.
- Alcance del PR: documentos de OpenSpec (cambio archivado, dos especificaciones), `docs/technical-debt.md` y esta sección; ningún archivo de código, estándar, `openspec/config.yaml`, habilidad ni gancho.

### 29.5 Riesgos residuales

- **Siguen abiertos:** TD-003, TD-063, TD-064 y R-D10. El texto de la política sigue siendo un borrador con seis marcadores `[A COMPLETAR POR LA INSTITUCIÓN ...]` y no está aprobado como un todo; el control `POLICY_RELEASE_CHECK=1` falla a propósito.
- **Aprobación de `2026-12-v3`:** la del 2026-12-16 cubre solo los dos párrafos sobre la práctica guardada; es funcional, no una opinión legal.
- **Estudiantes reales:** archivar no los habilita; no se agregó ninguna barrera técnica y la decisión de agregarla queda pendiente del dueño.
- **Documentos sin corregir:** `base-standards.md` §8 y `openspec/config.yaml` todavía dicen que la redacción de `2026-12-v3` espera aprobación (no se modificaron por instrucción del usuario).


## 30. Cierre de la evaluación del RAG con conjunto de referencia (`rag-golden-set-evaluation`)

**Herramientas:** Claude Code (modelo `claude-sonnet-5-5`, según la transcripción), OpenSpec y SpecBoot (`openspec archive`, `openspec validate`), GitHub CLI y CI de GitHub Actions. En este cierre no se ejecutó ninguna evaluación ni se llamó a Gemini; el trabajo es documental.

Los bloques de 30.1 son el texto de los mensajes del usuario, copiado de la transcripción por un programa; solo se quitaron las etiquetas de pegado y los espacios al final de línea. Las horas son UTC. Los resultados salen del cambio archivado y de `docs/technical-debt.md`.

### 30.1 Prompts y aprobaciones del usuario

**Prompt 1 (línea 5383, 2026-12-18 13:28 UTC; mensaje textual; análisis de solo lectura):**

```
Revisá el estado de rag-golden-set-evaluation utilizando el workflow oficial OpenSpec + SpecBoot.

Analizá las tareas pendientes, las evidencias existentes, los resultados parciales y los bloqueos relacionados con Gemini.

Evaluá las alternativas para completar la evaluación o cerrar el cambio conservando explícitamente sus limitaciones y deudas técnicas.

Identificá las dependencias con rag-eval, rrq-wt y las investigaciones respaldadas, sin confundir sus respectivos alcances.

Entregá una recomendación GO/NO-GO, alternativas y decisiones que requieren mi aprobación.

Solo lectura. No ejecutes evaluaciones, no consumas tokens de Gemini, no modifiques archivos ni worktrees y no ejecutes archive.

Mantené intacto el workflow OpenSpec + SpecBoot.
```

**Prompt 2 (línea 5463, 2026-12-18 14:01 UTC; mensaje textual; aprobación de la alternativa A):**

```
Aprobada la alternativa A.

Continuá con el cierre de rag-golden-set-evaluation utilizando el workflow oficial OpenSpec + SpecBoot.

Mantené la tarea 3.3b sin marcar, trasladá su seguimiento a TD-067 y documentá las limitaciones de la evaluación parcial.

Autorizo sincronización, archive, registro en prompts.md, commit, push y apertura del PR.

No abras un nuevo cambio de seguimiento por ahora. Mantené las deudas técnicas abiertas y los worktrees rag-eval y rrq-wt intactos.

No ejecutes evaluaciones ni llamadas a Gemini.

No modifiques base-standards.md, openspec/config.yaml, skills, hooks ni estándares. No hagas merge ni modifiques el stack.

Entregá las evidencias, el estado del CI y la recomendación GO/NO-GO para el merge.
```

### 30.2 Cómo se usó el flujo

- **Análisis:** lectura del cambio (26 de 27 tareas), los informes de las dos corridas reales del 2026-11-23, el registro de pedidos, TD-033, TD-062, TD-067, TD-091 y TD-109, y el estado de las dos ramas de investigación pausadas (solo lectura); recomendación GO para archivar sin llamar a Gemini y NO-GO para una tercera corrida.
- **Cierre (alternativa A):** worktree propio, nota de cierre en la tarea 3.3b sin marcarla, `openspec archive --yes` con sincronización de la especificación `rag-evaluation`, actualización de TD-067, repunte de las rutas del cambio en `docs/development_guide.md` y `docs/roadmap.md`, esta sección y PR.

### 30.3 Correcciones, desviaciones y hallazgos

1. **Cantidad de requisitos:** el análisis previo contó 16 requisitos de la especificación; el archive sincronizó 17 (error de conteo del análisis).
2. **Propósito de la especificación nueva:** el archive dejó "TBD"; se escribió a mano y dice que el baseline de respuestas nunca se completó.
3. **Archive con una tarea incompleta:** autorizado por el usuario. La tarea 3.3b queda sin marcar, con nota; no se marca como ejecutada.
4. **Rutas movidas:** el registro de pedidos del repositorio y el informe de las corridas pasan a la carpeta archivada; el código del arnés recibe la ruta por argumento, así que no cambia.

### 30.4 Resultados de validación

- `openspec validate --all --strict`: 49 de 49 tras el último cambio.
- Alcance del PR: documentos de OpenSpec (cambio archivado y especificación nueva), `docs/technical-debt.md`, `docs/development_guide.md`, `docs/roadmap.md` y esta sección; ningún archivo de código, estándar, `openspec/config.yaml`, habilidad ni gancho.

### 30.5 Riesgos residuales

- **Sin baseline de respuestas con el modelo real:** las dos corridas parciales (10 de 45 casos, todos respondibles; 8 de 18 pedidos con `503` y `504`) no son un baseline. Lo medido es recuperación y rechazo; la atribución con un modelo real sigue sin medirse a escala (TD-062).
- **Abiertas:** TD-033, TD-062 y TD-067. El conjunto `v0.2-draft` lo escribió un solo autor y el dueño no lo revisó.
- **Investigación pausada:** `AsistenteIA-rag-eval` guarda una copia ampliada de este cambio con el mismo nombre (15 commits locales sin empujar); hay que renombrarla antes de integrarla alguna vez. `AsistenteIA-rrq-wt` pertenece a otro cambio (`rag-retrieval-quality`). Ninguno de los dos se tocó.
- **Sin seguimiento abierto:** por decisión del dueño no se abrió un cambio nuevo para el baseline; una corrida futura necesita su decisión, un `authorised_total` nuevo y que el proveedor esté disponible.

## 31. Framework de evaluación del RAG con RAGAS (`rag-evaluation-framework`, KAN-5)

**Herramientas y modelos:** Claude Code con `claude-sonnet-5-6` (planificación, implementación y cierre), OpenSpec + SpecBoot, RAGAS 0.4.4 con `gemini-3.1-flash-lite` como juez. Historia de Jira `KAN-5`.

### 31.1 Prompts y aprobaciones del usuario

Se transcriben los 3 mensajes más representativos (máximo por sección); el resto se resume.

**Prompt 1 (2026-12-21 22:43 UTC; mensaje textual):**

```
Apruebo el alcance enriquecido de KAN-5, con las fases 1 a 4.
La integración con CI/CD queda para una historia posterior.

Tomá RAGAS como primera opción y DeepEval como alternativa,
sin incorporar ambos si no existe un beneficio justificado.

Reutilizá el harness existente, el golden dataset v0.2 y las
respuestas históricas de Gemini. Prepará las respuestas de
referencia para mi validación.

Continuá con /opsx:propose siguiendo el workflow oficial
OpenSpec + SpecBoot.

Mantené las dependencias de evaluación aisladas del producto.
No modifiques el workflow, estándares, skills ni hooks.

Incluí en la planificación el presupuesto estimado de llamadas
para el spike y la evaluación de la línea base, diferenciando
las llamadas del generador y del juez.

No autorizo todavía instalaciones, implementación ni nuevas
llamadas a Gemini.

Presentame los artefactos para aprobación.
```

**Prompt 2 (2026-12-22 14:53 UTC; mensaje textual):**

```
Autorizo el spike de RAGAS con un máximo de 165 llamadas reales
a Gemini como juez, incluyendo cualquier intento fallido.

Autorizo establecer authorised_total en 165 exclusivamente
para esta ejecución y utilizar GOOGLE_API_KEY del .env existente,
sin exponerla, registrarla ni modificarla.

Acepto las limitaciones de TD-118 únicamente para el spike
experimental, manteniendo la deuda técnica abierta.

Continuá conforme a OpenSpec + SpecBoot y los controles aprobados.

No autorizo llamadas adicionales al generador, ejecución de la
línea base, commit, push ni merge.

Entregá las métricas obtenidas, consumo real, resultados de G1
a G6 y recomendación GO/NO-GO para adoptar RAGAS.
```

**Prompt 3 (2026-12-22 20:15 UTC; mensaje textual):**

```
Elijo explícitamente la opción 1, denominada
«Cobertura de la respuesta de referencia», no exactitud.

Recortá los datos que las preguntas no solicitan y ajustá
las preguntas independientes sin alterar su intención original.
En follow-03 verificá especialmente la referencia a embeddings.

Presentame las referencias pendientes y las previamente
aprobadas que hayan cambiado para mi validación.

Continuá con los ajustes correspondientes conforme a
OpenSpec + SpecBoot, sin ampliar el alcance de KAN-5.

Mantené TD-118 abierta. Todavía no autorizo llamadas a Gemini,
commit, push ni merge.
```

**Otras aprobaciones y pedidos (resumido, no textual):**

- Enriquecer la historia, y autorizar la implementación con dependencias solo en el entorno aislado.
- Pedir revisiones adversariales, aplicar sus correcciones y aprobar las referencias y las preguntas independientes, sin llamadas a Gemini.
- Autorizar un segundo spike (200 llamadas, `authorised_total` 220) y, después de confirmar la cuota en AI Studio, la línea base (200 llamadas).
- Mantener DeepEval y el dashboard como historias aparte.
- Autorizar commit, PR, merge, archive y cierre de KAN-5, con TD-118 abierta.

### 31.2 Cómo se usó el flujo y los subagentes

- `enrich-us` sobre KAN-5, `/opsx:propose`, `/opsx:apply` por grupos con pruebas primero, `/opsx:update` al cambiar el alcance y `/opsx:archive`.
- Cinco revisiones adversariales con subagentes independientes: FAIL (1 bloqueante, 7 mayores), FAIL (1 mayor), PASS WITH GAPS, FAIL (3 mayores) y PASS WITH GAPS. Los seis hallazgos menores de la última se corrigieron sin una nueva revisión.
- Entorno aislado `backend/evaluation/` con su propio lock; sin cambios en `backend/app`, `frontend`, compose ni el stack 5173.
- Cada ejecución con el juez real tuvo autorización propia, tope de pedidos y registro persistente.

### 31.3 Correcciones, desviaciones y decisiones del dueño

1. **Exactitud:** la corrección factual de RAGAS puntuó 0,0 una respuesta que dice lo mismo que su referencia; el dueño la reemplazó por «cobertura de la respuesta de referencia», que no es exactitud.
2. **Referencias:** el dueño aprobó las 32, con el recorte de `ans-bd04` y `follow-03` como cobertura parcial del material.
3. **Errores del juez:** en la línea base, `ans-bd02` puntuó 0 pese a decir lo mismo que la referencia y la librería añadió una afirmación en `ans-bd03`; la cobertura no sirve como umbral.
4. **CI:** el primer CI del PR #159 falló en 2 pruebas porque el hash del golden set dependía de los finales de línea; se fijó CRLF en `.gitattributes` (lección L92).
5. **Tarea 6.4:** pospuesta por el dueño; se archivó sin marcar (39 de 40 tareas).

### 31.4 Resultados de validación

- Línea base del 2026-12-22: 96 de 96 puntuaciones, 160 de 200 pedidos autorizados, sin reintentos ni fallos, 0 pedidos al generador. Medias de 28 casos respondidos: fidelidad 0,98, relevancia 0,62 (informativa), cobertura 0,94.
- Pruebas unitarias: 3205 aprobadas, 11 omitidas en el contenedor (sus archivos, 81 aprobadas en el host); integración local: 1868 aprobadas.
- PR #159 (implementación) y PR #161 (archive), con CI en verde.

### 31.5 Riesgos residuales

- **Exactitud sin medir**; la comparación con DeepEval queda para otra historia.
- **Sin cifras reales de latencia ni de tokens del generador** (tarea 6.4).
- **TD-118 abierta:** el juez es el mismo modelo que genera, un solo autor escribió casos y referencias, material ficticio y pocos casos.
- El contraste con etiquetas humanas cubre 4 respuestas, ninguna no respaldada: no prueba que el juez detecte infidelidades.
- CI no ejecuta el entorno aislado; su integración con CI/CD queda para otra historia.

## 32. Evaluación complementaria de la exactitud con DeepEval (`deepeval-answer-correctness`, KAN-6)

**Herramientas:** Claude Code (modelo `claude-sonnet-5-6`, según la transcripción), OpenSpec y SpecBoot, Jira (KAN-6), DeepEval 4.3.7, Gemini `gemini-3.1-flash-lite` como juez (el mismo modelo que generó las respuestas), un subagente independiente `claude-sonnet-5-6` como etiquetador, revisión adversarial por subagente, revisión automática de Codex en el PR, GitHub CLI y CI de GitHub Actions.

Los bloques de 32.1 son el texto de los mensajes del usuario, copiado de la transcripción por un programa; se quitaron las etiquetas de pegado y los espacios al final de línea, y los comandos se muestran como se escribieron. Las horas son UTC.

### 32.1 Prompts y aprobaciones del usuario

Se transcriben los 3 mensajes más representativos (máximo por sección); el resto se resume.

**Prompt 1 (línea 294, 2026-12-23 22:21 UTC; aprobación del alcance y propuesta):**

```
Apruebo el alcance enriquecido de KAN-6.

Utilizá inicialmente Gemini 3.1 Flash Lite como juez para
facilitar la comparación con RAGAS, documentando el sesgo
de utilizar el mismo modelo generador.

Continuá con /opsx:propose deepeval-answer-correctness
```

**Prompt 2 (línea 1610, 2026-12-24 00:22 UTC; etiquetado asistido por IA):**

```
No voy a realizar el etiquetado manual.

Delegá el etiquetado de las 32 respuestas a un subagente
independiente, sin acceso a las puntuaciones de RAGAS ni DeepEval.

Debe evaluar las preguntas, respuestas, referencias y fuentes,
asignando correct, partial o incorrect con una breve justificación.

Registrá las etiquetas como evaluación asistida por IA,
no como validación humana.

Actualizá los artefactos correspondientes mediante /opsx:update
para reflejar esta decisión y sus limitaciones.

Acepto este enfoque exclusivamente para la evaluación experimental.

Continuá conforme a OpenSpec + SpecBoot y presentame el GO/NO-GO
para ejecutar DeepEval, sin llamadas a Gemini todavía.
```

**Prompt 3 (línea 1945, 2026-12-24 01:46 UTC; autorización de lectura de la clave y ejecución):**

```
Autorizo leer exclusivamente GOOGLE_API_KEY de backend/.env
de la carpeta principal, sin exponerla, modificarla ni copiarla.

Verificá la cuota disponible y ejecutá la evaluación real
de DeepEval con el máximo de 200 solicitudes ya autorizado.

Respetá OpenSpec + SpecBoot y los criterios aprobados.

Presentame los resultados y la recomendación GO/NO-GO
para adoptar DeepEval.

Sin commit, push, merge ni archive todavía.
```

**Otras aprobaciones y pedidos (resumido, no textual):**

- Enriquecer la historia, presentar los controles negativos, y aprobar controles y umbrales con la instalación de DeepEval en su entorno aislado.
- Pedir la reescritura de tres controles y aprobarlos, manteniendo el umbral del criterio E6.
- Pedir validar un etiquetado manual que no llegó a quedar guardado en la hoja.
- Autorizar la prueba real, diferenciando errores de recuperación, abstenciones y errores de generación.
- Aceptar el GO limitado y autorizar commit, PR, corrección del comentario de Codex, merge, archive y cierre de KAN-6, con TD-118 y TD-119 abiertas.

### 32.2 Cómo se usó el flujo

- **Definición y propuesta:** historia enriquecida en Jira, alcance aprobado, `/opsx:propose`.
- **Implementación:** tests primero, entorno aislado para DeepEval, juez simulado hasta la autorización; controles negativos aprobados por el usuario antes de puntuar.
- **Prueba real:** una corrida autorizada, 91 de 200 solicitudes; regla de origen de los errores fijada antes de ver puntuaciones.
- **Cierre:** PR #162, corrección del comentario de Codex, PR #163 (archive con sincronización de `rag-quality-scoring`), KAN-6 en Done y worktree retirado.

### 32.3 Ajustes humanos, correcciones y desviaciones

1. **Tres controles reescritos** a pedido del usuario y aprobados de nuevo.
2. **Etiquetado:** el plan pedía etiquetas humanas; el usuario decidió no hacerlas y delegarlas a un subagente sin acceso a las puntuaciones. Es una evaluación asistida por IA, **no una validación humana**, aceptada solo para este experimento. El criterio de KAN-6 sobre desacuerdos con etiquetas humanas quedó cumplido únicamente en esa forma.
3. **Revisión adversarial:** la primera pasada dio FAIL con 3 hallazgos mayores; corregidos, la segunda dio PASS WITH GAPS. Los ajustes posteriores no se volvieron a revisar.
4. **Codex en el PR #162:** el plan de una corrida reanudada contaba una clasificación de más; corregido con test primero.

### 32.4 Resultados

- Criterios E1 a E6 cumplidos: 32 de 32 casos puntuados dos veces, diferencia media 0,00, 12 de 12 controles detectados.
- **GO limitado**, aceptado por el usuario: complemento manual y sin conexión a CI, solo para respuestas contestadas.
- Verificación final: 3274 tests unitarios y 1868 de integración; CI de `main` correcta tras el merge (`f0249e6`).

### 32.5 Riesgos residuales

- Las abstenciones se puntuaron de forma incoherente (1,0; 1,0; 0,2; 0,0): esa puntuación no se usa.
- 27 de 28 respuestas contestadas obtuvieron 1,0: la detección se apoya en los controles construidos.
- Juez igual al generador; 32 casos ficticios de un solo autor; umbrales experimentales.
- **Abiertas:** TD-118 y TD-119.

## 33. Pantalla de Calidad de IA para el administrador (`ai-quality-dashboard`, KAN-7)

**Herramientas y modelos:** Claude Code con `claude-sonnet-5-6` (planificación, implementación, revisiones y cierre), OpenSpec + SpecBoot, Playwright. Historia de Jira `KAN-7`. Sin llamadas a Gemini.

### 33.1 Prompts y aprobaciones del usuario

Se transcriben los 3 mensajes más representativos (máximo por sección); el resto se resume.

**Prompt 1 (2026-12-24 21:53 UTC; mensaje textual):**

```
Apruebo D1, D2 y D3 como recomendás.

Incorporá los mockups adjuntos a KAN-7 como referencia visual principal. Respetá el diseño de KAN-2, los temas claro y oscuro y el alcance funcional aprobado.

Continuá con /opsx:propose ai-quality-dashboard, siguiendo el workflow oficial OpenSpec + SpecBoot.

Presentame los artefactos para su aprobación, sin implementar todavía.
```

**Prompt 2 (2026-12-24 22:15 UTC; mensaje textual):**

```
Apruebo los artefactos de OpenSpec y las seis diferencias respecto de los mockups.

Continuá con /opsx:apply ai-quality-dashboard, siguiendo el workflow oficial OpenSpec + SpecBoot.

Priorizá la fidelidad visual a los mockups, la consistencia con KAN-2 y la trazabilidad de los indicadores respecto de las evaluaciones originales.

Mantené el dashboard de solo lectura, sin llamadas a Gemini y sin modificar los entornos existentes.

Presentame las evidencias visuales en ambos temas y el informe de implementación para mi aprobación, sin commit, push, merge ni archive todavía.
```

**Prompt 3 (2026-12-25 13:54 UTC; mensaje textual):**

```
Apruebo el indicador de acuerdo con etiquetas de IA, incluyendo la aclaración sobre abstenciones.

Resolvé TD-120 dentro del alcance de KAN-7 y revisá las desviaciones de testing conforme al workflow oficial OpenSpec + SpecBoot.

Prepará una demo local aislada para que pueda validar manualmente las cuatro vistas del dashboard en ambos temas, utilizando los resultados archivados.

No modifiques los entornos existentes ni realices llamadas a Gemini.

Sin commit, push, merge ni archive hasta mi aprobación visual.
```

**Otras aprobaciones y pedidos (resumido, no textual):**

- Enriquecer la historia KAN-7.
- Aprobar visualmente las cuatro vistas y autorizar commit, push y PR.
- Autorizar el merge, el archive en un PR aparte y el paso de KAN-7 a «Done».

### 33.2 Cómo se usó el flujo

- `enrich-us`, `/opsx:propose`, `/opsx:apply` con pruebas primero, `/opsx:update` para TD-120 y `/opsx:archive`.
- Dos revisiones adversariales con subagentes de contexto limpio.

### 33.3 Ajustes humanos, correcciones y desviaciones

- El dueño aprobó las decisiones D1 a D3, las seis diferencias con los mockups y el indicador de acuerdo con etiquetas de IA.
- La primera revisión falló por dos errores: «Ninguno» en casos cuyos errores no se habían clasificado y un error 500 ante una fecha imposible. Se corrigieron.
- Se completó la separación de ejecuciones no comparables y la cobertura de las medias, el defecto pendiente de TD-120.
- No se registró la primera corrida en rojo de las pruebas de la API ni se tomó una línea base de la base de datos en la primera ronda. Se compensó con mutaciones y con una línea base en la segunda.

### 33.4 Resultados

- PR #166 (implementación) y #167 (archive), fusionados con todos los checks del CI en verde.
- Cuatro vistas en ambos temas, aprobadas visualmente por el dueño.

### 33.5 Riesgos residuales

- TD-120 abierta: reglas de comparación duplicadas, datos del manifiesto escritos a mano, una sola ejecución por motor y las limitaciones de TD-118 y TD-119.
- Las correcciones a los menores de la segunda revisión no se volvieron a revisar.

## 34. Detección de regresiones de calidad del RAG, fase 1 (`rag-regression-detection`, KAN-8)

**Herramientas y modelos:** Claude Code con `claude-sonnet-5-6` (historia, planificación, implementación y cierre), un subagente de contexto limpio para la revisión adversarial, OpenSpec + SpecBoot, Playwright, Jira y GitHub. Sin llamadas a Gemini.

### 34.1 Prompts y aprobaciones del usuario

Se transcriben los 3 mensajes más representativos (máximo por sección); el resto se resume.

**Prompt 1 (2026-12-25 21:42 UTC; mensaje textual):**

```
aprobado

Priorizá la fase 1 y mantené separadas ambas fases en OpenSpec.

Considerá especialmente que una disminución de respuestas contestadas no debe ocultar una regresión mediante mejores promedios. No declares resultados satisfactorios con cobertura insuficiente ni umbrales sin calibrar.

Continuá con la propuesta OpenSpec de la fase 1, siguiendo el workflow oficial OpenSpec + SpecBoot.

Sin implementar, modificar el workflow ni realizar llamadas a Gemini todavía.
```

**Prompt 2 (2026-12-25 21:50 UTC; mensaje textual):**

```
aprobado, Diferenciá las regresiones observadas de las ejecuciones incompletas por fallos técnicos.
```

**Prompt 3 (2026-12-25 23:44 UTC; mensaje textual):**

```
Alineá KAN-8 en Jira con el alcance implementado y adjuntá las evidencias visuales pendientes.

Mantené TD-121 abierta y esperá los resultados de CI, siguiendo el workflow oficial OpenSpec + SpecBoot.
```

**Otras aprobaciones y pedidos (resumido, no textual):**

- Enriquecer la historia KAN-8 e implementar con `/opsx:apply`.
- Aprobar dos reglas nuevas tras la revisión adversarial: una referencia incompleta o una respuesta nueva sin puntuar dan «Ejecución incompleta».
- Autorizar la fusión de los PR #170 y #171 y el archive.

### 34.2 Cómo se usó el flujo

- `enrich-us`, `/opsx:propose`, `/opsx:update` para separar regresiones de fallos técnicos, `/opsx:apply` con pruebas primero y `/opsx:archive`.
- Dos pasadas de revisión adversarial con el mismo subagente.

### 34.3 Ajustes humanos, correcciones y desviaciones

- El dueño priorizó la fase 1, fijó que las medias no pueden ocultar respuestas perdidas y pidió distinguir las ejecuciones incompletas.
- La primera revisión falló con 4 hallazgos mayores: un caso duplicado ocultaba una respuesta perdida, una referencia parcial o una respuesta nueva sin puntuar podían leerse como satisfactorias, y el Resumen podía ocultar una regresión. Se corrigieron y la segunda pasada no dejó mayores abiertos.
- No se creó `GET /history`, previsto en la historia: la lista de ejecuciones ya es el histórico.
- En Windows fallan 7 pruebas unitarias ajenas al cambio por límites del equipo; en Linux pasan todas.

### 34.4 Resultados

- PR #170 (implementación) y #171 (archive), fusionados con los checks del CI en verde.
- Backend: 3.411 pruebas unitarias y 1.871 de integración (cobertura del 81 %). Frontend: 1.486 pruebas y 172 E2E.
- Verificación de recuperación con una referencia de 76 casos, repetida en dos corridas idénticas con el embedder local.
- KAN-8 alineada en Jira con cinco capturas; sigue en «To Do» porque falta la fase 2.

### 34.5 Riesgos residuales

- TD-121 abierta: verificación manual, sin umbrales calibrados y una respuesta nueva con puntuación baja puede leerse como satisfactoria una vez calibrado.
- La referencia de recuperación registra el comportamiento actual, incluidos 5 casos sin su fuente; no es un objetivo de calidad.
- Fase 2 (evaluación juzgada y calibración) sin proponer.
