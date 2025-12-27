from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from database import get_db, engine
from models import Match, Team

# --- CONFIGURATION ---
# We set the games for Dec 26 (Boxing Day)
MATCH_DATE = datetime(2025, 12, 26, 15, 0, 0) # 3:00 PM

# REALISTIC MATCHUPS & ODDS
# Format: (Home, Away, HomeOdds, DrawOdds, AwayOdds)
FIXTURES = [
    ("Manchester City", "Everton", 1.20, 6.50, 13.00),
    ("Liverpool", "Leicester", 1.33, 5.50, 8.50),
    ("Arsenal", "Aston Villa", 1.75, 3.80, 4.20),
    ("Chelsea", "Fulham", 1.55, 4.00, 5.50),
    ("Newcastle", "Nottingham Forest", 1.90, 3.50, 3.80),
    ("Manchester United", "Wolves", 1.65, 3.90, 5.00),
    ("Tottenham", "Southampton", 1.45, 4.50, 6.50),
    ("West Ham", "Brighton", 2.40, 3.40, 2.80),
    ("Brentford", "Crystal Palace", 2.10, 3.30, 3.40),
    ("Bournemouth", "Ipswich Town", 1.85, 3.60, 4.00)
]

def get_team_id(db, name):
    # Mapping for your specific DB names
    NAME_MAP = {
        "Leicester": "Leicester", # Ensure these match your DB exact spelling
        "Ipswich Town": "Ipswich Town" 
    }
    
    # Try exact match
    team = db.query(Team).filter(Team.name == name).first()
    if team: return team.id
    
    # Try mapped match
    mapped = NAME_MAP.get(name)
    if mapped:
        team = db.query(Team).filter(Team.name == mapped).first()
        if team: return team.id

    print(f"❌ Could not find team: {name}")
    return None

def inject():
    db = next(get_db())
    print(f"💉 Injecting {len(FIXTURES)} matches for {MATCH_DATE.date()}...")
    
    count = 0
    for home_name, away_name, h_odd, d_odd, a_odd in FIXTURES:
        h_id = get_team_id(db, home_name)
        a_id = get_team_id(db, away_name)
        
        if not h_id or not a_id:
            continue

        # Check if already exists to prevent duplicates
        exists = db.query(Match).filter(
            Match.home_team_id == h_id,
            Match.away_team_id == a_id,
            Match.start_time == MATCH_DATE
        ).first()

        if exists:
            print(f"   ⚠️ Skipped (Exists): {home_name} vs {away_name}")
            continue

        # Create Match
        # We use negative IDs for the fixtures so they don't clash with API IDs
        fake_id = -abs(hash(home_name + away_name)) % 1000000
        
        new_match = Match(
            api_fixture_id=fake_id,
            home_team_id=h_id,
            away_team_id=a_id,
            start_time=MATCH_DATE,
            status="NS", # Not Started
            odds={
                "home": h_odd,
                "draw": d_odd,
                "away": a_odd
            },
            full_time_stats={}
        )
        db.add(new_match)
        count += 1
        print(f"   ✅ Added: {home_name} vs {away_name}")

    db.commit()
    print("-" * 30)
    print(f"🏁 Done. Injected {count} matches.")

if __name__ == "__main__":
    inject()