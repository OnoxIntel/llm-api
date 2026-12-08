# Proyecto 1 — LLM Evaluation API

> **Por qué este proyecto:** Vals AI evalúa modelos LLM para empresas. Este proyecto demuestra que entiendes su dominio exacto.
> **Nivel:** Early-career, complejidad media (construible en sesiones cortas con IA)
> **Meta:** Que un ATS/reclutador vea evidencia de cada skill de la vacante en un solo repo.

---

## 1. Skills cubiertas (mapeo vacante → proyecto)

| Skill de la vacante | Dónde se aplica aquí |
|---|---|
| Python | Backend completo |
| FastAPI | API REST principal |
| Django | Módulo `admin/`: panel de administración (usuarios, datasets, runs) con Django + Django Admin |
| React + TypeScript | Dashboard de resultados |
| AWS CDK | IaC: VPC, RDS, ECS/Lambda, ALB |
| IaC | Todo el stack de AWS en código |
| Databases | PostgreSQL (resultados, usuarios, runs) |
| Containerization | Docker + docker-compose local |
| Load balancers | ALB en CDK + Nginx opcional en local |
| Distributed systems | Workers asíncronos de evaluación, colas |
| Git | Historial limpio, branches, PRs |
| GitHub Actions | CI: tests + lint + build + deploy |
| LLM APIs | Integración real con OpenAI/Anthropic API |
| Tokenization | Conteo y control de tokens por request/resultado |
| System design | README con diagrama de arquitectura |
| API | Endpoints documentados (OpenAPI automático de FastAPI) |

> **Nota sobre Django:** la vacante dice "Django/FastAPI" y aquí se usan **las dos**: FastAPI como API de alto rendimiento para runs/evaluación, y **Django + Django Admin** como panel de administración (gestión de usuarios, datasets y runs). En entrevista: *"FastAPI para el plano de datos de baja latencia, Django Admin para el panel interno — es lo que se ve en producción real."*

---

## 2. Descripción del producto

Plataforma para **ejecutar evaluaciones de modelos LLM y comparar resultados**:

1. Un usuario crea un **dataset de prompts** (CSV o JSON).
2. Lanza una **evaluación** contra uno o varios modelos (OpenAI, Anthropic, mock en dev).
3. Los **workers** ejecutan los prompts y guardan respuestas, tokens, latencia y costo.
4. Un **dashboard** muestra comparativas: calidad, latencia, costo por modelo.
5. Todo desplegado en **AWS** con infraestructura como código.

---

## 3. Requisitos funcionales

### F1 — Datasets de prompts
- CRUD de datasets (`/datasets`)
- Importar desde CSV/JSON
- Cada prompt tiene: id, texto, categoría, esperado (opcional)

### F2 — Runs de evaluación
- Crear un run: `{dataset_id, models[], metrics[]}`
- Estados: `queued → running → completed | failed`
- Ejecución **asíncrona** (BackgroundTasks o cola) — no bloquear el HTTP
- Reintentos con backoff ante errores de la API externa

### F3 — Métricas
- Latencia por request (p50, p95)
- Tokens de entrada/salida por modelo
- Costo estimado por modelo
- Exactitud/simple match contra `esperado` cuando existe
- **Mock mode**: sin API key, respuestas simuladas (para que el repo funcione sin secretos)

### F4 — Comparativa
- Endpoint y vista: modelo A vs modelo B, tabla + gráfica
- Exportar resultados a CSV

### F5 — Dashboard (React + TypeScript)
- Lista de runs con estado
- Detalle de run: tabla de resultados, gráficas (Recharts o similar)
- Vista comparativa entre modelos

### F6 — Panel de administración (Django + Django Admin)
- App Django `admin/` en el mismo repo, apuntando a la misma PostgreSQL
- Django Admin personalizado: usuarios, datasets, runs (lectura) con list/filtros
- Login admin y creación de usuarios desde el panel
- Servido en `/admin` (puerto separado o mismo host, según docker-compose)

---

## 4. Requisitos no funcionales

- **Docker:** `docker compose up` levanta API + DB + frontend + **admin Django** en local
- **Tests:** pytest para endpoints y lógica de métricas (mínimo 10 tests)
- **Lint/type:** mypy strict + ruff (¡coherente con tu experiencia en MyPy strict!)
- **CI:** GitHub Actions — en cada push: lint → mypy → tests → build Docker
- **Auth mínima:** API key por usuario o JWT simple
- **Documentación:** README en inglés con diagrama (Mermaid), endpoints, screenshots

