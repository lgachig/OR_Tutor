from __future__ import annotations

import json
import re
from typing import Any
from urllib.error import URLError
from urllib.request import Request, urlopen

from app.config import settings


MODULE_KEYWORDS = {
    "inventarios": ["inventario", "eoq", "pedido", "reorden", "faltante", "descuento", "epq", "stock"],
    "redes": ["ruta", "camino", "flujo", "árbol", "arbol", "red", "grafo", "asign", "nodo"],
    "ilp": ["entero", "entera", "binario", "binaria", "sí/no", "si/no", "seleccionar", "proyecto"],
    "dinamica": ["dinámica", "dinamica", "etapa", "etapas", "recurs", "mochila", "programación dinámica"],
    "transporte": ["transporte", "oferta", "demanda", "origen", "destino", "almacén", "almacen", "fábrica", "fabrica"],
}


def _clean_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip()).lower()


def _numbers(statement: str) -> list[float]:
    return [float(value.replace(",", ".")) for value in re.findall(r"\d+(?:[.,]\d+)?", statement)]


def _first_number(patterns: list[str], statement: str, default: float) -> float:
    for pattern in patterns:
        match = re.search(pattern, statement, flags=re.IGNORECASE)
        if match:
            return float(match.group(1).replace(",", "."))
    return default


def _detect_module(statement: str) -> str:
    normalized = _clean_text(statement)
    for module_type, keywords in MODULE_KEYWORDS.items():
        if any(keyword in normalized for keyword in keywords):
            return module_type
    return "lp"


def _build_lp_like_model(statement: str, integer: bool = False) -> dict[str, Any]:
    numbers = _numbers(statement)
    objective = numbers[:2] if len(numbers) >= 2 else [5.0, 4.0]

    coeff_rows = re.findall(
        r"(\d+(?:[.,]\d+)?)\s*h[^.]{0,40}?(\d+(?:[.,]\d+)?)\s*kg",
        statement,
        flags=re.IGNORECASE,
    )
    if len(coeff_rows) >= 2:
        c1 = [float(coeff_rows[0][0].replace(",", ".")), float(coeff_rows[0][1].replace(",", "."))]
        c2 = [float(coeff_rows[1][0].replace(",", ".")), float(coeff_rows[1][1].replace(",", "."))]
    else:
        c1 = [6.0, 4.0]
        c2 = [4.0, 8.0]

    rhs1 = _first_number([
        r"(\d+(?:[.,]\d+)?)\s*horas?\s+de\s+máquina",
        r"(\d+(?:[.,]\d+)?)\s*horas?\s+de\s+maquina",
        r"(\d+(?:[.,]\d+)?)\s*h\s*(?:de)?\s*máquina",
    ], statement, 240.0)
    rhs2 = _first_number([
        r"(\d+(?:[.,]\d+)?)\s*kg\s+de\s+materia\s+prima",
        r"(\d+(?:[.,]\d+)?)\s*kg\s+de\s+materia\s+prima",
    ], statement, 500.0)

    variables = ["x1", "x2"]
    model = {
        "variables": variables,
        "var_labels": {"x1": "Unidad 1", "x2": "Unidad 2"},
        "objective": {
            "sense": "max" if re.search(r"maximi[sz]", statement, flags=re.IGNORECASE) else "min" if re.search(r"minimi[sz]", statement, flags=re.IGNORECASE) else "max",
            "coefficients": {"x1": float(objective[0]), "x2": float(objective[1])},
        },
        "constraints": [
            {"name": "Restricción 1", "coefficients": {"x1": c1[0], "x2": c1[1]}, "relation": "<=", "rhs": rhs1},
            {"name": "Restricción 2", "coefficients": {"x1": c2[0], "x2": c2[1]}, "relation": "<=", "rhs": rhs2},
        ],
    }

    if integer:
        model["var_types"] = {"x1": "integer", "x2": "integer"}

    return model


def _build_transport_model(statement: str) -> dict[str, Any]:
    numbers = _numbers(statement)
    if len(numbers) < 8:
        numbers = numbers + [120.0, 80.0, 90.0, 110.0, 2.0, 3.0, 4.0, 5.0]

    supply = [float(numbers[0]), float(numbers[1])]
    demand = [float(numbers[2]), float(numbers[3])]
    costs = [[float(numbers[4]), float(numbers[5])], [float(numbers[6]), float(numbers[7])]]

    return {
        "origins": ["O1", "O2"],
        "destinations": ["D1", "D2"],
        "supply": supply,
        "demand": demand,
        "costs": costs,
    }


