---
description: A partir de criterios de aceptación, genera un proyecto full stack completo (React + Python/FastAPI + MySQL) con infraestructura Docker, repositorio GitHub, tests E2E y documentación de MR.
allowed-tools: Read, Write, Bash(git *), Bash(find *), Bash(ls *), Bash(cat *), Bash(mkdir *), Bash(cp *), Bash(curl *), Bash(npm *), Bash(pip *), Bash(python *), Bash(docker *), mcp__db__query, mcp__db__schema, mcp__browser__navigate, mcp__browser__screenshot, mcp__browser__click, mcp__browser__type, mcp__browser__evaluate
argument-hint: <criteria-file> [--repo-name <nombre>] [--private]
---

# Full Stack Feature Generator

Genera un proyecto full stack completo a partir de criterios de aceptación en markdown.

## Entrada esperada

<arguments>
$ARGUMENTS
</arguments>

Parsear argumentos:
- **CRITERIA_FILE**: primer argumento (ruta al archivo `.md` de criterios)
- **REPO_NAME**: valor de `--repo-name` si se pasa; si no, derivarlo del nombre del archivo de criterios en kebab-case (ej: `acceptance-criteria-v2.md` → `acceptance-criteria-v2`)
- **VISIBILITY**: `--private` si se pasa → `private`; default → `public`

Si falta CRITERIA_FILE, detener y mostrar:
```
Uso: /full-stack-feature <criteria-file> [--repo-name <nombre>] [--private]
Ejemplo: /full-stack-feature docs/criterios.md --repo-name csv-import-platform
```

---

## Paso 1 — Leer y analizar los criterios de aceptación

Leer el archivo completo:
```bash
cat $CRITERIA_FILE
```

Extraer y documentar internamente:

- **FEATURE_NAME**: nombre legible de la feature (para commits, docs, MR)
- **ENTITIES**: entidades de negocio y sus campos (para schema de DB y modelos)
- **ENDPOINTS**: endpoints REST requeridos con método, path, request y response shape
- **FRONTEND_VIEWS**: vistas o componentes requeridos explícita o implícitamente
- **BUSINESS_RULES**: validaciones, transformaciones, casos de error
- **EDGE_CASES**: comportamientos en condiciones límite
- **LLM_PROVIDER**: si los criterios mencionan integración con LLM, extraer configuración requerida
- **ENV_VARS**: variables de entorno mencionadas o implicadas

Si alguno de estos ítems no puede extraerse con certeza, asumir el mínimo razonable y documentar el supuesto en `ASSUMPTIONS.md` al final.

---

## Paso 2 — Detectar contexto del proyecto

```bash
ls -la
```

Determinar si es proyecto greenfield o existente:
- Si existe `server/` o `client/` → proyecto existente, NO pisar archivos sin leerlos primero
- Si no existe ninguno → greenfield, crear todo desde cero

En caso de proyecto existente:
```bash
find . -type f \( -name "*.py" -o -name "*.ts" -o -name "*.tsx" \) \
  -not -path "*/node_modules/*" -not -path "*/__pycache__/*" \
  -not -path "*/.git/*" | head -80
```

Leer archivos clave si existen:
```bash
cat server/pyproject.toml 2>/dev/null || cat server/requirements.txt 2>/dev/null
cat client/package.json 2>/dev/null
cat docker-compose.yml 2>/dev/null
```

---

## Paso 3 — Crear estructura de carpetas

Crear la estructura base del proyecto si no existe:

```
/                          ← raíz del proyecto
├── .gitignore             ← ignora .env, volumes, OS files
├── .env.example           ← variables requeridas documentadas
├── docker-compose.yml     ← orquesta front + back + db
├── README.md              ← instrucciones de arranque y validación
├── ASSUMPTIONS.md         ← supuestos tomados (se completa al final)
│
├── client/                ← React app
│   ├── .gitignore         ← node_modules, build, .env.local
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── api/           ← llamadas al backend (una función por endpoint)
│       ├── components/    ← componentes reutilizables
│       ├── pages/         ← una carpeta por vista
│       ├── hooks/         ← custom hooks
│       ├── types/         ← interfaces TypeScript que reflejan el modelo interno
│       └── tests/         ← tests de componentes con Vitest
│
├── server/                ← FastAPI app
│   ├── .gitignore         ← __pycache__, .venv, .env, *.pyc
│   ├── pyproject.toml     ← dependencias con uv o poetry
│   ├── Dockerfile
│   └── app/
│       ├── main.py        ← instancia FastAPI, registra routers, CORS
│       ├── config.py      ← carga variables de entorno con pydantic-settings
│       ├── domain/        ← entidades y reglas de negocio puras
│       ├── application/   ← use cases / servicios
│       ├── infrastructure/← adapters: DB, LLM, parsers
│       │   ├── database/  ← modelos SQLAlchemy + Alembic
│       │   └── llm/       ← adapter OpenAI / Ollama
│       ├── api/           ← routers FastAPI
│       └── tests/         ← pytest: unitarios + integración
│
└── docs/
    ├── ARCHITECTURE.md    ← decisiones de diseño
    └── MERGE_REQUEST.md   ← descripción del MR
```

