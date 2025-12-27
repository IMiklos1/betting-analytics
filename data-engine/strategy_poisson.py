import math
from sqlalchemy.orm import Session
from database import get_db, engine
from models import Match, Team, Tip, Base

# --- MATH HELPER ---
def calculate_poisson_probability(lmbda, k):
    """
    Calculates the probability of exactly 'k' goals happening
    when the expected average is 'lmbda'.
    Formula: (e^-lambda * lambda^k) / k!
    """
    return (math.exp(-lmbda) * math.pow(lmbda, k)) / math.factorial(k)

def run_poisson_strategy():
    db = next(get_db())
    print("🧠 Initializing Poisson Model...")

    # 1. FETCH ALL DATA
    matches = db.query(Match).filter(Match.status == 'FT').all()
    if not matches:
        print("❌ No matches found. Run fetch_fixtures.py first!")
        return

    # 2. CALCULATE LEAGUE AVERAGES (The Baseline)
    total_home_goals = 0
    total_away_goals = 0
    total_games = len(matches)

    # We need to track goals per team to calculate strengths
    team_stats = {} # { team_id: { home_goals: 0, home_conceded: 0, home_games: 0, ... } }

    for m in matches:
        stats = m.full_time_stats
        hg = stats.get('home_score', 0)
        ag = stats.get('away_score', 0)
        
        total_home_goals += hg
        total_away_goals += ag

        # Init dictionary if needed
        if m.home_team_id not in team_stats: team_stats[m.home_team_id] = {'hg':0,'hc':0,'h_games':0,'ag':0,'ac':0,'a_games':0}
        if m.away_team_id not in team_stats: team_stats[m.away_team_id] = {'hg':0,'hc':0,'h_games':0,'ag':0,'ac':0,'a_games':0}

        # Update Home Team Stats
        team_stats[m.home_team_id]['hg'] += hg
        team_stats[m.home_team_id]['hc'] += ag
        team_stats[m.home_team_id]['h_games'] += 1
        
        # Update Away Team Stats
        team_stats[m.away_team_id]['ag'] += ag
        team_stats[m.away_team_id]['ac'] += hg
        team_stats[m.away_team_id]['a_games'] += 1

    avg_home_goals_league = total_home_goals / total_games
    avg_away_goals_league = total_away_goals / total_games
    
    print(f"📊 League Averages: Home {avg_home_goals_league:.2f} - Away {avg_away_goals_league:.2f}")

    # 3. GENERATE TIPS
    # First, let's clear old tips so we don't mix strategies
    print("🧹 Clearing old tips...")
    db.query(Tip).delete()
    db.commit()

    correct_predictions = 0
    total_predictions = 0

    print("🔮 Generating new predictions...")
    
    for m in matches:
        home_id = m.home_team_id
        away_id = m.away_team_id
        
        # Get Team Stats
        h_stats = team_stats.get(home_id)
        a_stats = team_stats.get(away_id)
        
        if not h_stats or not a_stats or h_stats['h_games'] == 0 or a_stats['a_games'] == 0:
            continue

        # --- CALCULATE STRENGTHS ---
        # Attack Strength = (Team Scored Avg) / (League Scored Avg)
        h_attack = (h_stats['hg'] / h_stats['h_games']) / avg_home_goals_league
        a_attack = (a_stats['ag'] / a_stats['a_games']) / avg_away_goals_league
        
        # Defense Strength = (Team Conceded Avg) / (League Conceded Avg)
        h_defense = (h_stats['hc'] / h_stats['h_games']) / avg_away_goals_league
        a_defense = (a_stats['ac'] / a_stats['a_games']) / avg_home_goals_league

        # --- EXPECTED GOALS (The Magic Formula) ---
        h_xg = h_attack * a_defense * avg_home_goals_league
        a_xg = a_attack * h_defense * avg_away_goals_league

        # --- PREDICT WINNER ---
        # We simulate all scores from 0-0 to 5-5 to find the win probability
        home_win_prob = 0
        away_win_prob = 0
        draw_prob = 0
        
        for i in range(6): # Home goals 0 to 5
            for j in range(6): # Away goals 0 to 5
                prob = calculate_poisson_probability(h_xg, i) * calculate_poisson_probability(a_xg, j)
                
                if i > j: home_win_prob += prob
                elif i < j: away_win_prob += prob
                else: draw_prob += prob

        # Determine Selection
        if home_win_prob > away_win_prob and home_win_prob > draw_prob:
            selection = "HOME"
            confidence = home_win_prob
        elif away_win_prob > home_win_prob and away_win_prob > draw_prob:
            selection = "AWAY"
            confidence = away_win_prob
        else:
            selection = "DRAW"
            confidence = draw_prob

        # --- RESOLVE THE BET ---
        actual_h = m.full_time_stats.get('home_score')
        actual_a = m.full_time_stats.get('away_score')
        result = "LOST"
        
        if selection == "HOME" and actual_h > actual_a: result = "WON"
        elif selection == "AWAY" and actual_a > actual_h: result = "WON"
        elif selection == "DRAW" and actual_h == actual_a: result = "WON"

        if result == "WON": correct_predictions += 1
        total_predictions += 1

        # Save to DB
        new_tip = Tip(
            match_id=m.id,
            market_type="1X2",
            selection=selection,
            probability=confidence,
            result=result
        )
        db.add(new_tip)

    db.commit()
    
    print("-" * 30)
    print(f"✅ Strategy: POISSON MODEL")
    print(f"📈 Accuracy: {(correct_predictions/total_predictions)*100:.2f}%")
    print("-" * 30)

if __name__ == "__main__":
    run_poisson_strategy()