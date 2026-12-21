"""Donne le rôle administrateur à un compte EXISTANT et confirmé (aucun mot de passe n'est demandé ni affiché).

Usage (depuis la racine du projet) :  python scripts/creer_admin.py adresse@exemple.com
Pour retirer le rôle :                python scripts/creer_admin.py adresse@exemple.com --retirer
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from sqlalchemy import select  # noqa: E402

from app.database import SessionLocal, init_db  # noqa: E402
from app.models import User  # noqa: E402
from app.security import email_index  # noqa: E402
from app.services.audit import audit  # noqa: E402


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    email, remove = sys.argv[1], "--retirer" in sys.argv
    init_db()
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email_hash == email_index(email)))
        if user is None:
            print("Aucun compte avec cette adresse. Créez d'abord le compte dans l'application et confirmez l'e-mail.")
            return 1
        if user.status != "ACTIVE" and not remove:
            print("Le compte doit être confirmé (statut ACTIVE) avant de devenir administrateur.")
            return 1
        user.role = "creator" if remove else "admin"
        audit(db, "cli", "admin.role_removed" if remove else "admin.role_granted", target=user.id)
        db.commit()
    print("Rôle administrateur retiré." if remove else "Rôle administrateur attribué. Reconnectez-vous pour voir la section Administration.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
