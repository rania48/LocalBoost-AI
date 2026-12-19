"""Envoi des e-mails transactionnels par SMTP, ou affichage console si SMTP n'est pas configuré."""
from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from app.config import get_settings

log = logging.getLogger("localboost.email")

# Boîte d'envoi locale (mode console) : permet de retrouver le lien de confirmation en démonstration et en test.
OUTBOX: list[dict] = []


def send_email(to: str, subject: str, body: str) -> None:
    s = get_settings()
    if not s.smtp_host:
        OUTBOX.append({"to": to, "subject": subject, "body": body})
        del OUTBOX[:-50]
        log.warning("[E-MAIL CONSOLE] À : %s | Objet : %s\n%s", to, subject, body)
        return
    msg = EmailMessage()
    msg["From"], msg["To"], msg["Subject"] = s.smtp_from, to, subject
    msg.set_content(body)
    with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=15) as smtp:
        smtp.starttls()
        if s.smtp_user:
            smtp.login(s.smtp_user, s.smtp_password)
        smtp.send_message(msg)


def confirmation_email(link: str) -> tuple[str, str]:
    return ("Confirmez votre adresse — LocalBoost AI",
            f"Bienvenue sur LocalBoost AI.\n\nConfirmez votre adresse en ouvrant ce lien (valable 24 heures, usage unique) :\n{link}\n\n"
            "Si vous n'êtes pas à l'origine de cette inscription, ignorez ce message.")


def reset_email(link: str) -> tuple[str, str]:
    return ("Réinitialisation du mot de passe — LocalBoost AI",
            f"Ouvrez ce lien pour choisir un nouveau mot de passe (valable 30 minutes, usage unique) :\n{link}\n\n"
            "Si vous n'avez rien demandé, ignorez ce message : votre mot de passe reste inchangé.")
