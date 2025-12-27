import os
import requests
from datetime import datetime
from dotenv import load_dotenv
from sqlalchemy.orm import Session
from database import get_db
from models import Team, Match

load_dotenv(dotenv_path="../.env")
API_KEY = os.getenv("FOOTBALL_API_KEY")

# --- TIME MACHINE CONFIGURATION ---
LEAGUE_ID = 39   # Premier League
SEASON = 2023    # The 2023-2024 Season
FROM_DATE = "2023-08-05" # Season start
TO_DATE = "2023-08-30"   # First month of games
# ----------------------------------

def get_or_create_team(db: Session, team_data):
    team = db.query(Team).filter(Team.api_id == team_data['id']).first()
    if not team:
        print(f"   Constructor: Creating new team: {team_data['name']}")
        team = Team(name=team_data['name'], api_id=team_data['id'])
        db.add(team)
        db.commit()
        db.refresh(team)
    return team

def fetch_fixtures():
    print(f"⏳ Time Machine: Fetching matches from {SEASON} season ({FROM_DATE} to {TO_DATE})...")

    url = "https://v3.football.api-sports.io/fixtures"
    querystring = {
        "league": str(LEAGUE_ID),
        "season": str(SEASON),
        # "from": FROM_DATE,
        # "to": TO_DATE
    }

    headers = {
        "x-apisports-key": API_KEY
    }

    try:
        response = requests.get(url, headers=headers, params=querystring)
        response.raise_for_status()
        data = response.json()
    except requests.exceptions.RequestException as e:
        print(f"❌ Connection Error: {e}")
        return

    if "errors" in data and data["errors"]:
        print("❌ API Error:", data["errors"])
        return
    
    if data['results'] == 0:
        print("ℹ️ No matches found. Check your dates.")
        return

    db = next(get_db())
    print(f"✅ Received {data['results']} matches. Processing...")

    for fixture in data['response']:
        fixture_info = fixture['fixture']
        teams_info = fixture['teams']
        score_info = fixture['score'] # We get the scores now!
        
        home_team = get_or_create_team(db, teams_info['home'])
        away_team = get_or_create_team(db, teams_info['away'])

        # Check existing
        existing_match = db.query(Match).filter(Match.api_fixture_id == fixture_info['id']).first()
        if existing_match:
            print(f"   Skipping match {fixture_info['id']}")
            continue

        print(f"   Saving: {home_team.name} vs {away_team.name} (Result: {score_info['fulltime']['home']}-{score_info['fulltime']['away']})")
        
        match_date = datetime.fromisoformat(fixture_info['date'].replace('Z', '+00:00'))

        # Prepare the stats JSON
        # Since these are finished games, we have the scores instantly
        stats_payload = {
            "home_score": score_info['fulltime']['home'],
            "away_score": score_info['fulltime']['away'],
            "halftime_score": score_info['halftime']
        }

        new_match = Match(
            api_fixture_id=fixture_info['id'],
            home_team_id=home_team.id,
            away_team_id=away_team.id,
            start_time=match_date,
            status=fixture_info['status']['short'], # Should be 'FT' (Full Time)
            full_time_stats=stats_payload
        )
        
        db.add(new_match)
    
    db.commit()
    print("🏁 Done! Historical data loaded.")

if __name__ == "__main__":
    fetch_fixtures()