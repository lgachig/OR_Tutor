"""
Tools (herramientas) que se le ofrecen a Gemini para CLASIFICAR el
enunciado y EXTRAER los parámetros en un solo paso: el modelo elige cuál
tool llamar (= detecta el tipo de problema) y llena el input_schema
(= extrae las variables), directamente en el formato que espera cada
solver de Python (ver app/solvers/*.py).

Esto reemplaza por completo el "parseo de texto": nunca intentamos leer
el JSON de la respuesta en texto libre. Los schemas de acá están en un
formato genérico (type en minúscula); app/ai/gemini_schema.py los
traduce al dialecto exacto que espera la API de Gemini para function
calling, y con tool_config en modo "ANY" forzamos a que SIEMPRE llame
una de estas 6 tools, así el "args" de la function call cumple este
JSON Schema.
"""

NUM = {"type": "number"}
STR = {"type": "string"}

LP_TOOL = {
    "name": "submit_lp_model",
    "description": "Usar cuando el problema es de Programación Lineal clásica: variables continuas, función objetivo lineal (maximizar o minimizar), restricciones lineales de recursos.",
    "parameters": {
        "type": "object",
        "properties": {
            "variables": {"type": "array", "items": STR, "description": "Nombres cortos de variables, ej. ['x1','x2']"},
            "var_labels": {
                "type": "object",
                "description": "Mapa variable -> descripción legible tomada del enunciado. OBLIGATORIO: debe tener una entrada por cada variable listada en 'variables' (ej. {'x1': 'Marcos de puertas', 'x2': 'Marcos de ventanas'}). Nunca lo dejes vacío.",
                "additionalProperties": STR,
            },
            "objective": {
                "type": "object",
                "properties": {
                    "sense": {"type": "string", "enum": ["max", "min"]},
                    "coefficients": {
                        "type": "object",
                        "description": "Mapa variable -> coeficiente numérico de la función objetivo. OBLIGATORIO: una entrada por cada variable en 'variables', con el número EXACTO del enunciado (ej. {'x1': 3, 'x2': 5}). Nunca lo dejes vacío.",
                        "additionalProperties": NUM,
                    },
                },
                "required": ["sense", "coefficients"],
            },
            "constraints": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": STR,
                        "coefficients": {
                            "type": "object",
                            "description": "Mapa variable -> coeficiente numérico de ESTA restricción. Incluye solo las variables que aparecen en ella, con su número exacto (ej. {'x1': 1} si la restricción es x1 <= 4). Nunca lo dejes vacío.",
                            "additionalProperties": NUM,
                        },
                        "relation": {"type": "string", "enum": ["<=", ">=", "="]},
                        "rhs": NUM,
                    },
                    "required": ["coefficients", "relation", "rhs"],
                },
            },
        },
        "required": ["variables", "objective", "constraints"],
    },
}

TRANSPORT_TOOL = {
    "name": "submit_transport_model",
    "description": "Usar cuando el problema es de Transporte: distribuir bienes desde orígenes (con oferta limitada) hacia destinos (con demanda) minimizando el costo total.",
    "parameters": {
        "type": "object",
        "properties": {
            "origins": {"type": "array", "items": STR},
            "destinations": {"type": "array", "items": STR},
            "supply": {"type": "array", "items": NUM},
            "demand": {"type": "array", "items": NUM},
            "costs": {"type": "array", "items": {"type": "array", "items": NUM}, "description": "Matriz costos[origen][destino]"},
        },
        "required": ["origins", "destinations", "supply", "demand", "costs"],
    },
}

NETWORK_TOOL = {
    "name": "submit_network_model",
    "description": "Usar cuando el problema es de Redes/Grafos: ruta más corta, árbol de expansión mínima, flujo máximo, flujo de costo mínimo, o asignación.",
    "parameters": {
        "type": "object",
        "properties": {
            "subtype": {"type": "string", "enum": ["shortest_path", "mst", "max_flow", "min_cost_flow", "assignment"]},
            "nodes": {"type": "array", "items": STR},
            "arcs": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"from": STR, "to": STR, "weight": NUM, "capacity": NUM},
                    "required": ["from", "to"],
                },
            },
            "source": STR,
            "sink": STR,
            "directed": {"type": "boolean"},
            "cost_matrix": {"type": "array", "items": {"type": "array", "items": NUM}, "description": "Solo para subtype=assignment"},
            "workers": {"type": "array", "items": STR},
            "tasks": {"type": "array", "items": STR},
        },
        "required": ["subtype", "nodes"],
    },
}

