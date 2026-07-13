"""
Modelos de base de datos (SQLModel = Pydantic + SQLAlchemy).

Flujo que representan estas tablas:

  Problem  ──1:1──  (guarda el enunciado + tipo detectado + parámetros
                      extraídos + la última solución calculada)
     │
     └──1:N──  Conversation  ──1:N──  Message
                (una conversación de chat asociada al problema,
                 para que el estudiante pueda seguir preguntando
                 "¿y si cambio esto?" con contexto completo)
"""
from datetime import datetime
from typing import Optional
import json

from sqlmodel import SQLModel, Field, Relationship


class Problem(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

    statement: str  # enunciado original en texto libre
    module_type: Optional[str] = None  # "lp" | "transporte" | "redes" | "ilp" | "dinamica" | "inventarios"
    confidence: Optional[float] = None  # confianza de la clasificación (0-1)

    # Guardamos como JSON string (texto) porque el esquema de "parámetros"
    # cambia según el tipo de módulo (LP no tiene lo mismo que Transporte).
    extracted_params_json: str = "{}"
    solution_json: Optional[str] = None
    sensitivity_json: Optional[str] = None
    analysis_text: Optional[str] = None  # análisis narrativo generado por la IA (paso 3 del flujo)
    verification_json: Optional[str] = None  # resultado de la doble verificación Groq+Gemini (paso 1)

    conversations: list["Conversation"] = Relationship(back_populates="problem")

    # --- helpers para no andar haciendo json.loads/dumps en todos lados ---
    def get_params(self) -> dict:
        return json.loads(self.extracted_params_json or "{}")

    def set_params(self, data: dict) -> None:
        self.extracted_params_json = json.dumps(data, ensure_ascii=False)

    def get_solution(self) -> Optional[dict]:
        return json.loads(self.solution_json) if self.solution_json else None

    def set_solution(self, data: dict) -> None:
        self.solution_json = json.dumps(data, ensure_ascii=False)

    def get_sensitivity(self) -> Optional[dict]:
        return json.loads(self.sensitivity_json) if self.sensitivity_json else None

    def set_sensitivity(self, data: dict) -> None:
        self.sensitivity_json = json.dumps(data, ensure_ascii=False)

    def get_analysis(self) -> Optional[str]:
        return self.analysis_text

    def set_analysis(self, text: str) -> None:
        self.analysis_text = text

    def get_verification(self) -> Optional[dict]:
        return json.loads(self.verification_json) if self.verification_json else None

    def set_verification(self, data: dict) -> None:
        self.verification_json = json.dumps(data, ensure_ascii=False)


class Conversation(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    problem_id: Optional[int] = Field(default=None, foreign_key="problem.id")
    title: str = "Nueva conversación"

    problem: Optional[Problem] = Relationship(back_populates="conversations")
    messages: list["Message"] = Relationship(back_populates="conversation")


class Message(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    conversation_id: int = Field(foreign_key="conversation.id")

    role: str  # "user" | "assistant" | "tool"
    content: str

    conversation: Optional[Conversation] = Relationship(back_populates="messages")
