import subprocess
import time
import json
import re
from pathlib import Path
from datetime import datetime, timezone

BASE = Path(__file__).resolve().parent / "collected"
BASE.mkdir(parents=True, exist_ok=True)

STATE = BASE / "collector-state.json"
INTERVAL = 10

try:
    checkpoints = json.loads(STATE.read_text())
except (FileNotFoundError, json.JSONDecodeError):
    checkpoints = {}

def run(args):
    result = subprocess.run(
        args, capture_output=True,
        text=True, timeout=30
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return result.stdout

def save_state():
    temp = STATE.with_suffix(".tmp")
    temp.write_text(json.dumps(checkpoints))
    temp.replace(STATE)

def collect(key, command, filename, prefix=""):
    previous = checkpoints.get(key)
    since = previous or datetime.now(
        timezone.utc
    ).isoformat().replace("+00:00", "Z")

    result = subprocess.run(
        command + ["--since-time=" + since]
        if command[0] == "kubectl"
        else command + ["--since", since],
        capture_output=True,
        text=True,
        timeout=30
    )

    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())

    output = result.stdout

    if command[0] == "docker":
        output += "\n" + result.stderr

    records = []

    for line in output.splitlines():
        stamp, sep, message = line.partition(" ")
        if not sep or not re.match(
            r"^\d{4}-\d{2}-\d{2}T", stamp
        ):
            continue
        records.append((stamp, message))

    records.sort(key=lambda item: item[0])

    count = 0

    with (BASE / filename).open(
        "a", encoding="utf-8"
    ) as file:
        for stamp, message in records:
            if previous and stamp <= previous:
                continue

            if not re.search(
                r'"[A-Z]+ /(?:health|metrics)(?:[? ]|")',
                message
            ):
                file.write(prefix + message + "\n")
                count += 1

            checkpoints[key] = stamp

    if key not in checkpoints:
        checkpoints[key] = since

    save_state()
    return count

def docker_logs():
    container = run([
        "docker", "inspect",
        "--format", "{{.Id}}",
        "blogsphere2-web-1"
    ]).strip()

    return collect(
        "docker:" + container,
        ["docker", "logs", "--timestamps", container],
        "docker.log"
    )

def kubernetes_logs():
    data = json.loads(run([
        "kubectl", "get", "pods",
        "-n", "blogsphere", "-o", "json"
    ]))

    count = 0

    for pod in data["items"]:
        name = pod["metadata"]["name"]

        if not name.startswith("blogsphere-"):
            continue

        if pod["status"]["phase"] != "Running":
            continue

        for status in pod["status"].get(
            "containerStatuses", []
        ):
            if status["name"] != "web":
                continue

            container_id = status.get("containerID")
            if not container_id:
                continue

            try:
                count += collect(
                    "k8s:" + container_id,
                    [
                        "kubectl", "logs",
                        "-n", "blogsphere", name,
                        "-c", "web", "--timestamps=true"
                    ],
                    "kubernetes.log",
                    f"[pod/{name}/web] "
                )
            except Exception as error:
                print(f"Pod {name}: {error}", flush=True)

    return count

print("BlogSphere automatic log collector started",
      flush=True)

while True:
    docker_count = 0
    k8s_count = 0

    try:
        docker_count = docker_logs()
    except Exception as error:
        print(f"Docker: {error}", flush=True)

    try:
        k8s_count = kubernetes_logs()
    except Exception as error:
        print(f"Kubernetes: {error}", flush=True)

    print(
        f"{datetime.now(timezone.utc).isoformat()} | "
        f"Docker: {docker_count} | "
        f"Kubernetes: {k8s_count}",
        flush=True
    )

    time.sleep(INTERVAL)
