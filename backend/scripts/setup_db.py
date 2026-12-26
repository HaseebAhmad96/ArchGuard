"""Create a private local password once, then start the loopback-only database."""

import secrets
import subprocess

from app.core.config import PROJECT_ROOT

if __name__ == "__main__":
    path = PROJECT_ROOT / ".cache/db.env"
    path.parent.mkdir(exist_ok=True)
    if not path.exists():
        password = secrets.token_hex(24)
        with path.open("x", encoding="utf8") as file:
            file.write(f"ARCHGUARD_DB_PASSWORD={password}\n")
            file.write(
                f"DATABASE_URL=postgresql://archguard:{password}@127.0.0.1:55432/archguard\n"
            )
    subprocess.run(
        ["docker", "compose", "--env-file", str(path), "up", "-d", "--wait", "db"],
        cwd=PROJECT_ROOT,
        check=True,
    )
