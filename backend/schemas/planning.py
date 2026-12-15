"""Room planning and what-if HTTP schemas."""
from pydantic import BaseModel, Field


class RoomRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    length: float = Field(gt=0, le=1000)
    width: float = Field(gt=0, le=1000)
    height: float = Field(gt=0, le=100)
    windows: int = Field(ge=0, le=1000)
    doors: int = Field(ge=0, le=1000)
    coats: int = Field(ge=1, le=20)


class WhatIfRequest(BaseModel):
    room_name: str = Field(min_length=1, max_length=80)
    coats: int = Field(ge=1, le=20)
