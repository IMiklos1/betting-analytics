import math
from sqlalchemy.orm import Session
from database import get_db
from models import Match, Tip

# --- CONFIGURATION ---
MIN_GAMES_THRESHOLD = 5  # We need to watch 5 games per team before betting
# ---------------------

def calculate_poisson_probability(lmbda, k):
    return (math.exp(-lmbda) * math.pow(lmbda, k)) / math.factorial(k)

def run_rolling_strategy():
    db = next(get_db())
    print("⏳ Initializing Rolling Window Backtest...")

    # 1. Fetch matches SORTED BY DATE (Crucial!)
    matches = db.query(Match).filter(Match.status == 'FT').order_by(Match.start_time.asc()).all()
    
    if not matches:
        print("❌ No matches found.")
        return

    # 2. Clear old tips
    db.query(Tip).delete()
    db.commit()

    # 3. Initialize "The Robot's Memory"
    # We track running totals
    team_stats = {} 
    # Structure: { team_id: { 'scored': 0, 'conceded': 0, 'games': 0 } }
    
    league_total_goals = 0
    league_total_games = 0
    
    predictions_made = 0
    correct_predictions = 0

    print(f"🔄 Processing {len(matches)} matches chronologically...")

    for m in matches:
        home_id = m.home_team_id
        away_id = m.away_team_id
        
        # Ensure teams exist in memory
        if home_id not in team_stats: team_stats[home_id] = {'scored':0, 'conceded':0, 'games':0}
        if away_id not in team_stats: team_stats[away_id] = {'scored':0, 'conceded':0, 'games':0}

        h_memory = team_stats[home_id]
        a_memory = team_stats[away_id]

        # --- STEP A: PREDICT (Before looking at the result) ---
        # Only bet if we have enough data and the league has established an average
        if (h_memory['games'] >= MIN_GAMES_THRESHOLD and 
            a_memory['games'] >= MIN_GAMES_THRESHOLD and 
            league_total_games > 0):

            # 1. Calculate Rolling League Average
            # We assume home/away goals are roughly equal for simplicity in rolling calc, 
            # or you can split league_home_goals / league_away_goals if you want 100% precision.
            avg_goals_per_game = league_total_goals / league_total_games
            # Split roughly 55/45 for Home/Away bias roughly
            avg_home_goals_league = avg_goals_per_game / 2 * 1.1 
            avg_away_goals_league = avg_goals_per_game / 2 * 0.9

            # 2. Calculate Team Strengths (Rolling)
            h_attack = (h_memory['scored'] / h_memory['games']) / avg_home_goals_league
            h_defense = (h_memory['conceded'] / h_memory['games']) / avg_away_goals_league
            
            a_attack = (a_memory['scored'] / a_memory['games']) / avg_away_goals_league
            a_defense = (a_memory['conceded'] / a_memory['games']) / avg_home_goals_league

            # 3. Expected Goals
            h_xg = h_attack * a_defense * avg_home_goals_league
            a_xg = a_attack * h_defense * avg_away_goals_league

            # 4. Poisson Simulation
            home_win_prob = 0
            away_win_prob = 0
            draw_prob = 0
            
            for i in range(6):
                for j in range(6):
                    prob = calculate_poisson_probability(h_xg, i) * calculate_poisson_probability(a_xg, j)
                    if i > j: home_win_prob += prob
                    elif i < j: away_win_prob += prob
                    else: draw_prob += prob

            # 5. Make Selection
            if home_win_prob > away_win_prob and home_win_prob > draw_prob:
                selection = "HOME"
                confidence = home_win_prob
            elif away_win_prob > home_win_prob and away_win_prob > draw_prob:
                selection = "AWAY"
                confidence = away_win_prob
            else:
                selection = "DRAW"
                confidence = draw_prob

            # 6. Check Result
            actual_h = m.full_time_stats.get('home_score')
            actual_a = m.full_time_stats.get('away_score')
            
            result = "LOST"
            if selection == "HOME" and actual_h > actual_a: result = "WON"
            elif selection == "AWAY" and actual_a > actual_h: result = "WON"
            elif selection == "DRAW" and actual_h == actual_a: result = "WON"

            if result == "WON": correct_predictions += 1
            predictions_made += 1

            # Save Tip
            new_tip = Tip(
                match_id=m.id,
                market_type="1X2",
                selection=selection,
                probability=confidence,
                result=result
            )
            db.add(new_tip)

        # --- STEP B: UPDATE STATS (After the match is "finished") ---
        actual_h = m.full_time_stats.get('home_score', 0)
        actual_a = m.full_time_stats.get('away_score', 0)

        # Update Home Team
        h_memory['scored'] += actual_h
        h_memory['conceded'] += actual_a
        h_memory['games'] += 1

        # Update Away Team
        a_memory['scored'] += actual_a
        a_memory['conceded'] += actual_h
        a_memory['games'] += 1

        # Update League Global
        league_total_goals += (actual_h + actual_a)
        league_total_games += 2 # Two teams played

    db.commit()
    
    if predictions_made > 0:
        print("-" * 30)
        print(f"✅ Strategy: ROLLING POISSON (Min Games: {MIN_GAMES_THRESHOLD})")
        print(f"📊 Bets Placed: {predictions_made}")
        print(f"📈 Real Accuracy: {(correct_predictions/predictions_made)*100:.2f}%")
        print("-" * 30)
    else:
        print("No predictions made (Not enough data?)")

if __name__ == "__main__":
    run_rolling_strategy()