"""Logic tier: the use cases of the app. Uses Database for storage and the
models for validation. No Tkinter and no SQL in this file."""

import hashlib
import os
import shutil
import uuid
from datetime import date, datetime, timedelta

from database import AVAILABLE, BOOKED, MAINTENANCE, Database, DuplicateError
from models import (FIRST_HOUR, LAST_HOUR, STAGES, Booking, Pitch, Team, User,
                    ValidationError, hour_text)

DATE_FORMAT = "%Y-%m-%d"
IMAGES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "images")


def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def _parse_date(text, message="Enter the date in YYYY-MM-DD format."):
    try:
        return datetime.strptime(text.strip(), DATE_FORMAT).date()
    except ValueError:
        raise ValidationError(message)


def _slot_start(date_text, time_text):
    """('2026-12-10', '24:00') -> datetime of the start of that hour slot."""
    return datetime.strptime(date_text, DATE_FORMAT) + timedelta(hours=int(time_text[:2]))


def _hour_range(start_hour, end_hour):
    if start_hour < FIRST_HOUR or end_hour > LAST_HOUR:
        raise ValidationError("Hours must be between 08:00 AM and 02:00 AM")
    if end_hour <= start_hour:
        raise ValidationError("End time must be after start time")
    return range(start_hour, end_hour)


