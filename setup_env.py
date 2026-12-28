"""Set up local-only credentials for a new RetailVision installation."""
import secrets
from pathlib import Path

path = Path(".env")
if not path.exists():
    with path.open("x", encoding="utf8") as f:
        f.write("POSTGRES_PASSWORD=" + secrets.token_urlsafe(32) + "\n")
    path.chmod(0o600)
