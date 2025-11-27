"""
Match state tracker for goal detection
Maintains previous state to detect score changes
"""
from typing import Dict, Optional
from datetime import datetime


class MatchState:
    """Represents the state of a match"""
    
    def __init__(self, match_id: str, home_team: str, away_team: str, 
                 home_score: int, away_score: int, minute: int, status: str):
        self.match_id = match_id
        self.home_team = home_team
        self.away_team = away_team
        self.home_score = home_score
        self.away_score = away_score
        self.minute = minute
        self.status = status
        self.last_updated = datetime.utcnow()
    
    def has_score_changed(self, new_home_score: int, new_away_score: int) -> bool:
        """Check if score has changed"""
        return (new_home_score != self.home_score or 
                new_away_score != self.away_score)
    
    def get_scoring_team(self, new_home_score: int, new_away_score: int) -> Optional[str]:
        """Determine which team scored"""
        if new_home_score > self.home_score:
            return self.home_team
        elif new_away_score > self.away_score:
            return self.away_team
        return None
    
    def update(self, home_score: int, away_score: int, minute: int, status: str):
        """Update match state"""
        self.home_score = home_score
        self.away_score = away_score
        self.minute = minute
        self.status = status
        self.last_updated = datetime.utcnow()
    
    def __str__(self):
        return f"{self.home_team} {self.home_score}-{self.away_score} {self.away_team} ({self.minute}')"


class MatchTracker:
    """Tracks match states to detect goals"""
    
    def __init__(self):
        self.matches: Dict[str, MatchState] = {}
    
    def update_match(self, match_id: str, home_team: str, away_team: str,
                     home_score: int, away_score: int, minute: int, status: str) -> Optional[Dict]:
        """
        Update match state and detect if a goal occurred
        
        Returns:
            Dict with goal details if a goal was detected, None otherwise
        """
        # Get previous state
        prev_state = self.matches.get(match_id)
        
        # If first time seeing this match, just store it
        if prev_state is None:
            self.matches[match_id] = MatchState(
                match_id, home_team, away_team, 
                home_score, away_score, minute, status
            )
            return None
        
        # Check if score changed
        if prev_state.has_score_changed(home_score, away_score):
            scoring_team = prev_state.get_scoring_team(home_score, away_score)
            
            if scoring_team:
                goal_info = {
                    "match_id": match_id,
                    "home_team": home_team,
                    "away_team": away_team,
                    "scoring_team": scoring_team,
                    "home_score": home_score,
                    "away_score": away_score,
                    "minute": minute,
                    "prev_home_score": prev_state.home_score,
                    "prev_away_score": prev_state.away_score
                }
                
                # Update state
                prev_state.update(home_score, away_score, minute, status)
                
                return goal_info
        
        # Update state even if no goal (minute changes, etc.)
        prev_state.update(home_score, away_score, minute, status)
        
        return None
    
    def get_match(self, match_id: str) -> Optional[MatchState]:
        """Get current state of a match"""
        return self.matches.get(match_id)
    
    def remove_match(self, match_id: str):
        """Remove a match from tracking (e.g., when finished)"""
        if match_id in self.matches:
            del self.matches[match_id]
    
    def get_active_matches(self) -> Dict[str, MatchState]:
        """Get all tracked matches"""
        return self.matches.copy()
    
    def clear(self):
        """Clear all tracked matches"""
        self.matches.clear()
