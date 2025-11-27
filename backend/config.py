"""
Configuration management for ShockTrade
Loads from environment variables with sensible defaults
"""
import os
from pathlib import Path
from dotenv import load_dotenv


# Load .env file if it exists
env_path = Path(__file__).parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)


class Config:
    """Application configuration"""
    
    def __init__(self):
        # Database
        self.database_path = os.getenv("DATABASE_PATH", "shock_trader.db")
        
        # Exchange Mode
        self.exchange_mode = os.getenv("EXCHANGE_MODE", "mock").lower()
        
        # API Keys
        self.api_football_key = os.getenv("API_FOOTBALL_KEY", "")
        self.kalshi_api_key = os.getenv("KALSHI_API_KEY", "")
        self.kalshi_private_key = os.getenv("KALSHI_PRIVATE_KEY", "")
        
        # Trading Parameters
        self.take_profit_pct = float(os.getenv("TAKE_PROFIT_PCT", "10"))
        self.stop_loss_pct = float(os.getenv("STOP_LOSS_PCT", "20"))
        self.timeout_minutes = int(os.getenv("TIMEOUT_MINUTES", "5"))
        self.underdog_threshold = float(os.getenv("UNDERDOG_THRESHOLD", "0.50"))
        
        # Polling
        self.polling_interval = float(os.getenv("POLLING_INTERVAL", "1.0"))
        
        # Goal Detection
        self.goal_freshness_seconds = int(os.getenv("GOAL_FRESHNESS_SECONDS", "5"))
        
        # Mock Exchange Settings
        self.mock_initial_balance = float(os.getenv("MOCK_INITIAL_BALANCE", "10000"))
        self.mock_trade_amount = float(os.getenv("MOCK_TRADE_AMOUNT", "100"))
        
        # API Football Settings
        self.api_football_base_url = "https://v3.football.api-sports.io"
        
        # Kalshi Settings
        self.kalshi_base_url = os.getenv("KALSHI_BASE_URL", "https://trading-api.kalshi.com/trade-api/v2")
        self.kalshi_demo_mode = os.getenv("KALSHI_DEMO_MODE", "true").lower() == "true"
        
        # Leagues to monitor (soccer only)
        self.monitored_leagues = self._parse_leagues(
            os.getenv("MONITORED_LEAGUES", "39,140,78,135,2")
        )
        
    def _parse_leagues(self, leagues_str: str) -> list:
        """Parse comma-separated league IDs"""
        try:
            return [int(lid.strip()) for lid in leagues_str.split(",") if lid.strip()]
        except:
            # Default: EPL(39), La Liga(140), Bundesliga(78), Serie A(135), UCL(2)
            return [39, 140, 78, 135, 2]
    
    def validate(self):
        """Validate configuration"""
        errors = []
        
        if self.exchange_mode not in ["mock", "kalshi", "polymarket"]:
            errors.append(f"Invalid EXCHANGE_MODE: {self.exchange_mode}")
        
        if self.exchange_mode == "kalshi" and not self.kalshi_api_key:
            errors.append("KALSHI_API_KEY required for kalshi mode")
        
        if self.take_profit_pct <= 0:
            errors.append("TAKE_PROFIT_PCT must be positive")
        
        if self.stop_loss_pct <= 0:
            errors.append("STOP_LOSS_PCT must be positive")
        
        if self.timeout_minutes <= 0:
            errors.append("TIMEOUT_MINUTES must be positive")
        
        if not 0 < self.underdog_threshold < 1:
            errors.append("UNDERDOG_THRESHOLD must be between 0 and 1")
        
        if self.polling_interval < 0.1:
            errors.append("POLLING_INTERVAL must be at least 0.1 seconds")
        
        if errors:
            raise ValueError("Configuration errors:\n" + "\n".join(f"  - {e}" for e in errors))
        
        return True
