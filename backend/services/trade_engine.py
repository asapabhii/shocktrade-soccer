"""
Trade execution engine
Analyzes goal events and executes trades based on strategy
"""
from datetime import datetime
from typing import Optional
from models.events import GoalEvent
from models.trades import Trade, TradeStatus, TradeSide
from utils.logging import setup_logger
import uuid


logger = setup_logger(__name__)


class TradeEngine:
    """Executes trades based on goal events"""
    
    def __init__(self, db, exchange, config):
        self.db = db
        self.exchange = exchange
        self.config = config
    
    async def process_goal_event(self, goal_event: GoalEvent):
        """
        Process a goal event and potentially execute a trade
        
        Strategy:
        1. Get the current market price for the team that just scored
        2. Estimate what the probability was before they scored
        3. If they were an underdog (less than 50% chance), buy immediately
        4. Save the trade to the database for tracking
        """
        logger.info(f"Processing goal event: {goal_event.event_id}")
        
        scoring_team = goal_event.scoring_team
        match_id = goal_event.match_id
        
        # Fetch current market price (post-goal)
        market_data = await self.exchange.get_market_price(match_id, scoring_team)
        
        if not market_data:
            logger.warning(f"No market data available for {scoring_team}")
            return
        
        post_goal_prob = market_data["probability"]
        
        # Estimate pre-goal probability
        # In production, we'd fetch this from historical data or pre-cache
        # For now, we simulate: post-goal prob is typically higher than pre-goal
        # Reverse-engineer pre-goal prob
        pre_goal_prob = await self._estimate_pre_goal_probability(
            post_goal_prob, goal_event
        )
        
        logger.info(f"Pre-goal probability for {scoring_team}: {pre_goal_prob:.3f}")
        logger.info(f"Post-goal probability for {scoring_team}: {post_goal_prob:.3f}")
        
        # Check if underdog
        is_underdog = pre_goal_prob < self.config.underdog_threshold
        
        if not is_underdog:
            logger.info(f"SKIP: {scoring_team} was NOT underdog (prob={pre_goal_prob:.3f}). No trade.")
            return
        
        logger.info(f"CONFIRMED: {scoring_team} was UNDERDOG! Executing BUY order...")
        
        # Execute trade
        await self._execute_trade(
            goal_event=goal_event,
            market_data=market_data,
            pre_goal_prob=pre_goal_prob,
            post_goal_prob=post_goal_prob,
            is_underdog=is_underdog
        )
    
    async def _estimate_pre_goal_probability(self, post_goal_prob: float, 
                                            goal_event: GoalEvent) -> float:
        """
        Estimate what the probability was before the goal
        
        In a real production system, we would:
        1. Cache the market price right before the goal
        2. Pull from historical tick data
        3. Use a predictive model
        
        For now, we use a simple heuristic:
        - A team's win probability typically jumps 10-20% after scoring
        - So we subtract that increase to estimate the pre-goal probability
        """
        # When a team scores, their win probability usually increases by about 15%
        estimated_increase = 0.15
        
        pre_goal_prob = post_goal_prob - estimated_increase
        
        # Make sure we stay within valid probability bounds
        pre_goal_prob = max(0.05, min(0.95, pre_goal_prob))
        
        return pre_goal_prob
    
    async def _execute_trade(self, goal_event: GoalEvent, market_data: dict,
                            pre_goal_prob: float, post_goal_prob: float,
                            is_underdog: bool):
        """Execute the actual trade on the exchange"""
        
        trade_id = str(uuid.uuid4())
        team = goal_event.scoring_team
        market_id = market_data["market_id"]
        
        # Set up trade parameters
        entry_price = market_data["yes_price"]
        entry_amount = self.config.mock_trade_amount
        
        # Execute order on exchange
        order_result = await self.exchange.execute_order(
            market_id=market_id,
            side="buy",
            team=team,
            price=entry_price,
            amount=entry_amount
        )
        
        if not order_result.get("success"):
            logger.error(f"Order execution failed: {order_result.get('error')}")
            return
        
        # Create trade record
        trade = Trade(
            trade_id=trade_id,
            event_id=goal_event.event_id,
            match_id=goal_event.match_id,
            market_id=market_id,
            side=TradeSide.BUY,
            team=team,
            entry_price=entry_price,
            entry_amount=entry_amount,
            entry_time=datetime.utcnow(),
            pre_goal_probability=pre_goal_prob,
            post_goal_probability=post_goal_prob,
            is_underdog=is_underdog,
            status=TradeStatus.OPEN
        )
        
        # Save to database
        await self.db.insert_trade(trade.to_dict())
        
        logger.info(f"TRADE EXECUTED: {trade}")
        logger.info(f"   Entry: ${entry_price:.3f} x {entry_amount} = ${entry_price * entry_amount:.2f}")
