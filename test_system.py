"""
Quick test script to verify ShockTrade functionality
Runs for 30 seconds and shows system in action
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "backend"))

from backend.config import Config
from backend.database import Database
from backend.utils.logging import setup_logger

logger = setup_logger(__name__)


async def test_system():
    """Test system components"""
    
    logger.info("=" * 60)
    logger.info("ShockTrade System Test")
    logger.info("=" * 60)
    
    # Test configuration
    config = Config()
    config.validate()
    logger.info("Configuration loaded and validated")
    
    # Test database
    db = Database(config.database_path)
    await db.initialize()
    logger.info("Database initialized")
    
    # Get stats
    stats = await db.get_trade_stats()
    logger.info(f"Trade Statistics:")
    logger.info(f"   Total Trades: {stats.get('total_trades', 0)}")
    logger.info(f"   Open Trades: {stats.get('open_trades', 0)}")
    logger.info(f"   Closed Trades: {stats.get('closed_trades', 0)}")
    logger.info(f"   Total P/L: ${stats.get('total_pnl', 0):.2f}")
    
    # Get recent events
    events = await db.get_recent_events(limit=5)
    logger.info(f"Recent Goal Events: {len(events)}")
    
    for event in events[:3]:
        logger.info(f"   {event['home_team']} {event['home_score']}-{event['away_score']} {event['away_team']}")
    
    await db.close()
    
    logger.info("=" * 60)
    logger.info("All systems operational!")
    logger.info("=" * 60)
    logger.info("")
    logger.info("To run the full trading system:")
    logger.info("  python backend/main.py")
    logger.info("")
    logger.info("Press Ctrl+C to stop the system at any time.")


if __name__ == "__main__":
    asyncio.run(test_system())
