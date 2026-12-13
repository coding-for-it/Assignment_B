import subprocess
import json
import psutil


def run_command(command):
    allowed_commands = {
        "cpu": ["lscpu"],
        "disk": ["lsblk", "-J", "-o", "NAME,SIZE,TYPE,MODEL,TRAN"],
        "gpu": ["lspci"]
    }

    if command not in allowed_commands:
        return {"error": "Command not allowed"}

    try:
        result = subprocess.run(
            allowed_commands[command],
            capture_output=True,
            text=True,
            timeout=5,
            check=True,
            shell=False
        )

        return result.stdout

    except FileNotFoundError:
        return {"error": f"{command} tool is not installed"}

    except subprocess.TimeoutExpired:
        return {"error": "Command timed out"}

    except subprocess.CalledProcessError:
        return {"error": "Command execution failed"}


def get_cpu_info():
    output = run_command("cpu")

    if isinstance(output, dict):
        return output

    cpu_info = {}

    for line in output.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            cpu_info[key.strip()] = value.strip()

    return {
        "processor": cpu_info.get("Model name", "Unavailable"),
        "cores": cpu_info.get("CPU(s)", "Unavailable"),
        "architecture": cpu_info.get("Architecture", "Unavailable")
    }


def get_memory_info():
    memory = psutil.virtual_memory()

    return {
        "total_ram_gb": round(memory.total / (1024 ** 3), 2),
        "available_ram_gb": round(memory.available / (1024 ** 3), 2),
        "used_ram_percent": memory.percent
    }


def get_disk_info():
    output = run_command("disk")

    if isinstance(output, dict):
        return output

    try:
        disk_data = json.loads(output)
        return disk_data
    except json.JSONDecodeError:
        return {"error": "Could not parse disk information"}


def get_gpu_info():
    output = run_command("gpu")

    if isinstance(output, dict):
        return output

    gpu_list = []

    for line in output.splitlines():
        if " VGA " in line or " 3D " in line or " Display " in line:
            gpu_list.append(line)

    return {
        "gpu": gpu_list if gpu_list else "GPU information unavailable"
    }


def get_all_hardware():
    return {
        "cpu": get_cpu_info(),
        "memory": get_memory_info(),
        "disk": get_disk_info(),
        "gpu": get_gpu_info()
    }

