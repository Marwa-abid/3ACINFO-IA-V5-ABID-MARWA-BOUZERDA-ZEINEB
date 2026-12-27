"""Importe de VRAIES données libres pour une ville du monde.

  python -m scripts.import_real_data "Tokyo" --country Japan
- lieux (hôtels, visites, restaurants) : OpenStreetMap via Overpass (licence ODbL) ;
- guide : Wikivoyage (licence CC BY-SA 4.0).
Les offres créées ont un NOM réel mais un prix et une disponibilité SIMULÉS.
"""
import argparse
import hashlib
import re
from datetime import date

import httpx
from sqlalchemy import select

from app.db import SessionLocal
from app.models import Offer
from app.routers.assistant import reindex
from app.services import catalog, rag

OVERPASS = "https://overpass-api.de/api/interpreter"
HEADERS = {"User-Agent": "MarZeitrip-projet-etudiant/1.0"}
KINDS = {  # catégorie: (filtre OpenStreetMap, nombre maximal)
    "Hébergements": ('["tourism"~"^(hotel|guest_house|hostel)$"]', 8),
    "Visites": ('["tourism"~"^(museum|attraction|gallery|viewpoint)$"]', 12),
    "Restaurants": ('["amenity"="restaurant"]', 10),
}


def fetch_places(lat: float, lon: float) -> dict[str, list[dict]]:
    out = {}
    for label, (flt, limit) in KINDS.items():
        query = f'[out:json][timeout:60];nwr{flt}["name"](around:6000,{lat},{lon});out center tags 80;'
        r = httpx.post(OVERPASS, data={"data": query}, headers=HEADERS, timeout=90)
        r.raise_for_status()
        tags = [e.get("tags", {}) for e in r.json()["elements"]]
        # Les fiches les plus renseignées d'abord (site web, Wikidata...).
        tags.sort(key=len, reverse=True)
        unique = {t["name"]: t for t in tags if t.get("name")}
        out[label] = list(unique.values())[:limit]
    return out


def simulated_price(name: str, low: int, high: int) -> int:
    seed = int(hashlib.md5(name.encode()).hexdigest(), 16)
    return low + seed % ((high - low) // 10 + 1) * 10


def add_offers(db, destination, places) -> int:
    count = 0
    for label, kind, prefix, low, high in (("Hébergements", "hebergement", "OSH", 350, 1800),
                                           ("Visites", "activite", "OSA", 50, 450)):
        for tags in places.get(label, []):
            name = tags["name"][:200]
            key = hashlib.md5(f"{destination.id}{kind}{name}".encode()).hexdigest()[:10].upper()
            ref = f"{prefix}-{key}"
            if db.scalar(select(Offer.id).where(Offer.reference == ref)):
                continue
            db.add(Offer(reference=ref, type=kind, name=name, destination=destination,
                         price=simulated_price(name, low, high), max_persons=2 if kind == "hebergement" else 1,
                         capacity=6 if kind == "hebergement" else 20, accessible=tags.get("wheelchair") == "yes",
                         description=tags.get("website", "")[:300],
                         data_source="Nom : OpenStreetMap (ODbL). Prix simulé."))
            count += 1
    db.commit()
    return count


def header(destination: str, theme: str, source: str) -> str:
    return (f"destination: {destination}\ntheme: {theme}\npublic: tous\nsaison: toute\n"
            f"date_maj: {date.today().isoformat()}\nsource: {source}\n\n")


def places_document(destination: str, places) -> str:
    text = header(destination, "lieux", "OpenStreetMap contributors, licence ODbL")
    for label, items in places.items():
        text += f"## {label} à {destination}\n"
        for t in items:
            extra = [t[k] for k in ("addr:street", "cuisine", "opening_hours") if t.get(k)]
            if t.get("wheelchair"):
                extra.append(f"fauteuil roulant : {t['wheelchair']}")
            text += f"- {t['name']}" + (f" ({'; '.join(extra)})" if extra else "") + "\n"
        text += "\n"
    return text


def wikivoyage(destination: str) -> tuple[str, str] | None:
    for lang in ("fr", "en"):
        r = httpx.get(f"https://{lang}.wikivoyage.org/w/api.php", headers=HEADERS, timeout=30, params={
            "action": "query", "prop": "extracts", "explaintext": 1, "redirects": 1,
            "titles": destination, "format": "json"})
        r.raise_for_status()
        page = next(iter(r.json()["query"]["pages"].values()))
        if len(page.get("extract", "")) > 500:
            url = f"https://{lang}.wikivoyage.org/wiki/{page['title'].replace(' ', '_')}"
            return page["extract"], url
    return None


def guide_document(destination: str, extract: str, url: str) -> str:
    body = re.sub(r"^=+\s*(.*?)\s*=+\s*$", r"## \1", extract, flags=re.M)
    return header(destination, "guide", f"{url} (CC BY-SA 4.0)") + "## Présentation\n" + body


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("city")
    parser.add_argument("--country")
    args = parser.parse_args()
    with SessionLocal() as db:
        destination = catalog.find_destination(db, args.city, args.country)
        print(f"Ville : {destination.name} ({destination.country})")
        rag.upload_dir().mkdir(parents=True, exist_ok=True)
        slug = re.sub(r"\W+", "_", catalog.fold(f"{destination.name}_{destination.country}"))
        try:
            places = fetch_places(destination.lat, destination.lon)
            print(f"{add_offers(db, destination, places)} offres ajoutées.")
            (rag.upload_dir() / f"osm_{slug}.md").write_text(
                places_document(destination.name, places), encoding="utf-8")
        except httpx.HTTPError as e:
            print(f"OpenStreetMap indisponible ({e}). Réessayez dans une minute.")
        try:
            guide = wikivoyage(destination.name)
            if guide:
                (rag.upload_dir() / f"wikivoyage_{slug}.md").write_text(
                    guide_document(destination.name, *guide), encoding="utf-8")
                print(f"Guide Wikivoyage importé : {guide[1]}")
            else:
                print("Aucun guide Wikivoyage suffisant.")
        except httpx.HTTPError as e:
            print(f"Wikivoyage indisponible ({e}).")
        try:
            print(f"Index mis à jour : {len(reindex(db))} documents.")
        except catalog.BusinessError as e:
            print(e.message)


if __name__ == "__main__":
    main()