class SportsService:
    def __init__(self, db: Database):
        self.db = db

    # ------------------------------------------------------------- users
    def register(self, username, phone, password):
        clean_user, clean_phone = User.validate_registration(username, phone, password)
        try:
            self.db.create_user(clean_user, clean_phone, hash_password(password))
        except DuplicateError as error:
            raise ValidationError(str(error))

    def login(self, username, password):
        row = self.db.find_user(username.strip(), hash_password(password))
        if row is None:
            raise ValidationError("Wrong username or password")
        return User(row["id"], row["user_name"], row["role"], row["number"])

    def list_users(self):
        return [User(r["id"], r["user_name"], r["role"], r["number"]) for r in self.db.list_users()]

    def delete_user(self, user_id):
        if not self.db.delete_user(user_id):
            raise ValidationError("This account can't be deleted")

    # ----------------------------------------------------------- pitches
    def list_pitches(self, name_like="", only_available=False):
        rows = self.db.list_pitches(date.today().strftime(DATE_FORMAT), name_like.strip())
        pitches = [Pitch(r["field_name"], r["address"], r["price"], r["image"],
                         r["free"], r["booked"], r["maintenance"]) for r in rows]
        if only_available:
            pitches = [p for p in pitches if p.status == "Available"]
        return pitches

    def get_pitch(self, name):
        name = name.strip().lower()
        return next((p for p in self.list_pitches() if p.name.lower() == name), None)

    def _require_pitch(self, name):
        pitch = self.get_pitch(name)
        if pitch is None:
            raise ValidationError("Select a pitch first")
        return pitch

    @staticmethod
    def save_image(source_path):
        """Copy a picture into the images folder and return its new file name."""
        extension = os.path.splitext(source_path)[1].lower()
        if extension not in (".jpg", ".jpeg", ".png"):
            raise ValidationError("The image must be jpg or png")
        os.makedirs(IMAGES_DIR, exist_ok=True)
        filename = f"{uuid.uuid4().hex}{extension}"
        shutil.copy(source_path, os.path.join(IMAGES_DIR, filename))
        return filename

    @staticmethod
    def image_path(filename):
        """Full path of a saved picture (None if there is none)."""
        if not filename:
            return None
        path = os.path.join(IMAGES_DIR, filename)
        return path if os.path.exists(path) else None

    def _check_new_day(self, date_text):
        day = _parse_date(date_text)
        if day < date.today():
            raise ValidationError("The date can't be in the past")
        return day.strftime(DATE_FORMAT)

    def add_pitch(self, name, address, price_text, date_text, start_hour, end_hour, image_path=None):
        """New pitch with its first hour slots on one day."""
        name, address, price = Pitch.validate(name, address, price_text)
        if self.get_pitch(name):
            raise ValidationError("This pitch name already exists")
        day = self._check_new_day(date_text)
        hours = _hour_range(start_hour, end_hour)
        image = self.save_image(image_path) if image_path else None
        self.db.add_slots(name, address, price, day, hours, image)

    def add_slots(self, name, date_text, start_hour, end_hour):
        """More hour slots for an existing pitch. Returns how many were added."""
        pitch = self._require_pitch(name)
        day = self._check_new_day(date_text)
        hours = _hour_range(start_hour, end_hour)
        added = self.db.add_slots(pitch.name, pitch.address, pitch.price, day, hours)
        if added == 0:
            raise ValidationError("These time slots already exist")
        return added

    def update_pitch(self, old_name, name, address, price_text, image_path=None):
        old = self._require_pitch(old_name)
        name, address, price = Pitch.validate(name, address, price_text)
        other = self.get_pitch(name)
        if other and other.name.lower() != old.name.lower():
            raise ValidationError("This pitch name already exists")

        image = self.save_image(image_path) if image_path else None
        try:
            self.db.update_pitch(old.name, old.address, name, address, price)
        except DuplicateError as error:
            raise ValidationError(str(error))
        if image:
            self.db.set_pitch_image(name, address, image)

    def _future_slots(self, name, states):
        now = datetime.now()
        return [s for s in self.db.pitch_slots(name)
                if s["state"] in states and _slot_start(s["date"], s["time"]) > now]

    def count_future_bookings(self, name):
        return len(self._future_slots(name, (BOOKED,)))

    def delete_pitch(self, name):
        """Delete the pitch with all its slots. Returns the future booked hours that were cancelled."""
        pitch = self._require_pitch(name)
        cancelled = self.count_future_bookings(pitch.name)
        self.db.remove_pitch(pitch.name, pitch.address)
        return cancelled

    def toggle_pitch_status(self, name):
        """Open <-> closed for maintenance. Returns (new_status, cancelled_booked_hours)."""
        pitch = self._require_pitch(name)

        if pitch.status == "Maintenance":
            for slot in self.db.pitch_slots(pitch.name):
                if slot["state"] == MAINTENANCE:
                    self.db.update_state(slot["field_id"], AVAILABLE)
            return "Available", 0

        # close every free slot from today on, and the bookings that haven't started yet
        now, today = datetime.now(), date.today().strftime(DATE_FORMAT)
        to_close = [s for s in self.db.pitch_slots(pitch.name)
                    if s["date"] >= today and (s["state"] == AVAILABLE or
                                               (s["state"] == BOOKED
                                                and _slot_start(s["date"], s["time"]) > now))]
        if not to_close:
            raise ValidationError("This pitch has no upcoming time slots")
        cancelled = 0
        for slot in to_close:
            if slot["state"] == BOOKED:
                cancelled += 1
            self.db.update_state(slot["field_id"], MAINTENANCE)
        return "Maintenance", cancelled

    # ------------------------------------------------- slots of one day
    def day_slots(self, pitch_name, date_text, user_id=None):
        """{hour: status} for hours 8..25. Status: Available / Booked / Your booking /
        Maintenance / Passed / Not open."""
        rows = {int(r["time"][:2]): r for r in self.db.day_slots(pitch_name, date_text)}
        now = datetime.now()
        result = {}
        for hour in range(FIRST_HOUR, LAST_HOUR):
            row = rows.get(hour)
            if row is None:
                result[hour] = "Not open"
            elif row["state"] == MAINTENANCE:
                result[hour] = "Maintenance"
            elif row["state"] == BOOKED:
                result[hour] = "Your booking" if row["booked_by"] == user_id else "Booked"
            elif _slot_start(date_text, row["time"]) <= now:
                result[hour] = "Passed"
            else:
                result[hour] = "Available"
        return result

    def quote_price(self, pitch_name, date_text, start_hour, end_hour):
        """Total price of the hours, or ValidationError if they are not all open."""
        hours = _hour_range(start_hour, end_hour)
        rows = {int(r["time"][:2]): r for r in self.db.day_slots(pitch_name, date_text)}
        if any(hour not in rows for hour in hours):
            raise ValidationError("Not open")
        return sum(rows[hour]["price"] for hour in hours)

    # ---------------------------------------------------------- bookings
    def _status(self, date_text, end_hour):
        end = datetime.strptime(date_text, DATE_FORMAT) + timedelta(hours=end_hour)
        return "Completed" if end <= datetime.now() else "Confirmed"

    def _group(self, rows):
        """Join consecutive hour slots (same user, pitch, day) into Booking objects."""
        rows = sorted(rows, key=lambda r: (r["user_name"], r["field_name"], r["date"], r["time"]))
        bookings, current, last_hour = [], None, None

        for row in rows:
            hour = int(row["time"][:2])
            same = (current is not None and last_hour == hour - 1
                    and (current.user, current.pitch, current.date)
                    == (row["user_name"], row["field_name"], row["date"]))
            if same:
                current.end_hour = hour + 1
                current.price += row["price"]
                current.slots.append((row["field_name"], row["date"], row["time"]))
            else:
                current = Booking(row["field_id"], row["user_name"], row["field_name"], row["address"],
                                  row["date"], hour, hour + 1, row["price"], "Confirmed",
                                  [(row["field_name"], row["date"], row["time"])])
                bookings.append(current)
            last_hour = hour

        for booking in bookings:
            booking.status = self._status(booking.date, booking.end_hour)
        return sorted(bookings, key=lambda b: (b.date, b.start_hour, b.id))

    def list_bookings(self, date_from="", date_to="", pitch_name="", user_text="", start_text=""):
        """Admin search. A cancelled booking frees its slots, so it is not listed anymore."""
        date_from, date_to = date_from.strip(), date_to.strip()
        user_text, start_text = user_text.strip(), start_text.strip()

        if date_from:
            _parse_date(date_from, "Please enter date in YYYY-MM-DD format")
        if date_to:
            _parse_date(date_to, "Please enter date in YYYY-MM-DD format")
        if date_from and date_to and date_from > date_to:
            raise ValidationError("'From' date is after 'To' date")
        if start_text:
            try:
                start_text = datetime.strptime(start_text, "%H:%M").strftime("%H:%M")
            except ValueError:
                raise ValidationError("Please enter time in HH:MM format")

        rows = self.db.search_bookings(
            date_from or None, date_to or None,
            None if pitch_name in ("", "All Pitches") else pitch_name,
            user_text or None)
        bookings = self._group(rows)
        if start_text:
            bookings = [b for b in bookings if b.start == start_text]
        return bookings

    def my_bookings(self, user_id):
        return self._group(self.db.my_bookings(user_id))

    def ensure_cancellable(self, booking):
        if booking.status == "Completed":
            raise ValidationError("Completed bookings cannot be cancelled")

    def cancel_booking(self, booking, user_id=None):
        """user_id=None = admin (cancels any booking), otherwise only the owner's."""
        self.ensure_cancellable(booking)
        results = [self.db.unrent_field(name, day, time, user_id) for name, day, time in booking.slots]
        if not all(results):
            raise ValidationError("This booking is no longer active")

    def validate_booking(self, user_id, pitch_name, date_text, start_hour, end_hour):
        """Check every booking rule. Returns the total price or raises ValidationError."""
        pitch = self.get_pitch(pitch_name)
        if pitch is None:
            raise ValidationError("This pitch does not exist")
        if pitch.status == "Maintenance":
            raise ValidationError("This pitch is closed for maintenance")

        day = _parse_date(date_text, "Invalid date")
        hours = _hour_range(start_hour, end_hour)
        if day < date.today():
            raise ValidationError("Invalid date or time")
        if datetime.combine(day, datetime.min.time()) + timedelta(hours=start_hour) <= datetime.now():
            raise ValidationError("This time has passed")

        rows = {int(r["time"][:2]): r for r in self.db.day_slots(pitch.name, date_text.strip())}
        total = 0
        for hour in hours:
            row = rows.get(hour)
            if row is None:
                raise ValidationError(f"This pitch is not open at {hour_text(hour)}")
            if row["state"] == MAINTENANCE:
                raise ValidationError("This pitch is under maintenance at that time")
            if row["state"] == BOOKED:
                raise ValidationError("This pitch is already booked for that time")
            total += row["price"]
        return total

    def create_booking(self, user_id, pitch_name, date_text, start_hour, end_hour):
        total = self.validate_booking(user_id, pitch_name, date_text, start_hour, end_hour)
        pitch = self.get_pitch(pitch_name)
        times = [f"{hour:02d}:00" for hour in range(start_hour, end_hour)]
        if not self.db.rent_fields(pitch.name, date_text.strip(), times, user_id):
            raise ValidationError("This pitch is already booked for that time")
        return total

    # -------------------------------------------------------- tournament
    def list_teams(self):
        return [Team(r["team_name"], r["stage"], r["scores"]) for r in self.db.list_teams()]

    def add_team(self, name):
        name = Team.validate_name(name)
        if any(team.name.lower() == name.lower() for team in self.list_teams()):
            raise ValidationError("This team already exists.")
        if not self.db.add_team(name):
            raise ValidationError("This team already exists.")

    def set_score(self, name, points_text):
        points_text = points_text.strip()
        if not name:
            raise ValidationError("Select a team first.")
        if not points_text.isdigit():
            raise ValidationError("Points must be a whole number.")
        if not self.db.set_score(name, int(points_text)):
            raise ValidationError("Team not found.")

    def set_stage(self, name, stage):
        if not name:
            raise ValidationError("Select a team first.")
        if stage not in STAGES:
            raise ValidationError("Choose a valid stage.")
        if not self.db.set_stage(name, stage):
            raise ValidationError("Team not found.")

    def delete_team(self, name):
        if not name or not self.db.delete_team(name):
            raise ValidationError("Select a team first.")

    # ----------------------------------------------------------- reports
    def report(self):
        """dict: users, hours, revenue, by_month [(month, hours, revenue)], by_pitch [...]"""
        by_month = [(r[0], r[1], r[2] or 0) for r in self.db.revenue_by_month()]
        by_pitch = [(r[0], r[1], r[2] or 0) for r in self.db.revenue_by_pitch()]
        return {
            "users": self.db.count_users(),
            "hours": sum(r[1] for r in by_month),
            "revenue": sum(r[2] for r in by_month),
            "by_month": by_month,
            "by_pitch": by_pitch,
        }

    # --------------------------------------------------------- first run
    def seed_demo_data(self):
        """Default admin (always) + demo pitches and users on an empty database."""
        self.db.ensure_admin("admin", "01010734654", hash_password("@dm1n"))
        if self.db.list_pitches("0000-00-00"):
            return

        for name, number in (("ahmed", "01000000001"), ("omar", "01000000002")):
            try:
                self.db.create_user(name, number, hash_password("123456"))
            except DuplicateError:
                pass

        today = date.today()
        for name, address, price in (("Football Arena", "Benha", 300),
                                     ("Champions Field", "Cairo", 450),
                                     ("Green Stadium", "Tanta", 250)):
            for offset in range(-1, 8):
                day = (today + timedelta(days=offset)).strftime(DATE_FORMAT)
                self.db.add_slots(name, address, price, day, range(FIRST_HOUR, LAST_HOUR))

        users = {u.username: u.id for u in self.list_users()}
        demo = (("ahmed", "Football Arena", -1, 10, 12), ("omar", "Green Stadium", 3, 18, 20),
                ("ahmed", "Football Arena", 4, 16, 18))
        for username, pitch, offset, start, end in demo:
            day = (today + timedelta(days=offset)).strftime(DATE_FORMAT)
            self.db.rent_fields(pitch, day, [f"{h:02d}:00" for h in range(start, end)], users[username])