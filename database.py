"""Data tier: the SQLite file + SQL only. No business rules and no Tkinter here.

The tables and queries come from the database teammate's code
(accounts / Tour / rent classes), gathered in ONE class as the course
structure asks. Tables (created automatically in sports.db):

  users     id, user_name, number, password, role
  tourments tourment_number, team_name, stage, scores
  fields    one row = ONE hour slot of a pitch on a day
            state: 0 booked / 1 available / 2 under maintenance
            booked_by -> users.id
"""

import os
import sqlite3

DEFAULT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sports.db")

BOOKED, AVAILABLE, MAINTENANCE = 0, 1, 2


class DuplicateError(Exception):
    """A UNIQUE rule of the database was broken (same user name, same slot...)."""


class Database:
    def __init__(self, path=DEFAULT_PATH):
        self.conn = sqlite3.connect(path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.create_tables()

    def create_tables(self):
        with self.conn:
            self.conn.execute("""CREATE TABLE IF NOT EXISTS users (
                                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                                     user_name TEXT NOT NULL UNIQUE,
                                     number TEXT NOT NULL UNIQUE,
                                     password TEXT NOT NULL,
                                     role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')))""")
            self.conn.execute("""CREATE TABLE IF NOT EXISTS tourments (
                                     tourment_number INTEGER PRIMARY KEY AUTOINCREMENT,
                                     team_name TEXT NOT NULL UNIQUE,
                                     stage TEXT NOT NULL DEFAULT 'Group',
                                     scores INTEGER NOT NULL DEFAULT 0)""")
            self.conn.execute("""CREATE TABLE IF NOT EXISTS fields (
                                     field_id INTEGER PRIMARY KEY AUTOINCREMENT,
                                     field_name TEXT NOT NULL,
                                     address TEXT NOT NULL DEFAULT '',
                                     price INTEGER NOT NULL DEFAULT 100,
                                     date TEXT NOT NULL,
                                     time TEXT NOT NULL,
                                     state INTEGER NOT NULL DEFAULT 1 CHECK (state IN (0, 1, 2)),
                                     booked_by INTEGER,
                                     image TEXT,
                                     UNIQUE (field_name, address, date, time),
                                     FOREIGN KEY (booked_by) REFERENCES users(id))""")

    def close(self):
        self.conn.close()

    # ====================================================== accounts
    def create_user(self, user_name, number, password, role="user"):
        """New account. Raises DuplicateError if the name or number is used."""
        try:
            with self.conn:
                self.conn.execute(
                    "INSERT INTO users (user_name, number, password, role) VALUES (?,?,?,?)",
                    (user_name, number, password, role))
        except sqlite3.IntegrityError:
            raise DuplicateError("the user name or number is unavailable")

    def ensure_admin(self, user_name, number, password):
        """Default admin account (does nothing if it already exists)."""
        with self.conn:
            self.conn.execute(
                "INSERT OR IGNORE INTO users (user_name, number, password, role) VALUES (?,?,?,?)",
                (user_name, number, password, "admin"))

    def find_user(self, name, password):
        """Row (id, user_name, number, role) if the login is right, else None."""
        return self.conn.execute(
            "SELECT id, user_name, number, role FROM users WHERE user_name = ? AND password = ?",
            (name, password)).fetchone()

    def list_users(self):
        return self.conn.execute(
            "SELECT id, user_name, number, role FROM users ORDER BY id").fetchall()

    def count_users(self):
        return self.conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    def delete_user(self, user_id):
        """Remove an account (an admin can't be removed). Its booked hours become free again."""
        with self.conn:
            self.conn.execute(
                "UPDATE fields SET state = 1, booked_by = NULL WHERE booked_by = ?", (user_id,))
            cursor = self.conn.execute(
                "DELETE FROM users WHERE id = ? AND role != 'admin'", (user_id,))
        return cursor.rowcount == 1

    # ===================================================== tournament
    def add_team(self, team_name):
        """True if added, False if the name already exists."""
        with self.conn:
            cursor = self.conn.execute(
                "INSERT OR IGNORE INTO tourments (team_name) VALUES (?)", (team_name,))
        return cursor.rowcount == 1

    def list_teams(self):
        """All teams, highest score first."""
        return self.conn.execute(
            "SELECT team_name, stage, scores FROM tourments ORDER BY scores DESC, team_name").fetchall()

    def set_score(self, team_name, score):
        with self.conn:
            cursor = self.conn.execute(
                "UPDATE tourments SET scores = ? WHERE team_name = ?", (score, team_name))
        return cursor.rowcount == 1

    def set_stage(self, team_name, stage):
        with self.conn:
            cursor = self.conn.execute(
                "UPDATE tourments SET stage = ? WHERE team_name = ?", (stage, team_name))
        return cursor.rowcount == 1

    def delete_team(self, team_name):
        with self.conn:
            cursor = self.conn.execute(
                "DELETE FROM tourments WHERE team_name = ?", (team_name,))
        return cursor.rowcount == 1

    # =========================================================== pitches
    def add_slots(self, field_name, address, price, date, hours, image=None):
        """Add hour slots of a pitch on a day. Returns how many were really added
        (an existing slot is ignored). If no image is given, the pitch keeps its old one."""
        if image is None:
            row = self.conn.execute(
                "SELECT image FROM fields WHERE field_name = ? AND address = ? AND image IS NOT NULL LIMIT 1",
                (field_name, address)).fetchone()
            image = row["image"] if row else None

        added = 0
        with self.conn:
            for hour in hours:
                cursor = self.conn.execute(
                    "INSERT OR IGNORE INTO fields (field_name, address, price, date, time, image) "
                    "VALUES (?,?,?,?,?,?)",
                    (field_name, address, price, date, f"{hour:02d}:00", image))
                added += cursor.rowcount
        return added

    def list_pitches(self, today, name_like=""):
        """One row per pitch with counts of its upcoming slots (date >= today)."""
        return self.conn.execute(
            """SELECT field_name, address, MIN(price) AS price, MAX(image) AS image,
                      SUM(CASE WHEN date >= ? AND state = 1 THEN 1 ELSE 0 END) AS free,
                      SUM(CASE WHEN date >= ? AND state = 0 THEN 1 ELSE 0 END) AS booked,
                      SUM(CASE WHEN date >= ? AND state = 2 THEN 1 ELSE 0 END) AS maintenance
               FROM fields WHERE field_name LIKE ?
               GROUP BY field_name, address ORDER BY field_name""",
            (today, today, today, f"%{name_like}%")).fetchall()

    def update_pitch(self, old_name, old_address, name, address, price):
        """Rename / move the pitch (all its slots) and set the new price on its not-booked slots."""
        try:
            with self.conn:
                self.conn.execute(
                    "UPDATE fields SET field_name = ?, address = ? WHERE field_name = ? AND address = ?",
                    (name, address, old_name, old_address))
                self.conn.execute(
                    "UPDATE fields SET price = ? WHERE field_name = ? AND address = ? AND state != 0",
                    (price, name, address))
        except sqlite3.IntegrityError:
            raise DuplicateError("This pitch already has the same time slots")

    def remove_pitch(self, field_name, address=""):
        """Delete a pitch with all its slots. Returns the number of deleted rows."""
        with self.conn:
            cursor = self.conn.execute(
                "DELETE FROM fields WHERE field_name = ? AND address = ?", (field_name, address))
        return cursor.rowcount

    def set_pitch_image(self, field_name, address, filename):
        with self.conn:
            cursor = self.conn.execute(
                "UPDATE fields SET image = ? WHERE field_name = ? AND address = ?",
                (filename, field_name, address))
        return cursor.rowcount > 0

    # ============================================================ slots
    def pitch_slots(self, field_name):
        """Every slot of a pitch: field_id, date, time, state."""
        return self.conn.execute(
            "SELECT field_id, date, time, state FROM fields WHERE field_name = ? ORDER BY date, time",
            (field_name,)).fetchall()

    def day_slots(self, field_name, date):
        """Slots of one pitch on one day."""
        return self.conn.execute(
            "SELECT field_id, time, price, state, booked_by FROM fields "
            "WHERE field_name = ? AND date = ? ORDER BY time", (field_name, date)).fetchall()

    def available_slots(self, field_name, date):
        """Free slots of a pitch on a day: field_id, time, price."""
        return self.conn.execute(
            "SELECT field_id, time, price FROM fields WHERE field_name = ? AND date = ? AND state = 1 "
            "ORDER BY time", (field_name, date)).fetchall()

    def update_state(self, field_id, state):
        """0 booked / 1 available / 2 maintenance. Any state except 0 frees the booking."""
        with self.conn:
            cursor = self.conn.execute(
                "UPDATE fields SET state = ?, booked_by = CASE WHEN ? = 0 THEN booked_by ELSE NULL END "
                "WHERE field_id = ?", (state, state, field_id))
        return cursor.rowcount == 1

    # ========================================================= bookings
    def rent_field(self, field_name, date, time, user_id):
        """Book one slot. True if booked, False if it is taken or doesn't exist."""
        with self.conn:
            cursor = self.conn.execute(
                "UPDATE fields SET state = 0, booked_by = ? "
                "WHERE field_name = ? AND date = ? AND time = ? AND state = 1",
                (user_id, field_name, date, time))
        return cursor.rowcount == 1

    def rent_fields(self, field_name, date, times, user_id):
        """Book several slots of one day in ONE transaction: all of them or none."""
        with self.conn:
            for time in times:
                cursor = self.conn.execute(
                    "UPDATE fields SET state = 0, booked_by = ? "
                    "WHERE field_name = ? AND date = ? AND time = ? AND state = 1",
                    (user_id, field_name, date, time))
                if cursor.rowcount != 1:
                    self.conn.rollback()
                    return False
        return True

    def unrent_field(self, field_name, date, time, user_id=None):
        """Cancel one booked slot. user_id=None (admin) cancels anyone's, otherwise only his own."""
        sql = ("UPDATE fields SET state = 1, booked_by = NULL "
               "WHERE field_name = ? AND date = ? AND time = ? AND state = 0")
        params = [field_name, date, time]
        if user_id is not None:
            sql += " AND booked_by = ?"
            params.append(user_id)
        with self.conn:
            cursor = self.conn.execute(sql, params)
        return cursor.rowcount == 1

    _BOOKING_COLUMNS = """SELECT f.field_id, f.field_name, f.address, f.date, f.time, f.price,
                                 u.user_name, f.booked_by AS user_id
                          FROM fields f JOIN users u ON u.id = f.booked_by
                          WHERE f.state = 0"""

    def my_bookings(self, user_id):
        return self.conn.execute(
            self._BOOKING_COLUMNS + " AND f.booked_by = ? ORDER BY f.date, f.time", (user_id,)).fetchall()

    def search_bookings(self, date_from=None, date_to=None, field_name=None, user_name=None):
        """All booked slots with filters (a filter that is None is ignored)."""
        sql, params = self._BOOKING_COLUMNS, []
        if date_from:
            sql += " AND f.date >= ?"
            params.append(date_from)
        if date_to:
            sql += " AND f.date <= ?"
            params.append(date_to)
        if field_name:
            sql += " AND f.field_name = ?"
            params.append(field_name)
        if user_name:
            sql += " AND u.user_name LIKE ?"
            params.append(f"%{user_name}%")
        return self.conn.execute(sql + " ORDER BY f.date, f.time", params).fetchall()

    # ========================================================= reports
    def revenue_by_month(self):
        return self.conn.execute(
            "SELECT substr(date, 1, 7) AS month, COUNT(*), SUM(price) "
            "FROM fields WHERE state = 0 GROUP BY month ORDER BY month").fetchall()

    def revenue_by_pitch(self):
        return self.conn.execute(
            "SELECT field_name, COUNT(*), SUM(price) FROM fields WHERE state = 0 "
            "GROUP BY field_name ORDER BY SUM(price) DESC").fetchall()