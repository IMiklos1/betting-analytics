import math
from sqlalchemy.orm import Session
from database import get_db
from models import Match, Tip

# --- CONFIGURATION ---
MIN_GAMES_THRESHOLD = 5
MIN_VALUE_EDGE = 0.10  # LOWERED slightly to 10% to find more bets
MAX_ODDS = 4.00        # INCREASED slightly to catch more value
# ---------------------

def calculate_poisson_probability(lmbda, k):
    return (math.exp(-lmbda) * math.pow(lmbda, k)) / math.factorial(k)

def run_rolling_value_strategy():
    db = next(get_db())
    print(f"⏳ Initializing Future-Ready Strategy...")

    # 1. Fetch ALL matches (Removed the 'FT' filter)
    matches = db.query(Match).order_by(Match.start_time.asc()).all()
    
    if not matches:
        print("❌ No matches found.")
        return

    # 2. Clear old tips
    db.query(Tip).delete()
    db.commit()

    # 3. Stats Memory
    team_stats = {} 
    league_total_goals = 0
    league_total_games = 0
    
    bets_placed = 0
    pending_bets = 0
    
    print(f"🔄 Scanning {len(matches)} matches (Past & Future)...")

    for m in matches:
        home_id = m.home_team_id
        away_id = m.away_team_id
        
        # Init memory if new
        if home_id not in team_stats: team_stats[home_id] = {'scored':0, 'conceded':0, 'games':0}
        if away_id not in team_stats: team_stats[away_id] = {'scored':0, 'conceded':0, 'games':0}

        h_memory = team_stats[home_id]
        a_memory = team_stats[away_id]

        # --- PREDICT (If we have enough history) ---
        if (h_memory['games'] >= MIN_GAMES_THRESHOLD and 
            a_memory['games'] >= MIN_GAMES_THRESHOLD and 
            league_total_games > 0):

            # 1. League Averages
            avg_goals_per_game = league_total_goals / league_total_games
            avg_home_goals_league = avg_goals_per_game / 2 * 1.1 
            avg_away_goals_league = avg_goals_per_game / 2 * 0.9

            # 2. Team Strengths
            h_attack = (h_memory['scored'] / h_memory['games']) / avg_home_goals_league
            h_defense = (h_memory['conceded'] / h_memory['games']) / avg_away_goals_league
            a_attack = (a_memory['scored'] / a_memory['games']) / avg_away_goals_league
            a_defense = (a_memory['conceded'] / a_memory['games']) / avg_home_goals_league

            # 3. Expected Goals
            h_xg = h_attack * a_defense * avg_home_goals_league
            a_xg = a_attack * h_defense * avg_away_goals_league

            # 4. Probabilities
            home_prob = 0
            away_prob = 0
            draw_prob = 0
            
            for i in range(6):
                for j in range(6):
                    prob = calculate_poisson_probability(h_xg, i) * calculate_poisson_probability(a_xg, j)
                    if i > j: home_prob += prob
                    elif i < j: away_prob += prob
                    else: draw_prob += prob

            # --- VALUE CHECK ---
            best_selection = None
            highest_edge = -1.0
            
            if m.odds and isinstance(m.odds, dict):
                try:
                    # HOME
                    h_odds = float(m.odds.get('home', 0))
                    if 1.0 < h_odds <= MAX_ODDS: 
                        h_implied = 1 / h_odds
                        h_edge = home_prob - h_implied
                        if h_edge > MIN_VALUE_EDGE and h_edge > highest_edge:
                            best_selection = ("HOME", home_prob)
                            highest_edge = h_edge

                    # AWAY
                    a_odds = float(m.odds.get('away', 0))
                    if 1.0 < a_odds <= MAX_ODDS:
                        a_implied = 1 / a_odds
                        a_edge = away_prob - a_implied
                        if a_edge > MIN_VALUE_EDGE and a_edge > highest_edge:
                            best_selection = ("AWAY", away_prob)
                            highest_edge = a_edge
                except Exception:
                    pass

            # SAVE TIP
            if best_selection:
                sel, prob = best_selection
                
                # Determine Result
                result = "PENDING"
                
                # If the match is finished, check if we won
                if m.status == 'FT':
                    actual_h = m.full_time_stats.get('home_score')
                    actual_a = m.full_time_stats.get('away_score')
                    result = "LOST"
                    if sel == "HOME" and actual_h > actual_a: result = "WON"
                    elif sel == "AWAY" and actual_a > actual_h: result = "WON"
                    elif sel == "DRAW" and actual_h == actual_a: result = "WON"
                    bets_placed += 1
                else:
                    # Future game!
                    pending_bets += 1

                new_tip = Tip(
                    match_id=m.id,
                    market_type="1X2",
                    selection=sel,
                    probability=prob,
                    result=result
                )
                db.add(new_tip)

        # --- UPDATE STATS (ONLY IF MATCH IS FINISHED) ---
        if m.status == 'FT':
            actual_h = m.full_time_stats.get('home_score', 0)
            actual_a = m.full_time_stats.get('away_score', 0)
            
            team_stats[home_id]['scored'] += actual_h
            team_stats[home_id]['conceded'] += actual_a
            team_stats[home_id]['games'] += 1
            
            team_stats[away_id]['scored'] += actual_a
            team_stats[away_id]['conceded'] += actual_h
            team_stats[away_id]['games'] += 1

            league_total_goals += (actual_h + actual_a)
            league_total_games += 2

    db.commit()
    print("-" * 30)
    print(f"✅ Analysis Complete.")
    print(f"   Historical Bets: {bets_placed}")
    print(f"   🔮 FUTURE PREDICTIONS: {pending_bets}")
    print("-" * 30)

if __name__ == "__main__":
    run_rolling_value_strategy()