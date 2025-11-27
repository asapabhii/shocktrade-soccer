"""
ShockTrade - Soccer Only Edition
Main entry point for the trading system
"""
import asyncio
import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from config import Config
from database import Database
from utils.logging import setup_logger
from services.football_feed import FootballFeed
from services.goal_engine import GoalEngine
from services.trade_engine import TradeEngine
from services.exit_engine import ExitEngine
from exchange.mock_exchange import MockExchange


logger = setup_logger(__name__)


class ShockTradeApp:
    """Main application orchestrator"""
    
    def __init__(self):
        self.config = Config()
        self.db = Database(self.config.database_path)
        self.exchange = MockExchange(self.config)
        self.football_feed = FootballFeed(self.config)
        self.goal_engine = GoalEngine(self.db, self.football_feed)
        self.trade_engine = TradeEngine(self.db, self.exchange, self.config)
        self.exit_engine = ExitEngine(self.db, self.exchange, self.config)
        self.running = False
        
    async def start(self):
        """Start the trading system"""
        logger.info("=" * 60)
        logger.info("ShockTrade - Soccer Only Edition Starting")
        logger.info("=" * 60)
        logger.info(f"Mode: {self.config.exchange_mode}")
        logger.info(f"Polling Interval: {self.config.polling_interval}s")
        logger.info(f"Take Profit: {self.config.take_profit_pct}%")
        logger.info(f"Stop Loss: {self.config.stop_loss_pct}%")
        logger.info(f"Timeout: {self.config.timeout_minutes} minutes")
        logger.info("=" * 60)
        
        # Set up database connection and create tables if needed
        await self.db.initialize()
        logger.info("Database initialized")
        
        # Connect to exchange (mock or real)
        await self.exchange.initialize()
        logger.info("Exchange initialized")
        
        # Connect to football data feed
        await self.football_feed.initialize()
        logger.info("Football feed initialized")
        
        self.running = True
        
        # Run goal detection and exit monitoring concurrently
        tasks = [
            asyncio.create_task(self._goal_detection_loop()),
            asyncio.create_task(self._exit_monitoring_loop()),
        ]
        
        try:
            await asyncio.gather(*tasks)
        except KeyboardInterrupt:
            logger.info("Shutdown signal received")
            self.running = False
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
        finally:
            await self.shutdown()
    
    async def _goal_detection_loop(self):
        """Main loop for detecting goals and executing trades"""
        logger.info("Goal detection loop started")
        
        while self.running:
            try:
                # Check for new goals in live matches
                goals = await self.goal_engine.detect_goals()
                
                if goals:
                    logger.info(f"Detected {len(goals)} new goal(s)")
                    
                    for goal in goals:
                        # Process each goal and decide whether to trade
                        await self.trade_engine.process_goal_event(goal)
                
                # Sleep until next polling cycle
                await asyncio.sleep(self.config.polling_interval)
                
            except Exception as e:
                logger.error(f"Error in goal detection loop: {e}", exc_info=True)
                await asyncio.sleep(self.config.polling_interval)
    
    async def _exit_monitoring_loop(self):
        """Monitor open positions and execute exits"""
        logger.info("Exit monitoring loop started")
        
        # Give the system a moment to start up before checking positions
        await asyncio.sleep(2)
        
        while self.running:
            try:
                # Check all open positions for exit conditions
                await self.exit_engine.monitor_positions()
                
                # Check positions every 2 seconds
                await asyncio.sleep(2)
                
            except Exception as e:
                logger.error(f"Error in exit monitoring loop: {e}", exc_info=True)
                await asyncio.sleep(2)
    
    async def shutdown(self):
        """Clean shutdown"""
        logger.info("Shutting down ShockTrade...")
        
        # Close out any remaining open positions before shutting down
        await self.exit_engine.close_all_positions()
        
        # Clean up all connections
        await self.exchange.close()
        await self.football_feed.close()
        await self.db.close()
        
        logger.info("Shutdown complete")


async def main():
    """Entry point"""
    app = ShockTradeApp()
    await app.start()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nShutdown complete")
