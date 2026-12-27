import logging
import smtplib
from email.message import EmailMessage

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Notification, Offer, Preference, User

logger = logging.getLogger(__name__)


def notify(db: Session, user_id: int, title: str, body: str, notification_type: str = "info") -> Notification:
    notification = Notification(user_id=user_id, title=title, body=body, type=notification_type)
    db.add(notification)
    return notification


def send_email(db: Session, notification: Notification) -> bool:
    """Envoie après commit ; une panne SMTP ne modifie jamais le résultat métier."""
    user = db.get(User, notification.user_id)
    sender = settings.smtp_from_email or settings.smtp_username
    if not user or not user.email:
        logger.warning("Email notification skipped: recipient is unavailable (notification %s).",
                       notification.id)
        return False
    if not settings.smtp_host or not sender:
        logger.warning("Email notification skipped: SMTP is not configured (notification %s).",
                       notification.id)
        return False

    message = EmailMessage()
    message["Subject"] = notification.title
    message["From"] = sender
    message["To"] = user.email
    message.set_content(notification.body)
    try:
        if settings.smtp_use_ssl:
            server = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=10)
        else:
            server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10)
        with server as smtp:
            if settings.smtp_use_tls and not settings.smtp_use_ssl:
                smtp.starttls()
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password)
            smtp.send_message(message)
    except Exception as exc:
        logger.warning("Email delivery failed for notification %s (%s).",
                       notification.id, type(exc).__name__)
        return False
    return True


def announce_offer(db: Session, offer: Offer) -> list[Notification]:
    """Prévient les voyageurs dont une destination favorite correspond à la nouvelle offre."""
    wanted = offer.destination.name.casefold()
    rows = db.execute(select(Preference).join(User).where(User.role == "voyageur", User.active)).scalars()
    created = []
    for pref in rows:
        if wanted in [d.casefold() for d in pref.favorite_destinations or []]:
            created.append(notify(
                db, pref.user_id, f"Nouvelle offre à {offer.destination.name}",
                f"{offer.name} à partir de {offer.price:.0f} MAD (réf. {offer.reference}).", "offer",
            ))
    return created