def _build_network_model(statement: str) -> dict[str, Any]:
    normalized = _clean_text(statement)
    numbers = _numbers(statement)

    if "asign" in normalized:
        cost_a = numbers[:4] if len(numbers) >= 4 else [4.0, 6.0, 5.0, 3.0]
        return {
            "subtype": "assignment",
            "nodes": ["W1", "W2", "T1", "T2"],
            "workers": ["W1", "W2"],
            "tasks": ["T1", "T2"],
            "cost_matrix": [[cost_a[0], cost_a[1]], [cost_a[2], cost_a[3]]],
        }

    if "flujo" in normalized:
        return {
            "subtype": "max_flow",
            "nodes": ["A", "B", "C"],
            "arcs": [
                {"from": "A", "to": "B", "capacity": numbers[0] if numbers else 10.0, "weight": 1.0},
                {"from": "B", "to": "C", "capacity": numbers[1] if len(numbers) > 1 else 8.0, "weight": 1.0},
                {"from": "A", "to": "C", "capacity": numbers[2] if len(numbers) > 2 else 5.0, "weight": 1.0},
            ],
            "source": "A",
            "sink": "C",
            "directed": True,
        }

    if "árbol" in normalized or "arbol" in normalized:
        return {
            "subtype": "mst",
            "nodes": ["A", "B", "C"],
            "arcs": [
                {"from": "A", "to": "B", "weight": numbers[0] if numbers else 4.0},
                {"from": "B", "to": "C", "weight": numbers[1] if len(numbers) > 1 else 6.0},
                {"from": "A", "to": "C", "weight": numbers[2] if len(numbers) > 2 else 5.0},
            ],
            "directed": False,
        }

    return {
        "subtype": "shortest_path",
        "nodes": ["A", "B", "C"],
        "arcs": [
            {"from": "A", "to": "B", "weight": numbers[0] if numbers else 4.0, "capacity": 10.0},
            {"from": "B", "to": "C", "weight": numbers[1] if len(numbers) > 1 else 6.0, "capacity": 10.0},
            {"from": "A", "to": "C", "weight": numbers[2] if len(numbers) > 2 else 9.0, "capacity": 10.0},
        ],
        "source": "A",
        "sink": "C",
        "directed": True,
    }


def _build_dynamic_model(statement: str) -> dict[str, Any]:
    numbers = _numbers(statement)
    num_stages = int(numbers[0]) if numbers else 3
    resource_units = int(numbers[1]) if len(numbers) > 1 else 5

    return_table = []
    base = 0.0
    for stage in range(num_stages):
        row = []
        for units in range(resource_units + 1):
            row.append(round(base + stage * 2 + units * (stage + 1), 3))
        return_table.append(row)
        base += 1.0

    return {"sense": "max", "num_stages": num_stages, "resource_units": resource_units, "return_table": return_table}


def _build_inventory_model(statement: str) -> dict[str, Any]:
    normalized = _clean_text(statement)
    numbers = _numbers(statement)
    subtype = "eoq_basic"
    if "falt" in normalized or "backorder" in normalized:
        subtype = "eoq_backorders"
    elif "descuento" in normalized:
        subtype = "eoq_discounts"
    elif "epq" in normalized or "producción" in normalized or "produccion" in normalized:
        subtype = "epq"
    elif "reorden" in normalized or "punto de reorden" in normalized:
        subtype = "reorder_point"

    model = {"subtype": subtype, "D": numbers[0] if numbers else 1200.0, "S": numbers[1] if len(numbers) > 1 else 150.0, "H": numbers[2] if len(numbers) > 2 else 8.0}
    if subtype in {"eoq_backorders"}:
        model["B"] = numbers[3] if len(numbers) > 3 else 10.0
    if subtype == "epq":
        model["p"] = numbers[3] if len(numbers) > 3 else 4000.0
    if subtype == "reorder_point":
        model["L"] = numbers[3] if len(numbers) > 3 else 0.5
    if subtype == "eoq_discounts":
        model["price_breaks"] = [
            {"min_qty": 0, "price": numbers[3] if len(numbers) > 3 else 25.0},
            {"min_qty": 300, "price": numbers[4] if len(numbers) > 4 else 23.0},
        ]
    return model


