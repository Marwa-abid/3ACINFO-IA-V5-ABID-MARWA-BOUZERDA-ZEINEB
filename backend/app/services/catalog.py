import unicodedata
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import BusinessError
from app.models import Availability, Destination, Offer

TYPES = ("hebergement", "transport", "activite")


def fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text) if not unicodedata.combining(c)).casefold().strip()


ALIASES = {"lisbon": "lisbonne", "fez": "fes", "tangier": "tanger", "marrakesh": "marrakech",
           "london": "londres", "barcelona": "barcelone", "seville": "seville", "cairo": "le caire"}


def find_destination(db: Session, name: str, country: str | None = None) -> Destination:
    key = ALIASES.get(fold(name), fold(name))
    matches = [d for d in db.scalars(select(Destination)) if fold(d.name) == key
               and (not country or fold(d.country) == fold(country))]
    if not matches:
        raise BusinessError("destination_inconnue", f"La destination « {name} » n'est pas dans le catalogue.", 404)
    # Ville homonyme : on préfère celle qui a des offres.
    for d in matches:
        if db.scalar(select(Offer.id).where(Offer.destination_id == d.id).limit(1)):
            return d
    return matches[0]


def check_dates(start: date, end: date) -> None:
    if start < date.today():
        raise BusinessError("dates_invalides", "La date de départ est déjà passée.")
    if end < start:
        raise BusinessError("dates_invalides", "La date de retour est antérieure à la date de départ.")


def stay_days(offer_type: str, start: date, end: date) -> list[date]:
    """Jours qui consomment de la capacité : les nuits pour un hôtel, sinon le jour de début."""
    if offer_type != "hebergement":
        return [start]
    check_dates(start, end)
    if end == start:
        raise BusinessError("dates_invalides", "Un hébergement demande au moins une nuit.")
    return [start + timedelta(i) for i in range((end - start).days)]


def units_needed(offer: Offer, travelers: int) -> int:
    return -(-travelers // offer.max_persons) if offer.type == "hebergement" else travelers


def price_for(offer: Offer, travelers: int, start: date, end: date) -> float:
    return round(offer.price * units_needed(offer, travelers) * len(stay_days(offer.type, start, end)), 2)


def remaining(db: Session, offer: Offer, days: list[date]) -> int:
    rows = {a.day: a for a in db.scalars(select(Availability).where(
        Availability.offer_id == offer.id, Availability.day.in_(days)))}
    return min((rows[d].capacity - rows[d].booked) if d in rows else offer.capacity for d in days)


def offer_dict(offer: Offer) -> dict:
    return {
        "id": offer.id, "reference": offer.reference, "type": offer.type, "nom": offer.name,
        "destination": offer.destination.name, "depart": offer.origin, "mode": offer.mode,
        "prix_mad": offer.price, "personnes_par_chambre": offer.max_persons, "capacite": offer.capacity,
        "accessible": offer.accessible, "description": offer.description, "source": offer.data_source,
        "prix_simule": True, "active": offer.active,
    }


def search_offers(db: Session, type: str | None = None, destination: str | None = None,
                  start: date | None = None, end: date | None = None, travelers: int = 1,
                  max_price: float | None = None, accessible: bool | None = None, limit: int = 30) -> list[dict]:
    if travelers < 1:
        raise BusinessError("voyageurs_invalides", "Le nombre de voyageurs doit être positif.")
    if type and type not in TYPES:
        raise BusinessError("type_invalide", f"Type attendu : {', '.join(TYPES)}.")
    if start and start < date.today():
        raise BusinessError("dates_invalides", "La date de départ est déjà passée.")
    if start and end:
        check_dates(start, end)
    query = select(Offer).where(Offer.active).order_by(Offer.price)
    if type:
        query = query.where(Offer.type == type)
    if destination:
        try:
            match = find_destination(db, destination)
        except BusinessError:
            country_ids = [
                destination_id for destination_id, country in
                db.execute(select(Destination.id, Destination.country))
                if fold(country) == fold(destination)
            ]
            if not country_ids:
                raise
            query = query.where(Offer.destination_id.in_(country_ids))
        else:
            query = query.where(Offer.destination_id == match.id)
    if max_price is not None:
        query = query.where(Offer.price <= max_price)
    if accessible:
        query = query.where(Offer.accessible)
    results = []
    for offer in db.scalars(query):
        item = offer_dict(offer)
        if start:
            last = end or start + timedelta(1)
            if offer.type == "hebergement" and last == start:
                last = start + timedelta(1)
            free = remaining(db, offer, stay_days(offer.type, start, last))
            item["disponible"] = free >= units_needed(offer, travelers)
            item["restant"] = max(free, 0)
            item["total_mad"] = price_for(offer, travelers, start, last)
        results.append(item)
        if len(results) >= limit:
            break
    return results