Crear las carpetas:
```bash
mkdir -p client/src/{api,components,pages,hooks,types,tests}
mkdir -p server/app/{domain,application,infrastructure/{database,llm},api,tests}
mkdir -p docs
```

---

## Paso 4 — Consultar y definir el schema de base de datos

### 4a — Consultar schema existente via MCP

Si hay conexión MCP a la DB disponible, obtener el schema actual:
```
mcp__db__schema
```

Si no hay MCP disponible, buscar migraciones existentes:
```bash
find . -name "*.sql" -o -name "versions" -type d | head -20
```

### 4b — Definir schema necesario

A partir de ENTITIES extraídas en el Paso 1, definir las tablas necesarias.

Reglas de diseño del schema:
- Toda tabla debe tener `id` (UUID o AUTOINCREMENT según criterios), `created_at`, `updated_at`
- Usar `deleted_at` para soft-delete; NUNCA generar `DELETE` o `DROP` en migraciones
- Usar snake_case para nombres de tablas y columnas
- Definir índices para columnas usadas en filtros (`status`, `foreign keys`, fechas)
- Si los criterios definen un campo JSON/metadata, usar tipo `JSON` en MySQL

### 4c — Generar migración inicial

Crear `server/app/infrastructure/database/migrations/versions/001_initial_schema.sql`:

```sql
-- Migration: 001_initial_schema
-- Feature: $FEATURE_NAME
-- Fecha: [fecha actual]
-- Descripción: Schema inicial generado desde criterios de aceptación
--
-- TABLAS CREADAS: [listar]
-- ÍNDICES: [listar]
-- NOTA: Sin operaciones destructivas (no DELETE, DROP ni TRUNCATE)

BEGIN;

-- [DDL generado según ENTITIES]

COMMIT;
```

También generar el modelo Alembic en Python si el proyecto usa Alembic.

---

## Paso 5 — Implementar el backend (FastAPI)

Implementar en orden de dependencias:

### 5a — Configuración base
- `server/app/config.py`: cargar variables de entorno con `pydantic-settings`. Validar al arranque que todas las variables requeridas estén presentes; si falta alguna, lanzar error descriptivo con el nombre de la variable faltante.
- `server/app/main.py`: instanciar FastAPI, configurar CORS para `http://localhost:3000`, registrar routers.

### 5b — Dominio
Por cada entidad en ENTITIES:
- Crear dataclass o Pydantic model en `domain/` con las reglas de negocio puras
- Las clases de dominio NO deben importar SQLAlchemy, FastAPI, ni librerías externas

### 5c — Infraestructura
- Modelos SQLAlchemy en `infrastructure/database/models.py`
- Sesión de DB en `infrastructure/database/session.py`
- Si los criterios requieren LLM: adapter en `infrastructure/llm/` con interface port y dos implementaciones (OpenAI, Ollama)

### 5d — Use cases
Por cada endpoint o flujo de negocio identificado:
- Crear un use case en `application/` que orqueste dominio + infraestructura
- Cada use case recibe sus dependencias por inyección (no las instancia internamente)

### 5e — API
Por cada endpoint en ENDPOINTS:
- Crear router en `api/` con los schemas Pydantic de request/response
- Responder siempre con el contrato definido en los criterios
- Manejar errores con HTTPException y códigos apropiados (400, 404, 422, 500)

### 5f — Dockerfile del backend

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml .
RUN pip install uv && uv sync
COPY app/ ./app/
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

---

## Paso 6 — Implementar el frontend (React)

