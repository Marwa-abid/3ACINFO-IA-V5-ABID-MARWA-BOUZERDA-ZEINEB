"""Règles métier des réservations simulées (utilisées par l'API REST ET par le serveur MCP)."""
from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import BusinessError, not_found
from app.models import Availability, CancellationPolicy, Offer, Reservation, User
from app.services import catalog
from app.services.notifications import notify, send_email


def reservation_dict(r: Reservation) -> dict:
    return {
        "reference": r.reference, "offre": r.offer.reference, "nom": r.offer.name, "type": r.offer.type,
        "destination": r.offer.destination.name, "debut": r.start_date.isoformat(), "fin": r.end_date.isoformat(),
        "voyageurs": r.travelers, "montant_mad": r.amount, "frais_mad": r.fees, "statut": r.status,
        "user_id": r.user_id,
    }


def get_reservation(db: Session, user: User, reference: str, lock: bool = False) -> Reservation:
    query = select(Reservation).where(Reservation.reference == reference.upper())
    if lock:
        query = query.with_for_update()
    r = db.scalar(query)
    # Même message pour « inexistante » et « appartient à un autre » : aucune fuite d'information.
    if not r or (user.role == "voyageur" and r.user_id != user.id):
        raise not_found(f"Réservation {reference}")
    return r


def _offer(db: Session, offer_ref: str) -> Offer:
    offer = db.scalar(select(Offer).where(Offer.reference == offer_ref.upper()).with_for_update())
    if not offer or not offer.active:
        raise not_found(f"Offre {offer_ref}")
    return offer


def _take(db: Session, offer: Offer, start: date, end: date, units: int) -> None:
    for day in catalog.stay_days(offer.type, start, end):
        row = db.scalar(select(Availability).where(
            Availability.offer_id == offer.id, Availability.day == day).with_for_update())
        if not row:
            row = Availability(offer_id=offer.id, day=day, capacity=offer.capacity, booked=0)
            db.add(row)
        if row.capacity - row.booked < units:
            raise BusinessError("offre_complete",
                                f"{offer.name} ({offer.reference}) est complète le {day.isoformat()}. "
                                "Cherchez une autre offre ou d'autres dates.", 409)
        row.booked += units
        db.flush()


def _release(db: Session, r: Reservation) -> None:
    for day in catalog.stay_days(r.offer.type, r.start_date, r.end_date):
        row = db.scalar(select(Availability).where(
            Availability.offer_id == r.offer_id, Availability.day == day).with_for_update())
        if row:
            row.booked = max(row.booked - r.units, 0)
    db.flush()


def _validate(start: date, end: date, travelers: int) -> None:
    catalog.check_dates(start, end)
    if start < date.today():
        raise BusinessError("dates_invalides", "La date de début est déjà passée.")
    if not 1 <= travelers <= 20:
        raise BusinessError("voyageurs_invalides", "Le nombre de voyageurs doit être entre 1 et 20.")


def cancellation_quote(db: Session, r: Reservation, today: date | None = None) -> dict:
    if r.status == "annulee":
        raise BusinessError("deja_annulee", f"La réservation {r.reference} est déjà annulée.", 409)
    policy = db.scalar(select(CancellationPolicy).where(CancellationPolicy.offer_type == r.offer.type))
    days = (r.start_date - (today or date.today())).days
    late = bool(policy) and days < policy.free_days_before and r.status != "option"
    fees = round(r.amount * policy.late_fee_percent / 100, 2) if late else 0.0
    return {"reference": r.reference, "jours_avant_depart": days, "tardive": late, "frais_mad": fees,
            "regle": (f"Gratuit jusqu'à {policy.free_days_before} jours avant le début, "
                      f"puis {policy.late_fee_percent:.0f} % du montant." if policy else "Sans frais.")}


def create(db: Session, user: User, offer_ref: str, start: date, end: date, travelers: int,
           as_option: bool = False) -> Reservation:
    _validate(start, end, travelers)
    try:
        offer = _offer(db, offer_ref)
        units = catalog.units_needed(offer, travelers)
        _take(db, offer, start, end, units)
        r = Reservation(user_id=user.id, offer=offer, start_date=start, end_date=end, travelers=travelers,
                        units=units, amount=catalog.price_for(offer, travelers, start, end),
                        status="option" if as_option else "confirmee")
        db.add(r)
        db.flush()
        r.reference = f"RSV-{3000 + r.id}"
        notification = notify(
            db, user.id, "Option de réservation créée" if as_option else "Réservation confirmée",
            f"{r.reference} : {offer.name}, {r.amount:.0f} MAD.",
            "reservation_option" if as_option else "reservation_confirmed",
        )
        db.commit()
        send_email(db, notification)
    except IntegrityError:
        db.rollback()
        raise BusinessError("conflit", "Une autre opération a eu lieu en même temps. Réessayez.", 409)
    except BusinessError:
        db.rollback()
        raise
    return r


def modify(db: Session, user: User, reference: str, start: date | None = None, end: date | None = None,
           travelers: int | None = None) -> Reservation:
    try:
        r = get_reservation(db, user, reference, lock=True)
        if r.status == "annulee":
            raise BusinessError("deja_annulee", f"La réservation {r.reference} est déjà annulée.", 409)
        new_start = start or r.start_date
        new_end = end or (new_start + (r.end_date - r.start_date))
        new_travelers = r.travelers if travelers is None else travelers
        _validate(new_start, new_end, new_travelers)
        offer = _offer(db, r.offer.reference)
        _release(db, r)
        units = catalog.units_needed(offer, new_travelers)
        _take(db, offer, new_start, new_end, units)
        r.start_date, r.end_date, r.travelers, r.units = new_start, new_end, new_travelers, units
        r.amount = catalog.price_for(offer, new_travelers, new_start, new_end)
        r.status = "modifiee"
        notification = notify(
            db, r.user_id, "Réservation modifiée", f"{r.reference} : du {new_start} au {new_end}.",
            "reservation_modified",
        )
        db.commit()
        send_email(db, notification)
    except BusinessError:
        db.rollback()
        raise
    return r


def cancel(db: Session, user: User, reference: str) -> Reservation:
    try:
        r = get_reservation(db, user, reference, lock=True)
        r.fees = cancellation_quote(db, r)["frais_mad"]
        _release(db, r)
        r.status = "annulee"
        notification = notify(
            db, r.user_id, "Réservation annulée", f"{r.reference} annulée. Frais : {r.fees:.0f} MAD.",
            "reservation_cancelled",
        )
        db.commit()
        send_email(db, notification)
    except BusinessError:
        db.rollback()
        raise
    return r
