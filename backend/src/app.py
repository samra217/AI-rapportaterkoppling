from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator

app = FastAPI(title="AI Rapportåterkoppling API")

# CORS: Allows the Next.js frontend (localhost:3000) to talk to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials= True,
    allow_methods=["*"],
    allow_headers=["*"],

)

# Models

class MessageRequest(BaseModel):
    text:str
    @field_validator("text")
    @classmethod
    def text_not_empty(cls, value:str) -> str:
        if not value or not value.strip():
            raise ValueError("Text cannot be empty or white space")
        if len(value.strip()) > 5000:
            raise ValueError("Text cannot be longer than 5000 chars")
        return value.strip()
    
class MessageResponse(BaseModel):
    status: str
    message: str


# Routes

@app.get("/")
async def root():
    return {"message": "API running"}


@app.post("/api/message", response_model=MessageResponse)
async def recieve_message(request: MessageRequest) -> MessageResponse:
    """
    Recieves a txt message from the frontend
    Returns a confirmation response.
    """
    return MessageResponse(
        status="received",
        message=f"Message recieved: {request.text}"
    )