### 6a — Setup base
- `client/package.json`: React 18, TypeScript, Vite, Tailwind CSS, React Query, React Router
- `client/tsconfig.json`: strict mode activado
- `client/vite.config.ts`: proxy `/api` → `http://localhost:8000` para desarrollo

### 6b — Tipos
Crear en `src/types/` las interfaces TypeScript que reflejen exactamente el modelo interno definido en los criterios. Deben coincidir con los response shapes del backend.

### 6c — API layer
Por cada endpoint del backend:
- Crear una función en `src/api/` usando `fetch` o `axios`
- Las funciones deben ser tipadas: reciben parámetros tipados y retornan `Promise<T>`
- Manejar errores y retornar mensajes legibles

### 6d — Componentes y páginas
Por cada vista en FRONTEND_VIEWS:
- Crear una página en `src/pages/`
- Usar React Query para fetching y cache
- Mostrar estados de loading, error y empty state en cada vista
- Componentes reutilizables en `src/components/`

### 6e — Dockerfile del frontend

```dockerfile
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json .
RUN npm ci
COPY ../.. .
RUN npm run build

FROM nginx:alpine
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 3000
```

---

## Paso 7 — Generar docker-compose.yml

```yaml
services:
  db:
    image: mysql:8.0
    environment:
      MYSQL_ROOT_PASSWORD: ${DB_ROOT_PASSWORD}
      MYSQL_DATABASE: ${DB_NAME}
      MYSQL_USER: ${DB_USER}
      MYSQL_PASSWORD: ${DB_PASSWORD}
    ports:
      - "3306:3306"
    volumes:
      - db_data:/var/lib/mysql
    healthcheck:
      test: ["CMD", "mysqladmin", "ping", "-h", "localhost"]
      interval: 5s
      timeout: 5s
      retries: 10

  server:
    build: ./server
    environment:
      DATABASE_URL: mysql+pymysql://${DB_USER}:${DB_PASSWORD}@db:3306/${DB_NAME}
      LLM_PROVIDER: ${LLM_PROVIDER}
      OPENAI_API_KEY: ${OPENAI_API_KEY:-}
      OLLAMA_ENDPOINT: ${OLLAMA_ENDPOINT:-}
    ports:
      - "8000:8000"
    depends_on:
      db:
        condition: service_healthy
    volumes:
      - ./server/app:/app/app  # hot reload en desarrollo

  client:
    build: ./client
    ports:
      - "3000:3000"
    depends_on:
      - server

volumes:
  db_data:
```

Nota: `DATABASE_URL` no va en `.env` del usuario — está resuelta internamente por docker-compose usando las variables de DB.

---

## Paso 8 — Generar archivos de configuración raíz

### .env.example
Documentar solo las variables que el usuario debe configurar:
```bash
# Proveedor LLM: OPENAI | OLLAMA
LLM_PROVIDER=OLLAMA

# Requerido si LLM_PROVIDER=OPENAI
OPENAI_API_KEY=

# Requerido si LLM_PROVIDER=OLLAMA
OLLAMA_ENDPOINT=http://localhost:11434

# Base de datos (usadas internamente por docker-compose)
DB_NAME=app_db
DB_USER=app_user
DB_PASSWORD=change_me
DB_ROOT_PASSWORD=change_me_root
```

### .gitignore raíz
```gitignore
# Entorno
.env
*.env.local

# Docker volumes
db_data/

# OS
.DS_Store
Thumbs.db

# IDE
.idea/
.vscode/
*.swp
```

### client/.gitignore
```gitignore
node_modules/
dist/
.env.local
coverage/
```

### server/.gitignore
```gitignore
__pycache__/
*.pyc
.venv/
.env
*.egg-info/
.pytest_cache/
htmlcov/
```

---

## Paso 9 — Tests unitarios y de integración

### Backend (pytest)
Por cada business rule en BUSINESS_RULES:
- Test unitario del use case o función de dominio correspondiente
- Mockear dependencias externas (DB, LLM)

Por cada endpoint en ENDPOINTS:
- Test de integración con `TestClient` de FastAPI
- Cubrir happy path + casos de error definidos en criterios

Estructura de naming: `test_<what>_<when>_<expected>.py`

Ejecutar y verificar:
```bash
cd server && python -m pytest -v --tb=short 2>&1
```

