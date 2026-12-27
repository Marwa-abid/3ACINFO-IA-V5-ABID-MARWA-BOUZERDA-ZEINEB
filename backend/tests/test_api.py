from datetime import date, timedelta

from app.services import rag

SOON = date.today() + timedelta(40)


def next_friday():
    today = date.today()
    return today + timedelta((4 - today.weekday()) % 7 or 1)


def book(client, headers, offer, start=SOON, nights=2, travelers=2, confirm=True):
    return client.post("/reservations", headers=headers, json={
        "offer": offer, "start_date": str(start), "end_date": str(start + timedelta(nights)),
        "travelers": travelers, "confirm": confirm})


def test_scenario_1_budget_7300(client, auth):
    r = client.post("/budget", headers=auth("anas"), json={
        "offers": ["HTL-01", "TRN-01", "ACT-01"], "travelers": 2, "start_date": str(SOON),
        "end_date": str(SOON + timedelta(3)), "budget": 9000})
    assert r.json()["total_mad"] == 7300 and r.json()["ecart_mad"] == 1700


def test_budget_lines_match_total_and_duplicates_are_rejected(client, auth):
    h = auth("anas")
    response = client.post("/budget", headers=h, json={
        "offers": ["HTL-01", "TRN-01", "ACT-01"], "travelers": 2,
        "start_date": str(SOON), "end_date": str(SOON + timedelta(3)),
    })
    data = response.json()
    assert response.status_code == 200
    assert data["total_mad"] == sum(line["montant_mad"] for line in data["lignes"])
    assert data["par_personne_mad"] == data["total_mad"] / 2
    duplicated = client.post("/budget", headers=h, json={
        "offers": ["HTL-01", "htl-01"], "travelers": 2,
        "start_date": str(SOON), "end_date": str(SOON + timedelta(3)),
    })
    assert duplicated.status_code == 400
    assert duplicated.json()["error"] == "offres_dupliquees"


def test_past_dates_are_rejected_for_search_and_reservation(client, auth):
    yesterday = date.today() - timedelta(1)
    search = client.get("/offers", params={"destination": "Lisbonne", "start_date": str(yesterday)})
    assert search.status_code == 400 and search.json()["error"] == "dates_invalides"
    booking = book(client, auth("anas"), "HTL-01", start=yesterday)
    assert booking.status_code == 400 and booking.json()["error"] == "dates_invalides"


def test_scenario_2_late_fee_540(client, auth):
    r = client.get("/reservations/RSV-3016/cancellation-fees", headers=auth("hind"))
    assert r.json()["frais_mad"] == 540


def test_cancel_then_already_cancelled(client, auth, monkeypatch):
    from app.services import reservations

    h = auth("anas")
    email_calls = []
    monkeypatch.setattr(reservations, "send_email", lambda *_args: email_calls.append(True))
    r = client.post("/reservations/RSV-3017/cancel", headers=h, json={"confirm": True})
    assert r.json()["statut"] == "annulee"
    email_calls.clear()
    notifications_after_cancel = client.get("/notifications", headers=h).json()
    again = client.post("/reservations/RSV-3017/cancel", headers=h, json={"confirm": True})
    assert again.status_code == 409 and again.json()["error"] == "deja_annulee"
    assert client.get("/notifications", headers=h).json() == notifications_after_cancel
    assert email_calls == []


def test_no_write_without_confirmation(client, auth, monkeypatch):
    from app.services import reservations

    h = auth("anas")
    before = len(client.get("/reservations", headers=h).json())
    notifications_before = client.get("/notifications", headers=h).json()
    email_calls = []
    monkeypatch.setattr(reservations, "send_email", lambda *_args: email_calls.append(True))
    assert book(client, h, "HTL-01", confirm=False).status_code == 409
    assert len(client.get("/reservations", headers=h).json()) == before
    assert client.get("/notifications", headers=h).json() == notifications_before
    assert email_calls == []


def test_return_before_departure(client, auth):
    r = book(client, auth("anas"), "HTL-01", nights=-1)
    assert r.status_code == 400 and r.json()["error"] == "dates_invalides"


def test_full_offer(client, auth):
    r = book(client, auth("anas"), "HTL-08", start=next_friday())
    assert r.status_code == 409 and r.json()["error"] == "offre_complete"


