"""Remplit la base de démonstration. Villes réelles (OpenFlights) ; offres, prix et comptes FICTIFS.

python -m scripts.seed          (refuse d'écraser une base déjà remplie)
python -m scripts.seed --reset  (efface tout puis recrée)
"""
import csv
import sys
from datetime import date, timedelta

from sqlalchemy import select

from app.config import ROOT
from app.db import Base, SessionLocal, engine
from app.models import (Availability, CancellationPolicy, Destination, Offer, Preference, Reservation, User)
from app.security import hash_password
from app.services import catalog

DEMO_PASSWORD = "Demo1234!"  # comptes fictifs de démonstration uniquement

# nom: (pays, lat, lon, saisons, types, jours, description)
FEATURED = {
    "Fès": ("Morocco", 34.0331, -5.0003, "printemps, automne", "culture, artisanat", 2, "Médina historique."),
    "Marrakech": ("Morocco", 31.6295, -7.9811, "printemps, automne, hiver", "culture, gastronomie", 3, "Ville rouge."),
    "Tanger": ("Morocco", 35.7767, -5.8039, "printemps, été", "mer, histoire", 2, "Porte du détroit."),
    "Agadir": ("Morocco", 30.4278, -9.5981, "toute l'année", "plage, détente, famille", 4, "Station balnéaire."),
    "Chefchaouen": ("Morocco", 35.1688, -5.2636, "printemps, automne", "nature, photographie", 2, "La ville bleue."),
    "Lisbonne": ("Portugal", 38.7223, -9.1393, "printemps, été, automne", "architecture, gastronomie", 4, "Capitale sur le Tage."),
    "Paris": ("France", 48.8566, 2.3522, "printemps, automne", "culture, architecture", 4, "Capitale française."),
    "Istanbul": ("Turkey", 41.0082, 28.9784, "printemps, automne", "histoire, gastronomie", 4, "Entre deux continents."),
    "Barcelone": ("Spain", 41.3874, 2.1686, "printemps, été, automne", "architecture, plage", 4, "Capitale catalane."),
    "Rome": ("Italy", 41.9028, 12.4964, "printemps, automne", "histoire, gastronomie", 4, "Ville antique."),
    "Dubai": ("United Arab Emirates", 25.2048, 55.2708, "hiver", "moderne, famille", 4, "Ville du Golfe."),
    "Tokyo": ("Japan", 35.6762, 139.6503, "printemps, automne", "culture, gastronomie", 7, "Capitale japonaise."),
}
# ville: (prix hôtel 1, prix hôtel 2, transport, prix transport, activité 1, prix, activité 2, prix)
OFFERS = {
    "Lisbonne": (900, 1250, "vol", 1950, "Visite guidée architecture à Belém", 350, "Dîner fado", 450),
    "Agadir": (900, 550, "vol", 700, "Balade en bord de mer", 150, "Atelier argan", 200),
    "Marrakech": (650, 1100, "train", 220, "Visite guidée de la médina", 180, "Atelier de cuisine", 400),
    "Fès": (480, 800, "train", 160, "Circuit des artisans", 200, "Atelier zellige", 300),
    "Tanger": (600, 950, "train", 240, "Visite de la kasbah", 150, "Excursion cap Spartel", 250),
    "Chefchaouen": (400, 700, "vol", 800, "Randonnée guidée", 220, "Atelier tissage", 180),
    "Paris": (1400, 2200, "vol", 2100, "Visite de musée guidée", 400, "Croisière sur la Seine", 250),
    "Istanbul": (700, 1200, "vol", 3200, "Visite de Sultanahmet", 300, "Croisière sur le Bosphore", 280),
    "Barcelone": (1000, 1600, "vol", 1700, "Parcours Gaudí", 380, "Cours de tapas", 450),
    "Rome": (1100, 1700, "vol", 2000, "Visite de la Rome antique", 420, "Cours de pâtes", 500),
    "Dubai": (1300, 2500, "vol", 4800, "Safari désert", 550, "Visite de la vieille ville", 250),
    "Tokyo": (1200, 2000, "vol", 9500, "Visite d'Asakusa", 300, "Atelier sushi", 650),
}


def load_destinations(db):
    with open(ROOT / "data" / "destinations.csv", encoding="utf-8") as f:
        rows = {(r["name"], r["country"]): r for r in csv.DictReader(f)}
    for name, (country, lat, lon, *_rest) in FEATURED.items():
        rows.setdefault((name, country), {"name": name, "country": country, "lat": lat, "lon": lon, "iata": ""})
    featured, seen = {}, set()
    for (name, country), r in rows.items():
        # MySQL ignore la casse et les accents : « Juiz De Fora » = « Juiz de Fora ».
        key = (catalog.fold(name).rstrip(), catalog.fold(country))
        if key in seen:
            continue
        seen.add(key)
        d = Destination(name=name, country=country, lat=float(r["lat"]), lon=float(r["lon"]), iata=r["iata"])
        info = FEATURED.get(name)
        if info and info[0] == country:
            d.lat, d.lon, d.seasons, d.trip_types, d.ideal_days, d.description = info[1:]
            featured[name] = d
        db.add(d)
    db.flush()
    return featured


