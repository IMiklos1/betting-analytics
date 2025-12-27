from database import get_db
from models import Team

db = next(get_db())
teams = db.query(Team).order_by(Team.name).all()

print("--- TEAM NAMES IN DB ---")
for t in teams:
    print(f"'{t.name}'")
print("------------------------")