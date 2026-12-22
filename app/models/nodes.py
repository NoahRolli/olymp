"""Datenmodell für die Werte, die ein Node-Agent schickt."""
from pydantic import BaseModel, Field

Percent = Field(ge=0, le=100)


class Usage(BaseModel):
    total_bytes: int = Field(gt=0)
    used_bytes: int = Field(ge=0)


class Container(BaseModel):
    name: str = Field(max_length=128)
    state: str = Field(max_length=32)
    status: str = Field(max_length=128)
    cpu_percent: float | None = Field(default=None, ge=0, le=100)


class Process(BaseModel):
    name: str = Field(max_length=64)
    cpu_percent: float = Percent


class NodeMetrics(BaseModel):
    cpu_percent: float = Percent
    cpu_count: int = Field(ge=1, le=1024)
    gpu_percent: int | None = Field(default=None, ge=0, le=100)
    temperature_c: float | None = Field(default=None, ge=-50, le=200)
    memory: Usage
    disk: Usage
    uptime_seconds: int = Field(ge=0)
    # None heisst: Docker war auf dem Node nicht lesbar
    containers: list[Container] | None = Field(default=None, max_length=200)
    processes: list[Process] = Field(default_factory=list, max_length=20)
