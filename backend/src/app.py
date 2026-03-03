from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from models import MessageRequest, MessageResponse


app = FastAPI(title="AI Rapportåterkoppling API")

# CORS: Allows the Next.js frontend (localhost:3000) to talk to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials= True,
    allow_methods=["*"],
    allow_headers=["*"],

)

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