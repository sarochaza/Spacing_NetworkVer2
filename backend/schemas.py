"""Pydantic request models for FastAPI endpoints."""

from pydantic import BaseModel


class ConfigPayload(BaseModel):
    loss_rate: float | None = None
    loop_delay: float | None = None


class TogglePayload(BaseModel):
    spacecraft_id: str
