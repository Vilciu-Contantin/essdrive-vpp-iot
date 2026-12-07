from pydantic import BaseModel, Field
from datetime import datetime
from typing import Any

class PlantCreate(BaseModel):
    id: str
    name: str
    location: str = ""
    capacity_kwp: float = Field(ge=0)
    owner: str = ""

class TelemetryIn(BaseModel):
    schema_version: int = 1
    message_id: str | None = None
    tenant_id: str = "demo"
    plant_id: str
    device_id: str
    timestamp: datetime | None = None
    measurements: dict[str, float]

class CommandIn(BaseModel):
    command: str
    parameters: dict[str, Any] = {}