ILP_TOOL = {
    "name": "submit_ilp_model",
    "description": "Usar cuando el problema requiere variables ENTERAS o BINARIAS (decisiones sí/no, selección de proyectos, unidades no fraccionables que requieren Branch & Bound).",
    "parameters": {
        "type": "object",
        "properties": {
            "variables": {"type": "array", "items": STR},
            "var_labels": {
                "type": "object",
                "description": "Mapa variable -> descripción legible. OBLIGATORIO: una entrada por cada variable en 'variables'. Nunca lo dejes vacío.",
                "additionalProperties": STR,
            },
            "var_types": {
                "type": "object",
                "description": "variable -> 'integer'|'binary'|'continuous'. OBLIGATORIO: una entrada por cada variable en 'variables'. Nunca lo dejes vacío.",
                "additionalProperties": STR,
            },
            "objective": {
                "type": "object",
                "properties": {
                    "sense": {"type": "string", "enum": ["max", "min"]},
                    "coefficients": {
                        "type": "object",
                        "description": "Mapa variable -> coeficiente numérico de la función objetivo. OBLIGATORIO: una entrada por cada variable, con el número EXACTO del enunciado. Nunca lo dejes vacío.",
                        "additionalProperties": NUM,
                    },
                },
                "required": ["sense", "coefficients"],
            },
            "constraints": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "name": STR,
                        "coefficients": {
                            "type": "object",
                            "description": "Mapa variable -> coeficiente numérico de ESTA restricción. Nunca lo dejes vacío.",
                            "additionalProperties": NUM,
                        },
                        "relation": {"type": "string", "enum": ["<=", ">=", "="]},
                        "rhs": NUM,
                    },
                    "required": ["coefficients", "relation", "rhs"],
                },
            },
        },
        "required": ["variables", "var_types", "objective", "constraints"],
    },
}

DP_TOOL = {
    "name": "submit_dp_model",
    "description": "Usar cuando el problema es secuencial por ETAPAS y se resuelve con Programación Dinámica: asignar un recurso limitado entre varias etapas/actividades maximizando (o minimizando) el retorno total.",
    "parameters": {
        "type": "object",
        "properties": {
            "sense": {"type": "string", "enum": ["max", "min"]},
            "num_stages": {"type": "integer"},
            "resource_units": {"type": "integer"},
            "return_table": {
                "type": "array",
                "items": {"type": "array", "items": NUM},
                "description": "return_table[etapa][unidades_asignadas] = retorno. Debe tener num_stages filas y resource_units+1 columnas (incluyendo 0 unidades).",
            },
        },
        "required": ["sense", "num_stages", "resource_units", "return_table"],
    },
}

INVENTORY_TOOL = {
    "name": "submit_inventory_model",
    "description": "Usar cuando el problema es de gestión de INVENTARIOS: lote económico de pedido (EOQ), con faltantes planeados, con descuentos por cantidad, lote de producción (EPQ), o punto de reorden.",
    "parameters": {
        "type": "object",
        "properties": {
            "subtype": {"type": "string", "enum": ["eoq_basic", "eoq_backorders", "eoq_discounts", "epq", "reorder_point"]},
            "D": {**NUM, "description": "Demanda anual"},
            "S": {**NUM, "description": "Costo de ordenar por pedido"},
            "H": {**NUM, "description": "Costo de mantener 1 unidad por año (o tasa si H_is_rate=true)"},
            "H_is_rate": {"type": "boolean"},
            "C": {**NUM, "description": "Precio unitario"},
            "L": {**NUM, "description": "Tiempo de entrega en meses"},
            "B": {**NUM, "description": "Costo de faltante por unidad-año"},
            "p": {**NUM, "description": "Tasa de producción anual (para EPQ)"},
            "price_breaks": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {"min_qty": NUM, "price": NUM},
                    "required": ["min_qty", "price"],
                },
            },
        },
        "required": ["subtype", "D", "S", "H"],
    },
}

CLASSIFICATION_TOOLS = [LP_TOOL, TRANSPORT_TOOL, NETWORK_TOOL, ILP_TOOL, DP_TOOL, INVENTORY_TOOL]

TOOL_NAME_TO_MODULE = {
    "submit_lp_model": "lp",
    "submit_transport_model": "transporte",
    "submit_network_model": "redes",
    "submit_ilp_model": "ilp",
    "submit_dp_model": "dinamica",
    "submit_inventory_model": "inventarios",
}
