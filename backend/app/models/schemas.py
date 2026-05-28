from pydantic import BaseModel, Field
from typing import Optional, List
from enum import Enum


class FitnessGoal(str, Enum):
    WEIGHT_LOSS = "perte_de_poids"
    MUSCLE_GAIN = "prise_de_masse"
    ENDURANCE = "endurance"
    MAINTENANCE = "maintien"


class FitnessLevel(str, Enum):
    BEGINNER = "debutant"
    INTERMEDIATE = "intermediaire"
    ADVANCED = "avance"


class UserProfile(BaseModel):
    name: str
    age: int = Field(ge=16, le=80)
    weight_kg: float = Field(gt=0)
    height_cm: float = Field(gt=0)
    fitness_goal: FitnessGoal
    fitness_level: FitnessLevel
    gym_days_per_week: int = Field(ge=2, le=6)
    available_equipment: List[str]


class PlanRequest(BaseModel):
    profile: UserProfile
    session_id: Optional[str] = None


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    session_id: str
    history: List[ChatMessage] = []


class PlanResponse(BaseModel):
    session_id: str
    workout_plan: str
    weekly_summary: str
    generated_at: str


class ChatResponse(BaseModel):
    response: str
    session_id: str
    sources_used: int = 0


class AuditLog(BaseModel):
    timestamp: str
    session_id: str
    action: str
    details: dict


class HealthResponse(BaseModel):
    status: str
    service: str
    timestamp: str
    ollama_model: str
    chroma_documents: int
