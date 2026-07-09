from typing import Any, Optional
from pydantic import BaseModel


class SolveRequest(BaseModel):
    statement: str


class SolveResponse(BaseModel):
    problem_id: int
    module_type: str
    confidence: Optional[float] = None
    assumptions_note: Optional[str] = None
    params: dict[str, Any]
    solution: dict[str, Any]
    sensitivity: Optional[dict[str, Any]] = None
    ai_analysis: Optional[str] = None
    conversation_id: int


class SensitivityResponse(BaseModel):
    problem_id: int
    sensitivity: dict[str, Any]
    ai_analysis: Optional[str] = None


class ChatRequest(BaseModel):
    conversation_id: int
    message: str


class GeneralChatRequest(BaseModel):
    message: str
    history: list[dict[str, str]] = []



class ChatResponse(BaseModel):
    reply: str
    tool_calls: list[dict[str, Any]] = []


class ConversationHistoryItem(BaseModel):
    role: str
    content: str


class ProblemSummary(BaseModel):
    id: int
    statement: str
    module_type: Optional[str]
    created_at: str
