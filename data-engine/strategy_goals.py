import math
from database import get_db
from models import Match, Tip

MIN_GAMES = 5
MIN_EDGE = 0.05
MIN_ODDS = 1.80 

def poisson_prob(lmbda, k):
    return (math.exp(-lmbda) * math.pow(lmbda, k)) / math.factorial(k)

def run_goals_strategy():
    db = next(get_db())
    print(f"⚽️ Initializing MULTI-LEAGUE Strategy...")
    
    # clear old
    # db.query(Tip).delete()
    # db.commit()

    # Get distinct leagues
    leagues = db.query(Match.league).distinct().all()
    leagues = [l[0] for l in leagues] # Clean list
    
    total_bets = 0

    for league_name in leagues:
        print(f"   📊 Analyzing: {league_name}")
        
        # Fetch ONLY matches for this league
        matches = db.query(Match).filter(Match.league == league_name).order_by(Match.start_time.asc()).all()
        
        team_stats = {} 
        league_goals = 0
        league_games = 0
        
        for m in matches:
            h_id, a_id = m.home_team_id, m.away_team_id
            
            if h_id not in team_stats: team_stats[h_id] = {'scored':0, 'conceded':0, 'games':0}
            if a_id not in team_stats: team_stats[a_id] = {'scored':0, 'conceded':0, 'games':0}
            
            h_mem = team_stats[h_id]
            a_mem = team_stats[a_id]

            # PREDICT
            if h_mem['games'] >= MIN_GAMES and a_mem['games'] >= MIN_GAMES and league_games > 0:
                
                # League Specific Averages
                avg_league = league_goals / league_games
                avg_home = avg_league / 2 * 1.1
                avg_away = avg_league / 2 * 0.9
                
                h_att = (h_mem['scored']/h_mem['games']) / avg_home
                h_def = (h_mem['conceded']/h_mem['games']) / avg_away
                a_att = (a_mem['scored']/a_mem['games']) / avg_away
                a_def = (a_mem['conceded']/a_mem['games']) / avg_home
                
                h_xg = h_att * a_def * avg_home
                a_xg = a_att * h_def * avg_away
                
                # Probabilities
                prob_under = 0
                for h in range(3):
                    for a in range(3):
                        if h + a <= 2:
                            prob_under += (poisson_prob(h_xg, h) * poisson_prob(a_xg, a))
                prob_over = 1.0 - prob_under
                
                # Value Check
                if m.odds and isinstance(m.odds, dict):
                    try:
                        # Over 2.5
                        odds_o = float(m.odds.get('over25', 0))
                        if odds_o >= MIN_ODDS and (prob_over - (1/odds_o)) > MIN_EDGE:
                            res = "PENDING"
                            if m.status == 'FT':
                                score = m.full_time_stats['home_score'] + m.full_time_stats['away_score']
                                res = "WON" if score > 2.5 else "LOST"
                            
                            db.add(Tip(match_id=m.id, market_type="O/U2.5", selection="OVER", probability=prob_over, result=res))
                            total_bets += 1

                        # Under 2.5
                        odds_u = float(m.odds.get('under25', 0))
                        if odds_u >= MIN_ODDS and (prob_under - (1/odds_u)) > MIN_EDGE:
                            res = "PENDING"
                            if m.status == 'FT':
                                score = m.full_time_stats['home_score'] + m.full_time_stats['away_score']
                                res = "WON" if score < 2.5 else "LOST"
                            
                            db.add(Tip(match_id=m.id, market_type="O/U2.5", selection="UNDER", probability=prob_under, result=res))
                            total_bets += 1
                    except: pass

            # UPDATE STATS
            if m.status == 'FT':
                hg = m.full_time_stats.get('home_score', 0)
                ag = m.full_time_stats.get('away_score', 0)
                
                team_stats[h_id]['scored'] += hg
                team_stats[h_id]['conceded'] += ag
                team_stats[h_id]['games'] += 1
                
                team_stats[a_id]['scored'] += ag
                team_stats[a_id]['conceded'] += hg
                team_stats[a_id]['games'] += 1
                
                league_goals += (hg + ag)
                league_games += 2

    db.commit()
    print(f"✅ Generated {total_bets} bets across all leagues.")

if __name__ == "__main__":
    run_goals_strategy()