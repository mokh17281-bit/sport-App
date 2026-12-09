"""Entry point: wires the three tiers together."""

from database import Database      # Data tier
from service import SportsService  # Logic tier
from gui import App                # Presentation tier


def main():
    db = Database()                # creates sports.db automatically
    service = SportsService(db)
    service.seed_demo_data()       # admin account + demo data (first run only)
    app = App(service)
    app.mainloop()
    db.close()


if __name__ == "__main__":
    main()