from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from message_models import MessageRequest, MessageResponse
from .llm.__init__ import create_provider


app = FastAPI(title="AI Rapportåterkoppling API")
llm = create_provider(
    provider="ollama",
    model_name = "mistral:7B",
    system_prompts={"general" : "Du är en hjälpsam AI."} #Detta ska bytas ut
)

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


@app.post("/api/feedback")
async def generate_feedback(request : MessageRequest) -> StreamingResponse:
    """
    Tar emot en text från frontend och streamar tillbaka tokens via SSE
    """

    context = [] #Här ska kontext hämtas med hjälp av retrievern.
    return StreamingResponse(
        llm.stream_response(request.text,context, request.feedback_type),
        media_type = "text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    ) 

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