import math
from collections import deque
from database import get_db
from models import Match, Tip

# --- CONFIGURATION ---
MIN_GAMES = 5
MIN_EDGE = 0.05 
MIN_ODDS = 1.70  # Slightly lower allowed because the Trend Filter protects us
WINDOW_SIZE = 10 # Look at the last 10 bets per league
MIN_WIN_RATE = 0.40 # If recent win rate drops below 40%, STOP betting on this league
# ---------------------

def poisson_prob(lmbda, k):
    return (math.exp(-lmbda) * math.pow(lmbda, k)) / math.factorial(k)

def run_dynamic_strategy():
    db = next(get_db())
    print(f"🧠 Initializing DYNAMIC HEDGE FUND Strategy...")
    print(f"   (Circuit Breaker: Last {WINDOW_SIZE} bets < {MIN_WIN_RATE*100}% Win Rate -> STOP)")

    # 1. Clear Old Tips to re-simulate
    db.query(Tip).delete()
    db.commit()

    # 2. Fetch all matches chronologically
    matches = db.query(Match).order_by(Match.start_time.asc()).all()
    
    # 3. Memory Banks
    team_stats = {} 
    league_globals = {} # { 'Premier League': {goals: 0, games: 0} }
    
    # The "Ghost Ledger" (Tracks recent performance per league)
    # Format: { 'Premier League': deque([1, 0, 1, 1, 0...], maxlen=10) } 
    # 1 = Win, 0 = Loss
    league_trends = {} 

    real_bets_placed = 0
    bets_skipped_by_circuit_breaker = 0

    for m in matches:
        # Init League Memory
        if m.league not in league_globals:
            league_globals[m.league] = {'goals': 0, 'games': 0}
            league_trends[m.league] = deque(maxlen=WINDOW_SIZE)
        
        # Init Team Memory
        if m.home_team_id not in team_stats: team_stats[m.home_team_id] = {'scored':0, 'conceded':0, 'games':0}
        if m.away_team_id not in team_stats: team_stats[m.away_team_id] = {'scored':0, 'conceded':0, 'games':0}
        
        h_mem = team_stats[m.home_team_id]
        a_mem = team_stats[m.away_team_id]
        l_glob = league_globals[m.league]

        # --- STEP 1: PREDICT (Paper Trade) ---
        prediction = None
        prob_val = 0
        selection = ""
        market = ""

        if h_mem['games'] >= MIN_GAMES and a_mem['games'] >= MIN_GAMES and l_glob['games'] > 0:
            
            # Poisson Math
            avg_league = l_glob['goals'] / l_glob['games']
            avg_home = avg_league / 2 * 1.1
            avg_away = avg_league / 2 * 0.9
            
            h_att = (h_mem['scored']/h_mem['games']) / avg_home
            h_def = (h_mem['conceded']/h_mem['games']) / avg_away
            a_att = (a_mem['scored']/a_mem['games']) / avg_away
            a_def = (a_mem['conceded']/a_mem['games']) / avg_home
            
            h_xg = h_att * a_def * avg_home
            a_xg = a_att * h_def * avg_away
            
            # Calc Probabilities (Over/Under 2.5)
            prob_under = 0
            for h in range(3):
                for a in range(3):
                    if h + a <= 2: prob_under += (poisson_prob(h_xg, h) * poisson_prob(a_xg, a))
            prob_over = 1.0 - prob_under
            
            # Find Value
            if m.odds and isinstance(m.odds, dict):
                try:
                    # Check Over
                    o_odds = float(m.odds.get('over25', 0))
                    if o_odds >= MIN_ODDS and (prob_over - (1/o_odds)) > MIN_EDGE:
                        prediction = "OVER"
                        prob_val = prob_over
                        market = "O/U2.5"
                    
                    # Check Under (Only if we haven't picked Over)
                    if not prediction:
                        u_odds = float(m.odds.get('under25', 0))
                        if u_odds >= MIN_ODDS and (prob_under - (1/u_odds)) > MIN_EDGE:
                            prediction = "UNDER"
                            prob_val = prob_under
                            market = "O/U2.5"
                except: pass

        # --- STEP 2: CHECK CIRCUIT BREAKER ---
        if prediction:
            # Check the trend for this league
            recent_results = league_trends[m.league]
            
            # Default to "Green Light" if not enough data yet (less than 5 bets)
            is_healthy = True 
            if len(recent_results) >= 5:
                win_rate = sum(recent_results) / len(recent_results)
                if win_rate < MIN_WIN_RATE:
                    is_healthy = False
            
            # Determine "Real" vs "Ghost" Result
            actual_result = "PENDING"
            paper_win = 0 # For updating the trend
            
            if m.status == 'FT':
                total_goals = m.full_time_stats['home_score'] + m.full_time_stats['away_score']
                if prediction == "OVER":
                    paper_win = 1 if total_goals > 2.5 else 0
                else:
                    paper_win = 1 if total_goals < 2.5 else 0
                
                # Update the Trend Memory (The Ghost Ledger)
                league_trends[m.league].append(paper_win)
                
                actual_result = "WON" if paper_win == 1 else "LOST"

            # --- STEP 3: EXECUTE ---
            if is_healthy:
                # PLACE REAL BET
                db.add(Tip(match_id=m.id, market_type=market, selection=prediction, probability=prob_val, result=actual_result))
                real_bets_placed += 1
            else:
                # SKIP BET (But we still tracked the result in league_trends above!)
                bets_skipped_by_circuit_breaker += 1

        # --- UPDATE STATS ---
        if m.status == 'FT':
            hg = m.full_time_stats.get('home_score', 0)
            ag = m.full_time_stats.get('away_score', 0)
            
            team_stats[m.home_team_id]['scored'] += hg
            team_stats[m.home_team_id]['conceded'] += ag
            team_stats[m.home_team_id]['games'] += 1
            
            team_stats[m.away_team_id]['scored'] += ag
            team_stats[m.away_team_id]['conceded'] += hg
            team_stats[m.away_team_id]['games'] += 1
            
            l_glob['goals'] += (hg + ag)
            l_glob['games'] += 2

    db.commit()
    print("-" * 30)
    print(f"✅ Dynamic Simulation Complete.")
    print(f"   💰 Real Bets Placed: {real_bets_placed}")
    print(f"   🛡️  Bets Skipped (Cold Trend): {bets_skipped_by_circuit_breaker}")
    print("-" * 30)

if __name__ == "__main__":
    run_dynamic_strategy()