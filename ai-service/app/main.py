
from fastapi import FastAPI, HTTPException
import requests
from pydantic import BaseModel

from app.agents.supervisor import SupervisorAgent

app = FastAPI(
    title="Multi-Agent AI Service"
)


@app.get("/")
def home():
    return {
        "message": "AI Service Running"
    }


@app.get("/health")
def health():
    return {
        "service": "Python FastAPI",
        "status": "running"
    }


@app.get("/llm/test")
def test_llm():

    response = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": "qwen2.5-coder:1.5b",
            "messages": [
                {
                    "role": "user",
                    "content": "Explain Java in one sentence."
                }
            ],
            "stream": False
        },
        timeout=120
    )

    response.raise_for_status()

    return response.json()["message"]


class TaskRequest(BaseModel):
    task: str


@app.post("/llm/execute")
def execute_task(request: TaskRequest):

    task = request.task.strip()

    if not task:
        raise HTTPException(
            status_code=400,
            detail="Task cannot be empty"
        )

    response = requests.post(
        "http://127.0.0.1:11434/api/chat",
        json={
            "model": "qwen2.5-coder:1.5b",
            "messages": [
                {
                    "role": "user",
                    "content": task
                }
            ],
            "stream": False
        },
        timeout=240
    )

    response.raise_for_status()

    result = response.json()

    return {
        "task": task,
        "role": result["message"]["role"],
        "content": result["message"]["content"]
    }


# Multi-Agent Execution Endpoint

@app.post("/agents/execute")
def execute_multi_agent_task(request: TaskRequest):

    task = request.task.strip()

    if not task:
        raise HTTPException(
            status_code=400,
            detail="Task cannot be empty"
        )

    supervisor = SupervisorAgent()

    result = supervisor.execute_task(task)

    return result
