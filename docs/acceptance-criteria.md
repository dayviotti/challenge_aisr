# Acceptance Criteria – CSV Import Platform (v2)

## 1. Setup & Environment

### AC-1.1 - Ejecución completa con Docker Compose
**Given** el repositorio clonado  
**When** el usuario ejecuta `docker-compose up --build`  
**Then** todos los servicios deben levantarse correctamente:
- backend (FastAPI)
- frontend (React)
- base de datos

**And** la aplicación debe ser accesible desde:
- Frontend: http://localhost:3000
- Backend: http://localhost:8000

> **Criterio de fallo:** alguno de los servicios termina con exit code != 0 o la aplicación no responde en los puertos indicados.

---

### AC-1.2 - Variables de entorno
**Given** el archivo `.env.example`  
**Then** debe contener todas las variables necesarias para ejecutar el sistema

**And** debe existir un archivo `.env` utilizado por docker-compose

**And** las variables que el usuario debe configurar son exactamente:
- `LLM_PROVIDER`: `OPENAI` | `OLLAMA`
- `OPENAI_API_KEY`: API key de OpenAI (requerida si `LLM_PROVIDER=OPENAI`)
- `OLLAMA_ENDPOINT`: URL base del servicio Ollama (requerida si `LLM_PROVIDER=OLLAMA`)

**And** la base de datos debe levantarse como servicio Docker y su conexión debe estar resuelta internamente por docker-compose, sin requerir configuración manual del usuario

**And** los modelos a utilizar por cada proveedor deben estar hardcodeados en el código, no configurables por `.env`

**Given** que el archivo `.env` no existe o `LLM_PROVIDER` no está definida  
**Then** el sistema debe fallar al arrancar con un mensaje de error claro indicando qué variable falta  
**And** no debe levantarse en estado indefinido ni asumir defaults silenciosos

---

### AC-1.3 - Selección de proveedor LLM
**Given** `LLM_PROVIDER=OPENAI` y `OPENAI_API_KEY` presente  
**When** el sistema necesita resolver ambigüedad con IA  
**Then** debe usar OpenAI con el modelo hardcodeado

**Given** `LLM_PROVIDER=OLLAMA` y `OLLAMA_ENDPOINT` presente  
**When** el sistema necesita resolver ambigüedad con IA  
**Then** debe usar Ollama con el modelo hardcodeado y el endpoint configurado

**Given** que el proveedor configurado no está disponible en runtime (ej: Ollama caído, API key inválida)  
**Then** el campo ambiguo debe resolverse como `UNKNOWN` con severidad `WARNING`, sin interrumpir el procesamiento del job

---

## 2. Arquitectura

### AC-2.1 - Separación de capas
El sistema debe estar organizado en capas claramente separadas:
- `domain`
- `application` (use cases)
- `infrastructure`
- `api`

**And** la capa `domain` no debe contener imports directos de frameworks ni librerías externas (SQLAlchemy, FastAPI, httpx, librerías LLM, etc.)

> **Criterio de fallo:** se encuentra cualquier import de infraestructura dentro de `domain/`.

---

### AC-2.2 - Uso de Ports & Adapters
**Given** componentes externos (DB, LLM, CSV parser)  
**Then** deben ser accedidos mediante interfaces (ports)

**And** implementados mediante adapters concretos

**And** el dominio debe depender únicamente de las interfaces, nunca de las implementaciones concretas

---

### AC-2.3 - Orquestación del flujo de procesamiento
**Given** el flujo de procesamiento de registros  
**Then** debe estar modelado como un pipeline o grafo con nodos claramente separados

**And** debe incluir al menos:
- nodo de validación determinística
- nodo de decisión (¿usar IA?)
- nodo LLM (OpenAI u Ollama)
- nodo de normalización final

**And** puede implementarse con LangGraph, una implementación custom, o cualquier herramienta equivalente, siempre que la elección esté justificada en el README

---

### AC-2.4 - Decisión de uso de IA
**Given** un registro con datos ambiguos  
**When** la lógica determinística no puede resolverlo  
**Then** el flujo debe derivar al nodo LLM

**Given** un registro con datos claros  
**Then** el flujo debe continuar sin invocar al LLM

