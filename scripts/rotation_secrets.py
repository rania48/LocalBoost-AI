"""Renouvelle les secrets internes (JWT_SECRET, ENCRYPTION_KEY, EMAIL_HASH_KEY) sans perdre de données.

Étapes, dans une seule transaction SQLite :
  1. déchiffre chaque valeur chiffrée (e-mails, références et jetons Instagram) avec l'ancienne clé AES-256-GCM ;
  2. la rechiffre avec la nouvelle clé et recalcule l'index HMAC de chaque e-mail avec la nouvelle clé HMAC ;
  3. ferme toutes les sessions (le nouveau JWT_SECRET invalide de toute façon les jetons d'accès) ;
  4. vérifie que tout se relit avec les nouvelles clés, puis valide la transaction et remplace .env.

Aucun secret n'est affiché ni conservé ailleurs que dans .env. Les clés de services (Groq, Tavily, SMTP...) ne sont pas
touchées : elles se renouvellent chez chaque fournisseur. Le serveur doit être arrêté pendant l'opération.

Usage : python scripts/rotation_secrets.py [--env CHEMIN_DU_.env] [--oui]
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import hmac
import os
import secrets
import socket
import sqlite3
import sys
from datetime import datetime, timezone
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = Path(__file__).resolve().parents[1]
KEYS = ("JWT_SECRET", "ENCRYPTION_KEY", "EMAIL_HASH_KEY")
ENCRYPTED = {"user": ["email_enc"], "social_account": ["account_ref_enc", "access_token_enc", "refresh_token_enc"]}


def read_env(path: Path) -> tuple[list[str], dict[str, str]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    values = {}
    for line in lines:
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            values[k.strip()] = v.split("#")[0].strip()
    return lines, values


def db_path(values: dict[str, str]) -> Path:
    url = values.get("DATABASE_URL") or "sqlite:///./localboost.db"
    if not url.startswith("sqlite:///"):
        raise SystemExit("Seule une base SQLite est prise en charge par ce script.")
    rel = url[len("sqlite:///"):]
    p = Path(rel)
    return p if p.is_absolute() or (len(rel) > 1 and rel[1] == ":") else (ROOT / "backend" / rel).resolve()


def server_running(port: int = 8000) -> bool:
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) == 0


def enc(key: bytes, text: str) -> str:
    nonce = os.urandom(12)
    return base64.b64encode(nonce + AESGCM(key).encrypt(nonce, text.encode(), None)).decode()


def dec(key: bytes, token: str) -> str:
    raw = base64.b64decode(token)
    return AESGCM(key).decrypt(raw[:12], raw[12:], None).decode()


def index(key: str, email: str) -> str:
    return hmac.new(key.encode(), email.strip().lower().encode(), hashlib.sha256).hexdigest()


def rotate(env_path: Path, check_server: bool = True) -> dict:
    lines, values = read_env(env_path)
    missing = [k for k in KEYS if not values.get(k)]
    if missing:
        raise SystemExit(f"Secrets absents de {env_path.name} : {', '.join(missing)} (lancez d'abord scripts/generate_secrets.py).")
    if check_server and server_running():
        raise SystemExit("Le serveur LocalBoost tourne encore (port 8000) : fermez la fenêtre du backend puis relancez.")
    old_key = base64.b64decode(values["ENCRYPTION_KEY"])
    new = {"JWT_SECRET": secrets.token_urlsafe(48), "ENCRYPTION_KEY": base64.b64encode(os.urandom(32)).decode(),
           "EMAIL_HASH_KEY": secrets.token_urlsafe(32)}
    new_key = base64.b64decode(new["ENCRYPTION_KEY"])
    path = db_path(values)
    stats = {"base": path.name, "comptes": 0, "valeurs_rechiffrees": 0, "sessions_fermees": 0}
    tmp_env = env_path.with_name(env_path.name + ".rotation")
    con = sqlite3.connect(path) if path.exists() else None
    try:
        if con is not None:
            con.execute("BEGIN IMMEDIATE")
            tables = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for table, cols in ENCRYPTED.items():
                if table not in tables:
                    continue
                for row in con.execute(f"SELECT id, {', '.join(cols)} FROM {table}").fetchall():
                    updates = {}
                    for col, val in zip(cols, row[1:]):
                        if val:
                            updates[col] = enc(new_key, dec(old_key, val))
                            stats["valeurs_rechiffrees"] += 1
                    if table == "user":
                        email = dec(old_key, row[1])
                        updates["email_hash"] = index(new["EMAIL_HASH_KEY"], email)
                        stats["comptes"] += 1
                    if updates:
                        sets = ", ".join(f"{c} = ?" for c in updates)
                        con.execute(f"UPDATE {table} SET {sets} WHERE id = ?", (*updates.values(), row[0]))
            if "refresh_session" in tables:
                now = datetime.now(timezone.utc).replace(tzinfo=None).isoformat(sep=" ")
                stats["sessions_fermees"] = con.execute(
                    "UPDATE refresh_session SET revoked_at = ? WHERE revoked_at IS NULL", (now,)).rowcount
            # Contrôle avant validation : tout se relit avec les nouvelles clés.
            for table, cols in ENCRYPTED.items():
                if table in tables:
                    for row in con.execute(f"SELECT {', '.join(cols)} FROM {table}"):
                        for val in row:
                            if val:
                                dec(new_key, val)
            if "user" in tables:
                for e, h in con.execute("SELECT email_enc, email_hash FROM user"):
                    assert index(new["EMAIL_HASH_KEY"], dec(new_key, e)) == h
        # Nouveau .env écrit et forcé sur disque AVANT de valider la base : jamais de données sans leur clé.
        out = []
        for line in lines:
            k = line.split("=", 1)[0].strip()
            out.append(f"{k}={new[k]}" if k in new and "=" in line and not line.lstrip().startswith("#") else line)
        with open(tmp_env, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(out) + "\n")
            f.flush()
            os.fsync(f.fileno())
        if con is not None:
            con.commit()
        os.replace(tmp_env, env_path)
    except BaseException:
        if con is not None:
            con.rollback()
        if tmp_env.exists():
            tmp_env.unlink()
        raise
    finally:
        if con is not None:
            con.close()
    return stats


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--env", default=str(ROOT / ".env"))
    ap.add_argument("--oui", action="store_true", help="ne pas demander de confirmation")
    args = ap.parse_args()
    if not args.oui:
        rep = input("Renouveler JWT_SECRET, ENCRYPTION_KEY et EMAIL_HASH_KEY ? Toutes les sessions seront fermées. [o/N] ")
        if rep.strip().lower() not in ("o", "oui", "y"):
            print("Abandon, rien n'a été modifié.")
            return
    stats = rotate(Path(args.env))
    print(f"Rotation terminée ({datetime.now():%Y-%m-%d %H:%M}) : base {stats['base']}, {stats['comptes']} compte(s), "
          f"{stats['valeurs_rechiffrees']} valeur(s) rechiffrée(s), {stats['sessions_fermees']} session(s) fermée(s). "
          "Les nouveaux secrets sont dans .env (non affichés).")


if __name__ == "__main__":
    sys.exit(main())
