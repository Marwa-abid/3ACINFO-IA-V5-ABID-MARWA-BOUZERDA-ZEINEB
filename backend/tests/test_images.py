import json

from app.services import images


class Response:
    def __init__(self, payload=b"{}"):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.payload


def unsplash_photo(**overrides):
    photo = {
        "id": "photo-123",
        "urls": {"raw": "https://images.unsplash.com/photo-123?ixid=keep-this"},
        "links": {
            "html": "https://unsplash.com/photos/photo-123",
            "download_location": "https://api.unsplash.com/photos/photo-123/download?ixid=keep-this",
        },
        "alt_description": "A Lisbon tram",
        "user": {
            "name": "A Photographer",
            "links": {"html": "https://unsplash.com/@photographer"},
        },
    }
    photo.update(overrides)
    return photo


def test_unsplash_search_preserves_original_url_and_adds_required_attribution(monkeypatch):
    requests = []
    payload = {"results": [
        unsplash_photo(),
        unsplash_photo(id="bad", urls={"raw": "https://evil.example/photo.jpg"}),
        unsplash_photo(id="missing-description", alt_description="", description=None),
    ]}

    def fake_urlopen(request, **_kwargs):
        requests.append(request)
        return Response(json.dumps(payload).encode())

    monkeypatch.setattr(images.settings, "unsplash_access_key", "test-key")
    monkeypatch.setattr(images, "urlopen", fake_urlopen)

    result = images.search("Lisbonne", 20)

    assert len(result) == 1
    image = result[0]
    assert image["url"] == "https://images.unsplash.com/photo-123?ixid=keep-this"
    assert image["source"] == "Unsplash"
    assert image["photographer"] == "A Photographer"
    assert image["source_url"] == "https://unsplash.com/photos/photo-123?utm_source=marzeitrip&utm_medium=referral"
    assert image["photographer_url"] == (
        "https://unsplash.com/@photographer?utm_source=marzeitrip&utm_medium=referral"
    )
    assert image["unsplash_url"] == "https://unsplash.com/?utm_source=marzeitrip&utm_medium=referral"
    assert image["download_location"] == (
        "https://api.unsplash.com/photos/photo-123/download?ixid=keep-this"
    )
    assert requests[0].get_header("Authorization") == "Client-ID test-key"
    assert requests[0].get_header("Accept-version") == "v1"
    assert "query=Lisbonne" in requests[0].full_url and "per_page=12" in requests[0].full_url


def test_search_does_not_trigger_download_event(monkeypatch):
    monkeypatch.setattr(images.settings, "unsplash_access_key", "test-key")
    monkeypatch.setattr(images, "urlopen", lambda *_args, **_kwargs: Response(
        json.dumps({"results": [unsplash_photo()]}).encode()
    ))
    triggered = []
    monkeypatch.setattr(images, "track_download", lambda *args: triggered.append(args))

    images.search("Lisbonne")

    assert triggered == []


def test_destination_images_endpoint_preserves_shape_and_tracks_only_user_selection(
        client, auth, monkeypatch):
    photo = {
        "url": "https://images.unsplash.com/photo-123?ixid=keep-this",
        "description": "A Lisbon tram", "source": "Unsplash",
        "source_url": "https://unsplash.com/photos/photo-123?utm_source=marzeitrip&utm_medium=referral",
        "photographer": "A Photographer",
        "photo_id": "photo-123",
        "photographer_url": "https://unsplash.com/@photographer?utm_source=marzeitrip&utm_medium=referral",
        "unsplash_url": "https://unsplash.com/?utm_source=marzeitrip&utm_medium=referral",
        "download_location": "https://api.unsplash.com/photos/photo-123/download?ixid=keep-this",
    }
    tracked = []
    monkeypatch.setattr(images, "search", lambda destination, limit: [photo])
    monkeypatch.setattr(images, "track_download", lambda photo_id, location: tracked.append((photo_id, location)))

    assert client.get("/destinations/Lisbonne/images").status_code == 401
    response = client.get("/destinations/Lisbonne/images?limit=3", headers=auth("anas"))
    assert response.status_code == 200
    assert response.json() == {"destination": "Lisbonne", "images": [photo]}
    assert tracked == []

    use = client.post("/destinations/images/photo-123/use", headers=auth("anas"), json={
        "download_location": photo["download_location"],
    })
    assert use.status_code == 200 and use.json() == {"ok": True}
    assert tracked == [("photo-123", photo["download_location"])]
    assert client.post("/destinations/images/photo-123/use", json={
        "download_location": photo["download_location"],
    }).status_code == 401


def test_track_download_uses_only_matching_unsplash_download_location(monkeypatch):
    from app.errors import BusinessError

    requests = []
    monkeypatch.setattr(images.settings, "unsplash_access_key", "test-key")
    monkeypatch.setattr(images, "urlopen", lambda request, **_kwargs: requests.append(request) or Response())

    images.track_download("photo-123", "https://api.unsplash.com/photos/photo-123/download?ixid=keep-this")

    assert requests[0].full_url.endswith("?ixid=keep-this")
    assert requests[0].get_header("Authorization") == "Client-ID test-key"

    try:
        images.track_download("photo-123", "https://evil.example/photos/photo-123/download")
    except BusinessError as error:
        assert error.code == "image_invalide"
    else:
        raise AssertionError("An untrusted download URL must be rejected")


def test_images_without_access_key_fail_explicitly(monkeypatch):
    from app.errors import BusinessError

    monkeypatch.setattr(images.settings, "unsplash_access_key", "")
    try:
        images.search("Marrakech")
    except BusinessError as error:
        assert error.code == "images_non_configurees"
    else:
        raise AssertionError("Expected an explicit configuration error")
