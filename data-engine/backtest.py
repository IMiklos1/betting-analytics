from sqlalchemy.orm import Session
from database import get_db
from models import Match, Tip

def run_backtest():
    db = next(get_db())
    
    # 1. Get all finished matches
    matches = db.query(Match).filter(Match.status == 'FT').all()
    print(f"🤖 Backtester initialized. analyzing {len(matches)} matches...")
    
    wins = 0
    losses = 0
    
    for match in matches:
        # Check if we already have a tip for this match to avoid duplicates
        existing_tip = db.query(Tip).filter(Tip.match_id == match.id).first()
        
        if existing_tip:
            continue # Skip if we already processed this one

        # --- THE "BRAIN" (Our Strategy) ---
        # Strategy: Always bet HOME WIN
        predicted_selection = "HOME"
        # ----------------------------------

        # --- THE "RESOLVER" (Did we win?) ---
        # We look at the actual stats we stored in JSON
        home_score = match.full_time_stats.get('home_score')
        away_score = match.full_time_stats.get('away_score')
        
        outcome = "PENDING"
        
        # Logic to check if Home won
        if home_score > away_score:
            outcome = "WON"
            wins += 1
        else:
            outcome = "LOST" # Draw counts as lost in a simple "Home Win" bet
            losses += 1
            
        # Save the Tip to Database
        new_tip = Tip(
            match_id=match.id,
            market_type="1X2",    # "1X2" is the standard name for Match Winner market
            selection=predicted_selection,
            probability=0.45,     # A dummy confidence number
            result=outcome
        )
        
        db.add(new_tip)
        print(f"   Match {match.id}: {home_score}-{away_score} -> Prediction: {predicted_selection} -> {outcome}")

    db.commit()
    
    # Summary
    total = wins + losses
    if total > 0:
        win_rate = (wins / total) * 100
        print("---------------------------------------------------")
        print(f"🏁 Backtest Complete.")
        print(f"✅ Wins: {wins}")
        print(f"❌ Losses: {losses}")
        print(f"📈 Win Rate: {win_rate:.2f}%")
    else:
        print("No new matches to backtest.")

if __name__ == "__main__":
    run_backtest()