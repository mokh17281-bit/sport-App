"""Logic tier: plain model classes and their validation rules (no GUI, no SQL)."""

from dataclasses import dataclass, field
from math import isfinite

# A pitch is bookable by the hour from 8 AM to 2 AM (the next day).
# Hours are numbers: 8 = 08:00 ... 24 = 00:00 (next day) ... 26 = 02:00.
FIRST_HOUR = 8
LAST_HOUR = 26

STAGES = ["Group", "Round of 16", "Quarter-final", "Semi-final", "Final", "Winner"]


class ValidationError(Exception):
    """Raised when an input or a business rule is not valid.
    str(error) is a ready message for the GUI."""


def hour_text(hour):
    """26 -> '02:00'"""
    return f"{int(hour) % 24:02d}:00"


@dataclass
class User:
    id: int
    username: str
    role: str
    phone: str = ""

    @staticmethod
    def validate_registration(username, phone, password):
        """Return (clean_username, clean_phone) or raise ValidationError."""
        clean_user = username.strip()
        clean_phone = phone.strip()

        if not clean_user:
            raise ValidationError("Please enter username")
        if not clean_phone:
            raise ValidationError("Please enter phone number")
        if not password:
            raise ValidationError("Please enter a password")
        if not clean_phone.isdigit() or len(clean_phone) != 11:
            raise ValidationError("Phone number is wrong")
        if len(password) < 6:
            raise ValidationError("Please enter 6 letters or more")

        return clean_user, clean_phone


@dataclass
class Pitch:
    name: str
    address: str
    price: float
    image: str = None
    free: int = 0          # upcoming free hour slots
    booked: int = 0        # upcoming booked hour slots
    maintenance: int = 0   # upcoming slots closed for maintenance

    @property
    def status(self):
        if self.maintenance > 0 and self.free == 0:
            return "Maintenance"
        if self.free > 0:
            return "Available"
        if self.booked > 0:
            return "Fully Booked"
        return "No Slots"

    @staticmethod
    def validate(name, address, price_text):
        """Return (name, address, price) cleaned, or raise ValidationError."""
        name, address, price_text = name.strip(), address.strip(), price_text.strip()
        if not name or not address or not price_text:
            raise ValidationError("Please fill all fields")
        try:
            price = float(price_text)
            if price <= 0 or not isfinite(price):
                raise ValueError
        except ValueError:
            raise ValidationError("Price must be a positive number")
        return name, address, int(price) if price.is_integer() else price


@dataclass
class Booking:
    """One booking = consecutive hour slots of one pitch, on one day, by one user."""
    id: int                 # field_id of its first slot
    user: str
    pitch: str
    address: str
    date: str               # YYYY-MM-DD
    start_hour: int
    end_hour: int           # can be 24..26 (after midnight)
    price: float
    status: str             # Confirmed / Completed
    slots: list = field(default_factory=list)   # [(pitch, date, "HH:00"), ...]

    @property
    def start(self):
        return hour_text(self.start_hour)

    @property
    def end(self):
        return hour_text(self.end_hour)


@dataclass
class Team:
    name: str
    stage: str
    points: int

    @staticmethod
    def validate_name(name):
        name = name.strip()
        if not name:
            raise ValidationError("Please enter a team name.")
        return name