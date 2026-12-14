import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = "andeytiramicy-coder/wb_stocks_service"
DESC = "Asynchronous Python FastAPI microservice for Wildberries FBS multi-warehouse stock sync & Honest Sign (DataMatrix/SGTIN) binding."
TOPICS = [
    "python",
    "fastapi",
    "wildberries",
    "wildberries-api",
    "honest-sign",
    "datamatrix",
    "sgtin",
    "ecommerce",
    "microservice",
    "asyncio",
]

_NO_WIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_SI = subprocess.STARTUPINFO() if os.name == "nt" else None
if _SI is not None:
    _SI.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    _SI.wShowWindow = 0

def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess:
    kw = {"cwd": ROOT, "capture_output": True, "text": True, "timeout": 30, "creationflags": _NO_WIN}
    if _SI is not None:
        kw["startupinfo"] = _SI
    return subprocess.run(cmd, **kw)

def sync_repo() -> str:
    run_cmd(["git", "add", "README.md", "README.ru.md"])
    st = run_cmd(["git", "status", "--porcelain"])
    if st.stdout.strip():
        run_cmd(["git", "commit", "-m", "docs: add bilingual README and architecture diagrams"])
    run_cmd(["git", "push", "origin", "HEAD"])

    cmd = ["gh", "repo", "edit", REPO, "--description", DESC]
    for t in TOPICS:
        cmd.extend(["--add-topic", t])
    res = run_cmd(cmd)
    if res.returncode == 0:
        return f"OK: updated {REPO}"
    return f"ERR: {(res.stderr or res.stdout).strip()}"

if __name__ == "__main__":
    print(sync_repo())
