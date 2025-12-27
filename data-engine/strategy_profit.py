from database import get_db
from models import Match, Tip

def run_profit_simulation():
    db = next(get_db())
    print("💰 RUNNING PROFIT SIMULATION (Multi-Market)")

    tips = db.query(Tip).all()
    
    if not tips:
        print("❌ No tips found.")
        return

    print(f"🔎 Found {len(tips)} predictions. Matching with odds...")

    bankroll = 1000.00
    bet_size = 50.00 
    
    wins = 0
    losses = 0
    pending = 0
    skipped = 0

    print(f"💵 Starting Bankroll: ${bankroll:.2f}")
    print("-" * 30)

    for tip in tips:
        match = db.query(Match).filter(Match.id == tip.match_id).first()
        
        # 1. Skip Pending Bets (Future games)
        if tip.result == "PENDING":
            pending += 1
            continue

        # 2. Check Odds Data Exists
        if not match.odds or not isinstance(match.odds, dict):
            skipped += 1
            continue

        # 3. SELECT THE CORRECT ODDS KEY
        decimal_odds = 0.0
        
        try:
            if tip.market_type == "1X2":
                # Map HOME/AWAY/DRAW -> home/away/draw
                key = tip.selection.lower() 
                decimal_odds = float(match.odds.get(key, 0))
                
            elif tip.market_type == "O/U2.5":
                # Map OVER -> over25, UNDER -> under25
                if tip.selection == "OVER":
                    decimal_odds = float(match.odds.get('over25', 0))
                elif tip.selection == "UNDER":
                    decimal_odds = float(match.odds.get('under25', 0))
            
            else:
                # Unknown market type
                skipped += 1
                continue

        except (ValueError, TypeError):
            skipped += 1
            continue

        # 4. Valid Odds Check
        if decimal_odds <= 1.0:
            skipped += 1
            continue

        # 5. Simulate
        if tip.result == "WON":
            profit = (bet_size * decimal_odds) - bet_size
            bankroll += profit
            wins += 1
        else:
            bankroll -= bet_size
            losses += 1

    total_settled = wins + losses
    
    print("-" * 30)
    print(f"📊 Summary:")
    print(f"   Settled Bets: {total_settled}")
    print(f"   Pending (Future): {pending}")
    print(f"   Skipped (No Odds): {skipped}")
    
    if total_settled > 0:
        print(f"   Wins: {wins} | Losses: {losses}")
        print(f"   Win Rate: {wins/total_settled*100:.2f}%")
        
        profit_loss = bankroll - 1000
        color = "🟢" if profit_loss > 0 else "🔴"
        
        print("-" * 30)
        print(f"{color} FINAL BANKROLL: ${bankroll:.2f}")
        print(f"   Total P/L: ${profit_loss:.2f}")
    else:
        print("❌ No settled bets found.")

if __name__ == "__main__":
    run_profit_simulation()