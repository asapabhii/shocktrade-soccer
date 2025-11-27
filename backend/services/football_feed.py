"""
Football data feed service
Fetches live match data from API-Football or mock provider
"""
import httpx
from typing import List, Dict, Any, Optional
from datetime import datetime
from utils.logging import setup_logger


logger = setup_logger(__name__)


class FootballFeed:
    """Live football data feed"""
    
    def __init__(self, config):
        self.config = config
        self.api_key = config.api_football_key
        self.base_url = config.api_football_base_url
        self.monitored_leagues = config.monitored_leagues
        self.client: Optional[httpx.AsyncClient] = None
        self.use_mock = not self.api_key
        
    async def initialize(self):
        """Initialize HTTP client"""
        if self.use_mock:
            logger.info("Football Feed: Using MOCK data provider (no API key)")
        else:
            self.client = httpx.AsyncClient(
                base_url=self.base_url,
                headers={
                    "x-rapidapi-key": self.api_key,
                    "x-rapidapi-host": "v3.football.api-sports.io"
                },
                timeout=10.0
            )
            logger.info("Football Feed: Connected to API-Football")
    
    async def get_live_matches(self) -> List[Dict[str, Any]]:
        """
        Get all live matches from monitored leagues
        
        Returns:
            List of match data dictionaries
        """
        if self.use_mock:
            return await self._get_mock_live_matches()
        
        try:
            all_matches = []
            
            for league_id in self.monitored_leagues:
                response = await self.client.get(
                    "/fixtures",
                    params={
                        "league": league_id,
                        "live": "all"
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    fixtures = data.get("response", [])
                    all_matches.extend(fixtures)
                else:
                    logger.warning(f"Failed to fetch league {league_id}: {response.status_code}")
            
            return self._parse_api_football_response(all_matches)
            
        except Exception as e:
            logger.error(f"Error fetching live matches: {e}")
            return []
    
    def _parse_api_football_response(self, fixtures: List[Dict]) -> List[Dict[str, Any]]:
        """Parse API-Football response into standardized format"""
        matches = []
        
        for fixture in fixtures:
            try:
                match_data = {
                    "match_id": str(fixture["fixture"]["id"]),
                    "league_id": fixture["league"]["id"],
                    "league_name": fixture["league"]["name"],
                    "home_team": fixture["teams"]["home"]["name"],
                    "away_team": fixture["teams"]["away"]["name"],
                    "home_score": fixture["goals"]["home"] or 0,
                    "away_score": fixture["goals"]["away"] or 0,
                    "minute": fixture["fixture"]["status"]["elapsed"] or 0,
                    "status": fixture["fixture"]["status"]["short"],
                    "timestamp": fixture["fixture"]["date"]
                }
                matches.append(match_data)
            except Exception as e:
                logger.error(f"Error parsing fixture: {e}")
        
        return matches
    
    async def _get_mock_live_matches(self) -> List[Dict[str, Any]]:
        """
        Generate mock live match data for testing
        Simulates realistic soccer matches with score changes
        """
        import random
        
        # Mock matches with realistic data
        mock_matches = [
            {
                "match_id": "mock_12345",
                "league_id": 39,
                "league_name": "Premier League",
                "home_team": "Arsenal",
                "away_team": "Chelsea",
                "home_score": 1,
                "away_score": 0,
                "minute": 34,
                "status": "1H",
                "timestamp": datetime.utcnow().isoformat()
            },
            {
                "match_id": "mock_12346",
                "league_id": 140,
                "league_name": "La Liga",
                "home_team": "Real Madrid",
                "away_team": "Barcelona",
                "home_score": 0,
                "away_score": 1,
                "minute": 67,
                "status": "2H",
                "timestamp": datetime.utcnow().isoformat()
            }
        ]
        
        # Randomly update scores to simulate goals
        # This creates dynamic test data
        for match in mock_matches:
            # 5% chance of score change per poll
            if random.random() < 0.05:
                if random.random() < 0.5:
                    match["home_score"] += 1
                else:
                    match["away_score"] += 1
                
                logger.debug(f"Mock goal: {match['home_team']} {match['home_score']}-{match['away_score']} {match['away_team']}")
        
        return mock_matches
    
    async def get_match_details(self, match_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed information about a specific match"""
        if self.use_mock:
            # Return mock data
            return {
                "match_id": match_id,
                "league_id": 39,
                "league_name": "Premier League",
                "home_team": "Arsenal",
                "away_team": "Chelsea",
                "home_score": 1,
                "away_score": 0,
                "minute": 45,
                "status": "1H"
            }
        
        try:
            response = await self.client.get(
                "/fixtures",
                params={"id": match_id}
            )
            
            if response.status_code == 200:
                data = response.json()
                fixtures = data.get("response", [])
                if fixtures:
                    return self._parse_api_football_response(fixtures)[0]
            
        except Exception as e:
            logger.error(f"Error fetching match details: {e}")
        
        return None
    
    async def close(self):
        """Close HTTP client"""
        if self.client:
            await self.client.aclose()
        logger.info("Football Feed closed")
