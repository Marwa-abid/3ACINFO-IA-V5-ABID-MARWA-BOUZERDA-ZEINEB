import asyncio
import logging
from datetime import date, datetime, timedelta, timezone
from typing import Callable
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import settings
from app.db import SessionLocal
from app.models import Reservation, TravelReminder
from app.services.notifications import notify, send_email

logger = logging.getLogger(__name__)

CONFIRMED_STATUSES = ("confirmee", "modifiee")


def _today_in_app_timezone(now: datetime | None = None) -> date:
    current = now or datetime.now(timezone.utc)
    return current.astimezone(ZoneInfo(settings.app_timezone)).date()


def process_due_travel_reminders(
    today: date | None = None,
    *,
    session_factory: Callable[[], Session] | None = None,
) -> int:
    factory = session_factory or SessionLocal
    local_today = today or _today_in_app_timezone()
    departure_date = local_today + timedelta(days=1)

    with factory() as db:
        reservation_ids = db.scalars(
            select(Reservation.id)
            .where(
                Reservation.start_date == departure_date,
                Reservation.status.in_(CONFIRMED_STATUSES),
            )
            .order_by(Reservation.id)
        ).all()

    created = 0
    for reservation_id in reservation_ids:
        with factory() as db:
            reservation = db.scalar(
                select(Reservation)
                .where(
                    Reservation.id == reservation_id,
                    Reservation.start_date == departure_date,
                    Reservation.status.in_(CONFIRMED_STATUSES),
                )
                .with_for_update()
            )
            if reservation is None or db.get(TravelReminder, reservation_id) is not None:
                continue

            notification = notify(
                db,
                reservation.user_id,
                "Rappel de départ demain",
                f"Votre voyage à {reservation.offer.destination.name} commence demain "
                f"({reservation.start_date.isoformat()}). Réservation {reservation.reference}.",
                "travel_reminder",
            )
            db.add(TravelReminder(reservation_id=reservation_id))

            try:
                db.commit()
            except IntegrityError:
                db.rollback()
                if db.get(TravelReminder, reservation_id) is not None:
                    logger.info("Rappel déjà enregistré pour la réservation %s.", reservation_id)
                else:
                    logger.exception("Impossible d'enregistrer le rappel de la réservation %s.",
                                     reservation_id)
                continue
            except SQLAlchemyError:
                db.rollback()
                logger.exception("Erreur de base pendant le rappel de la réservation %s.",
                                 reservation_id)
                continue

            created += 1
            try:
                if not send_email(db, notification):
                    logger.warning(
                        "Email du rappel non envoyé pour la réservation %s ; la notification est conservée.",
                        reservation_id,
                    )
            except Exception:
                logger.exception(
                    "Erreur d'envoi du rappel pour la réservation %s ; la notification est conservée.",
                    reservation_id,
                )

    return created


async def travel_reminder_scheduler(poll_seconds: int = 60) -> None:
    while True:
        await asyncio.sleep(poll_seconds)
        worker = asyncio.create_task(asyncio.to_thread(process_due_travel_reminders))
        try:
            await asyncio.shield(worker)
        except asyncio.CancelledError:
            try:
                await worker
            except Exception:
                logger.exception("Erreur pendant l'arrêt du traitement des rappels.")
            raise
        except Exception:
            logger.exception("Erreur pendant le traitement automatique des rappels.")
