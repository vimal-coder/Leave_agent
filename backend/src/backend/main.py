from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from backend.agent_superviser.supervisor import run_supervisor

app = FastAPI(title="Leave Approval Agent")

# Allow the React dev server to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    thread_id: str | None = None  # same thread_id = same conversation (memory)


class ChatResponse(BaseModel):
    reply: str
    thread_id: str


@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Send a chat message to the supervisor (database, approval and email agents)."""
    thread_id = request.thread_id or str(uuid4())
    try:
        reply = await run_supervisor(request.message, thread_id)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Agent error: {e}")
    return ChatResponse(reply=reply or "Sorry, I could not process that.", thread_id=thread_id)
