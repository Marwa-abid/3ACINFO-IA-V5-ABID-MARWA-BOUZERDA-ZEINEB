from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import BusinessError, not_found
from app.models import Offer
from app.services import catalog


def compute(db: Session, offer_refs: list[str], travelers: int, start: date, end: date,
            budget: float | None = None) -> dict:
    """Hôtel : prix x chambres x nuits. Transport/activité : prix x voyageurs (une fois par référence citée)."""
    catalog.check_dates(start, end)
    if travelers < 1:
        raise BusinessError("voyageurs_invalides", "Le nombre de voyageurs doit être positif.")
    if not offer_refs:
        raise BusinessError("offres_manquantes", "Indiquez au moins une référence d'offre.")
    normalized_refs = [ref.strip().upper() for ref in offer_refs]
    if len(normalized_refs) != len(set(normalized_refs)):
        raise BusinessError("offres_dupliquees", "Une offre ne peut être comptée qu'une seule fois.")
    lines, total = [], 0.0
    for ref in normalized_refs:
        offer = db.scalar(select(Offer).where(Offer.reference == ref))
        if not offer:
            raise not_found(f"Offre {ref}")
        amount = catalog.price_for(offer, travelers, start, end)
        lines.append({"reference": offer.reference, "nom": offer.name, "montant_mad": amount})
        total += amount
    result = {"lignes": lines, "total_mad": round(total, 2), "par_personne_mad": round(total / travelers, 2)}
    if budget is not None:
        result["budget_mad"] = budget
        result["ecart_mad"] = round(budget - total, 2)
        result["depassement"] = total > budget
    return result
