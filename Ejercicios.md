# Ejercicios de prueba — OR Tutor (uno por módulo)

Cada ejercicio trae el **enunciado en texto plano** (tal como lo espera
`POST /api/problems/solve` en `{"statement": "..."}`) y el **resultado
esperado**, calculado de forma independiente (con `scipy`/`networkx`/fuerza
bruta), para que puedas comparar contra lo que devuelva el backend.

---

## 1. Programación Lineal (LP)

### Enunciado
> Una fábrica produce ventanas y puertas de vidrio. Cada puerta deja una ganancia de $3 y cada ventana deja una ganancia de $5. La producción pasa por 3 plantas: en la Planta 1 se fabrica el marco de las puertas, que tiene capacidad para 4 puertas por semana (no afecta a las ventanas). En la Planta 2 se fabrica el marco de las ventanas, con capacidad para 12 unidades de ventana por semana (usa 2 unidades de capacidad por ventana). En la Planta 3 se ensamblan ambos productos, con 18 horas disponibles por semana: cada puerta usa 3 horas y cada ventana usa 2 horas. ¿Cuántas ventanas y puertas se deben producir por semana para maximizar la ganancia?

*(Es el clásico problema "Wyndor Glass Co.": x = puertas, y = ventanas; x≤4; 2y≤12; 3x+2y≤18; max 3x+5y)*

### Resultado esperado
| Variable | Valor |
|---|---|
| Puertas (x) | 2 |
| Ventanas (y) | 6 |
| **Ganancia total (Z)** | **$36** |

Restricciones activas (holgura 0): Planta 2 (2y=12) y Planta 3 (3x+2y=18).
Planta 1 queda con holgura (x=2 < 4 → sobran 2 unidades de capacidad).

---

## 2. Transporte

### Enunciado
> Una empresa tiene 3 plantas (O1, O2, O3) que abastecen a 3 centros de
> distribución (D1, D2, D3). Las plantas producen 20, 30 y 25 unidades
> respectivamente. Los centros demandan 15, 30 y 30 unidades
> respectivamente. El costo de transporte por unidad (en dólares) es:
>
> |        | D1 | D2 | D3 |
> |--------|----|----|----|
> | **O1** | 4  | 6  | 8  |
> | **O2** | 6  | 4  | 3  |
> | **O3** | 5  | 7  | 4  |
>
> Determina el plan de envíos que minimiza el costo total de transporte.

*(Problema balanceado: oferta total = demanda total = 75 unidades)*

### Resultado esperado
| Origen \ Destino | D1 | D2 | D3 |
|---|---|---|---|
| **O1** | 15 | 5  | 0  |
| **O2** | 0  | 25 | 5  |
| **O3** | 0  | 0  | 25 |

**Costo total mínimo = $305**

---

## 3. Redes (ruta más corta)

### Enunciado
> Una empresa de logística conecta 6 ciudades (A, B, C, D, E, F) con las
> siguientes rutas y sus costos de transporte (en miles de $, no dirigidas):
>
> - A–B: 4
> - A–C: 2
> - B–C: 1
> - B–D: 5
> - C–D: 8
> - C–E: 10
> - D–E: 2
> - D–F: 6
> - E–F: 3
>
> Encuentra la ruta de menor costo desde la ciudad A hasta la ciudad F.

### Resultado esperado
**Ruta óptima:** A → C → B → D → E → F

**Costo total mínimo = 13**

(Desglose: A–C=2, C–B=1, B–D=5, D–E=2, E–F=3 → 2+1+5+2+3 = 13)

> Nota: si tu backend modela este mismo grafo como **Árbol de Expansión
> Mínima (MST)** en vez de ruta más corta, el resultado esperado del MST es:
> aristas {A–C(2), B–C(1), B–D(5), D–E(2), E–F(3)}, con **peso total = 13**
> también (coincidencia numérica de este grafo en particular, no es la regla
> general).

---

## 4. Programación Lineal Entera (ILP)

