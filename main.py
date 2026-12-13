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
    version="2.2"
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
    question_lower = question.lower()

    if not question:
        return {
            "question": question,
            "answer": "Please enter a hardware question.",
            "source": "Input validation"
        }

    hardware_data = get_all_hardware()

    # Direct CPU answer using live system data
    if "cpu" in question_lower or "processor" in question_lower:
        cpu_data = hardware_data.get("cpu", {})

        processor = cpu_data.get("processor")
        cores = cpu_data.get("cores")
        architecture = cpu_data.get("architecture")

        if processor:
            answer = (
                f"Your computer has an {processor} processor "
                f"with {cores} cores. "
                f"Its architecture is {architecture}. "
                "In simple words, the CPU is the brain of your computer "
                "that processes instructions and runs programs."
            )
        else:
            answer = "CPU information is not available in the hardware data collected."

        return {
            "question": question,
            "answer": answer,
            "source": "Live system data"
        }

    # Direct GPU answer using live system data
    if "gpu" in question_lower or "graphics" in question_lower:
        gpu_data = hardware_data.get("gpu", {}).get("gpu", [])

        if gpu_data:
            answer = (
                f"The graphics device detected by your Linux environment is: "
                f"{gpu_data[0]}. "
                "This does not confirm your physical GPU model."
            )
        else:
            answer = "GPU information is not available in the hardware data collected."

        return {
            "question": question,
            "answer": answer,
            "source": "Live system data"
        }

    # Direct disk answer using live system data
    if "disk" in question_lower or "storage" in question_lower:
        disks = hardware_data.get("disk", {}).get("blockdevices", [])

        if disks:
            disk_list = ", ".join(
                f"{disk.get('name')}: {disk.get('size')}"
                for disk in disks
            )
            answer = (
                f"Your Linux environment detected these disks: {disk_list}. "
                "These values show disk sizes, not available free space."
            )
        else:
            answer = "Disk information is not available in the hardware data collected."

        return {
            "question": question,
            "answer": answer,
            "source": "Live system data"
        }

    # Direct RAM answer using live system data
    if "ram" in question_lower or "memory" in question_lower:
        ram_data = hardware_data.get("memory", {})

        total = ram_data.get("total_ram_gb")
        available = ram_data.get("available_ram_gb")
        used = ram_data.get("used_ram_percent")

        if total is not None:
            answer = (
                f"Your system has {total} GB of total RAM, "
                f"with {available} GB available. "
                f"RAM usage is {used}%. "
                "RAM temporarily stores data used by running programs."
            )
        else:
            answer = "RAM information is not available in the hardware data collected."

        return {
            "question": question,
            "answer": answer,
            "source": "Live system data"
        }

    prompt = f"""
You are SpecWise AI, a reliable Linux hardware assistant.

RULES:
1. Use only facts explicitly present in the LIVE HARDWARE DATA.
2. Never guess or invent hardware specifications.
3. Do not infer CPU generation, performance, age, or quality.
4. Do not assume a detected GPU is the physical computer's GPU.
5. Clearly distinguish total RAM from available RAM.
6. Do not confuse disk size with free disk space.
7. If a requested detail is absent, say:
   "This information is not available in the hardware data collected."
8. Explain technical terms in simple beginner-friendly words.
9. Keep answers concise and relevant.
10. Answer only questions related to CPU, RAM, GPU, or storage.
11. Do not invent measurements, units, or facts.

LIVE HARDWARE DATA:
{json.dumps(hardware_data, indent=2)}

USER QUESTION:
{question}

Give a factual answer based strictly on the data above.
"""

    try:
        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "prompt": prompt,
                "stream": False,
                "options": {
                    "temperature": 0,
                    "num_predict": 180
                }
            },
            timeout=120
        )

        response.raise_for_status()
        result = response.json()

        answer = result.get("response", "").strip()

        if not answer:
            answer = "The AI did not generate an answer. Please try again."

        return {
            "question": question,
            "answer": answer,
            "source": "Live system data + local Qwen AI"
        }

    except requests.exceptions.ConnectionError:
        return {
            "question": question,
            "answer": "Cannot connect to Ollama. Please ensure Ollama is running on Windows.",
            "source": "Connection error"
        }

    except requests.exceptions.Timeout:
        return {
            "question": question,
            "answer": "The AI response timed out. Please try again.",
            "source": "Timeout"
        }

    except requests.exceptions.RequestException:
        return {
            "question": question,
            "answer": "An error occurred while contacting the local AI model.",
            "source": "API error"
        }