def test_unknown_destination(client):
    assert client.get("/offers", params={"destination": "Atlantide"}).json()["error"] == "destination_inconnue"


def test_search_hotel_marrakech_under_700(client):
    r = client.get("/offers", params={"type": "hebergement", "destination": "Marrakech", "max_price": 700,
                                      "travelers": 2, "start_date": str(SOON)}).json()
    assert [o["prix_mad"] for o in r] == [650] and r[0]["disponible"]


def test_traveler_cannot_read_another_file(client, auth):
    assert client.get("/reservations/RSV-3016/cancellation-fees", headers=auth("anas")).status_code == 404
    mine = client.get("/reservations", headers=auth("anas"), params={"user_id": 4}).json()
    assert {r["reference"] for r in mine} == {"RSV-3012", "RSV-3017"}


def test_capacity_released_after_cancel(client, auth):
    h = auth("anas")
    free = date.today() + timedelta(75)  # après la période des week-ends complets
    refs = [book(client, h, "HTL-08", start=free).json()["reference"] for _ in range(2)]
    assert book(client, h, "HTL-08", start=free).status_code == 409
    client.post(f"/reservations/{refs[0]}/cancel", headers=h, json={"confirm": True})
    assert book(client, h, "HTL-08", start=free).status_code == 201


def test_failed_modification_keeps_booking(client, auth, monkeypatch):
    from app.services import reservations

    h = auth("anas")
    email_calls = []
    monkeypatch.setattr(reservations, "send_email", lambda *_args: email_calls.append(True))
    ref = book(client, h, "HTL-01").json()["reference"]
    email_calls.clear()
    notifications_before = client.get("/notifications", headers=h).json()
    r = client.patch(f"/reservations/{ref}", headers=h, json={"travelers": 20, "confirm": True})
    assert r.status_code == 409
    kept = [x for x in client.get("/reservations", headers=h).json() if x["reference"] == ref][0]
    assert kept["voyageurs"] == 2 and kept["statut"] == "confirmee"
    assert client.get("/notifications", headers=h).json() == notifications_before
    assert email_calls == []


def test_roles_and_offer_notification(client, auth):
    offer = {"reference": "HTL-99", "type": "hebergement", "name": "Nouvel hôtel démo",
             "destination": "Lisbonne", "price": 500, "max_persons": 2}
    assert client.post("/offers", headers=auth("anas"), json=offer).status_code == 403
    r = client.post("/offers", headers=auth("conseiller"), json=offer)
    assert r.status_code == 201 and r.json()["voyageurs_notifies"] >= 1
    assert "Lisbonne" in client.get("/notifications", headers=auth("anas")).json()[0]["title"]


def test_register_and_weak_input(client):
    ok = client.post("/auth/register", json={"email": "n@demo.ma", "full_name": "Nouveau", "password": "motdepasse1"})
    assert ok.status_code == 201 and ok.json()["role"] == "voyageur"
    assert client.post("/auth/register", json={"email": "x", "full_name": "a", "password": "1"}).status_code == 422
    assert client.get("/reservations").status_code == 401


def test_upload_document_and_search(client, auth):
    h = auth("admin")
    text = "destination: Essaouira\n\n## Port\nLe port d'Essaouira et ses barques bleues, visite d'une heure."
    r = client.post("/documents", headers=h, files={"file": ("guide_essaouira.txt", text.encode())})
    assert r.status_code == 201, r.text
    hit = client.get("/search", headers=h, params={"q": "port barques", "destination": "Essaouira"}).json()[0]
    assert hit["document"] == "guide_essaouira.txt"
    assert client.post("/documents", headers=auth("anas"), files={"file": ("a.txt", b"x")}).status_code == 403
    (rag.upload_dir() / "guide_essaouira.txt").unlink()
    rag.build_index()


def test_rag_returns_right_city_and_formats():
    hits = rag.search("artisanat à Fès", destination="Fès")
    assert hits[0]["document"] == "guide_fes.pdf" and hits[0]["page"] >= 1
    assert not any(h["destination"] == "Marrakech" for h in hits)
    assert len({p.suffix for p in rag.all_files()}) >= 3 and len(rag.all_files()) >= 10
