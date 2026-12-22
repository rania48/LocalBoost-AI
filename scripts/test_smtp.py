"""Envoie un e-mail de test réel avec la configuration SMTP du .env (vers SMTP_USER, ou l'adresse donnée).

Usage : python scripts/test_smtp.py [destinataire]
Le mot de passe SMTP n'est jamais affiché ; l'adresse est masquée dans la sortie.
"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.config import get_settings  # noqa: E402
from app.services.email import EmailNotConfigured, EmailSendError, mask_email, send_email  # noqa: E402

s = get_settings()
to = sys.argv[1] if len(sys.argv) > 1 else s.smtp_user
print(f"Serveur : {s.smtp_host or '(vide)'}:{s.smtp_port} | compte : {mask_email(s.smtp_user)} | "
      f"mot de passe : {'renseigné (' + str(len(s.smtp_password)) + ' caractères)' if s.smtp_password else 'ABSENT'}")
if not s.smtp_host or not to:
    sys.exit("SMTP_HOST ou SMTP_USER vide dans .env : rien n'a été envoyé.")
try:
    send_email(to, "Test d'envoi — LocalBoost AI",
               f"Ce message confirme que LocalBoost AI peut envoyer des e-mails ({datetime.now():%d/%m/%Y %H:%M}).\n"
               "Aucune action n'est nécessaire.", kind="test")
except (EmailNotConfigured, EmailSendError) as exc:
    sys.exit(f"ÉCHEC : {exc}")
print(f"OK : e-mail de test envoyé à {mask_email(to)} à {datetime.now():%H:%M:%S}. Vérifiez la boîte de réception (et les spams).")
