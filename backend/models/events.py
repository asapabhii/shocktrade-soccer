"""
Event data models
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass
class GoalEvent:
    """Represents a detected goal event"""
    
    event_id: str
    match_id: str
    league_id: int
    league_name: Optional[str]
    home_team: str
    away_team: str
    scoring_team: str
    home_score: int
    away_score: int
    minute: Optional[int]
    player_name: Optional[str]
    detected_at: datetime
    
    def to_dict(self):
        """Convert to dictionary for database storage"""
        return {
            "event_id": self.event_id,
            "match_id": self.match_id,
            "league_id": self.league_id,
            "league_name": self.league_name,
            "home_team": self.home_team,
            "away_team": self.away_team,
            "scoring_team": self.scoring_team,
            "home_score": self.home_score,
            "away_score": self.away_score,
            "minute": self.minute,
            "player_name": self.player_name,
            "detected_at": self.detected_at.isoformat()
        }
    
    def is_home_goal(self) -> bool:
        """Check if home team scored"""
        return self.scoring_team == self.home_team
    
    def is_away_goal(self) -> bool:
        """Check if away team scored"""
        return self.scoring_team == self.away_team
    
    def __str__(self):
        return (f"Goal: {self.scoring_team} ({self.home_team} {self.home_score}-{self.away_score} "
                f"{self.away_team}) at {self.minute}'")
