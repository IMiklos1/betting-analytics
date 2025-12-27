from database import get_db
from models import Match, Tip
from collections import defaultdict

def run_audit():
    db = next(get_db())
    print("🕵️‍♂️ RUNNING LEAGUE AUDIT...")
    print("-" * 50)

    tips = db.query(Tip).all()
    
    # Storage: {'Premier League': {'profit': 0, 'wins': 0, 'bets': 0}}
    stats = defaultdict(lambda: {'profit': 0.0, 'wins': 0, 'bets': 0})
    
    bet_size = 50.0

    for tip in tips:
        match = db.query(Match).filter(Match.id == tip.match_id).first()
        league = match.league
        
        # Skip if pending or no odds
        if tip.result == "PENDING" or not match.odds:
            continue
            
        # Get Odds
        odds = 0.0
        try:
            if tip.market_type == 'O/U2.5':
                if tip.selection == 'OVER': odds = float(match.odds.get('over25', 0))
                elif tip.selection == 'UNDER': odds = float(match.odds.get('under25', 0))
        except: continue
        
        if odds <= 1.0: continue

        # Update Stats
        stats[league]['bets'] += 1
        
        if tip.result == 'WON':
            profit = (bet_size * odds) - bet_size
            stats[league]['profit'] += profit
            stats[league]['wins'] += 1
        else:
            stats[league]['profit'] -= bet_size

    # Print Report
    print(f"{'LEAGUE':<20} | {'BETS':<6} | {'WIN%':<6} | {'PROFIT/LOSS':<12}")
    print("-" * 50)
    
    total_pl = 0
    
    for league, data in stats.items():
        if data['bets'] == 0: continue
        
        win_rate = (data['wins'] / data['bets']) * 100
        pl = data['profit']
        total_pl += pl
        
        color_start = "\033[92m" if pl > 0 else "\033[91m" # Green/Red
        color_end = "\033[0m"
        
        print(f"{league:<20} | {data['bets']:<6} | {win_rate:<5.1f}% | {color_start}${pl:>.2f}{color_end}")

    print("-" * 50)
    print(f"TOTAL P/L: ${total_pl:.2f}")

if __name__ == "__main__":
    run_audit()