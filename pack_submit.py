import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).parent.resolve()
ARCHIVE_NAME = "wb_stocks_service_submit.zip"
SKIP_DIRS = {".venv", "venv", "__pycache__", ".backups", ".idea", ".vscode"}
SKIP_FILES = {".env", ARCHIVE_NAME, "PROJECT_CONTEXT.txt", "tasks.txt"}


def ensure_clean_git() -> None:
    if not (ROOT / ".git").exists():
        subprocess.run(["git", "init"], cwd=ROOT, check=True)
    subprocess.run(["git", "rm", "--cached", "--ignore-unmatch", ".env"], cwd=ROOT, capture_output=True)
    subprocess.run(["git", "add", "-A"], cwd=ROOT, check=True)
    st = subprocess.run(["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True)
    if st.stdout.strip():
        subprocess.run(["git", "commit", "-m", "chore: prepare submission archive"], cwd=ROOT, check=True)


def build_archive() -> Path:
    out_path = ROOT / ARCHIVE_NAME
    if out_path.exists():
        out_path.unlink()

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted(ROOT.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(ROOT)
            if any(part in SKIP_DIRS for part in rel.parts):
                continue
            if rel.name in SKIP_FILES or rel.suffix == ".zip":
                continue
            zf.write(path, arcname=f"wb_stocks_service/{rel.as_posix()}")

    size_mb = out_path.stat().st_size / (1024 * 1024)
    print(f"Архив собран: {out_path} ({size_mb:.2f} МБ)")
    if size_mb > 20.0:
        raise RuntimeError(f"Размер архива превышает лимит 20 МБ: {size_mb:.2f} МБ")
    return out_path


if __name__ == "__main__":
    ensure_clean_git()
    build_archive()
