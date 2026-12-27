"""Serveur MCP MarZeitrip (transport stdio).

Le backend lance ce processus pour UNE session authentifiée et lui passe l'identité dans
MARZEI_USER_ID. Le modèle ne peut donc pas choisir l'utilisateur.
"""
import os
from datetime import date
from typing import Literal

from mcp.server.fastmcp import FastMCP

from app.db import SessionLocal
from app.errors import BusinessError
from app.models import Itinerary, Preference, Reservation, User
from app.services import catalog, itineraries, reservations

mcp = FastMCP("marzeitrip", log_level="WARNING")


def _user(db) -> User:
    user = db.get(User, int(os.environ.get("MARZEI_USER_ID", "0")))
    if not user or not user.active:
        raise BusinessError("non_authentifie", "Aucune session authentifiée.", 401)
    return user


def _run(action):
    """Ouvre la base, exécute, et renvoie des erreurs exploitables par l'agent."""
    with SessionLocal() as db:
        try:
            return {"ok": True, "data": action(db, _user(db))}
        except BusinessError as e:
            return {"ok": False, "erreur": e.code, "message": e.message}


@mcp.tool()
def rechercher_offres(type: Literal["hebergement", "transport", "activite"] | None = None,
                      destination: str | None = None, date_debut: date | None = None,
                      date_fin: date | None = None, voyageurs: int = 1, prix_max: float | None = None,
                      accessible: bool = False) -> dict:
    """Recherche des offres simulées (tarif, capacité, disponibilité). Lecture seule.
    prix_max est en MAD, par nuit (hôtel) ou par personne (transport, activité)."""
    return _run(lambda db, _: catalog.search_offers(
        db, type, destination, date_debut, date_fin, voyageurs, prix_max, accessible, limit=15))


@mcp.tool()
def consulter_voyages(rubrique: Literal["preferences", "itineraires", "reservations", "frais_annulation"],
                      reference: str | None = None, depuis: date | None = None,
                      jusqu_a: date | None = None) -> dict:
    """Lit les données du voyageur connecté. Lecture seule. 'frais_annulation' exige la référence RSV-xxxx
    et chiffre les frais sans rien annuler. depuis/jusqu_a filtrent par date de début."""
    def action(db, user):
        if rubrique == "preferences":
            p = db.query(Preference).filter_by(user_id=user.id).first()
            return None if not p else {"interets": p.interests, "rythme": p.pace, "budget_mad": p.budget,
                                       "accessibilite": p.accessibility,
                                       "destinations_favorites": p.favorite_destinations}
        if rubrique == "frais_annulation":
            if not reference:
                raise BusinessError("reference_manquante", "Indiquez la référence de la réservation.")
            return reservations.cancellation_quote(db, reservations.get_reservation(db, user, reference))
        model = Itinerary if rubrique == "itineraires" else Reservation
        q = db.query(model).filter(model.user_id == user.id)
        if depuis:
            q = q.filter(model.start_date >= depuis)
        if jusqu_a:
            q = q.filter(model.start_date <= jusqu_a)
        convert = itineraries.to_dict if model is Itinerary else reservations.reservation_dict
        return [convert(x) for x in q.order_by(model.start_date)]
    return _run(action)


@mcp.tool()
def gerer_reservation(operation: Literal["creer", "modifier", "annuler"], offre: str | None = None,
                      reservation: str | None = None, date_debut: date | None = None,
                      date_fin: date | None = None, voyageurs: int | None = None) -> dict:
    """Crée (offre + dates + voyageurs), modifie ou annule (reservation) une réservation SIMULÉE. Écriture."""
    def action(db, user):
        if operation == "creer":
            if not (offre and date_debut and date_fin and voyageurs):
                raise BusinessError("parametres_manquants", "offre, date_debut, date_fin et voyageurs sont requis.")
            r = reservations.create(db, user, offre, date_debut, date_fin, voyageurs)
        else:
            if not reservation:
                raise BusinessError("parametres_manquants", "La référence de la réservation est requise.")
            if operation == "annuler":
                r = reservations.cancel(db, user, reservation)
            else:
                r = reservations.modify(db, user, reservation, date_debut, date_fin, voyageurs)
        return reservations.reservation_dict(r)
    return _run(action)


if __name__ == "__main__":
    mcp.run()
