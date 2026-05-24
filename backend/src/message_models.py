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
            raise ValueError("Text cannot exceed 20000 characters")
        return value.strip()
    

class ModelChangeRequest(BaseModel):
    model_name: str
    provider_name: Optional[str] = "gemini"

    @field_validator("model_name")
    @classmethod
    def model_name_not_empty(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Model name cannot be empty or whitespace only")
        return value.strip()


class MessageResponse(BaseModel):
    status: str
    message: str



class Comment(BaseModel):
    id: str
    passage_text: str
    prefix: str
    suffix: str
    title: str
    description: str
    suggested_rewrite: str | None
    section: str

class AnalyzeResponse(BaseModel):
    summary: str
    report_text: str
    comments: list[Comment]