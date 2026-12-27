from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class RegisterIn(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=190)
    full_name: str = Field(min_length=2, max_length=120)
    password: str = Field(min_length=4, max_length=72)


class UserAdminIn(BaseModel):
    role: Literal["voyageur", "conseiller", "admin"] | None = None
    active: bool | None = None


class PreferenceIn(BaseModel):
    interests: list[str] = []
    pace: Literal["calme", "modéré", "intense"] = "modéré"
    budget: float | None = Field(None, ge=0)
    accessibility: str = Field("", max_length=255)
    favorite_destinations: list[str] = []


class DestinationIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    country: str = Field(min_length=2, max_length=80)
    lat: float = Field(0, ge=-90, le=90)
    lon: float = Field(0, ge=-180, le=180)
    iata: str = Field("", max_length=4)
    seasons: str = ""
    trip_types: str = ""
    ideal_days: int = Field(3, ge=1, le=60)
    description: str = ""


class OfferIn(BaseModel):
    reference: str = Field(min_length=3, max_length=20)
    type: Literal["hebergement", "transport", "activite"]
    name: str = Field(min_length=2, max_length=200)
    destination: str
    origin: str = ""
    mode: Literal["", "vol", "train"] = ""
    price: float = Field(gt=0)
    max_persons: int = Field(1, ge=1, le=10)
    capacity: int = Field(10, ge=0, le=1000)
    accessible: bool = False
    description: str = ""
    active: bool = True
    confirm: bool = False


class CapacityIn(BaseModel):
    day: date
    capacity: int = Field(ge=0, le=1000)
    confirm: bool = False


class ReservationIn(BaseModel):
    offer: str
    start_date: date
    end_date: date
    travelers: int = Field(ge=1, le=20)
    as_option: bool = False
    confirm: bool = False


class ReservationUpdate(BaseModel):
    start_date: date | None = None
    end_date: date | None = None
    travelers: int | None = Field(None, ge=1, le=20)
    confirm: bool = False


class Confirm(BaseModel):
    confirm: bool = False


class BudgetIn(BaseModel):
    offers: list[str]
    travelers: int = Field(ge=1, le=20)
    start_date: date
    end_date: date
    budget: float | None = None


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: int | None = None


class SuggestIn(BaseModel):
    wish: str = Field(min_length=3, max_length=1000)
    duration: int = Field(3, ge=1, le=60)
    budget: float | None = None


class PlanIn(BaseModel):
    destination: str
    origin: str = "Casablanca"
    start_date: date
    end_date: date
    travelers: int = Field(1, ge=1, le=20)
    budget: float = Field(gt=0)


class QuestionIn(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
