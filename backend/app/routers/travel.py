from datetime import date

from fastapi import APIRouter, Body, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.errors import BusinessError, not_found
from app.models import Availability, Destination, Itinerary, Offer, Reservation, User
from app.schemas import (BudgetIn, CapacityIn, Confirm, DestinationIn, OfferIn, ReservationIn,
                         ReservationUpdate)
from app.security import current_user, require
from app.services import budget, catalog, images, itineraries, notifications, reservations

router = APIRouter()
staff = require("conseiller", "admin")


def confirmed(flag: bool):
    if not flag:
        raise BusinessError("confirmation_requise", "Renvoyez la demande avec confirm = true après accord "
                            "de l'utilisateur.", 409)


def destination_dict(d: Destination) -> dict:
    return {c: getattr(d, c) for c in ("id", "name", "country", "lat", "lon", "iata", "seasons", "trip_types",
                                       "ideal_days", "description")}


@router.get("/destinations", tags=["destinations"])
def destinations(q: str | None = None, country: str | None = None, season: str | None = None,
                 trip_type: str | None = None, days: int | None = None, with_offers: bool = False,
                 limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
                 db: Session = Depends(get_db)):
    query = select(Destination).order_by(Destination.seasons == "", Destination.name)
    if q:
        query = query.where(Destination.name.ilike(f"%{q}%"))
    if country:
        query = query.where(Destination.country.ilike(country))
    if season:
        query = query.where(Destination.seasons.ilike(f"%{season}%"))
    if trip_type:
        query = query.where(Destination.trip_types.ilike(f"%{trip_type}%"))
    if days:
        query = query.where(Destination.seasons != "", Destination.ideal_days <= days)
    if with_offers:
        query = query.where(Destination.id.in_(select(Offer.destination_id)))
    return [destination_dict(d) for d in db.scalars(query.limit(limit).offset(offset))]


@router.get("/destinations/{destination}/images", tags=["destinations"])
def destination_images(destination: str, limit: int = Query(6, ge=1, le=12),
                       _: User = Depends(current_user)):
    return {"destination": destination, "images": images.search(destination, limit)}


@router.post("/destinations/images/{photo_id}/use", tags=["destinations"])
def use_destination_image(photo_id: str, download_location: str = Body(embed=True),
                          _: User = Depends(current_user)):
    """Signale Unsplash seulement après que l'utilisateur a réellement choisi la photo."""
    images.track_download(photo_id, download_location)
    return {"ok": True}


@router.post("/destinations", status_code=201, tags=["destinations"])
def add_destination(body: DestinationIn, _: User = Depends(require("admin")), db: Session = Depends(get_db)):
    if db.scalar(select(Destination).where(Destination.name == body.name, Destination.country == body.country)):
        raise BusinessError("existe_deja", "Destination déjà présente.", 409)
    d = Destination(**body.model_dump())
    db.add(d)
    db.commit()
    return destination_dict(d)


@router.get("/offers", tags=["offres"])
def offers(type: str | None = None, destination: str | None = None, start_date: date | None = None,
           end_date: date | None = None, travelers: int = 1, max_price: float | None = None,
           accessible: bool = False, limit: int = Query(50, ge=1, le=200), db: Session = Depends(get_db)):
    return catalog.search_offers(db, type, destination, start_date, end_date, travelers, max_price,
                                 accessible, limit)


def _fill(db: Session, offer: Offer, body: OfferIn):
    data = body.model_dump(exclude={"confirm", "destination", "reference"})
    for key, value in data.items():
        setattr(offer, key, value)
    offer.reference = body.reference.upper()
    offer.destination = catalog.find_destination(db, body.destination)


@router.post("/offers", status_code=201, tags=["conseiller"])
def create_offer(body: OfferIn, _: User = Depends(staff), db: Session = Depends(get_db)):
    if db.scalar(select(Offer).where(Offer.reference == body.reference.upper())):
        raise BusinessError("existe_deja", "Référence déjà utilisée.", 409)
    offer = Offer()
    _fill(db, offer, body)
    db.add(offer)
    db.flush()
    created_notifications = notifications.announce_offer(db, offer) if offer.active else []
    db.commit()
    for notification in created_notifications:
        notifications.send_email(db, notification)
    return {**catalog.offer_dict(offer), "voyageurs_notifies": len(created_notifications)}


