import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from threading import Barrier

import pytest
from sqlalchemy import create_engine, inspect, select, text
from sqlalchemy.orm import sessionmaker

from app.config import settings
from app.db import Base
from app.migrations import migrate_notifications
from app.models import Destination, Notification, Offer, Reservation, TravelReminder, User
from app.services import notifications, travel_reminders


@pytest.fixture
def reminder_store(tmp_path):
    engine = create_engine(
        f"sqlite:///{(tmp_path / 'reminders.db').as_posix()}",
        connect_args={"check_same_thread": False, "timeout": 10},
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    yield engine, factory
    engine.dispose()


def add_reservation(factory, owner: str, start: date, status: str = "confirmee"):
    with factory() as db:
        user = User(
            email=f"{owner}@example.test",
            full_name=owner,
            password_hash="unused",
        )
        destination = Destination(name=f"Destination {owner}", country="Maroc")
        db.add_all([user, destination])
        db.flush()
        offer = Offer(
            reference=f"HTL-{owner}",
            type="hebergement",
            name=f"Hôtel {owner}",
            destination_id=destination.id,
            price=500,
        )
        db.add(offer)
        db.flush()
        reservation = Reservation(
            reference=f"RSV-{owner}",
            user_id=user.id,
            offer_id=offer.id,
            start_date=start,
            end_date=start + timedelta(days=2),
            travelers=1,
            units=1,
            amount=1000,
            status=status,
        )
        db.add(reservation)
        db.commit()
        return reservation.id, user.id, user.email


def mock_smtp(monkeypatch, fail: bool = False):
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
    monkeypatch.setattr(notifications.settings, "smtp_port", 587)
    monkeypatch.setattr(notifications.settings, "smtp_from_email", "sender@example.test")
    monkeypatch.setattr(notifications.settings, "smtp_username", "")
    monkeypatch.setattr(notifications.settings, "smtp_use_tls", False)
    monkeypatch.setattr(notifications.settings, "smtp_use_ssl", False)
    return sent


def test_reminder_is_sent_the_day_before_to_reservation_owner(reminder_store, monkeypatch):
    _engine, factory = reminder_store
    today = date(2026, 5, 10)
    reservation_id, user_id, email = add_reservation(
        factory, "owner", today + timedelta(days=1)
    )
    sent = mock_smtp(monkeypatch)

    assert travel_reminders.process_due_travel_reminders(today, session_factory=factory) == 1

    with factory() as db:
        reminder = db.scalar(select(Notification).where(Notification.type == "travel_reminder"))
        assert reminder is not None
        assert reminder.user_id == user_id
        assert db.get(TravelReminder, reservation_id) is not None
    assert len(sent) == 1
    assert sent[0]["To"] == email


def test_cancelled_and_unconfirmed_reservations_are_ignored(reminder_store, monkeypatch):
    _engine, factory = reminder_store
    today = date(2026, 5, 10)
    add_reservation(factory, "cancelled", today + timedelta(days=1), "annulee")
    add_reservation(factory, "option", today + timedelta(days=1), "option")
    sent = mock_smtp(monkeypatch)

    assert travel_reminders.process_due_travel_reminders(today, session_factory=factory) == 0

    with factory() as db:
        assert db.scalar(select(Notification).where(Notification.type == "travel_reminder")) is None
    assert sent == []


def test_past_departure_does_not_get_a_reminder(reminder_store, monkeypatch):
    _engine, factory = reminder_store
    today = date(2026, 5, 10)
    add_reservation(factory, "past", today - timedelta(days=1))
    sent = mock_smtp(monkeypatch)

    assert travel_reminders.process_due_travel_reminders(today, session_factory=factory) == 0

    with factory() as db:
        assert db.scalar(select(Notification).where(Notification.type == "travel_reminder")) is None
    assert sent == []


def test_repeated_runs_do_not_duplicate_reminder(reminder_store, monkeypatch):
    _engine, factory = reminder_store
    today = date(2026, 5, 10)
    add_reservation(factory, "once", today + timedelta(days=1))
    sent = mock_smtp(monkeypatch)

    assert travel_reminders.process_due_travel_reminders(today, session_factory=factory) == 1
    assert travel_reminders.process_due_travel_reminders(today, session_factory=factory) == 0

    with factory() as db:
        assert len(db.scalars(select(Notification).where(
            Notification.type == "travel_reminder"
        )).all()) == 1
        assert len(db.scalars(select(TravelReminder)).all()) == 1
    assert len(sent) == 1


def test_smtp_failure_keeps_persisted_notification(reminder_store, monkeypatch):
    _engine, factory = reminder_store
    today = date(2026, 5, 10)
    reservation_id, user_id, _email = add_reservation(
        factory, "smtp-failure", today + timedelta(days=1)
    )
    sent = mock_smtp(monkeypatch, fail=True)

    assert travel_reminders.process_due_travel_reminders(today, session_factory=factory) == 1

    with factory() as db:
        reminder = db.scalar(select(Notification).where(Notification.type == "travel_reminder"))
        assert reminder is not None and reminder.user_id == user_id
        assert db.get(TravelReminder, reservation_id) is not None
    assert len(sent) == 1


def test_multiple_users_receive_only_their_own_reminders(reminder_store, monkeypatch):
    _engine, factory = reminder_store
    today = date(2026, 5, 10)
    _first_id, first_user_id, first_email = add_reservation(
        factory, "first", today + timedelta(days=1)
    )
    _second_id, second_user_id, second_email = add_reservation(
        factory, "second", today + timedelta(days=1)
    )
    sent = mock_smtp(monkeypatch)

    assert travel_reminders.process_due_travel_reminders(today, session_factory=factory) == 2

    with factory() as db:
        user_ids = set(db.scalars(
            select(Notification.user_id).where(Notification.type == "travel_reminder")
        ).all())
    assert user_ids == {first_user_id, second_user_id}
    assert {message["To"] for message in sent} == {first_email, second_email}


def test_concurrent_runs_create_only_one_reminder(reminder_store, monkeypatch):
    _engine, factory = reminder_store
    today = date(2026, 5, 10)
    reservation_id, user_id, _email = add_reservation(
        factory, "concurrent", today + timedelta(days=1)
    )
    sent = mock_smtp(monkeypatch)
    barrier = Barrier(2)
    original_notify = travel_reminders.notify

    def synchronized_notify(*args, **kwargs):
        barrier.wait(timeout=10)
        return original_notify(*args, **kwargs)

    monkeypatch.setattr(travel_reminders, "notify", synchronized_notify)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(
            lambda _index: travel_reminders.process_due_travel_reminders(
                today, session_factory=factory
            ),
            range(2),
        ))

    with factory() as db:
        assert db.get(TravelReminder, reservation_id) is not None
        reminders = db.scalars(
            select(Notification).where(Notification.type == "travel_reminder")
        ).all()
        assert len(reminders) == 1
        assert reminders[0].user_id == user_id
    assert sum(results) == 1
    assert len(sent) == 1


