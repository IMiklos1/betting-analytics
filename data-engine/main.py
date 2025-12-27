from database import engine, get_db
from models import Base, Team

# 1. Create tables if they don't exist (Syncs Python models with Postgres)
Base.metadata.create_all(bind=engine)

def test_connection():
    # Get a database session
    db = next(get_db())
    
    print("Checking database...")
    
    # Try to insert a dummy team
    try:
        # Check if team exists first to avoid error on re-run
        existing_team = db.query(Team).filter(Team.name == "Test FC").first()
        
        if not existing_team:
            new_team = Team(name="Test FC", api_id=9999)
            db.add(new_team)
            db.commit()
            print("✅ Success! 'Test FC' added to the database.")
        else:
            print("✅ Connection works! 'Test FC' was already there.")
            
    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    test_connection()