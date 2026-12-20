"""Create local database credentials once, without printing or replacing them."""

import secrets
from pathlib import Path

directory = Path(__file__).resolve().parents[1] / ".local"
directory.mkdir(mode=0o700, exist_ok=True)
for name in ("admin_password", "app_password"):
    path = directory / name
    if not path.exists():
        with path.open("x", encoding="ascii") as file:
            file.write(secrets.token_hex(32))