### Enunciado
> Un estudiante quiere llevar objetos de estudio a un examen en una mochila
> que soporta máximo 14 kg. Tiene 4 objetos posibles, cada uno se lleva
> completo o no se lleva (no se puede llevar una fracción):
>
> | Objeto | Valor (utilidad) | Peso (kg) |
> |---|---|---|
> | X | 8  | 5 |
> | Y | 11 | 7 |
> | Z | 6  | 4 |
> | W | 4  | 3 |
>
> ¿Qué combinación de objetos debe llevar para maximizar el valor total sin
> exceder los 14 kg?

### Resultado esperado
| Objeto | ¿Se lleva? |
|---|---|
| X | No (0) |
| Y | Sí (1) |
| Z | Sí (1) |
| W | Sí (1) |

**Peso usado = 14 kg (capacidad justa, sin holgura)**
**Valor total máximo (Z) = 21**

---

## 5. Programación Dinámica

### Enunciado
> Una empresa tiene 4 unidades de presupuesto (en bloques de $10,000) para repartir entre 3 proyectos, buscando maximizar el retorno total. El retorno esperado según las unidades asignadas es: Proyecto 1: 0 unidades = 0, 1 unidad = 3, 2 unidades = 5, 3 unidades = 6, 4 unidades = 7. Proyecto 2: 0 unidades = 0, 1 unidad = 4, 2 unidades = 6, 3 unidades = 7, 4 unidades = 7. Proyecto 3: 0 unidades = 0, 1 unidad = 2, 2 unidades = 4, 3 unidades = 6, 4 unidades = 8. Determine, usando programación dinámica con 3 etapas (una por proyecto) y el presupuesto como estado, cómo repartir las 4 unidades entre los 3 proyectos para maximizar el retorno total.

### Resultado esperado
**Retorno total óptimo = 11**

Una política óptima válida (puede haber empates con el mismo valor total):

| Etapa | Proyecto | Unidades asignadas |
|---|---|---|
| 1 | Proyecto 1 | 1 |
| 2 | Proyecto 2 | 1 |
| 3 | Proyecto 3 | 2 |

Verificación: retorno(P1,1)=3 + retorno(P2,1)=4 + retorno(P3,2)=4 → 3+4+4 = **11**

> Nota: existe al menos otra asignación con el mismo retorno total 11
> (Proyecto1=2, Proyecto2=1, Proyecto3=1 → 5+4+2=11). Si el backend devuelve
> esa política en vez de la de la tabla, el retorno total (11) sigue siendo
> el criterio correcto para validar la respuesta.

---

## 6. Inventarios (EOQ básico)

### Enunciado
> Una tienda vende 1200 unidades al año de un producto. Cada pedido que
> realiza tiene un costo fijo de $50 (sin importar el tamaño del pedido).
> Mantener una unidad en inventario durante un año cuesta $2. Calcula la
> cantidad económica de pedido (EOQ), el costo total anual asociado
> (ordenar + mantener), el número de pedidos al año y el tiempo entre
> pedidos.

### Resultado esperado
| Métrica | Valor |
|---|---|
| **Q\* (EOQ)** | ≈ 244.95 unidades |
| **Costo total anual (TC)** | ≈ $489.90 |
| **Número de pedidos al año (N)** | ≈ 4.90 pedidos |
| **Tiempo entre pedidos (T)** | ≈ 2.45 meses |

Fórmulas usadas:
- Q\* = √(2·D·S / H) = √(2·1200·50 / 2) = √60000 ≈ 244.95
- TC = (D/Q\*)·S + (Q\*/2)·H
- N = D / Q\*
- T = (Q\*/D)·12

---

## Cómo probarlos rápido (curl)

```bash
curl -X POST http://localhost:8000/api/problems/solve \
  -H "Content-Type: application/json" \
  -d '{"statement": "PEGA_AQUI_EL_ENUNCIADO"}'
```

Compara el campo `solution` (y `objective_value` cuando aplique) de la
respuesta contra la tabla de "Resultado esperado" de cada ejercicio.