def test_reminder_date_uses_configured_timezone(monkeypatch):
    monkeypatch.setattr(settings, "app_timezone", "America/Los_Angeles")
    now = datetime(2026, 5, 10, 1, tzinfo=timezone.utc)

    assert travel_reminders._today_in_app_timezone(now) == date(2026, 5, 9)


def test_fastapi_lifespan_starts_and_stops_scheduler(monkeypatch):
    from app import main

    async def run_lifespan():
        started = asyncio.Event()
        stopped = asyncio.Event()

        async def scheduler_stub():
            started.set()
            try:
                await asyncio.Event().wait()
            finally:
                stopped.set()

        monkeypatch.setattr(settings, "travel_reminders_enabled", True)
        monkeypatch.setattr(main, "travel_reminder_scheduler", scheduler_stub)
        async with main.lifespan(main.app):
            await asyncio.wait_for(started.wait(), timeout=1)
        assert stopped.is_set()

    asyncio.run(run_lifespan())


def test_new_reminder_table_is_additive_and_preserves_notifications(tmp_path):
    engine = create_engine(f"sqlite:///{(tmp_path / 'legacy.db').as_posix()}")
    with engine.begin() as connection:
        connection.execute(text(
            "CREATE TABLE notifications (id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, "
            "title VARCHAR(200) NOT NULL, body TEXT NOT NULL, read BOOLEAN NOT NULL DEFAULT 0, "
            "created_at DATETIME)"
        ))
        connection.execute(text(
            "INSERT INTO notifications (id, user_id, title, body) "
            "VALUES (1, 42, 'Historique', 'À conserver')"
        ))

    Base.metadata.create_all(engine)
    migrate_notifications(engine)

    with engine.connect() as connection:
        preserved = connection.execute(text(
            "SELECT user_id, title, body, type FROM notifications WHERE id = 1"
        )).one()
    assert (preserved.user_id, preserved.title, preserved.body, preserved.type) == (
        42, "Historique", "À conserver", "info"
    )
    assert inspect(engine).has_table("travel_reminders")
    engine.dispose()