> **Criterio de fallo:** el LLM es invocado para registros que podían resolverse determinísticamente, o no es invocado para campos genuinamente ambiguos del archivo messy.

---

## 3. Backend – Procesamiento

### AC-3.1 - Creación de Job
**Given** uno de los 3 archivos CSV disponibles (`clean`, `invalid`, `messy`)  
**When** el usuario crea un job via `POST /jobs`  
**Then** se debe registrar un job con estado `PENDING` y retornar su `id`

---

### AC-3.2 - Ejecución de Job
**When** se inicia el procesamiento  
**Then** el estado debe pasar a `RUNNING`

**And** al finalizar:
- `COMPLETED` si termina correctamente (incluso con errores por fila)
- `FAILED` si ocurre un error crítico que impide procesar el archivo

---

### AC-3.3 - Procesamiento resiliente
**Given** filas inválidas en el CSV  
**Then** el procesamiento debe continuar con las filas restantes

**And** los errores deben registrarse individualmente por fila

> **Criterio de fallo:** el job pasa a `FAILED` por errores de validación de fila.

---

### AC-3.4 - Validación determinística
**Then** el sistema debe validar por código, sin intervención de IA:
- presencia de columnas requeridas
- tipos de datos esperados
- formatos (fecha ISO, email, moneda ISO-4217)
- valores no negativos en `amount`

---

### AC-3.5 - Transformación
**Then** todos los registros deben convertirse al modelo interno normalizado definido en la sección de Output

**And** los campos que no puedan resolverse (por errores de validación) deben almacenarse como `null` o `UNKNOWN` en el modelo normalizado

**And** ningún registro debe descartarse silenciosamente: todo registro aparece en `normalized_records`, y los errores de fila en `row_errors`

---

### AC-3.6 - Activación de IA en archivo messy
**Given** un valor de `currency` que no puede mapearse a ISO-4217 por reglas (ej: `"pesos"`, `"dólares"`, `"usd dollar"`)  
**Then** el sistema debe derivar al nodo LLM para resolverlo

**Given** un valor de `cost_type` no mapeable directamente (ej: `"gasto"`, `"costo operativo"`)  
**Then** el sistema debe derivar al nodo LLM y resolver a `COST | EXPENSE | UNKNOWN`

**Given** un valor de `counterparty_role` no mapeable directamente (ej: `"proveedor"`, `"cliente final"`)  
**Then** el sistema debe derivar al nodo LLM y resolver a `CUSTOMER | SUPPLIER | UNKNOWN`

**And** en todos los casos el LLM debe retornar salida estructurada (JSON)

---

### AC-3.7 - Trazabilidad de IA
**When** se usa IA para resolver un campo  
**Then** se debe registrar en el campo `ai_trace` del registro normalizado:
- `model`: nombre del modelo utilizado
- `prompt_tokens`: cantidad de tokens del prompt (si aplica)
- `completion_tokens`: cantidad de tokens de la respuesta (si aplica)
- `rationale`: explicación breve de la decisión tomada

---

## 4. Persistencia

### AC-4.1 - Gestión del schema de base de datos
**Then** el schema de base de datos debe estar declarado de forma versionada y reproducible

**And** debe existir al menos:
- un script de referencia con el DDL inicial (`db/init.sql`)
- creación automática del schema al iniciar la aplicación (SQLAlchemy `create_all()`)

**And** la elección de herramienta debe estar justificada en la documentación

> **Nota de implementación:** se utiliza SQLAlchemy `create_all()` en el startup del servidor como mecanismo de creación inicial. El archivo `db/init.sql` contiene el DDL de referencia equivalente. Alembic está identificado como la evolución natural para cuando el schema requiera migraciones incrementales en producción (ver Scaling Path en ARCHITECTURE.md).

---

### AC-4.2 - Entidades persistidas
El sistema debe persistir:
- jobs (con estado y timestamps)
- eventos del job (historial de transiciones de estado)
- registros normalizados
- errores por registro

---

### AC-4.3 - Métricas del job
Cada job debe almacenar:
- `total_records`
- `valid_records`
- `invalid_records`
- `warning_records`
- `duration_ms`

