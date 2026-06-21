from typing import Optional, List
from pydantic import BaseModel

from .user import RegisterIn, UserCreateSchema, LoginIn, LoginOut, UserSchema, ResponseOut


class PredictResponse(BaseModel):
    task_id: str
    message: str


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str
    progress: int
    message: str
    stage: str


class ChatRequest(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str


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
    implant_nii_file: Optional[str] = None