---

## 5. Infraestructura (AWS CDK)

Nivel mínimo para impresionar (todo en código, en `infra/`):

```
CDK stacks:
├── NetworkStack     → VPC, subnets
├── DataStack        → RDS PostgreSQL (o Aurora)
├── ComputeStack     → ECS Fargate (API) o Lambda + ALB
└── FrontendStack    → S3 + CloudFront (build de React)
```

- Variables de entorno vía SSM/Secrets Manager (nunca keys en el repo)
- **Obligatorio:** un `README` explica el diagrama y cómo hacer `cdk deploy`

---

## 6. Estructura del repo

```
llm-eval-api/
├── README.md              # inglés, con diagrama Mermaid + screenshots
├── backend/
│   ├── app/
│   │   ├── main.py        # FastAPI
│   │   ├── api/           # routers
│   │   ├── core/          # config, security
│   │   ├── models/        # SQLAlchemy
│   │   ├── schemas/       # Pydantic
│   │   ├── services/      # evaluación, métricas, llm clients
│   │   └── workers/       # ejecución async
│   ├── tests/
│   ├── mypy.ini
│   └── requirements.txt
├── frontend/              # React + TypeScript + Vite
├── admin/                 # Django + Django Admin (panel interno)
│   ├── config/            # settings Django (misma DB que FastAPI)
│   ├── core/              # models compartidos: users, datasets, runs
│   └── manage.py
├── infra/                 # AWS CDK (TypeScript o Python)
├── docker-compose.yml
└── .github/workflows/ci.yml
```

---

## 7. Hitos (para avanzar en sesiones cortas)

| # | Hito | Entregable | Estimado* |
|---|------|-----------|-----------|
| 1 | Esqueleto backend | FastAPI + models + CRUD datasets | 1 sesión |
| 2 | Motor de evaluación | Runs async + mock mode + métricas | 1 sesión |
| 3 | Tests + CI | pytest + GitHub Actions verde | 1 sesión |
| 4 | Frontend | Dashboard React con tabla y 2 gráficas | 1-2 sesiones |
| 5 | Django admin | App `admin/` + Django Admin sobre la misma DB | 1 sesión |
| 6 | Docker completo | `docker compose up` funcional | media sesión |
| 7 | CDK | `cdk deploy` a AWS (cuenta free tier) | 1-2 sesiones |
| 8 | README final | Diagrama, screenshots, setup, demo GIF | media sesión |

*Construyendo conmigo en OpenCode; sin IA, multiplica ×4-5.

---

## 8. Criterios de aceptación (definition of done)

- [ ] `docker compose up` levanta todo desde cero en < 5 min (API + frontend + **admin Django**)
- [ ] `/admin` responde, permite login y listar/crear datasets y usuarios
- [ ] Un run completo con mock mode produce métricas comparables
- [ ] CI verde en GitHub (lint + mypy + tests)
- [ ] `cdk synth` sin errores (deploy real opcional pero ideal)
- [ ] README en inglés con: diagrama, screenshots, endpoints, stack, setup
- [ ] Puedes explicar **cada decisión** en entrevista (¿por qué FastAPI + Django Admin? ¿por qué async? ¿cómo calculas p95?)

---

## 9. Preparación para entrevista (documenta mientras construyes)

Guarda en `docs/adr/` o en el README respuestas a:
1. ¿Por qué FastAPI para la API y Django Admin para el panel? (¿por qué no todo en uno?)
2. ¿Cómo manejas errores de la API externa (retries, backoff, idempotencia)?
3. ¿Cómo calculas p95 y por qué no solo el promedio?
4. ¿Cómo separas costo de tokens de latencia en tus métricas?
5. ¿Qué parte escalaría primero si llegan 10× usuarios y por qué?

---

## 10. Skills del CV que refuerza

Python · FastAPI · **Django/Django Admin** · REST APIs · Docker · SQL/PostgreSQL · CI/CD (GitHub Actions) · MyPy strict · Microservices · Webhooks (callbacks de runs) · Sistemas distribuidos · LLM APIs (nueva, clave para la vacante) · AWS/IaC (nueva, clave para la vacante)
