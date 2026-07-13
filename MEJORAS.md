# OR Tutor — Resumen de mejoras implementadas y decisiones técnicas

Este documento resume qué se cambió sobre el proyecto original, por qué, y qué
queda pendiente para quien continúe el trabajo. Todo lo descrito aquí fue
probado con scripts standalone (scipy/networkx están disponibles; PuLP y
FastAPI no estaban instalados en el entorno de edición, así que esas partes se
validaron con `python -m py_compile` y revisión manual cuidadosa, no con
ejecución end-to-end del servidor). El frontend se validó con `tsc --noEmit`
(sin errores de sintaxis) ya que no había `node_modules` disponible para un
build completo sin acceso a red.

## 1. Multi-API-Key de Gemini (requerimiento #12)

- `Backend/app/config.py`: nueva variable `GEMINI_API_KEYS` (CSV), se combina
  con `GEMINI_API_KEY` vía `settings.resolved_api_keys()`.
- `Backend/app/ai/key_manager.py` (nuevo): `GeminiKeyManager.call_with_rotation()`
  prueba la key "actual", y si la llamada falla con un error que huele a cuota
  (429 / "RESOURCE_EXHAUSTED" / "quota" / "rate limit"), marca esa key como
  agotada (con un cooldown de 60s antes de reintentarla) y prueba la
  siguiente, **reintentando la misma petición**. Si todas fallan, lanza
  `AllKeysExhaustedError` con un mensaje claro. Errores que NO son de cuota
  (payload inválido, etc.) se propagan de inmediato sin rotar.
- `Backend/app/ai/client.py`: reescrito para usar `key_manager` en vez de leer
  una sola key de `settings` directamente.
- Decisión: no se usó el SDK oficial de Google (`google-generativeai`) para no
  agregar una dependencia nueva; se mantiene el cliente REST liviano con
  `urllib` que ya traía el proyecto.

## 2. Prompt de clasificación (`classifier.py`)

Ya estaba razonablemente bien (fuerza function calling, prohíbe inventar
números). Se mantiene sin cambios estructurales grandes.

## 3. Prompt de análisis (`analysis.py`) y del tutor (`tutor.py`) — requerimientos #2, #3, #4, #6

Reescritos con reglas explícitas y no negociables:
- Prohibido inventar números — todo debe salir de `solution`/`procedure_used`/
  `sensitivity` (los 3 bloques de datos reales que el backend calculó).
- Prohibido resumir cálculos — se exige la sustitución numérica completa
  (fórmula → números → cada operación → resultado).
- Prohibido omitir iteraciones — debe recorrer TODAS las tablas/nodos/pasos,
  no solo la primera y la última.
- Estructura socrática explícita: qué se hace, por qué, qué significa, por qué
  entra/sale una variable, qué pasaría si cambia un parámetro.
- `generate_analysis()` ahora recibe también `procedure_used` (la traza real
  del método), que se auto-extrae de `solution` si no se pasa explícitamente.
- Se subió `max_output_tokens` (2000→6000 en análisis, 1500→2500 en chat) ya
  que ahora se pide mostrar iteraciones completas, no solo conclusiones.
- El tutor (`tutor.py`) ya forzaba `recalculate_model`/`run_sensitivity_analysis`
  vía function calling; se reforzó el prompt con las mismas reglas y se
  corrigió el `functionResponse` para serializar el resultado como JSON real
  (antes usaba `str(dict)`, que no es JSON válido).

## 4. Simplex real: Gráfico / Simplex / Gran M / Dos Fases (requerimientos #5, #7, #10)

Nuevo módulo `Backend/app/solvers/simplex_trace.py`. Implementa el método
Simplex tabular clásico (con holguras/excedentes/artificiales), la variante de
la Gran M, y la de Dos Fases, registrando **cada iteración completa**: columna
pivote, fila pivote, elemento pivote, tabla antes/después, entra/sale. También
calcula los vértices reales de la región factible para el método Gráfico
(solo con 2 variables).