def load_offers(db, featured):
    hotel = activity = transport = 0
    for city, (h1, h2, mode, t_price, a1, p1, a2, p2) in OFFERS.items():
        dest = featured[city]
        for name, price, access in ((f"Riad / hôtel démo Centre {city}", h1, False),
                                    (f"Hôtel démo Confort {city}", h2, True)):
            hotel += 1
            # HTL-08 est la petite offre utilisée pour le cas de test « offre complète ».
            db.add(Offer(reference=f"HTL-{hotel:02d}", type="hebergement", name=name, destination=dest, price=price,
                         max_persons=2, capacity=2 if hotel == 8 else 8, accessible=access))
        transport += 1
        db.add(Offer(reference=f"TRN-{transport:02d}", type="transport", mode=mode, origin="Casablanca",
                     name=f"{'Train' if mode == 'train' else 'Vol'} démo Casablanca → {city} (aller-retour)",
                     destination=dest, price=t_price, capacity=40, accessible=True))
        for name, price, access in ((a1, p1, False), (a2, p2, True)):
            activity += 1
            db.add(Offer(reference=f"ACT-{activity:02d}", type="activite", name=name, destination=dest,
                         price=price, capacity=15, accessible=access))
    db.flush()


def load_users(db):
    hashed = hash_password(DEMO_PASSWORD)
    people = [("admin@demo.ma", "Admin Démo", "admin"), ("conseiller@demo.ma", "Conseiller Démo", "conseiller")]
    names = ["Anas", "Hind", "Bennani", "Salma", "Youssef", "Imane", "Omar", "Sara", "Mehdi", "Aya"]
    people += [(f"{n.lower()}@demo.ma", f"{n} (fictif)", "voyageur") for n in names]
    users = {}
    for email, full_name, role in people:
        u = User(email=email, full_name=full_name, role=role, password_hash=hashed)
        u.preferences = Preference(interests=["culture", "gastronomie"], budget=9000, favorite_destinations=["Lisbonne"])
        db.add(u)
        users[email.split("@")[0]] = u
    users["anas"].preferences.interests = ["architecture", "gastronomie"]
    users["bennani"].preferences = Preference(interests=["famille", "culture"], pace="calme", budget=12000,
                                              accessibility="grand-parent à mobilité réduite",
                                              favorite_destinations=["Fès", "Chefchaouen"])
    db.flush()
    return users


def load_reservations(db, users):
    today = date.today()
    friday = today + timedelta((4 - today.weekday()) % 7 or 1)
    offers = {o.reference: o for o in db.scalars(select(Offer))}
    refs = ["HTL-05", "HTL-07", "ACT-05", "HTL-01", "TRN-01", "ACT-01", "HTL-09", "TRN-03", "HTL-13", "ACT-13",
            "TRN-05", "HTL-01", "ACT-07", "HTL-11", "TRN-07", "HTL-03", "ACT-02", "HTL-15", "ACT-09", "TRN-02"]
    owners = ["salma", "youssef", "imane", "omar", "sara", "mehdi", "aya", "salma", "youssef", "imane",
              "omar", "anas", "sara", "mehdi", "aya", "bennani", "anas", "bennani", "salma", "hind"]
    statuses = ["confirmee", "option", "modifiee", "annulee"]
    for i, (ref, owner) in enumerate(zip(refs, owners), 1):
        offer = offers[ref]
        start, status = today + timedelta(20 + i), statuses[i % 4]
        if i in (12, 17):
            status = "confirmee"
        if i == 16:  # scénario 2 : Hind, 3 nuits à Agadir (2 700 MAD), annulation tardive
            owner, offer, start, status = "hind", offers["HTL-03"], friday, "confirmee"
        end = start + timedelta(3) if offer.type == "hebergement" else start
        travelers = 2
        units = catalog.units_needed(offer, travelers)
        db.add(Reservation(id=i, reference=f"RSV-{3000 + i}", user_id=users[owner].id, offer=offer,
                           start_date=start, end_date=end, travelers=travelers, units=units, status=status,
                           amount=catalog.price_for(offer, travelers, start, end)))
    db.flush()
    taken = {}
    for r in db.scalars(select(Reservation).where(Reservation.status != "annulee")):
        for day in catalog.stay_days(r.offer.type, r.start_date, r.end_date):
            taken[r.offer_id, day] = taken.get((r.offer_id, day), 0) + r.units
    full = offers["HTL-08"]
    for week in range(8):
        for i in range(3):  # vendredi, samedi, dimanche complets
            taken[full.id, friday + timedelta(7 * week + i)] = full.capacity
    for o in offers.values():
        for n in range(90):
            day = today + timedelta(n)
            db.add(Availability(offer_id=o.id, day=day, capacity=o.capacity, booked=taken.pop((o.id, day), 0)))
    for (offer_id, day), booked in taken.items():
        db.add(Availability(offer_id=offer_id, day=day, capacity=offers_capacity(offers, offer_id), booked=booked))


def offers_capacity(offers, offer_id):
    return next(o.capacity for o in offers.values() if o.id == offer_id)


def seed(reset=False):
    if reset:
        Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        if db.scalar(select(User.id).limit(1)):
            raise SystemExit("La base contient déjà des données (utilisez --reset pour tout effacer).")
        featured = load_destinations(db)
        load_offers(db, featured)
        users = load_users(db)
        for kind, days, fee in (("hebergement", 7, 20), ("transport", 7, 30), ("activite", 2, 20)):
            db.add(CancellationPolicy(offer_type=kind, free_days_before=days, late_fee_percent=fee))
        load_reservations(db, users)
        db.commit()


if __name__ == "__main__":
    seed("--reset" in sys.argv)
    print(f"Base prête. Comptes : admin@demo.ma, conseiller@demo.ma, anas@demo.ma, hind@demo.ma ... / {DEMO_PASSWORD}")