Si fallan: corregir implementación y reintentar hasta 3 veces.
Si después de 3 intentos siguen fallando: continuar, marcar como ⚠️ en el resumen.

### Frontend (Vitest)
Por cada componente crítico identificado en FRONTEND_VIEWS:
- Test de renderizado básico
- Test de interacción principal (click, submit)

```bash
cd client && npm run test -- --run 2>&1
```

Misma política de reintentos que el backend.

---

## Paso 10 — Tests E2E con MCP de browser

Levantar los servicios si no están corriendo:
```bash
docker compose up -d --build 2>&1
```

Esperar que los servicios estén healthy:
```bash
sleep 10
curl -f http://localhost:8000/health && echo "Backend OK"
curl -f http://localhost:3000 && echo "Frontend OK"
```

Por cada flujo principal identificado en los criterios, ejecutar con MCP de browser:

```
mcp__browser__navigate → http://localhost:3000
mcp__browser__screenshot → capturar estado inicial
```

Para cada flujo de usuario:
1. Navegar a la vista correspondiente
2. Interactuar según el criterio (click, type, submit)
3. Capturar screenshot del resultado
4. Verificar que el estado final coincide con el comportamiento esperado del criterio

Si un flujo falla:
- Documentar el fallo con el screenshot en `docs/e2e-failures/`
- Continuar con el siguiente flujo
- Listar todos los fallos en el resumen final

---

## Paso 11 — Inicializar repositorio GitHub

### 11a — Git init y primer commit
```bash
git init
git add .
git commit -m "feat: initial full stack implementation

$(cat <<'COMMIT_BODY'
Generated from acceptance criteria: $CRITERIA_FILE

Stack:
- Frontend: React 18 + TypeScript + Vite + Tailwind
- Backend: Python 3.12 + FastAPI + SQLAlchemy
- Database: MySQL 8.0
- Infra: Docker Compose

Includes:
- Domain-driven backend architecture (ports & adapters)
- React Query frontend with typed API layer
- Database migrations
- Unit + integration + E2E tests
- Architecture documentation
COMMIT_BODY
)"
```

### 11b — Crear repositorio en GitHub
```bash
gh repo create $REPO_NAME \
  --$VISIBILITY \
  --description "$(head -3 $CRITERIA_FILE | tail -1)" \
  --source=. \
  --push
```

Si `gh` no está disponible, mostrar instrucciones manuales:
```
GitHub CLI no encontrado. Para crear el repositorio manualmente:
1. Ir a https://github.com/new
2. Nombre: $REPO_NAME
3. Visibilidad: $VISIBILITY
4. NO inicializar con README (ya tenemos uno)
5. Ejecutar:
   git remote add origin https://github.com/<tu-usuario>/$REPO_NAME.git
   git push -u origin main
```

---

## Paso 12 — Generar documentación

### 12a — docs/ARCHITECTURE.md

```markdown
# Arquitectura — $FEATURE_NAME

**Fecha:** [fecha actual]  
**Stack:** React 18 + FastAPI + MySQL 8.0 + Docker Compose

## Contexto

[Descripción del problema extraída de los criterios]

## Estructura del proyecto

[Descripción de client/, server/, docker-compose.yml]

## Decisiones de diseño

### Backend
- Arquitectura hexagonal (ports & adapters): el dominio no depende de frameworks
- Use cases como orquestadores: cada flujo de negocio es un use case independiente
- [Decisiones específicas tomadas para esta feature]

### Frontend  
- React Query para fetching: cache automático, estados de loading/error declarativos
- API layer tipado: un módulo por recurso, interfaces que reflejan el modelo interno
- [Decisiones específicas tomadas para esta feature]

### Base de datos
- [Tablas creadas y justificación]
- [Índices y justificación]
- Soft delete con `deleted_at` en lugar de DELETE

### LLM / IA
- [Si aplica: dónde se usa, qué modelo, por qué]
- [Qué se resuelve deterministicamente y qué va al LLM]

## Trade-offs

| Decisión | Alternativa descartada | Razón |
|----------|----------------------|-------|
| [decisión] | [alternativa] | [razón] |

## Cómo escalaría

[Puntos de extensión: queue para procesamiento async, separar worker, etc.]
```

### 12b — README.md

