from database import get_db
from models import Tip
db = next(get_db())
db.query(Tip).delete()
db.commit()
print("🗑️ All tips deleted.")