def _has_required_fields(module_type: str, params: dict[str, Any]) -> bool:
    if not isinstance(params, dict):
        return False

    if module_type in {"lp", "ilp"}:
        required = {"variables", "objective", "constraints"}
        if not required.issubset(params):
            return False
        if module_type == "ilp" and "var_types" not in params:
            return False
        return True

    if module_type == "transporte":
        required = {"origins", "destinations", "supply", "demand", "costs"}
        return required.issubset(params)

    if module_type == "redes":
        return "nodes" in params and "subtype" in params

    if module_type == "dinamica":
        required = {"sense", "num_stages", "resource_units", "return_table"}
        return required.issubset(params)

    if module_type == "inventarios":
        required = {"subtype", "D", "S", "H"}
        return required.issubset(params)

    return False


def _normalize_classification(parsed: dict[str, Any] | None, statement: str) -> dict[str, Any] | None:
    if not parsed:
        return None

    module_type = parsed.get("module_type")
    params = parsed.get("params")
    if module_type not in {"lp", "transporte", "redes", "ilp", "dinamica", "inventarios"}:
        return None
    if not _has_required_fields(module_type, params):
        return None

    parsed.setdefault("assumptions_note", "Clasificación gratuita con Gemini.")
    parsed.setdefault("confidence", 0.7)
    return parsed


def _extract_json(text: str) -> dict[str, Any] | None:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if not match:
            return None
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            return None


def _ollama_chat(system: str, user_prompt: str, model: str) -> str:
    payload = {
        "model": model,
        "stream": False,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user_prompt},
        ],
    }
    request = Request(
        f"{settings.ollama_base_url.rstrip('/')}/api/chat",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))
    return data.get("message", {}).get("content", "")


def _gemini_generate(system: str, user_prompt: str, model: str, api_key: str) -> str:
    payload = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {"temperature": 0.2, "topP": 0.9, "maxOutputTokens": 2000},
    }
    request = Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    candidates = data.get("candidates", [])
    if not candidates:
        return ""
    content = candidates[0].get("content", {})
    parts = content.get("parts", [])
    return "".join(part.get("text", "") for part in parts)


def classify_statement_local(statement: str) -> dict[str, Any]:
    module_type = _detect_module(statement)

    if module_type == "transporte":
        params = _build_transport_model(statement)
    elif module_type == "redes":
        params = _build_network_model(statement)
    elif module_type == "ilp":
        params = _build_lp_like_model(statement, integer=True)
    elif module_type == "dinamica":
        params = _build_dynamic_model(statement)
    elif module_type == "inventarios":
        params = _build_inventory_model(statement)
    else:
        params = _build_lp_like_model(statement, integer=False)

    return {
        "module_type": module_type,
        "params": params,
        "assumptions_note": "Clasificación gratuita local sin API externa. Si quieres más precisión, puedes usar Ollama o Anthropic.",
        "confidence": 0.45,
    }


def classify_statement(statement: str) -> dict[str, Any]:
    provider = settings.ai_provider.lower()

    if provider == "gemini" and settings.gemini_api_key:
        prompt = (
            "Devuelve SOLO un JSON válido con estas claves: module_type, params, assumptions_note, confidence. "
            "module_type debe ser uno de: lp, transporte, redes, ilp, dinamica, inventarios. "
            "params debe ser un objeto listo para el solver. "
            "Si faltan datos, usa supuestos razonables. Enunciado:\n\n"
            f"{statement}"
        )
        try:
            text = _gemini_generate(
                "Eres un clasificador de problemas de investigación operativa.",
                prompt,
                settings.gemini_model,
                settings.gemini_api_key,
            )
            parsed = _normalize_classification(_extract_json(text), statement)
            if parsed:
                return parsed
        except (URLError, TimeoutError, OSError, ValueError):
            pass

    if provider == "ollama":
        prompt = (
            "Devuelve SOLO un JSON válido con estas claves: module_type, params, assumptions_note, confidence. "
            "module_type debe ser uno de: lp, transporte, redes, ilp, dinamica, inventarios. "
            "params debe ser un objeto listo para el solver. "
            "Si faltan datos, usa supuestos razonables. Enunciado:\n\n"
            f"{statement}"
        )
        try:
            text = _ollama_chat("Eres un clasificador de problemas de investigación operativa.", prompt, settings.ollama_model)
            parsed = _normalize_classification(_extract_json(text), statement)
            if parsed:
                return parsed
        except (URLError, TimeoutError, OSError, ValueError):
            pass

    return classify_statement_local(statement)


