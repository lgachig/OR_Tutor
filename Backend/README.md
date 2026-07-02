# OR Tutor — Backend

Backend en Python (FastAPI) que implementa el flujo:

```
Enunciado (texto) ──▶ Claude clasifica el tipo + extrae variables (tool_use)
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
         Python real cuando el estudiante pregunta "¿y si cambio X?"
```

## 1. Instalación

```bash
cd or_tutor_backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

Edita `.env`. El proyecto está preparado para usar Google Gemini como IA principal, que tiene una API key gratuita para desarrollo. Si no defines la key todavía, el backend cae a un modo local de respaldo para que no se rompa el arranque.

```
AI_PROVIDER=gemini
GEMINI_API_KEY=tu_api_key_gratuita_de_gemini
GEMINI_MODEL=gemini-2.5-flash
DATABASE_URL=postgresql+psycopg2://or_tutor:or_tutor_password@localhost:15432/or_tutor
FRONTEND_ORIGIN=http://localhost:5173
```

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
| POST | `/api/chat` | Envía `{"conversation_id": N, "message": "..."}`. El tutor responde y, si hace falta, RE-CALCULA con los solvers reales (tool_use) antes de contestar. |
| GET | `/api/chat/{conversation_id}/history` | Historial completo de mensajes de una conversación. |
| GET | `/api/history` | Lista de todos los problemas resueltos (para la pantalla "Registro IA" del frontend). |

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
├── main.py                 # App FastAPI + CORS + rutas
├── config.py                # Variables de entorno (.env)
├── schemas.py                # Pydantic request/response
├── db/
│   ├── models.py             # Problem, Conversation, Message (SQLModel)
│   └── session.py            # Conexión SQLite / creación de tablas
├── ai/
│   ├── tools.py               # 6 tools de Claude (una por tipo de ejercicio)
│   ├── classifier.py          # Enunciado -> tipo + variables (tool_choice="any")
│   ├── tutor.py                # Chat socrático con tool_use para recalcular
│   └── client.py               # Wrapper del SDK de Anthropic
├── solvers/
│   ├── lp_solver.py            # Programación Lineal (SciPy/HiGHS, con duales)
│   ├── transport_solver.py     # Transporte (LP con balanceo automático)
│   ├── network_solver.py       # Redes (NetworkX): ruta mínima, MST, flujo máx, asignación
│   ├── ilp_solver.py           # PL Entera (PuLP/CBC, Branch & Bound + gap vs relajación)
│   ├── dynamic_solver.py       # Programación Dinámica (recursión hacia atrás)
│   ├── inventory_solver.py     # Inventarios (EOQ, EOQ+faltantes, EOQ+descuentos, EPQ, ROP)
│   ├── sensitivity.py          # Motor GENÉRICO de sensibilidad (perturbación paramétrica)
│   └── registry.py             # Dispatcher module_type -> solver
└── api/
    ├── routes_problems.py
    ├── routes_chat.py
    └── routes_history.py
```

## 6. Cómo conectar con el frontend (Vite/React)

El frontend ya trae toda la maqueta visual con datos de ejemplo hardcodeados
(`Frontend/src/app/App.tsx`). Para conectarlo:

1. Agrega en el frontend un archivo `src/lib/api.ts` con funciones `solveProblem()`,
   `sendChatMessage()`, `getSensitivity()`, etc., apuntando a
   `http://localhost:8000/api/...`.
2. En `WizardScreen`, reemplaza la simulación del paso 2 ("Análisis de IA") por
   una llamada real a `POST /api/problems/solve`.
3. En cada módulo (`LPModule`, `TransporteModule`, etc.) reemplaza los arrays
   hardcodeados por el `solution` que devuelve el backend para ese `problem_id`.
4. En `AIChatPanel`, reemplaza las respuestas aleatorias (`responses[Math.floor(...)]`)
   por `POST /api/chat` usando el `conversation_id` del problema activo.

## 7. Notas técnicas importantes

- **Sensibilidad de LP**: se usan los precios sombra (duales) reales que devuelve
  HiGHS al resolver — no son estimados.
- **Sensibilidad de los demás módulos**: se usa un motor genérico de perturbación
  paramétrica (`solvers/sensitivity.py`) que vuelve a resolver el problema real
  subiendo/bajando cada parámetro ±10%/±20%. Es válido pedagógicamente y funciona
  igual para todos los tipos de ejercicio sin código adicional por módulo.
- **Modo Gemini**: si `AI_PROVIDER=gemini` y defines `GEMINI_API_KEY`, el backend usa
  Google Gemini para clasificar y conversar; si no, cae automáticamente al modo local.
- **El chat nunca "inventa" números**: cuando `AI_PROVIDER=anthropic`, Claude puede
  volver a invocar los solvers reales con `recalculate_model` / `run_sensitivity_analysis`.
- **Base de datos**: SQLite por defecto (cero configuración). Para producción,
  cambia `DATABASE_URL` en `.env` a una URL de PostgreSQL — el código no cambia
  porque SQLModel/SQLAlchemy son agnósticos al motor.
