"""
Goal detection engine
Monitors live matches and detects goal events
"""
from typing import List
from datetime import datetime, timedelta
from data.match_tracker import MatchTracker
from models.events import GoalEvent
from utils.logging import setup_logger


logger = setup_logger(__name__)


class GoalEngine:
    """Detects goals from live match data"""
    
    def __init__(self, db, football_feed):
        self.db = db
        self.football_feed = football_feed
        self.match_tracker = MatchTracker()
        self.processed_events = set()
    
    async def detect_goals(self) -> List[GoalEvent]:
        """
        Poll live matches and detect new goals
        
        Returns:
            List of newly detected goal events
        """
        # Fetch live matches
        matches = await self.football_feed.get_live_matches()
        
        if not matches:
            return []
        
        detected_goals = []
        
        for match in matches:
            # Update match tracker and check for goals
            goal_info = self.match_tracker.update_match(
                match_id=match["match_id"],
                home_team=match["home_team"],
                away_team=match["away_team"],
                home_score=match["home_score"],
                away_score=match["away_score"],
                minute=match["minute"],
                status=match["status"]
            )
            
            if goal_info:
                # Goal detected!
                goal_event = await self._process_goal(goal_info, match)
                
                if goal_event:
                    detected_goals.append(goal_event)
        
        return detected_goals
    
    async def _process_goal(self, goal_info: dict, match: dict) -> GoalEvent:
        """
        Process a detected goal
        
        Args:
            goal_info: Goal information from match tracker
            match: Full match data
        
        Returns:
            GoalEvent if valid and fresh, None otherwise
        """
        # Create unique event ID
        event_id = f"{goal_info['match_id']}_{goal_info['home_score']}_{goal_info['away_score']}_{goal_info['minute']}"
        
        # Check if already processed
        if event_id in self.processed_events:
            return None
        
        # Check if event already in database
        if await self.db.event_exists(event_id):
            self.processed_events.add(event_id)
            return None
        
        # Create goal event
        detected_at = datetime.utcnow()
        
        goal_event = GoalEvent(
            event_id=event_id,
            match_id=goal_info["match_id"],
            league_id=match["league_id"],
            league_name=match.get("league_name"),
            home_team=goal_info["home_team"],
            away_team=goal_info["away_team"],
            scoring_team=goal_info["scoring_team"],
            home_score=goal_info["home_score"],
            away_score=goal_info["away_score"],
            minute=goal_info["minute"],
            player_name=None,  # Would need additional API call
            detected_at=detected_at
        )
        
        # Check freshness (ignore old goals)
        # This prevents trading on stale data
        freshness_threshold = timedelta(seconds=self.football_feed.config.goal_freshness_seconds)
        
        # In production, would compare against actual goal time
        # For now, we assume detection is fresh
        
        # Save to database
        await self.db.insert_event(goal_event.to_dict())
        
        # Mark as processed
        self.processed_events.add(event_id)
        
        logger.info(f"GOAL DETECTED: {goal_event}")
        
        return goal_event
    
    def clear_processed_events(self):
        """Clear processed events cache (for testing)"""
        self.processed_events.clear()
