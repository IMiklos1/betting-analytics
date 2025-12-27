import ssl
import pandas as pd
from datetime import datetime
from sqlalchemy.orm import Session
from database import get_db
from models import Match, Team

ssl._create_default_https_context = ssl._create_unverified_context

# --- MULTI-LEAGUE CONFIGURATION ---
# We download the current 25/26 season for 5 major leagues
BASE_URL = "https://www.football-data.co.uk/mmz4281/2526/"

LEAGUES = {
    "Premier League": "E0.csv",
    "La Liga": "SP1.csv",
    "Bundesliga": "D1.csv",
    "Serie A": "I1.csv",
    "Ligue 1": "F1.csv"
}

# Simplified Mapping (You can add more as you find errors)
# The script will auto-create teams, so we just map the tricky ones.
TEAM_MAPPING = {
    "Man City": "Manchester City",
    "Man United": "Manchester United",
    "Spurs": "Tottenham",
    "Atletico Madrid": "Ath Madrid", 
    "Inter": "Inter Milan",
    "Milan": "AC Milan",
    "Leverkusen": "Bayer Leverkusen",
    "Bayern Munich": "Bayern Munchen",
    "PSG": "Paris SG"
}

def normalize_name(name):
    return TEAM_MAPPING.get(name, name)

def get_or_create_team(db, name):
    team = db.query(Team).filter(Team.name == name).first()
    if not team:
        fake_id = -abs(hash(name)) % 1000000 
        team = Team(name=name, api_id=fake_id)
        db.add(team)
        db.commit()
        db.refresh(team)
    return team

def run_import():
    db = next(get_db())
    print(f"🌍 Starting Global Import (Big 5 Leagues)...")

    for league_name, filename in LEAGUES.items():
        url = BASE_URL + filename
        print(f"\n📥 Processing {league_name} ({url})...")
        
        try:
            df = pd.read_csv(url)
        except Exception as e:
            print(f"   ❌ Failed to download {league_name}: {e}")
            continue
            
        print(f"   📊 Found {len(df)} matches.")
        
        count = 0
        for index, row in df.iterrows():
            # Basic Validation
            if pd.isna(row.get('HomeTeam')) or pd.isna(row.get('Date')):
                continue

            home_name = normalize_name(row['HomeTeam'])
            away_name = normalize_name(row['AwayTeam'])
            
            try:
                match_date = datetime.strptime(row['Date'], "%d/%m/%Y")
            except:
                continue

            # Odds (Includes 1X2 and Over/Under)
            odds_data = {
                "home": row.get('B365H', 0),
                "draw": row.get('B365D', 0),
                "away": row.get('B365A', 0),
                "over25": row.get('B365>2.5', 0),
                "under25": row.get('B365<2.5', 0)
            }

            # Stats (Goals)
            status = 'FT' if not pd.isna(row.get('FTHG')) else 'NS'
            home_score = int(row['FTHG']) if status == 'FT' else 0
            away_score = int(row['FTAG']) if status == 'FT' else 0

            # --- NEW: ADVANCED STATS ---
            # HST = Home Shots on Target, HC = Home Corners
            h_shots = int(row.get('HST', 0)) if not pd.isna(row.get('HST')) else 0
            a_shots = int(row.get('AST', 0)) if not pd.isna(row.get('AST')) else 0
            h_corners = int(row.get('HC', 0)) if not pd.isna(row.get('HC')) else 0
            a_corners = int(row.get('AC', 0)) if not pd.isna(row.get('AC')) else 0
            # ---------------------------

            # DB Sync
            home_team = get_or_create_team(db, home_name)
            away_team = get_or_create_team(db, away_name)

            # Unique Match ID based on Date + Teams (Hash)
            # We use a distinct ID logic so leagues don't clash
            unique_hash = abs(hash(f"{league_name}{home_name}{away_name}{match_date}")) % 2000000
            
            match = db.query(Match).filter(Match.api_fixture_id == -unique_hash).first()
            
            payload = {"home_score": home_score, "away_score": away_score}
            
            if match:
                match.odds = odds_data
                match.status = status
                match.full_time_stats = payload
                match.league = league_name # Update League
                # UPDATE STATS
                match.home_shots = h_shots
                match.away_shots = a_shots
                match.home_corners = h_corners
                match.away_corners = a_corners
            else:
                new_match = Match(
                    api_fixture_id= -unique_hash,
                    league=league_name, # Save League
                    home_team_id=home_team.id,
                    away_team_id=away_team.id,
                    start_time=match_date,
                    status=status,
                    full_time_stats=payload,
                    odds=odds_data,
                    # INSERT STATS
                    home_shots=h_shots,
                    away_shots=a_shots,
                    home_corners=h_corners,
                    away_corners=a_corners
                )
                db.add(new_match)
                count += 1
        
        db.commit()
        print(f"   ✅ Synced {count} new/updated matches for {league_name}")

if __name__ == "__main__":
    run_import()