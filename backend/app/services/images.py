import json
import logging
import re
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
from urllib.request import Request, urlopen

from app.config import settings
from app.errors import BusinessError

logger = logging.getLogger(__name__)
UNSPLASH_API_URL = "https://api.unsplash.com"
UNSPLASH_SEARCH_URL = f"{UNSPLASH_API_URL}/search/photos"
UNSPLASH_ATTRIBUTION_URL = "https://unsplash.com/"
PHOTO_ID = re.compile(r"^[A-Za-z0-9_-]+$")


def _trusted_url(value: object, host: str) -> bool:
    if not isinstance(value, str):
        return False
    try:
        parsed = urlparse(value)
        port = parsed.port
    except ValueError:
        return False
    return (parsed.scheme == "https" and parsed.hostname == host
            and parsed.username is None and parsed.password is None and port is None)


def _attribution_url(value: object) -> str | None:
    if not _trusted_url(value, "unsplash.com"):
        return None
    parsed = urlparse(value)
    query = [(key, val) for key, val in parse_qsl(parsed.query, keep_blank_values=True)
             if key not in {"utm_source", "utm_medium"}]
    query.extend((("utm_source", "marzeitrip"), ("utm_medium", "referral")))
    return urlunparse(parsed._replace(query=urlencode(query)))


def _valid_download_location(value: object, photo_id: str) -> bool:
    if not _trusted_url(value, "api.unsplash.com"):
        return False
    parsed = urlparse(value)
    return parsed.path == f"/photos/{photo_id}/download"


def _request_headers() -> dict[str, str]:
    return {
        "Authorization": f"Client-ID {settings.unsplash_access_key}",
        "Accept": "application/json",
        "Accept-Version": "v1",
    }


def search(destination: str, limit: int = 6) -> list[dict]:
    if not destination.strip():
        raise BusinessError("destination_manquante", "Indiquez une destination pour chercher des images.")
    if not settings.unsplash_access_key:
        raise BusinessError("images_non_configurees", "Le service d'images n'est pas configuré.", 503)

    query = urlencode({"query": destination, "per_page": min(max(limit, 1), 12)})
    request = Request(f"{UNSPLASH_SEARCH_URL}?{query}", headers=_request_headers())
    try:
        with urlopen(request, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
        logger.warning("Unsplash image search failed (%s).", type(exc).__name__)
        raise BusinessError("images_indisponibles", "Le service d'images est temporairement indisponible.",
                            502) from exc

    photos = payload.get("results") if isinstance(payload, dict) else None
    if not isinstance(photos, list):
        raise BusinessError("reponse_images_invalide", "Le service d'images a renvoyé une réponse invalide.", 502)

    images = []
    for photo in photos:
        if not isinstance(photo, dict):
            continue
        photo_id = photo.get("id")
        urls = photo.get("urls")
        links = photo.get("links")
        user = photo.get("user")
        if not isinstance(photo_id, str) or not PHOTO_ID.fullmatch(photo_id):
            continue
        if not all(isinstance(item, dict) for item in (urls, links, user)):
            continue

        image_url = urls.get("raw")
        photo_url = _attribution_url(links.get("html"))
        photographer = user.get("name")
        photographer_url = _attribution_url((user.get("links") or {}).get("html")
                                            if isinstance(user.get("links"), dict) else None)
        download_location = links.get("download_location")
        description = photo.get("alt_description") or photo.get("description")
        if (not _trusted_url(image_url, "images.unsplash.com") or not photo_url
                or not isinstance(photographer, str) or not photographer.strip() or not photographer_url
                or not _valid_download_location(download_location, photo_id)
                or not isinstance(description, str) or not description.strip()):
            continue
        images.append({
            "url": image_url,
            "description": description.strip(),
            "source": "Unsplash",
            "source_url": photo_url,
            "photographer": photographer.strip(),
            "photo_id": photo_id,
            "photographer_url": photographer_url,
            "unsplash_url": _attribution_url(UNSPLASH_ATTRIBUTION_URL),
            "download_location": download_location,
        })
    return images


def track_download(photo_id: str, download_location: str) -> None:
    if (not PHOTO_ID.fullmatch(photo_id)
            or not _valid_download_location(download_location, photo_id)):
        raise BusinessError("image_invalide", "Le lien d'utilisation de la photo est invalide.", 400)
    if not settings.unsplash_access_key:
        raise BusinessError("images_non_configurees", "Le service d'images n'est pas configuré.", 503)

    request = Request(download_location, headers=_request_headers())
    try:
        with urlopen(request, timeout=10):
            pass
    except (HTTPError, URLError, TimeoutError) as exc:
        logger.warning("Unsplash download event failed (%s).", type(exc).__name__)
        raise BusinessError("images_indisponibles", "L'utilisation de cette photo n'a pas pu être signalée.",
                            502) from exc