Este es el arreglo central del bug explícito del requerimiento #10: antes,
cambiar el selector de método en `LPModule` no cambiaba nada en pantalla.
Ahora `solve_lp()` calcula las 5 trazas de una sola vez (`solution.procedures`)
y el frontend simplemente muestra la sección correspondiente al método
seleccionado (componente nuevo `MethodProcedureCard` en `App.tsx`).

**Validación:** se probó contra scipy/HiGHS con más de 30 combinaciones de
restricciones `<=`, `>=`, `=`, y el valor óptimo de las 4 trazas coincide
exactamente con el de HiGHS en todos los casos. Si un modelo no aplica a un
método (p.ej. Gráfico con más de 2 variables, o Simplex puro con restricciones
`>=`/`=`), se devuelve `available: false` con una razón explicada — nunca una
tabla inventada.

## 5. Branch & Bound real para ILP (requerimiento #7)

Nuevo módulo `Backend/app/solvers/branch_and_bound_trace.py`. PuLP/CBC no
expone su árbol interno fácilmente, así que se implementó un B&B propio que
resuelve cada nodo con el mismo solver LP real (scipy/HiGHS), y registra: qué
variable fraccionaria se ramifica, los dos hijos generados, y por qué se poda
cada nodo (infactible / por cota / entero factible). El resultado final se
valida contra el óptimo real de CBC (`matches_cbc`).

**Validación:** probado contra fuerza bruta en un ejemplo pequeño — coincide
exactamente (Z=19, x1=3, x2=1).

## 6. Transporte: Vogel (VAM) + MODI reales (requerimientos #7, #10)

Nuevo módulo `Backend/app/solvers/transport_trace.py`. Implementa VAM completo
(penalizaciones fila/columna en cada paso) para la solución inicial, y MODI
completo (multiplicadores u/v, costos de oportunidad, detección del ciclo
cerrado vía el árbol de celdas básicas, ajuste de la asignación) para la
optimización — incluyendo manejo de degeneración (celdas básicas con
asignación 0 cuando faltan para completar m+n-1).

**Validación:** stress test con 30 problemas de transporte aleatorios
(tamaños 2×2 a 4×4, costos y oferta/demanda aleatorios): el costo final de
MODI coincidió exactamente con el óptimo LP/HiGHS en los 30 casos.

## 7. Redes: Dijkstra / Kruskal / Ford-Fulkerson / Húngaro reales (requerimientos #7, #10)

Nuevo módulo `Backend/app/solvers/network_trace.py`. Antes, la "Traza del
algoritmo" del módulo de Redes en el frontend mostraba una tabla **hardcodeada**
de ejemplo sin importar el problema real. Ahora:
- Ruta más corta → Dijkstra manual (qué nodo se fija, cómo se relajan vecinos).
- Árbol de expansión mínima → Kruskal manual (acepta/rechaza cada arista y por qué).
- Flujo máximo → Ford-Fulkerson/Edmonds-Karp (BFS), cada camino de aumento y
  su cuello de botella.
- Asignación → método Húngaro (reducción de filas y columnas).

**Validación:** probado contra NetworkX/scipy en varios grafos; los 4 subtipos
coinciden exactamente (`matches_networkx: true`).

## 8. Inventarios: desarrollo explícito de fórmulas (requerimiento #4)

`Backend/app/solvers/inventory_solver.py`: cada subtipo (EOQ básico, con
faltantes, EPQ, descuentos, punto de reorden) ahora devuelve
`calculation_steps`: una lista de `{label, formula, substitution, result}` con
la sustitución numérica completa, en vez de solo el resultado final.

## 9. Sensibilidad enriquecida (requerimiento #6)

`Backend/app/solvers/sensitivity.py` reescrito. Antes solo comparaba el valor
del objetivo. Ahora, para cada punto perturbado (±10%/±20%), compara la
solución **completa**: qué variables cambiaron de valor, cuáles entraron/
salieron de la base (comparando qué variables pasaron de 0 a positivas o
viceversa), si cambió la factibilidad (óptimo ↔ infactible), y qué
restricciones cambiaron de estado (activa ↔ inactiva). Los parámetros se
ordenan por criticidad (si cambian la base o la factibilidad van primero).

**Validación:** probado con el ejemplo del README — detecta correctamente
cuándo `x2` sale de la base al perturbar un coeficiente.

