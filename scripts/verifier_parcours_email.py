"""Relit le journal d'audit pour prouver un parcours réel (sans afficher d'adresse ni de secret).

Affiche, pour chaque compte créé depuis N heures, la suite des événements : inscription, confirmation, connexions,
déconnexion, réinitialisation, verrouillage. Usage : python scripts/verifier_parcours_email.py [heures=24]
"""
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.config import get_settings  # noqa: E402

hours = float(sys.argv[1]) if len(sys.argv) > 1 else 24
db = get_settings().database_url.replace("sqlite:///", "")
con = sqlite3.connect(db)
since = (datetime.utcnow() - timedelta(hours=hours)).isoformat(sep=" ")
print(f"Base : {Path(db).name} — événements depuis {hours:g} h (heures UTC)")
users = con.execute("SELECT id, status, email_verified_at, last_login_at, failed_login_count, locked_until FROM user").fetchall()
for uid, status, verified, last_login, fails, locked in users:
    events = con.execute("SELECT created_at, action FROM audit_log WHERE actor = ? AND created_at >= ? ORDER BY id",
                         (uid, since)).fetchall()
    if not events:
        continue
    print(f"\nCompte {uid[:8]} — statut {status}, confirmé {verified or 'non'}, dernière connexion {last_login or 'aucune'}, "
          f"échecs en cours {fails}, verrou {locked or 'aucun'}")
    for at, action in events:
        print(f"  {at[:19]}  {action}")
unknown = con.execute("SELECT COUNT(*) FROM audit_log WHERE action = 'login.unknown_account' AND created_at >= ?", (since,)).fetchone()[0]
print(f"\nTentatives de connexion avec une adresse inconnue : {unknown}")