```markdown
# $REPO_NAME

[Descripción de una línea extraída de los criterios]

## Setup rápido

\`\`\`bash
cp .env.example .env
# Editar .env con tus valores de LLM_PROVIDER y credenciales
docker compose up --build
\`\`\`

- Frontend: http://localhost:3000  
- Backend: http://localhost:8000  
- API Docs: http://localhost:8000/docs

## Variables de entorno

| Variable | Requerida | Descripción |
|----------|-----------|-------------|
| LLM_PROVIDER | ✅ | OPENAI o OLLAMA |
| OPENAI_API_KEY | Si LLM_PROVIDER=OPENAI | API key de OpenAI |
| OLLAMA_ENDPOINT | Si LLM_PROVIDER=OLLAMA | URL base de Ollama |
| DB_NAME | ✅ | Nombre de la base de datos |
| DB_USER | ✅ | Usuario de MySQL |
| DB_PASSWORD | ✅ | Password de MySQL |

## Cómo validar el flujo completo

[Pasos concretos extraídos de los criterios: qué hacer, qué esperar ver]

## Tests

\`\`\`bash
# Backend
cd server && python -m pytest -v

# Frontend
cd client && npm test

# E2E (requiere docker compose up)
[comando si se configuró playwright u otro runner]
\`\`\`

## Arquitectura

Ver [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

## Supuestos tomados

Ver [ASSUMPTIONS.md](ASSUMPTIONS.md)
```

### 12c — ASSUMPTIONS.md

Documentar cada decisión tomada donde los criterios eran ambiguos o incompletos:

```markdown
# Supuestos

Lista de decisiones tomadas donde los criterios no especificaban el comportamiento exacto.

| # | Área | Supuesto tomado | Alternativa posible |
|---|------|----------------|---------------------|
| 1 | [área] | [qué se asumió] | [qué podría ser distinto] |
```

### 12d — docs/MERGE_REQUEST.md

```markdown
# Merge Request — $FEATURE_NAME

**Branch:** `main`  
**Fecha:** [fecha actual]

## Descripción

[Qué se implementó y por qué]

## Criterios de aceptación cubiertos

[Lista de cada AC con checkbox marcado]

## Archivos generados

| Archivo | Tipo | Descripción |
|---------|------|-------------|
[tabla generada automáticamente con todos los archivos creados]

## Tests

| Suite | Tests | Estado |
|-------|-------|--------|
| Backend unitarios | N | ✅ / ⚠️ |
| Backend integración | N | ✅ / ⚠️ |
| Frontend | N | ✅ / ⚠️ |
| E2E | N flujos | ✅ / ⚠️ |

## Cambios en base de datos

**Migración:** `server/app/infrastructure/database/migrations/versions/001_initial_schema.sql`

> Sin operaciones destructivas.

## Supuestos tomados

Ver ASSUMPTIONS.md

## Notas para el reviewer

[Tests que fallaron con descripción del error, si aplica]
[Cualquier decisión técnica que merezca discusión]
```

---

## Paso 13 — Resumen final

Mostrar al usuario:

```
═══════════════════════════════════════════════════════════
  ENTREGABLES GENERADOS — $REPO_NAME
═══════════════════════════════════════════════════════════

📁 ESTRUCTURA
   client/          React 18 + TypeScript + Vite
   server/          FastAPI + SQLAlchemy + Alembic
   docker-compose.yml

🗄️  BASE DE DATOS
   → migrations/001_initial_schema.sql
   → Tablas: [lista]

🧪 TESTS
   → Backend:  [N] tests — [✅ pasan / ⚠️ N fallan]
   → Frontend: [N] tests — [✅ pasan / ⚠️ N fallan]
   → E2E:      [N] flujos — [✅ pasan / ⚠️ N fallan]

🌐 REPOSITORIO
   → $VISIBILITY: https://github.com/<usuario>/$REPO_NAME

📄 DOCUMENTACIÓN
   → README.md
   → ASSUMPTIONS.md
   → docs/ARCHITECTURE.md
   → docs/MERGE_REQUEST.md

[Si hay fallos:]
⚠️  ATENCIÓN — Los siguientes ítems requieren revisión manual:
   - [lista de tests fallidos con descripción]
   - [flujos E2E fallidos con link a screenshot]

═══════════════════════════════════════════════════════════
Para levantar: cp .env.example .env && docker compose up --build
API Docs:      http://localhost:8000/docs
═══════════════════════════════════════════════════════════
```
