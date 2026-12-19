"""Génère les secrets locaux (JWT, clé AES-256-GCM, clé HMAC) et les écrit dans .env s'ils sont vides."""
import base64
import os
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
env, example = root / ".env", root / ".env.example"
if not env.exists():
    env.write_text(example.read_text(encoding="utf-8"), encoding="utf-8")
values = {
    "JWT_SECRET": secrets.token_urlsafe(48),
    "ENCRYPTION_KEY": base64.b64encode(os.urandom(32)).decode(),
    "EMAIL_HASH_KEY": secrets.token_urlsafe(32),
}
lines, done = [], set()
for line in env.read_text(encoding="utf-8").splitlines():
    key = line.split("=", 1)[0].strip()
    if key in values and line.split("=", 1)[1].split("#")[0].strip() == "":
        line = f"{key}={values[key]}"
        done.add(key)
    lines.append(line)
env.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("Secrets générés :", ", ".join(sorted(done)) or "aucun (déjà présents)")