## 10. Frontend — bugs corregidos y datos reales

- **`MethodProcedureCard`** (nuevo, en `App.tsx`): corrige el bug central del
  requerimiento #10 en LP — ahora cambiar entre Gráfico/Simplex/Gran M/Dos
  Fases/Software sí cambia el procedimiento, las tablas y las iteraciones
  mostradas, usando `solution.procedures[method]`.
- **Transporte**: los selectores de método inicial (Vogel) y de optimización
  (MODI) ahora muestran la traza real paso a paso. Los otros dos métodos que
  el backend aún no calcula (Esquina Noroeste, Costo Mínimo, Stepping Stone)
  muestran un aviso honesto en vez de datos falsos.
- **Redes**: se eliminó la tabla hardcodeada de Dijkstra y se reemplazó con la
  traza real por subtipo (Dijkstra/Kruskal/Ford-Fulkerson/Húngaro).
- **ILP**: se eliminó el texto "el backend no expone el árbol completo" y se
  reemplazó con el árbol de Branch & Bound real, nodo por nodo.
- **Inventarios**: nueva tarjeta "Desarrollo completo de las fórmulas" que
  muestra `calculation_steps` tal como los devuelve el backend.
- **`SensitivityCard`**: ahora muestra qué variables entran/salen de la base,
  si cambia la factibilidad, y qué restricciones cambian de estado — no solo
  el nuevo valor del objetivo.
- **Tipos de `src/lib/api.ts`**: se agregaron los campos nuevos (`procedures`,
  `procedure`, `branch_and_bound`, `calculation_steps`, y la comparación
  completa en `SensitivityPoint`/`SensitivityParameter`).

## 11. Qué NO se alcanzó a rehacer por completo (transparencia)

- **`ChatScreen`** (el chat general "Auto-detectar" sin un problema activo
  todavía asociado) sigue usando respuestas de ejemplo aleatorias
  (`aiReplies[Math.floor(Math.random() * ...)]`). No está conectado a
  `POST /api/chat` porque ese endpoint requiere un `conversation_id` ligado a
  un problema ya resuelto; conectar un chat verdaderamente libre requeriría
  una ruta de backend nueva (fuera de las 6 rutas listadas en el
  requerimiento #8). Se deja documentado como próximo paso.
- **Transporte**: "Esquina Noroeste", "Costo Mínimo" y "Stepping Stone" no
  tienen traza real propia (el backend sólo implementó Vogel/MODI, que son los
  métodos que ya usaba el frontend por defecto). La UI lo indica honestamente
  en vez de simular datos.
- El entorno de edición no tenía `pulp`, `fastapi`, `sqlmodel` ni
  `node_modules` instalados (sin acceso a red), así que no se pudo levantar el
  servidor completo ni correr `npm run build` end-to-end. Se recomienda, antes
  de desplegar:
  ```bash
  cd Backend && pip install -r requirements.txt && uvicorn app.main:app --reload
  cd Frontend && npm install && npm run dev
  ```
  y verificar manualmente los 6 endpoints con un par de problemas de ejemplo
  de cada módulo.

## 12. Archivos nuevos

```
Backend/app/ai/key_manager.py
Backend/app/solvers/simplex_trace.py
Backend/app/solvers/branch_and_bound_trace.py
Backend/app/solvers/transport_trace.py
Backend/app/solvers/network_trace.py
MEJORAS.md   (este archivo)
```

## 13. Archivos modificados

```
Backend/app/config.py
Backend/app/ai/client.py
Backend/app/ai/analysis.py
Backend/app/ai/tutor.py
Backend/app/solvers/lp_solver.py
Backend/app/solvers/ilp_solver.py
Backend/app/solvers/transport_solver.py
Backend/app/solvers/network_solver.py
Backend/app/solvers/inventory_solver.py
Backend/app/solvers/sensitivity.py
Backend/.env.example
Backend/README.md
Frontend/src/lib/api.ts
Frontend/src/app/App.tsx
```


cd Backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # y pon ahí tu GEMINI_API_KEY
uvicorn app.main:app --reload --port 8000

cd Frontend
npm install
cp .env.example .env            # verifica que apunte a http://localhost:8000
npm run dev