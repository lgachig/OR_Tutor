# OR Tutor — Frontend

Aplicación web (Vite + React + TypeScript) del proyecto **OR Tutor**: interfaz
para plantear enunciados de Investigación Operativa, ver su solución paso a
paso (Programación Lineal, Transporte, Redes, PL Entera, Programación Dinámica,
Inventarios) y conversar con un tutor socrático que puede recalcular resultados
en tiempo real.

Diseño original en Figma: https://www.figma.com/design/xabzgTU9X2P3JmsV9F9vC2/OR-Tutor-Web-Application

## 1. Requisitos

- Node.js 18+
- El backend (`../Backend`) corriendo — ver `Backend/README.md`. Sin backend
  levantado, la app no puede resolver problemas ni chatear (no hay datos de
  prueba simulados).

## 2. Instalación

```bash
cd Frontend
npm i
cp .env.example .env
```

Edita `.env`:

```
VITE_API_BASE_URL=http://localhost:8000
```

Esta es la única variable de entorno del frontend: apunta a la URL base del
backend FastAPI (`app/main.py`). Si cambias el puerto o el host donde corre el
backend, actualiza este valor.

## 3. Arrancar el servidor de desarrollo

```bash
npm run dev
```

Por defecto Vite sirve en http://localhost:5173. Ese es también el valor que
el backend espera en `FRONTEND_ORIGIN` (su propio `.env`) para permitir CORS.

## 4. Conexión con el backend

Toda la comunicación con la API vive en `src/lib/api.ts`, que lee
`VITE_API_BASE_URL` y expone funciones ya conectadas a las rutas reales del
backend:

- `solveProblem` → `POST /api/problems/solve`
- `runSensitivity` → `POST /api/problems/{id}/sensitivity`
- `sendChatMessage` → `POST /api/chat`
- `getChatHistory` → `GET /api/chat/{conversation_id}/history`
- `getHistory` → `GET /api/history`

No quedan respuestas simuladas/mockeadas en el flujo principal (`src/app/App.tsx`):
todo lo que se ve en pantalla viene de una resolución real hecha en el backend
(Groq para clasificar/extraer variables + solvers de Python reales; ver
`Backend/README.md` para el detalle del cambio de proveedor de IA).

## 5. Notas

- Si el backend responde error por falta de `GROQ_API_KEY`, la UI mostrará ese
  error tal cual lo entrega la API — no hay "modo demo" local.
- El chat del tutor puede tardar un poco más cuando el backend tiene el RAG
  (Gemini) configurado, porque recupera contexto adicional antes de responder;
  esto es opcional del lado del backend y no requiere ningún cambio en el
  frontend.