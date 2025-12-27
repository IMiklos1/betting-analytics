import math
from database import get_db
from models import Match

def poisson_prob(lmbda, k):
    return (math.exp(-lmbda) * math.pow(lmbda, k)) / math.factorial(k)

def run_optimization():
    db = next(get_db())
    print("🚀 STARTING HYPERPARAMETER GRID SEARCH...")
    print("   (Testing 27 different strategies against historical data)")
    print("-" * 65)
    print(f"{'ODDS':<6} | {'EDGE':<6} | {'MARKET':<8} | {'BETS':<5} | {'WIN%':<6} | {'PROFIT':<10}")
    print("-" * 65)

    matches = db.query(Match).order_by(Match.start_time.asc()).all()
    
    test_odds = [1.50, 1.80, 2.10]
    test_edges = [0.05, 0.10, 0.15]
    test_markets = ["GOALS", "WINNER"] 

    best_config = None
    max_profit = -999999

    for mkt in test_markets:
        for odds_thresh in test_odds:
            for edge_thresh in test_edges:
                
                bankroll = 0 
                bets = 0
                wins = 0
                
                # Reset Stats Memory for each run
                team_stats = {}
                league_globals = {}

                for m in matches:
                    # Init Memory
                    if m.league not in league_globals: league_globals[m.league] = {'goals': 0, 'games': 0}
                    if m.home_team_id not in team_stats: team_stats[m.home_team_id] = {'s':0, 'c':0, 'g':0}
                    if m.away_team_id not in team_stats: team_stats[m.away_team_id] = {'s':0, 'c':0, 'g':0}
                    
                    h_mem = team_stats[m.home_team_id]
                    a_mem = team_stats[m.away_team_id]
                    l_glob = league_globals[m.league] # <--- Shortcut created here

                    # Predict
                    if h_mem['g'] >= 5 and a_mem['g'] >= 5 and l_glob['games'] > 0:
                        
                        avg_league = l_glob['goals'] / l_glob['games']
                        avg_home = avg_league / 2 * 1.1
                        avg_away = avg_league / 2 * 0.9
                        
                        h_att = (h_mem['s']/h_mem['g']) / avg_home
                        h_def = (h_mem['c']/h_mem['g']) / avg_away
                        a_att = (a_mem['s']/a_mem['g']) / avg_away
                        a_def = (a_mem['c']/a_mem['g']) / avg_home
                        
                        h_xg = h_att * a_def * avg_home
                        a_xg = a_att * h_def * avg_away

                        prob = 0
                        sel_odds = 0
                        result = 0 
                        
                        if mkt == "GOALS":
                            prob_under = 0
                            for h in range(3):
                                for a in range(3):
                                    if h+a <= 2: prob_under += (poisson_prob(h_xg, h) * poisson_prob(a_xg, a))
                            prob_over = 1.0 - prob_under
                            
                            if m.odds and isinstance(m.odds, dict):
                                try:
                                    o = float(m.odds.get('over25', 0))
                                    if o >= odds_thresh and (prob_over - (1/o)) > edge_thresh:
                                        sel_odds = o
                                        score = m.full_time_stats['home_score'] + m.full_time_stats['away_score']
                                        result = 1 if score > 2.5 else -1
                                    
                                    if result == 0:
                                        u = float(m.odds.get('under25', 0))
                                        if u >= odds_thresh and (prob_under - (1/u)) > edge_thresh:
                                            sel_odds = u
                                            score = m.full_time_stats['home_score'] + m.full_time_stats['away_score']
                                            result = 1 if score < 2.5 else -1
                                except: pass
                        
                        elif mkt == "WINNER":
                            h_prob, a_prob, d_prob = 0, 0, 0
                            for h in range(6):
                                for a in range(6):
                                    p = poisson_prob(h_xg, h) * poisson_prob(a_xg, a)
                                    if h>a: h_prob+=p
                                    elif a>h: a_prob+=p
                                    else: d_prob+=p
                            
                            if m.odds and isinstance(m.odds, dict):
                                try:
                                    ho = float(m.odds.get('home', 0))
                                    if ho >= odds_thresh and (h_prob - (1/ho)) > edge_thresh:
                                        sel_odds = ho
                                        result = 1 if m.full_time_stats['home_score'] > m.full_time_stats['away_score'] else -1
                                    if result == 0:
                                        ao = float(m.odds.get('away', 0))
                                        if ao >= odds_thresh and (a_prob - (1/ao)) > edge_thresh:
                                            sel_odds = ao
                                            result = 1 if m.full_time_stats['away_score'] > m.full_time_stats['home_score'] else -1
                                except: pass

                        if result != 0:
                            bets += 1
                            if result == 1:
                                wins += 1
                                bankroll += (50 * sel_odds) - 50
                            else:
                                bankroll -= 50

                    # Update Memory
                    if m.status == 'FT':
                        hg = m.full_time_stats.get('home_score', 0)
                        ag = m.full_time_stats.get('away_score', 0)
                        team_stats[m.home_team_id]['s'] += hg
                        team_stats[m.home_team_id]['c'] += ag
                        team_stats[m.home_team_id]['g'] += 1
                        team_stats[m.away_team_id]['s'] += ag
                        team_stats[m.away_team_id]['c'] += hg
                        team_stats[m.away_team_id]['g'] += 1
                        
                        # --- FIX IS HERE ---
                        # Was: l_glob[m.league]['goals']
                        # Now: l_glob['goals']
                        l_glob['goals'] += (hg+ag)
                        l_glob['games'] += 2
                
                win_rate = (wins/bets*100) if bets > 0 else 0
                color = "\033[92m" if bankroll > 0 else "\033[91m"
                end = "\033[0m"
                
                print(f"{odds_thresh:<6} | {edge_thresh:<6} | {mkt:<8} | {bets:<5} | {win_rate:<5.1f}% | {color}${bankroll:>.2f}{end}")
                
                if bankroll > max_profit:
                    max_profit = bankroll
                    best_config = (mkt, odds_thresh, edge_thresh)

    print("-" * 65)
    print(f"🏆 BEST STRATEGY: {best_config} with profit ${max_profit:.2f}")

if __name__ == "__main__":
    run_optimization()