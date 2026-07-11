# OR Tutor — Backend

Backend en Python (FastAPI) que implementa el flujo:

```
Enunciado (texto) ──▶ Groq clasifica el tipo + extrae variables (function calling forzado)
                              │
                              ▼
              Se envían las variables al solver de Python correcto
              (PuLP / SciPy / NetworkX / fórmulas EOQ)
                              │
                              ▼
                Resultado + Análisis de sensibilidad (real, recalculado)
                              │
                              ▼
         Chat socrático con historial en DB — puede RE-CALCULAR con
         Python real cuando el estudiante pregunta "¿y si cambio X?",
         apoyado en contexto extra recuperado por RAG (ChromaDB)
```

## 0. Proveedores de IA (importante)

Este proyecto cambió de proveedor de IA para todo el flujo de texto (clasificación,
extracción de variables, chat socrático, análisis pedagógico): **antes usaba Gemini,
ahora usa Groq** (API compatible con OpenAI, modelos tipo Llama).

Gemini **no desapareció del todo**: se sigue usando, pero únicamente para generar
los *embeddings* del sistema RAG (`app/ai/rag_builder.py` y `app/ai/rag_retriever.py`,
con ChromaDB como base vectorial), a través del modelo `gemini-embedding-2`.

En resumen:

| Uso | Proveedor | Variable clave |
|---|---|---|
| Clasificar enunciado, extraer variables, chat, análisis | **Groq** | `GROQ_API_KEY` |
| Embeddings para el RAG (contexto extra del tutor) | **Gemini** | `GEMINI_API_KEY` / `GEMINI_API_KEYS` |

## 1. Instalación

```bash
cd Backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edita `.env`:

```
# Proveedor principal (clasificación, function calling, chat, análisis)
GROQ_API_KEY=tu_api_key_de_groq       # la consigues gratis en https://console.groq.com
GROQ_MODEL=llama3-70b-8192

# Solo para embeddings del RAG (opcional, mejora el contexto del tutor)
GEMINI_API_KEY=
GEMINI_API_KEYS=

DATABASE_URL=postgresql+psycopg2://or_tutor:or_tutor_password@localhost:15432/or_tutor
FRONTEND_ORIGIN=http://localhost:5173
```

Sin `GROQ_API_KEY` configurada, la API responde con error explicando cómo
configurarla — no hay modo de "datos de prueba" ni heurísticas locales de relleno:
todos los parámetros numéricos que llegan al solver salen de la lectura real que
el modelo hace del enunciado.

Sin `GEMINI_API_KEY`/`GEMINI_API_KEYS`, el backend sigue funcionando con normalidad;
simplemente el tutor no tendrá contexto adicional recuperado por RAG.

Si vas a usar Postgres (recomendado, viene con `docker-compose.yml` en la raíz):

```bash
cd ..
docker compose up -d
```

Si no defines `DATABASE_URL`, el proyecto cae automáticamente en SQLite
(`sqlite:///./or_tutor.db`), sin configuración adicional.

## 2. Arrancar el servidor

```bash
uvicorn app.main:app --reload --port 8000
```

Docs interactivas (Swagger) en: http://localhost:8000/docs

## 3. Endpoints principales

| Método | Ruta | Qué hace |
|---|---|---|
| POST | `/api/problems/solve` | Recibe `{"statement": "..."}`, clasifica con IA, resuelve con Python, guarda en DB y crea una conversación. Devuelve `problem_id`, `module_type`, `params`, `solution`, `conversation_id`. |
| POST | `/api/problems/{id}/sensitivity` | Corre el análisis de sensibilidad (perturbación paramétrica real) sobre un problema ya resuelto. |
| GET | `/api/problems/{id}` | Devuelve el problema completo (enunciado, parámetros, solución, sensibilidad si ya se corrió). |
| POST | `/api/chat` | Envía `{"conversation_id": N, "message": "..."}`. El tutor responde (con contexto RAG si hay Gemini configurado) y, si hace falta, RE-CALCULA con los solvers reales (function calling) antes de contestar. |
| GET | `/api/chat/{conversation_id}/history` | Historial completo de mensajes de una conversación. |
| GET | `/api/history` | Lista de todos los problemas resueltos (para la pantalla "Registro IA" del frontend). |
| GET | `/api/health` | Health check simple. |

## 4. Ejemplo de uso rápido (curl)

```bash
curl -X POST http://localhost:8000/api/problems/solve \
  -H "Content-Type: application/json" \
  -d '{"statement": "Una fábrica produce dos productos A y B. El producto A genera $5 de ganancia por unidad y el B genera $4. Se dispone de 240 horas de máquina y 500 kg de materia prima. Cada unidad de A requiere 6h máquina y 4kg MP; cada unidad de B requiere 4h máquina y 8kg MP. Maximizar la ganancia total."}'
```

