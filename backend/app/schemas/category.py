from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class CategoryCreate(BaseModel):
    name: str = Field(min_length=1, max_length=60)
    parent_name: Optional[str] = Field(default=None, max_length=60)
    color: Optional[str] = Field(default=None, max_length=7)
    icon: Optional[str] = Field(default=None, max_length=40)


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    parent_name: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None


class CategoryPublic(BaseModel):
    id: int
    name: str
    parent_name: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None
    is_default: int

    class Config:
        from_attributes = True
