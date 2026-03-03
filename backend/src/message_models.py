from pydantic import BaseModel, field_validator
from typing import Optional

class MessageRequest(BaseModel):
    text: str
    feedback_type: Optional[str] = "general"

    @field_validator("text")
    @classmethod
    def text_not_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Text cannot be empty or whitespace only")
        if len(value.strip()) > 10000:
            raise ValueError("Text cannot exceed 10000 characters")
        return value.strip()


class MessageResponse(BaseModel):
    status: str
    message: str