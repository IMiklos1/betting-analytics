import math
from database import get_db
from models import Match, Tip

# --- CHAMPION SETTINGS (Derived from Optimization) ---
MARKET = "WINNER"      # 1X2 Only
MIN_ODDS = 2.10        # Contrarian: Only bet if payout is high
MIN_EDGE = 0.15        # Strict: massive advantage required
MIN_GAMES = 5
# -----------------------------------------------------

def poisson_prob(lmbda, k):
    return (math.exp(-lmbda) * math.pow(lmbda, k)) / math.factorial(k)

def run_champion_strategy():
    db = next(get_db())
    print(f"🏆 Initializing CHAMPION Strategy...")
    print(f"   (Market: {MARKET} | Min Odds: {MIN_ODDS} | Min Edge: {MIN_EDGE*100}%)")

    # 1. Clear Old Tips
    db.query(Tip).delete()
    db.commit()

    matches = db.query(Match).order_by(Match.start_time.asc()).all()
    
    # Memory Banks
    team_stats = {} 
    league_globals = {} 
    
    bets_placed = 0

    for m in matches:
        # Init Memory
        if m.league not in league_globals: league_globals[m.league] = {'goals': 0, 'games': 0}
        if m.home_team_id not in team_stats: team_stats[m.home_team_id] = {'s':0, 'c':0, 'g':0}
        if m.away_team_id not in team_stats: team_stats[m.away_team_id] = {'s':0, 'c':0, 'g':0}
        
        h_mem = team_stats[m.home_team_id]
        a_mem = team_stats[m.away_team_id]
        l_glob = league_globals[m.league]

        # PREDICT
        if h_mem['g'] >= MIN_GAMES and a_mem['g'] >= MIN_GAMES and l_glob['games'] > 0:
            
            # Poisson Math
            avg_league = l_glob['goals'] / l_glob['games']
            avg_home = avg_league / 2 * 1.1
            avg_away = avg_league / 2 * 0.9
            
            h_att = (h_mem['s']/h_mem['g']) / avg_home
            h_def = (h_mem['c']/h_mem['g']) / avg_away
            a_att = (a_mem['s']/a_mem['g']) / avg_away
            a_def = (a_mem['c']/a_mem['g']) / avg_home
            
            h_xg = h_att * a_def * avg_home
            a_xg = a_att * h_def * avg_away

            # 1X2 Probabilities
            h_prob, a_prob = 0, 0
            for h in range(6):
                for a in range(6):
                    p = poisson_prob(h_xg, h) * poisson_prob(a_xg, a)
                    if h > a: h_prob += p
                    elif a > h: a_prob += p
            
            # Value Check
            best_pick = None
            pick_prob = 0
            
            if m.odds and isinstance(m.odds, dict):
                try:
                    # Check Home Win
                    h_odd = float(m.odds.get('home', 0))
                    if h_odd >= MIN_ODDS:
                        edge = h_prob - (1/h_odd)
                        if edge > MIN_EDGE:
                            best_pick = "HOME"
                            pick_prob = h_prob
                    
                    # Check Away Win (Only if Home wasn't picked)
                    if not best_pick:
                        a_odd = float(m.odds.get('away', 0))
                        if a_odd >= MIN_ODDS:
                            edge = a_prob - (1/a_odd)
                            if edge > MIN_EDGE:
                                best_pick = "AWAY"
                                pick_prob = a_prob
                except: pass

            # Place Bet
            if best_pick:
                res = "PENDING"
                if m.status == 'FT':
                    home_s = m.full_time_stats['home_score']
                    away_s = m.full_time_stats['away_score']
                    if best_pick == "HOME" and home_s > away_s: res = "WON"
                    elif best_pick == "AWAY" and away_s > home_s: res = "WON"
                    else: res = "LOST"
                
                db.add(Tip(match_id=m.id, market_type="1X2", selection=best_pick, probability=pick_prob, result=res))
                bets_placed += 1

        # UPDATE STATS
        if m.status == 'FT':
            hg = m.full_time_stats.get('home_score', 0)
            ag = m.full_time_stats.get('away_score', 0)
            team_stats[m.home_team_id]['s'] += hg
            team_stats[m.home_team_id]['c'] += ag
            team_stats[m.home_team_id]['g'] += 1
            team_stats[m.away_team_id]['s'] += ag
            team_stats[m.away_team_id]['c'] += hg
            team_stats[m.away_team_id]['g'] += 1
            l_glob['goals'] += (hg + ag)
            l_glob['games'] += 2

    db.commit()
    print("-" * 30)
    print(f"✅ Strategy Executed.")
    print(f"   Bets Placed: {bets_placed}")
    print("-" * 30)

if __name__ == "__main__":
    run_champion_strategy()