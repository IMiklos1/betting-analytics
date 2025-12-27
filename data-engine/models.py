from sqlalchemy import Column, Integer, String, Boolean, Float, DateTime, ForeignKey, JSON
from sqlalchemy.orm import declarative_base, relationship
from sqlalchemy.sql import func

Base = declarative_base()

class Team(Base):
    __tablename__ = "teams"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True)
    api_id = Column(Integer, unique=True)

class Match(Base):
    __tablename__ = "matches"
    id = Column(Integer, primary_key=True, index=True)
    api_fixture_id = Column(Integer, unique=True)
    league = Column(String)
    home_team_id = Column(Integer, ForeignKey("teams.id"))
    away_team_id = Column(Integer, ForeignKey("teams.id"))
    start_time = Column(DateTime)
    status = Column(String) # 'NS', 'FT'
    odds = Column(JSON, default={})
    
    # HERE IS THE JSONB POWER
    # We use JSON type here, SQLAlchemy handles the rest
    full_time_stats = Column(JSON, default={}) 

    home_shots = Column(Integer, default=0)
    away_shots = Column(Integer, default=0)
    home_corners = Column(Integer, default=0)
    away_corners = Column(Integer, default=0)
    # -----------------------------------

    home_team = relationship("Team", foreign_keys=[home_team_id])
    away_team = relationship("Team", foreign_keys=[away_team_id])

class Tip(Base):
    __tablename__ = "tips"
    id = Column(Integer, primary_key=True, index=True)
    match_id = Column(Integer, ForeignKey("matches.id"))
    market_type = Column(String) # '1X2', 'CORNERS'
    selection = Column(String)
    probability = Column(Float)
    result = Column(String, default="PENDING")
    created_at = Column(DateTime, server_default=func.now())