@router.put("/offers/{offer_id}", tags=["conseiller"])
def update_offer(offer_id: int, body: OfferIn, _: User = Depends(staff), db: Session = Depends(get_db)):
    confirmed(body.confirm)
    offer = db.get(Offer, offer_id)
    if not offer:
        raise not_found("Offre")
    other = db.scalar(select(Offer.id).where(Offer.reference == body.reference.upper(), Offer.id != offer_id))
    if other:
        raise BusinessError("existe_deja", "Référence déjà utilisée.", 409)
    _fill(db, offer, body)
    db.commit()
    return catalog.offer_dict(offer)


@router.put("/offers/{offer_id}/availability", tags=["conseiller"])
def set_capacity(offer_id: int, body: CapacityIn, _: User = Depends(staff), db: Session = Depends(get_db)):
    confirmed(body.confirm)
    if not db.get(Offer, offer_id):
        raise not_found("Offre")
    row = db.scalar(select(Availability).where(Availability.offer_id == offer_id, Availability.day == body.day)
                    ) or Availability(offer_id=offer_id, day=body.day, booked=0)
    if body.capacity < row.booked:
        raise BusinessError("capacite_insuffisante", f"{row.booked} unité(s) sont déjà réservées.", 409)
    row.capacity = body.capacity
    db.add(row)
    db.commit()
    return {"day": row.day, "capacity": row.capacity, "booked": row.booked}


@router.post("/budget", tags=["itinéraires"])
def compute_budget(body: BudgetIn, _: User = Depends(current_user), db: Session = Depends(get_db)):
    return budget.compute(db, body.offers, body.travelers, body.start_date, body.end_date, body.budget)


@router.get("/itineraries", tags=["itinéraires"])
def list_itineraries(user_id: int | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(Itinerary).order_by(Itinerary.start_date)
    if user.role == "voyageur":
        query = query.where(Itinerary.user_id == user.id)
    elif user_id:
        query = query.where(Itinerary.user_id == user_id)
    return [itineraries.to_dict(i) for i in db.scalars(query)]


@router.get("/itineraries/{itinerary_id}", tags=["itinéraires"])
def get_itinerary(itinerary_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return itineraries.to_dict(itineraries.get(db, user, itinerary_id))


@router.post("/itineraries", status_code=201, tags=["itinéraires"])
def create_itinerary(body: itineraries.ItineraryIn, user: User = Depends(current_user),
                     db: Session = Depends(get_db)):
    return itineraries.to_dict(itineraries.save(db, user, body))


@router.put("/itineraries/{itinerary_id}", tags=["itinéraires"])
def replace_itinerary(itinerary_id: int, body: itineraries.ItineraryIn, confirm: bool = False,
                      user: User = Depends(current_user), db: Session = Depends(get_db)):
    confirmed(confirm)
    return itineraries.to_dict(itineraries.save(db, user, body, itinerary_id))


@router.get("/reservations", tags=["réservations"])
def list_reservations(user_id: int | None = None, status: str | None = None,
                      user: User = Depends(current_user), db: Session = Depends(get_db)):
    query = select(Reservation).order_by(Reservation.start_date)
    if user.role == "voyageur":
        query = query.where(Reservation.user_id == user.id)
    elif user_id:
        query = query.where(Reservation.user_id == user_id)
    if status:
        query = query.where(Reservation.status == status)
    return [reservations.reservation_dict(r) for r in db.scalars(query)]


@router.post("/reservations", status_code=201, tags=["réservations"])
def create_reservation(body: ReservationIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    confirmed(body.confirm)
    return reservations.reservation_dict(reservations.create(
        db, user, body.offer, body.start_date, body.end_date, body.travelers, body.as_option))


@router.get("/reservations/{reference}/cancellation-fees", tags=["réservations"])
def fees(reference: str, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return reservations.cancellation_quote(db, reservations.get_reservation(db, user, reference))


@router.patch("/reservations/{reference}", tags=["réservations"])
def update_reservation(reference: str, body: ReservationUpdate, user: User = Depends(current_user),
                       db: Session = Depends(get_db)):
    confirmed(body.confirm)
    return reservations.reservation_dict(reservations.modify(
        db, user, reference, body.start_date, body.end_date, body.travelers))


@router.post("/reservations/{reference}/cancel", tags=["réservations"])
def cancel_reservation(reference: str, body: Confirm, user: User = Depends(current_user),
                       db: Session = Depends(get_db)):
    confirmed(body.confirm)
    return reservations.reservation_dict(reservations.cancel(db, user, reference))
