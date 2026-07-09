"""Standard API response helpers."""

from typing import Any, Optional
from pydantic import BaseModel


class SuccessResponse(BaseModel):
    status: str = "success"
    data: Any = None

class ErrorResponse(BaseModel):
    status: str = "error"
    error: str = ""


def success(data: Any = None) -> dict:
    return SuccessResponse(status="success", data=data).model_dump()

def error(msg: str) -> dict:
    return ErrorResponse(status="error", error=msg).model_dump()
