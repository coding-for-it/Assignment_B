from fastapi import FastAPI
from pydantic import BaseModel
import requests
import json

from hardware import (
    get_cpu_info,
    get_memory_info,
    get_disk_info,
    get_gpu_info,
    get_all_hardware
)

app = FastAPI(
    title="SpecWise AI",
    description="Local Linux Hardware Q&A Assistant",
    version="2.0"
)

OLLAMA_URL = "http://172.20.128.1:11434/api/generate"
MODEL = "qwen2.5:1.5b"


class Question(BaseModel):
    question: str


@app.get("/")
def home():
    return {
        "message": "Welcome to SpecWise AI",
        "status": "running"
    }


@app.get("/hardware")
def hardware():
    return get_all_hardware()


@app.get("/hardware/cpu")
def cpu():
    return get_cpu_info()


@app.get("/hardware/memory")
def memory():
    return get_memory_info()


@app.get("/hardware/disk")
def disk():
    return get_disk_info()


@app.get("/hardware/gpu")
def gpu():
    return get_gpu_info()


@app.post("/ask")
def ask_question(request: Question):
    question = request.question.strip()

    if not question:
        return {
            "question": question,
            "answer": "Please enter a hardware question.",
            "source": "Input validation"
        }

    hardware_data = get_all_hardware()

    prompt = f"""
You are SpecWise AI, a Linux hardware assistant.

Answer the user's question using ONLY the live hardware information below.

Rules:
- Do not invent hardware specifications.
- If information is missing, clearly say it is unavailable.
- Keep the answer simple and beginner-friendly.
- Answer only hardware-related questions.
- If the question is unrelated to hardware, explain that you support CPU, RAM, GPU, and storage questions.

LIVE HARDWARE DATA:
{json.dumps(hardware_data, indent=2)}

USER QUESTION:
{question}

ANSWER:
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "prompt": prompt,
                "stream": False
            },
            timeout=120
        )

        response.raise_for_status()
        result = response.json()

        answer = result.get(
            "response",
            "The AI could not generate an answer."
        ).strip()

        return {
            "question": question,
            "answer": answer,
            "source": "Live system data + local Qwen AI"
        }

    except requests.exceptions.ConnectionError:
        return {
            "question": question,
            "answer": "Cannot connect to Ollama. Please check whether Ollama is running on Windows.",
            "source": "Connection error"
        }

    except requests.exceptions.Timeout:
        return {
            "question": question,
            "answer": "The AI response timed out. Please try again.",
            "source": "Timeout"
        }

    except requests.exceptions.RequestException as error:
        return {
            "question": question,
            "answer": f"An error occurred while contacting Ollama: {error}",
            "source": "API error"
        }
