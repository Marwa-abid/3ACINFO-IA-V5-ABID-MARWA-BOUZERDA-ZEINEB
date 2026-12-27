from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, Float, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def pk():
    return mapped_column(primary_key=True)


def fk(target: str, **kw):
    return mapped_column(ForeignKey(target, ondelete="CASCADE"), index=True, **kw)


def money(**kw):
    return mapped_column(Numeric(10, 2, asdecimal=False), **kw)


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = pk()
    email: Mapped[str] = mapped_column(String(190), unique=True)
    full_name: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(100))
    role: Mapped[str] = mapped_column(String(20), default="voyageur")  # voyageur | conseiller | admin
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    preferences: Mapped["Preference"] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")


class Preference(Base):
    __tablename__ = "preferences"
    id: Mapped[int] = pk()
    user_id: Mapped[int] = fk("users.id", unique=True)
    interests: Mapped[list] = mapped_column(JSON, default=list)
    pace: Mapped[str] = mapped_column(String(20), default="modéré")
    budget: Mapped[float | None] = money(nullable=True)
    accessibility: Mapped[str] = mapped_column(String(255), default="")
    favorite_destinations: Mapped[list] = mapped_column(JSON, default=list)
    user: Mapped[User] = relationship(back_populates="preferences")


class Destination(Base):
    __tablename__ = "destinations"
    __table_args__ = (UniqueConstraint("name", "country"),)
    id: Mapped[int] = pk()
    name: Mapped[str] = mapped_column(String(120), index=True)
    country: Mapped[str] = mapped_column(String(80), index=True)
    lat: Mapped[float] = mapped_column(Float, default=0)
    lon: Mapped[float] = mapped_column(Float, default=0)
    iata: Mapped[str] = mapped_column(String(4), default="")
    seasons: Mapped[str] = mapped_column(String(120), default="")
    trip_types: Mapped[str] = mapped_column(String(200), default="")
    ideal_days: Mapped[int] = mapped_column(default=3)
    description: Mapped[str] = mapped_column(Text, default="")


class Offer(Base):
    """Offre simulée. Le nom d'un lieu peut être réel (OpenStreetMap), le prix ne l'est jamais."""
    __tablename__ = "offers"
    id: Mapped[int] = pk()
    reference: Mapped[str] = mapped_column(String(20), unique=True)
    type: Mapped[str] = mapped_column(String(20), index=True)  # hebergement | transport | activite
    name: Mapped[str] = mapped_column(String(200))
    destination_id: Mapped[int] = fk("destinations.id")
    origin: Mapped[str] = mapped_column(String(120), default="")
    mode: Mapped[str] = mapped_column(String(20), default="")  # vol | train | ""
    price: Mapped[float] = money()  # MAD : chambre/nuit, personne/trajet, personne/activité
    max_persons: Mapped[int] = mapped_column(default=1)  # voyageurs par chambre
    capacity: Mapped[int] = mapped_column(default=10)  # chambres ou places par jour
    accessible: Mapped[bool] = mapped_column(Boolean, default=False)
    description: Mapped[str] = mapped_column(Text, default="")
    data_source: Mapped[str] = mapped_column(String(120), default="données fictives")
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    destination: Mapped[Destination] = relationship(lazy="joined")


class Availability(Base):
    __tablename__ = "availabilities"
    __table_args__ = (UniqueConstraint("offer_id", "day"),)
    id: Mapped[int] = pk()
    offer_id: Mapped[int] = fk("offers.id")
    day: Mapped[date] = mapped_column(Date)
    capacity: Mapped[int] = mapped_column()
    booked: Mapped[int] = mapped_column(default=0)


class CancellationPolicy(Base):
    __tablename__ = "cancellation_policies"
    id: Mapped[int] = pk()
    offer_type: Mapped[str] = mapped_column(String(20), unique=True)
    free_days_before: Mapped[int] = mapped_column()
    late_fee_percent: Mapped[float] = mapped_column(Float)


class Itinerary(Base):
    __tablename__ = "itineraries"
    id: Mapped[int] = pk()
    user_id: Mapped[int] = fk("users.id")
    destination_id: Mapped[int] = fk("destinations.id")
    title: Mapped[str] = mapped_column(String(200))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    travelers: Mapped[int] = mapped_column(default=1)
    budget: Mapped[float | None] = money(nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    destination: Mapped[Destination] = relationship(lazy="joined")
    steps: Mapped[list["Step"]] = relationship(cascade="all, delete-orphan", order_by="Step.day, Step.position", lazy="selectin")


class Step(Base):
    __tablename__ = "steps"
    id: Mapped[int] = pk()
    itinerary_id: Mapped[int] = fk("itineraries.id")
    day: Mapped[int] = mapped_column()
    position: Mapped[int] = mapped_column()
    activity: Mapped[str] = mapped_column(String(255))
    duration: Mapped[str] = mapped_column(String(50))
    estimated_cost: Mapped[float] = money(default=0)
    source: Mapped[str] = mapped_column(String(255))


class Reservation(Base):
    __tablename__ = "reservations"
    id: Mapped[int] = pk()
    reference: Mapped[str | None] = mapped_column(String(20), unique=True, nullable=True)
    user_id: Mapped[int] = fk("users.id")
    offer_id: Mapped[int] = fk("offers.id")
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    travelers: Mapped[int] = mapped_column()
    units: Mapped[int] = mapped_column()  # chambres ou places par jour
    amount: Mapped[float] = money()
    fees: Mapped[float] = money(default=0)
    status: Mapped[str] = mapped_column(String(20), default="confirmee")  # option|confirmee|modifiee|annulee
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    offer: Mapped[Offer] = relationship(lazy="joined")


class Conversation(Base):
    __tablename__ = "conversations"
    id: Mapped[int] = pk()
    user_id: Mapped[int] = fk("users.id")
    title: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Message(Base):
    __tablename__ = "messages"
    id: Mapped[int] = pk()
    conversation_id: Mapped[int] = fk("conversations.id")
    role: Mapped[str] = mapped_column(String(10))
    content: Mapped[str] = mapped_column(Text)
    sources: Mapped[list] = mapped_column(JSON, default=list)
    tool_calls: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class PendingAction(Base):
    """Écriture proposée par l'agent : rien n'est exécuté sans confirmation de l'utilisateur."""
    __tablename__ = "pending_actions"
    id: Mapped[int] = pk()
    user_id: Mapped[int] = fk("users.id")
    conversation_id: Mapped[int] = fk("conversations.id")
    tool: Mapped[str] = mapped_column(String(60))
    arguments: Mapped[dict] = mapped_column(JSON)
    summary: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="en_attente")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Document(Base):
    __tablename__ = "documents"
    id: Mapped[int] = pk()
    filename: Mapped[str] = mapped_column(String(190), unique=True)
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    chunks: Mapped[int] = mapped_column(default=0)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class AgentLog(Base):
    __tablename__ = "agent_logs"
    id: Mapped[int] = pk()
    user_id: Mapped[int] = fk("users.id")
    tool: Mapped[str] = mapped_column(String(60))
    arguments: Mapped[dict] = mapped_column(JSON)
    result: Mapped[str] = mapped_column(Text)
    success: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = pk()
    user_id: Mapped[int] = fk("users.id")
    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    type: Mapped[str] = mapped_column(String(40), default="info", server_default="info")
    read: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class TravelReminder(Base):
    __tablename__ = "travel_reminders"
    reservation_id: Mapped[int] = mapped_column(
        ForeignKey("reservations.id", ondelete="CASCADE"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
