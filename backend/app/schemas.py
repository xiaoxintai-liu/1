"""Pydantic schemas for API request/response models."""
from typing import Optional, List
from pydantic import BaseModel


# --- Segmentation ---

class PredictResponse(BaseModel):
    task_id: str
    message: str


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    progress: int
    message: str
    stage: str


# --- Chat ---

class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str


# --- Implant Planning ---

class ImplantPlanRequest(BaseModel):
    label_file: Optional[str] = None
    task_id: Optional[str] = None
    side: str = "left"
    output_dir: Optional[str] = None


class ImplantData(BaseModel):
    vertical_entry: List[float]
    angled_entry: List[float]
    final_point: List[float]
    implant_direction: List[float]
    mushroom_point: List[float]
    issues: List[str]


class ImplantPlanResponse(BaseModel):
    success: bool
    message: str
    data: Optional[ImplantData] = None
    output_file: Optional[str] = None
