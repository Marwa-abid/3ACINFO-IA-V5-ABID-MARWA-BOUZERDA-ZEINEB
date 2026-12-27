from datetime import date

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.errors import BusinessError, not_found
from app.models import Itinerary, Step, User
from app.services import catalog
from app.services.notifications import notify, send_email


class StepIn(BaseModel):
    day: int = Field(ge=1, description="Numéro du jour, à partir de 1")
    activity: str = Field(min_length=2, max_length=255)
    duration: str = Field(max_length=50, description="Ex. : 2 h")
    estimated_cost: float = Field(ge=0, description="Coût estimé en MAD pour le groupe")
    source: str = Field(min_length=3, max_length=255, description="Champ 'source' d'un document trouvé")


class ItineraryIn(BaseModel):
    destination: str
    titre: str = Field(max_length=200)
    start_date: date
    end_date: date
    travelers: int = Field(1, ge=1, le=20)
    budget: float | None = Field(None, ge=0)
    steps: list[StepIn] = Field(min_length=1)


def to_dict(it: Itinerary) -> dict:
    return {
        "id": it.id, "titre": it.title, "destination": it.destination.name, "debut": it.start_date.isoformat(),
        "fin": it.end_date.isoformat(), "voyageurs": it.travelers, "budget_mad": it.budget,
        "etapes": [{"jour": s.day, "etape": s.position, "activite": s.activity, "duree": s.duration,
                    "cout_estime_mad": s.estimated_cost, "source": s.source} for s in it.steps],
    }


def get(db: Session, user: User, itinerary_id: int) -> Itinerary:
    it = db.get(Itinerary, itinerary_id)
    if not it or (user.role == "voyageur" and it.user_id != user.id):
        raise not_found("Itinéraire")
    return it


def save(db: Session, user: User, data: ItineraryIn, itinerary_id: int | None = None) -> Itinerary:
    catalog.check_dates(data.start_date, data.end_date)
    days = (data.end_date - data.start_date).days + 1
    if any(s.day > days for s in data.steps):
        raise BusinessError("etape_hors_sejour", f"Le séjour ne compte que {days} jour(s).")
    destination = catalog.find_destination(db, data.destination)
    it = get(db, user, itinerary_id) if itinerary_id else Itinerary(user_id=user.id)
    it.destination, it.title, it.travelers, it.budget = destination, data.titre, data.travelers, data.budget
    it.start_date, it.end_date = data.start_date, data.end_date
    positions: dict[int, int] = {}
    steps = []
    for s in sorted(data.steps, key=lambda s: s.day):
        positions[s.day] = positions.get(s.day, 0) + 1
        steps.append(Step(position=positions[s.day], **s.model_dump()))
    it.steps = steps
    db.add(it)
    notification = notify(
        db, user.id, "Itinéraire enregistré", f"{it.title} à {destination.name}.", "itinerary_saved",
    )
    db.commit()
    send_email(db, notification)
    return it
