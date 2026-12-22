"""Envoi des e-mails transactionnels.

- SMTP configuré (SMTP_HOST) : envoi réel, quel que soit le mode (STARTTLS sur 587, SSL implicite sur 465).
- Mode démonstration sans SMTP : le message est rangé dans une boîte d'envoi de démonstration en mémoire, consultable
  seulement par la route /api/dev/outbox (développement + démo). Rien n'est écrit dans les journaux, ni lien ni jeton.
- Mode réel sans SMTP : aucun envoi simulé ; EmailNotConfigured est levée et l'API répond par une erreur claire.

Les journaux ne contiennent jamais le corps du message, le lien, le jeton ni le mot de passe SMTP ; l'adresse est masquée.
"""
from __future__ import annotations

import logging
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr, make_msgid

from app.config import get_settings

log = logging.getLogger("localboost.email")

# Boîte d'envoi de démonstration (mode démo sans SMTP uniquement).
OUTBOX: list[dict] = []


class EmailNotConfigured(RuntimeError):
    """Mode réel sans serveur SMTP : impossible d'envoyer un vrai e-mail."""


class EmailSendError(RuntimeError):
    """Le serveur SMTP a refusé ou n'a pas répondu (le détail technique est journalisé sans secret)."""


def mask_email(address: str) -> str:
    """ra***@gmail.com : assez pour diagnostiquer, sans exposer l'adresse complète dans les journaux."""
    local, _, domain = (address or "").partition("@")
    return f"{local[:2]}***@{domain}" if domain else "***"


def smtp_configured() -> bool:
    return bool(get_settings().smtp_host)


def delivery_mode() -> str:
    """smtp | demo_outbox | indisponible — affiché dans /api/config et l'écran Paramètres."""
    s = get_settings()
    if s.smtp_host:
        return "smtp"
    return "demo_outbox" if s.is_demo else "indisponible"


def _build(to: str, subject: str, body: str) -> EmailMessage:
    s = get_settings()
    msg = EmailMessage()
    sender = s.smtp_from or s.smtp_user or "no-reply@localboost.local"
    msg["From"] = formataddr(("LocalBoost AI", sender))
    msg["To"] = to
    msg["Subject"] = subject
    msg["Message-ID"] = make_msgid(domain=sender.partition("@")[2] or "localboost.local")
    msg.set_content(body)
    return msg


def _send_smtp(msg: EmailMessage) -> None:
    s = get_settings()
    context = ssl.create_default_context()
    if int(s.smtp_port) == 465:
        smtp = smtplib.SMTP_SSL(s.smtp_host, s.smtp_port, timeout=20, context=context)
    else:
        smtp = smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=20)
    with smtp:
        smtp.ehlo()
        if int(s.smtp_port) != 465:
            smtp.starttls(context=context)
            smtp.ehlo()
        if s.smtp_user:
            smtp.login(s.smtp_user, s.smtp_password)
        smtp.send_message(msg)


def send_email(to: str, subject: str, body: str, kind: str = "message") -> None:
    s = get_settings()
    if not s.smtp_host:
        if not s.is_demo:
            log.error("E-mail « %s » non envoyé à %s : SMTP non configuré en mode réel.", kind, mask_email(to))
            raise EmailNotConfigured("L'envoi d'e-mails n'est pas configuré sur ce serveur (SMTP).")
        OUTBOX.append({"to": to, "subject": subject, "body": body})
        del OUTBOX[:-50]
        log.info("E-mail « %s » rangé dans la boîte de démonstration pour %s (aucun envoi réel).", kind, mask_email(to))
        return
    try:
        _send_smtp(_build(to, subject, body))
    except smtplib.SMTPAuthenticationError as exc:
        log.error("SMTP : authentification refusée par %s (code %s). Vérifiez SMTP_USER et le mot de passe d'application.",
                  s.smtp_host, exc.smtp_code)
        raise EmailSendError("Le serveur d'e-mail a refusé l'authentification.") from None
    except (smtplib.SMTPException, OSError) as exc:
        log.error("SMTP : envoi « %s » vers %s impossible (%s).", kind, mask_email(to), type(exc).__name__)
        raise EmailSendError("Le serveur d'e-mail est injoignable.") from None
    log.info("E-mail « %s » envoyé par SMTP à %s.", kind, mask_email(to))


def confirmation_email(link: str) -> tuple[str, str]:
    return ("Confirmez votre adresse — LocalBoost AI",
            f"Bienvenue sur LocalBoost AI.\n\nConfirmez votre adresse en ouvrant ce lien (valable 24 heures, usage unique) :\n{link}\n\n"
            "Si vous n'êtes pas à l'origine de cette inscription, ignorez ce message.")


def reset_email(link: str) -> tuple[str, str]:
    return ("Réinitialisation du mot de passe — LocalBoost AI",
            f"Ouvrez ce lien pour choisir un nouveau mot de passe (valable 30 minutes, usage unique) :\n{link}\n\n"
            "Si vous n'avez rien demandé, ignorez ce message : votre mot de passe reste inchangé.")
