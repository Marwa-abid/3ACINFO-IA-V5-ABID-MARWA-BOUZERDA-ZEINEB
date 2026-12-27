from datetime import date, timedelta

from sqlalchemy import create_engine, select, text
from sqlalchemy.orm import sessionmaker

from app.db import Base, SessionLocal
from app.models import Notification, User
from app.migrations import migrate_notifications
from app.services import notifications


def mock_smtp(monkeypatch, fail=False):
    sent = []

    class SMTPStub:
        def __init__(self, *_args, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def send_message(self, message):
            sent.append(message)
            if fail:
                raise OSError("SMTP unavailable")

    monkeypatch.setattr(notifications.smtplib, "SMTP", SMTPStub)
    monkeypatch.setattr(notifications.settings, "smtp_host", "smtp.example.test")
    monkeypatch.setattr(notifications.settings, "smtp_from_email", "marzeitrip@example.test")
    monkeypatch.setattr(notifications.settings, "smtp_username", "")
    monkeypatch.setattr(notifications.settings, "smtp_use_tls", False)
    monkeypatch.setattr(notifications.settings, "smtp_use_ssl", False)
    return sent


def test_notifications_are_user_scoped_and_can_be_marked_all_read(client, auth):
    with SessionLocal() as db:
        anas = db.scalar(select(User).where(User.email == "anas@demo.ma"))
        hind = db.scalar(select(User).where(User.email == "hind@demo.ma"))
        anas_note = notifications.notify(db, anas.id, "Réservation", "Confirmée", "reservation_confirmed")
        anas_second_note = notifications.notify(db, anas.id, "Voyage", "Rappel", "travel_reminder")
        hind_note = notifications.notify(db, hind.id, "Voyage", "Bientôt", "travel_reminder")
        db.commit()
        anas_id, anas_second_id, hind_id = anas_note.id, anas_second_note.id, hind_note.id

    anas_headers = auth("anas")
    hind_headers = auth("hind")
    listed = client.get("/notifications", headers=anas_headers).json()
    assert {item["id"] for item in listed} == {anas_id, anas_second_id}
    anas_unread = client.get("/notifications?unread_only=true", headers=anas_headers).json()
    hind_unread = client.get("/notifications?unread_only=true", headers=hind_headers).json()
    assert {item["id"] for item in anas_unread} == {anas_id, anas_second_id}
    assert {item["id"] for item in hind_unread} == {hind_id}
    assert anas_unread[0]["type"] == "travel_reminder"
    assert client.get("/notifications/unread-count", headers=anas_headers).json() == {"count": 2}

    own_read = client.post(f"/notifications/{anas_id}/read", headers=anas_headers)
    assert own_read.status_code == 200 and own_read.json() == {"ok": True}
    anas_all = client.get("/notifications", headers=anas_headers).json()
    assert next(item for item in anas_all if item["id"] == anas_id)["read"] is True
    assert {item["id"] for item in client.get(
        "/notifications?unread_only=true", headers=anas_headers
    ).json()} == {anas_second_id}
    assert client.post(f"/notifications/{hind_id}/read", headers=anas_headers).status_code == 404
    assert {item["id"] for item in client.get(
        "/notifications?unread_only=true", headers=hind_headers
    ).json()} == {hind_id}

    marked = client.post("/notifications/read-all", headers=anas_headers)
    assert marked.json() == {"ok": True, "updated": 1}
    assert client.get("/notifications/unread-count", headers=anas_headers).json() == {"count": 0}
    assert client.get("/notifications/unread-count", headers=hind_headers).json() == {"count": 1}
    assert {item["id"] for item in client.get(
        "/notifications?unread_only=true", headers=hind_headers
    ).json()} == {hind_id}


def test_notifications_persist_after_session_reopen_on_temporary_sqlite(tmp_path):
    database_path = (tmp_path / "notifications-persistence.db").as_posix()
    engine = create_engine(f"sqlite:///{database_path}")
    Base.metadata.create_all(engine, tables=[User.__table__, Notification.__table__])
    TestSession = sessionmaker(bind=engine, expire_on_commit=False)

    with TestSession() as db:
        user = User(email="persist@example.test", full_name="Persist Test", password_hash="unused")
        db.add(user)
        db.flush()
        saved = notifications.notify(db, user.id, "Test", "Persistance", "reservation_confirmed")
        db.commit()
        user_id, notification_id = user.id, saved.id

    with TestSession() as reopened_db:
        persisted = reopened_db.get(Notification, notification_id)
        assert persisted is not None
        assert persisted.user_id == user_id
        assert persisted.title == "Test"
        assert persisted.body == "Persistance"
        assert persisted.type == "reservation_confirmed"

    engine.dispose()


def test_successful_reservation_emails_account_address(client, auth, monkeypatch):
    sent = []

    class SMTPStub:
        def __init__(self, *_args, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def send_message(self, message):
            sent.append(message)

    monkeypatch.setattr(notifications.smtplib, "SMTP", SMTPStub)
    monkeypatch.setattr(notifications.settings, "smtp_host", "smtp.example.test")
    monkeypatch.setattr(notifications.settings, "smtp_from_email", "marzeitrip@example.test")
    monkeypatch.setattr(notifications.settings, "smtp_username", "")
    monkeypatch.setattr(notifications.settings, "smtp_use_tls", False)
    start = date.today() + timedelta(80)

    response = client.post("/reservations", headers=auth("anas"), json={
        "offer": "HTL-01", "start_date": str(start), "end_date": str(start + timedelta(2)),
        "travelers": 2, "confirm": True,
    })

    assert response.status_code == 201, response.text
    assert len(sent) == 1 and sent[0]["To"] == "anas@demo.ma"
    assert client.get("/notifications", headers=auth("anas")).json()[0]["type"] == "reservation_confirmed"


def test_email_failure_does_not_undo_confirmed_reservation(client, auth, monkeypatch):
    class FailingSMTP:
        def __init__(self, *_args, **_kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def send_message(self, _message):
            raise OSError("SMTP unavailable")

    monkeypatch.setattr(notifications.smtplib, "SMTP", FailingSMTP)
    monkeypatch.setattr(notifications.settings, "smtp_host", "smtp.example.test")
    monkeypatch.setattr(notifications.settings, "smtp_from_email", "marzeitrip@example.test")
    monkeypatch.setattr(notifications.settings, "smtp_username", "")
    monkeypatch.setattr(notifications.settings, "smtp_use_tls", False)
    start = date.today() + timedelta(85)

    response = client.post("/reservations", headers=auth("anas"), json={
        "offer": "HTL-01", "start_date": str(start), "end_date": str(start + timedelta(2)),
        "travelers": 2, "confirm": True,
    })

    assert response.status_code == 201, response.text
    assert response.json()["statut"] == "confirmee"
    assert client.get("/notifications", headers=auth("anas")).json()[0]["type"] == "reservation_confirmed"


def test_modify_and_cancel_create_notifications_only_after_success(client, auth, monkeypatch):
    sent = mock_smtp(monkeypatch)
    headers = auth("anas")
    start = date.today() + timedelta(100)
    created = client.post("/reservations", headers=headers, json={
        "offer": "HTL-01", "start_date": str(start), "end_date": str(start + timedelta(2)),
        "travelers": 2, "confirm": True,
    })
    assert created.status_code == 201, created.text
    reference = created.json()["reference"]
    sent.clear()
    notifications_before = client.get("/notifications", headers=headers).json()

    modified = client.patch(f"/reservations/{reference}", headers=headers, json={
        "start_date": str(start + timedelta(10)), "travelers": 1, "confirm": True,
    })
    assert modified.status_code == 200, modified.text
    assert modified.json()["statut"] == "modifiee"
    modified_notifications = client.get("/notifications", headers=headers).json()
    assert len(modified_notifications) == len(notifications_before) + 1
    assert modified_notifications[0]["type"] == "reservation_modified"
    assert len(sent) == 1 and sent[0]["To"] == "anas@demo.ma"
    assert sent[0]["Subject"] == "Réservation modifiée"

    sent.clear()
    cancelled = client.post(f"/reservations/{reference}/cancel", headers=headers, json={"confirm": True})
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["statut"] == "annulee"
    cancelled_notifications = client.get("/notifications", headers=headers).json()
    assert len(cancelled_notifications) == len(modified_notifications) + 1
    assert cancelled_notifications[0]["type"] == "reservation_cancelled"
    assert len(sent) == 1 and sent[0]["To"] == "anas@demo.ma"
    assert sent[0]["Subject"] == "Réservation annulée"


def test_smtp_failure_does_not_undo_confirmed_modify_or_cancel(client, auth, monkeypatch):
    sent = mock_smtp(monkeypatch)
    headers = auth("anas")
    start = date.today() + timedelta(110)
    created = client.post("/reservations", headers=headers, json={
        "offer": "HTL-01", "start_date": str(start), "end_date": str(start + timedelta(2)),
        "travelers": 2, "confirm": True,
    })
    assert created.status_code == 201, created.text
    sent.clear()
    reference = created.json()["reference"]

    failed_sends = mock_smtp(monkeypatch, fail=True)
    modified = client.patch(f"/reservations/{reference}", headers=headers, json={
        "start_date": str(start + timedelta(10)), "travelers": 1, "confirm": True,
    })
    assert modified.status_code == 200, modified.text
    assert modified.json()["statut"] == "modifiee"
    assert [message["To"] for message in failed_sends] == ["anas@demo.ma"]

    failed_sends.clear()
    cancelled = client.post(f"/reservations/{reference}/cancel", headers=headers, json={"confirm": True})
    assert cancelled.status_code == 200, cancelled.text
    assert cancelled.json()["statut"] == "annulee"
    assert [message["To"] for message in failed_sends] == ["anas@demo.ma"]

    types = {item["type"] for item in client.get("/notifications", headers=headers).json()}
    assert {"reservation_modified", "reservation_cancelled"} <= types


def test_itinerary_save_creates_typed_notification(client, auth):
    start = date.today() + timedelta(50)
    response = client.post("/itineraries", headers=auth("anas"), json={
        "destination": "Lisbonne", "titre": "Séjour de test", "start_date": str(start),
        "end_date": str(start + timedelta(1)), "travelers": 1, "steps": [
            {"day": 1, "activity": "Belém", "duration": "2 h", "estimated_cost": 0, "source": "guide test"},
        ],
    })

    assert response.status_code == 201, response.text
    notification = client.get("/notifications", headers=auth("anas")).json()[0]
    assert notification["type"] == "itinerary_saved"


def test_notification_type_migration_preserves_existing_rows():
    engine = create_engine("sqlite://")
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE notifications (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, "
            "title VARCHAR(200) NOT NULL, body TEXT NOT NULL, read BOOLEAN NOT NULL DEFAULT 0, "
            "created_at DATETIME)"
        ))
        connection.execute(text(
            "INSERT INTO notifications (id, user_id, title, body) VALUES (1, 7, 'Old', 'Preserved')"
        ))
        connection.execute(text(
            "INSERT INTO notifications (id, user_id, title, body) VALUES (2, 8, 'Other', 'Association')"
        ))

    migrate_notifications(engine)

    with engine.connect() as connection:
        rows = connection.execute(text(
            "SELECT id, user_id, title, body, type FROM notifications ORDER BY id"
        )).all()
    assert [(row.id, row.user_id, row.title, row.body, row.type) for row in rows] == [
        (1, 7, "Old", "Preserved", "info"),
        (2, 8, "Other", "Association", "info"),
    ]
    engine.dispose()
