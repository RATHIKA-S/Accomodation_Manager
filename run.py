"""Windows and Linux launcher. Only the Python standard library is needed to start."""

import os
import secrets
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)


def configure():
    path = ROOT / ".env"
    if not path.exists():
        path.write_text((ROOT / ".env.example").read_text())
    lines = path.read_text().splitlines()
    for key, size in [
        ("SECRET_KEY", 50),
        ("POSTGRES_PASSWORD", 30),
        ("DEMO_PASSWORD", 12),
    ]:
        if key + "=" in lines:
            lines[lines.index(key + "=")] += secrets.token_urlsafe(size)
    path.write_text("\n".join(lines) + "\n")
    for line in lines:
        if line and not line.startswith("#"):
            key, value = line.split("=", 1)
            os.environ.setdefault(key, value)
    print("Local sample users: admin@stay.test, manager@stay.test, resident@stay.test")
    print("Sample password (also in .env):", os.environ["DEMO_PASSWORD"], flush=True)


def launch():
    configure()
    if "--docker" in sys.argv:
        subprocess.run(
            ["docker", "compose", "up", "--build", "-d", "--wait"], check=True
        )
        print("Open http://127.0.0.1:" + os.getenv("STAYWELL_PORT", "8740"))
        return
    python = (
        ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    )
    if not python.exists():
        venv.create(ROOT / ".venv", with_pip=True)
    subprocess.run(
        [python, "-m", "pip", "install", "-q", "-r", "requirements.txt"], check=True
    )
    if "--test" in sys.argv:
        subprocess.run([python, "manage.py", "test"], check=True)
        return
    for cmd in ["migrate", "seed"]:
        subprocess.run([python, "manage.py", cmd], check=True)
    try:
        result = subprocess.run([python, "server.py"])
    except KeyboardInterrupt:
        return
    if result.returncode:
        raise SystemExit(result.returncode)


if __name__ == "__main__":
    launch()