---

## 5. API

### AC-5.1 - Endpoints requeridos
El backend debe exponer:

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| `POST` | `/jobs` | Crea un job para un CSV dado |
| `GET` | `/jobs` | Lista todos los jobs |
| `GET` | `/jobs/{id}` | Detalle de un job con su estado actual |
| `GET` | `/jobs/{id}/errors` | Errores por fila del job |
| `GET` | `/jobs/{id}/summary` | Resumen ejecutivo del job |

---

### AC-5.2 - Contratos de respuesta mínimos

**`POST /jobs`** debe retornar:
```json
{ "job_id": "uuid", "status": "PENDING" }
```

**`GET /jobs/{id}/summary`** debe retornar:
```json
{
  "job_id": "uuid",
  "status": "COMPLETED",
  "total_records": 100,
  "valid_records": 90,
  "invalid_records": 7,
  "warning_records": 3,
  "started_at": "ISO-8601",
  "finished_at": "ISO-8601",
  "duration_ms": 1234
}
```

**`GET /jobs/{id}/errors`** debe retornar una lista donde cada elemento incluye al menos:
```json
{
  "row_number": 5,
  "field": "email",
  "code": "INVALID_FORMAT",
  "message": "...",
  "severity": "ERROR"
}
```

---

## 6. Frontend (React)

### AC-6.1 - Visualización de archivos
**Then** el usuario debe poder ver los 3 CSV disponibles (`clean`, `invalid`, `messy`)

---

### AC-6.2 - Creación de job
**When** el usuario selecciona un archivo  
**Then** debe poder iniciar un job con una acción explícita (botón u equivalente)

---

### AC-6.3 - Visualización de resultados
**Then** debe poder ver para cada job:
- estado actual
- métricas (total, válidos, inválidos, warnings)
- listado de errores por fila
- registros procesados (opcional)

---

## 7. Manejo de errores

### AC-7.1 - Error por fila
Cada error debe incluir:
- `row_number`
- `field`
- `code` (ej: `REQUIRED`, `INVALID_FORMAT`, `OUT_OF_RANGE`, `UNMAPPABLE_VALUE`)
- `message`
- `severity`

---

### AC-7.2 - Severidades
**Then** deben existir exactamente dos niveles:
- `ERROR`: impide que el registro sea normalizado
- `WARNING`: el registro se procesa pero con observaciones

---

## 8. Datos especiales

### AC-8.1 - Extra_JSON válido
**Given** una columna `Extra_JSON` con contenido JSON válido  
**Then** debe parsearse y almacenarse como objeto estructurado en `metadata`

---

### AC-8.2 - Extra_JSON inválido
**Given** una columna `Extra_JSON` con contenido no parseable  
**Then** debe registrarse un error con severidad `WARNING`

**And** el string original debe conservarse en `metadata_raw`

**And** el registro debe continuar siendo procesado

---

## 9. Documentación

### AC-9.1 - README
Debe incluir:
- qué se construyó y qué alcance tiene
- qué se asumió
- cómo correr el sistema (`docker-compose up`)
- cómo probar el flujo completo
- limitaciones conocidas
- qué se mejoraría con más tiempo
- decisiones arquitectónicas y trade-offs
- criterio de uso de IA (dónde sí, dónde no, por qué)
- declaración de herramientas de IA usadas durante el desarrollo

---

### AC-9.2 - Diagramas
Debe incluir al menos:
- diagrama de arquitectura/componentes
- diagrama de secuencia o flujo de procesamiento de un job

Pueden estar en Mermaid, imagen, o cualquier formato legible.

---

## 10. Testing

### AC-10.1 - Tests mínimos verificables
**Then** deben existir al menos:
- un test unitario del pipeline de validación determinística (ej: fecha inválida, campo requerido ausente)
- un test de integración del endpoint `POST /jobs` que verifique creación y estado `PENDING`

---

### AC-10.2 - Reproducibilidad
**Then** cualquier reviewer debe poder:
1. clonar el repositorio
2. copiar `.env.example` → `.env`
3. ejecutar `docker-compose up --build`
4. probar el sistema completo

Sin configuración adicional ni pasos manuales no documentados.