def tutor_reply(module_type: str, params: dict[str, Any], solution: dict[str, Any], history: list[dict[str, str]], user_message: str) -> dict[str, Any]:
    provider = settings.ai_provider.lower()

    if provider == "gemini" and settings.gemini_api_key:
        system = (
            "Eres un tutor socrático breve de investigación operativa. "
            "Responde en español, sin inventar números nuevos. "
            "Usa el contexto del modelo y la solución para explicar resultados de forma clara."
        )
        prompt = (
            f"Módulo: {module_type}\n"
            f"Parámetros: {json.dumps(params, ensure_ascii=False)}\n"
            f"Solución: {json.dumps(solution, ensure_ascii=False)}\n"
            f"Historial: {json.dumps(history, ensure_ascii=False)}\n"
            f"Mensaje del estudiante: {user_message}\n\n"
            "Da una respuesta breve, útil y socrática."
        )
        try:
            text = _gemini_generate(system, prompt, settings.gemini_model, settings.gemini_api_key)
            if text.strip():
                return {"reply": text.strip(), "tool_calls": []}
        except (URLError, TimeoutError, OSError, ValueError):
            pass

    if provider == "ollama":
        system = (
            "Eres un tutor socrático breve de investigación operativa. "
            "Responde en español, sin inventar números nuevos. "
            "Usa el contexto del modelo y la solución para explicar resultados de forma clara."
        )
        prompt = (
            f"Módulo: {module_type}\n"
            f"Parámetros: {json.dumps(params, ensure_ascii=False)}\n"
            f"Solución: {json.dumps(solution, ensure_ascii=False)}\n"
            f"Historial: {json.dumps(history, ensure_ascii=False)}\n"
            f"Mensaje del estudiante: {user_message}\n\n"
            "Da una respuesta breve, útil y socrática."
        )
        try:
            text = _ollama_chat(system, prompt, settings.ollama_model)
            if text.strip():
                return {"reply": text.strip(), "tool_calls": []}
        except (URLError, TimeoutError, OSError, ValueError):
            pass

    normalized = _clean_text(user_message)
    objective_value = solution.get("objective_value") or solution.get("total_cost") or solution.get("Q_star") or solution.get("reorder_point")
    status = solution.get("status", "optimal")

    if "sensibilidad" in normalized:
        reply = "La sensibilidad sirve para ver qué tan estable es la solución ante cambios pequeños. En este modo gratuito local, puedes usar el endpoint de sensibilidad para recalcular con perturbaciones reales."
    elif "y si" in normalized or "qué pasa si" in normalized or "que pasa si" in normalized:
        reply = "En modo gratuito local no hago el recálculo simbólico automático del cambio puntual. Si quieres, puedo explicarte cómo interpretar el efecto sobre la solución actual y qué variable o restricción deberías revisar."
    elif status != "optimal":
        reply = f"El solver devolvió estado {status}. Conviene revisar los datos de entrada antes de interpretar resultados."
    elif module_type == "lp":
        reply = f"La solución óptima obtenida es {objective_value}. Fíjate en qué restricciones quedan activas y qué variables quedan en cero: ahí está la interpretación económica del modelo."
    elif module_type == "transporte":
        reply = f"El costo mínimo total es {objective_value}. Revisa qué orígenes alimentan a qué destinos y si apareció un nodo ficticio para balancear."
    elif module_type == "redes":
        reply = f"El resultado óptimo es {objective_value}. En redes, la clave está en la ruta, el flujo o el conjunto de aristas seleccionadas."
    elif module_type == "ilp":
        reply = f"La solución entera óptima es {objective_value}. Las variables binarias o enteras te dicen qué decisión sí se toma y cuál no."
    elif module_type == "dinamica":
        reply = f"El valor óptimo es {objective_value}. La política óptima muestra cómo conviene repartir el recurso entre etapas."
    elif module_type == "inventarios":
        reply = f"El valor óptimo es {objective_value}. En inventarios, lo importante es comparar el costo total con el tamaño de lote o el punto de reorden."
    else:
        reply = "Ya tengo la solución calculada; si me dices qué parte te confunde, la interpretamos paso a paso."

    return {"reply": reply, "tool_calls": []}