Con el `conversation_id` que te devuelva, puedes seguir la conversación:

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"conversation_id": 1, "message": "¿Y si la ganancia de A subiera a $8 por unidad?"}'
```

## 5. Estructura del proyecto

```
app/
├── main.py                    # App FastAPI + CORS + rutas + manejo de errores
├── config.py                  # Variables de entorno (.env): Groq + Gemini + DB
├── schemas.py                 # Pydantic request/response
├── db/
│   ├── models.py               # Problem, Conversation, Message (SQLModel)
│   └── session.py               # Conexión SQLite/Postgres + creación de tablas
├── ai/
│   ├── tools.py                 # 6 tools (una por tipo de ejercicio), en JSON Schema genérico
│   ├── gemini_schema.py         # Traduce ese JSON Schema al dialecto de function calling
│   ├── classifier.py            # Enunciado -> tipo + variables (function calling forzado)
│   ├── tutor.py                  # Chat socrático con function calling + contexto RAG
│   ├── analysis.py               # Redacta el análisis pedagógico a partir de la solución+sensibilidad reales
│   ├── client.py                  # Wrapper REST: Groq (chat/completions) + Gemini (embeddings)
│   ├── key_manager.py             # Rotación automática entre varias GEMINI_API_KEYS (para embeddings)
│   ├── rag_builder.py              # Indexa PDFs/TXT de la carpeta RAG/ en ChromaDB (usa embeddings de Gemini)
│   └── rag_retriever.py            # Recupera contexto relevante de ChromaDB para el tutor
├── solvers/
│   ├── lp_solver.py             # Programación Lineal (SciPy/HiGHS, con duales)
│   ├── transport_solver.py      # Transporte (LP con balanceo automático)
│   ├── network_solver.py        # Redes (NetworkX): ruta mínima, MST, flujo máx, asignación
│   ├── ilp_solver.py            # PL Entera (PuLP/CBC, Branch & Bound + gap vs relajación)
│   ├── dynamic_solver.py        # Programación Dinámica (recursión hacia atrás)
│   ├── inventory_solver.py      # Inventarios (EOQ, EOQ+faltantes, EOQ+descuentos, EPQ, ROP)
│   ├── sensitivity.py           # Motor GENÉRICO de sensibilidad (perturbación paramétrica)
│   └── registry.py              # Dispatcher module_type -> solver
└── api/
    ├── routes_problems.py
    ├── routes_chat.py
    └── routes_history.py
```

## 6. Estado de la integración con el frontend (Vite/React)

El frontend (`Frontend/src/app/App.tsx` + `Frontend/src/lib/api.ts`) ya está
conectado a estas rutas reales (`solveProblem`, `sendChatMessage`, `getHistory`,
`runSensitivity`, `getChatHistory`) — no quedan respuestas simuladas en el
flujo principal. Detalles de la integración y de las mejoras del método
seleccionado, VAM/MODI, Branch & Bound, Dijkstra/Kruskal/Ford-Fulkerson/Húngaro
y el desarrollo completo de fórmulas de inventarios están documentados en
`MEJORAS.md` en la raíz del proyecto.

## 7. Notas técnicas importantes

- **Migración de proveedor de IA**: el flujo de texto (clasificación, extracción
  de variables, chat, análisis) corre sobre **Groq**, no Gemini. `Gemini` quedó
  reservado exclusivamente para embeddings del RAG.
- **Sensibilidad de LP**: se usan los precios sombra (duales) reales que devuelve
  HiGHS al resolver — no son estimados.
- **Sensibilidad de los demás módulos**: se usa un motor genérico de perturbación
  paramétrica (`solvers/sensitivity.py`) que vuelve a resolver el problema real
  subiendo/bajando cada parámetro ±10%/±20%.
- **Extracción estructurada real**: `classifier.py` fuerza al modelo a llamar una
  de las 6 tools declaradas en `tools.py` (function calling en modo forzado),
  así el JSON que llega al solver siempre cumple el schema esperado — nunca se
  parsea texto libre.
- **El chat nunca "inventa" números**: cuando el estudiante pregunta "¿y si cambio
  X?", el modelo vuelve a invocar los solvers reales con `recalculate_model` /
  `run_sensitivity_analysis` (function calling) en vez de estimar de memoria.
- **RAG opcional**: si configuras `GEMINI_API_KEY`/`GEMINI_API_KEYS`, `tutor.py`
  enriquece sus respuestas con fragmentos relevantes recuperados de ChromaDB
  (`chroma_db/`, generado a partir de material en `RAG/` vía `rag_builder.py`).
  Si no configuras Gemini, esta parte simplemente queda vacía y el resto de la
  app funciona igual.
- **Base de datos**: SQLite por defecto (cero configuración). Para producción,
  usa `docker-compose.yml` (Postgres) y define `DATABASE_URL` en `.env` — el
  código no cambia porque SQLModel/SQLAlchemy son agnósticos al motor.