"""
Administrador de múltiples GEMINI_API_KEY (requerimiento #12).

Objetivo: si el proyecto se configura con varias keys (variable de
entorno `GEMINI_API_KEYS`, separadas por coma), este módulo permite:

  - Rotar automáticamente a la siguiente key cuando la actual agota su
    cuota gratuita (HTTP 429, o los mensajes típicos de Gemini:
    "RESOURCE_EXHAUSTED" / "quota"much).
  - Reintentar la MISMA petición con la nueva key, de forma transparente
    para el resto del backend (classifier.py, analysis.py, tutor.py no
    se enteran de que hubo rotación).
  - Registrar (logging) qué key (por índice, nunca el valor real) se usó
    en cada llamada, para poder auditar el consumo de cuota.
  - Si TODAS las keys fallan, propagar un error claro explicando que no
    quedan keys disponibles, en vez de fallar en silencio o inventar
    datos.

Este módulo es puramente sobre "qué key usar en el próximo intento":
la llamada HTTP real sigue viviendo en app/ai/client.py, que es quien
importa y usa `key_manager.call_with_rotation(...)`.
"""
from __future__ import annotations

import logging
import threading
import time
from typing import Callable, TypeVar

from app.config import settings

logger = logging.getLogger("or_tutor.gemini_keys")

T = TypeVar("T")


class NoApiKeysAvailableError(RuntimeError):
    """No hay ninguna GEMINI_API_KEY configurada."""


class AllKeysExhaustedError(RuntimeError):
    """Todas las keys configuradas agotaron su cuota o fallaron."""


class QuotaExceededError(RuntimeError):
    """Marca que una key específica agotó su cuota (para decidir rotar)."""


def _is_quota_error(exc: Exception) -> bool:
    """Detecta si una excepción representa un límite de cuota/rate-limit
    de Gemini, para saber cuándo vale la pena rotar de key en vez de
    simplemente propagar el error (p.ej. un 400 por payload inválido NO
    debe rotar, porque cambiar de key no lo arregla)."""
    message = str(exc).lower()
    quota_markers = (
        "429",
        "resource_exhausted",
        "quota",
        "rate limit",
        "rate_limit",
        "too many requests",
    )
    return any(marker in message for marker in quota_markers)


class GeminiKeyManager:
    """Mantiene el estado de rotación entre múltiples API keys.

    Es thread-safe (usa un lock) porque FastAPI puede atender varias
    requests concurrentes y todas comparten esta misma instancia.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # índice de la key "preferida" actualmente (se avanza cuando una falla por cuota)
        self._current_index = 0
        # keys marcadas como agotadas, con el timestamp en que se marcaron
        # (se les da una segunda oportunidad pasado un tiempo, por si la
        # cuota se reinicia, p.ej. cuotas diarias/por-minuto)
        self._exhausted_at: dict[int, float] = {}
        self._cooldown_seconds = 60.0

    def _keys(self) -> list[str]:
        return settings.resolved_api_keys()

    def has_keys(self) -> bool:
        return len(self._keys()) > 0

    def _available_indices(self, keys: list[str]) -> list[int]:
        now = time.time()
        available = []
        for i in range(len(keys)):
            marked_at = self._exhausted_at.get(i)
            if marked_at is None or (now - marked_at) > self._cooldown_seconds:
                available.append(i)
        return available

    def mark_exhausted(self, index: int) -> None:
        with self._lock:
            self._exhausted_at[index] = time.time()
            logger.warning("Gemini key #%d marcada como agotada (cuota). Rotando a la siguiente.", index + 1)

    def call_with_rotation(self, fn: Callable[[str], T]) -> T:
        """
        Ejecuta `fn(api_key)` probando keys en orden (empezando por la
        última que funcionó), rotando automáticamente si `fn` lanza una
        excepción que huele a límite de cuota. Si `fn` falla por un
        motivo NO relacionado con cuota, se propaga de inmediato (no
        tiene sentido probar con otra key).
        """
        keys = self._keys()
        if not keys:
            raise NoApiKeysAvailableError(
                "Falta GEMINI_API_KEY (o GEMINI_API_KEYS). Copia Backend/.env.example a "
                "Backend/.env y coloca al menos una API key real de Gemini "
                "(la consigues gratis en https://aistudio.google.com/apikey). Puedes poner "
                "varias separadas por coma en GEMINI_API_KEYS para que la app rote "
                "automáticamente cuando una agote su cuota."
            )

        with self._lock:
            start_index = self._current_index if self._current_index < len(keys) else 0
        order = self._available_indices(keys)
        # aseguramos que empecemos por la key "actual" si sigue disponible, y si no,
        # igual probamos todas las que existan (incluidas las marcadas, por si el
        # cooldown ya expiró en otra request concurrente)
        if start_index in order:
            order = [start_index] + [i for i in order if i != start_index]
        elif not order:
            order = list(range(len(keys)))

        last_error: Exception | None = None
        for index in order:
            try:
                result = fn(keys[index])
                with self._lock:
                    self._current_index = index
                logger.info("Gemini: request atendida con key #%d/%d.", index + 1, len(keys))
                return result
            except Exception as exc:  # noqa: BLE001
                if _is_quota_error(exc):
                    self.mark_exhausted(index)
                    last_error = exc
                    continue
                raise

        raise AllKeysExhaustedError(
            f"Las {len(keys)} GEMINI_API_KEY configuradas agotaron su cuota o fallaron. "
            "Agrega más keys en GEMINI_API_KEYS, espera a que se reinicie la cuota, o "
            "revisa tu plan en https://aistudio.google.com/apikey."
        ) from last_error


key_manager = GeminiKeyManager()


class GroqKeyManager:
    """Rotación automática entre múltiples GROQ_API_KEY, mismo patrón
    que GeminiKeyManager pero para Groq (rate limits de 30 req/min)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._current_index = 0
        self._exhausted_at: dict[int, float] = {}
        self._cooldown_seconds = 60.0

    def _keys(self) -> list[str]:
        return settings.resolved_groq_keys()

    def has_keys(self) -> bool:
        return len(self._keys()) > 0

    def call_with_rotation(self, fn: Callable[[str], T]) -> T:
        keys = self._keys()
        if not keys:
            raise NoApiKeysAvailableError("No hay GROQ_API_KEY configurada.")

        now = time.time()
        available = [
            i for i in range(len(keys))
            if self._exhausted_at.get(i) is None
            or (now - self._exhausted_at[i]) > self._cooldown_seconds
        ]

        with self._lock:
            start = self._current_index if self._current_index < len(keys) else 0
        if start in available:
            order = [start] + [i for i in available if i != start]
        elif available:
            order = available
        else:
            order = list(range(len(keys)))

        last_error: Exception | None = None
        for index in order:
            try:
                result = fn(keys[index])
                with self._lock:
                    self._current_index = index
                logger.info("Groq: request atendida con key #%d/%d.", index + 1, len(keys))
                return result
            except Exception as exc:  # noqa: BLE001
                if _is_quota_error(exc):
                    with self._lock:
                        self._exhausted_at[index] = time.time()
                    logger.warning("Groq key #%d agotada. Rotando.", index + 1)
                    last_error = exc
                    continue
                raise

        raise AllKeysExhaustedError(
            f"Las {len(keys)} GROQ_API_KEY configuradas agotaron su cuota."
        ) from last_error


groq_key_manager = GroqKeyManager()
