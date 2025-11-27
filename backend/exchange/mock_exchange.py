"""
Mock exchange for testing and development
Simulates instant fills with realistic price movements
"""
import asyncio
from typing import Optional, Dict, Any
from datetime import datetime
import random
from utils.logging import setup_logger


logger = setup_logger(__name__)


class MockExchange:
    """Mock exchange that simulates trading"""
    
    def __init__(self, config):
        self.config = config
        self.balance = config.mock_initial_balance
        self.positions: Dict[str, Dict[str, Any]] = {}
        self.order_counter = 0
        
    async def initialize(self):
        """Initialize exchange connection"""
        logger.info(f"Mock Exchange initialized with balance: ${self.balance:.2f}")
    
    async def get_market_price(self, match_id: str, team: str) -> Optional[Dict[str, Any]]:
        """
        Get current market price for a team to win
        
        Returns:
            Dict with 'price' (YES price) and 'probability' (implied win probability)
        """
        # Simulate realistic soccer win probabilities
        # In mock mode, we generate random but realistic prices
        
        # Base probability (random between 0.20 and 0.80)
        base_prob = random.uniform(0.20, 0.80)
        
        # YES price is typically close to implied probability
        # Add small spread/noise
        yes_price = base_prob + random.uniform(-0.02, 0.02)
        yes_price = max(0.01, min(0.99, yes_price))  # Clamp to valid range
        
        return {
            "market_id": f"mock_market_{match_id}_{team}",
            "team": team,
            "yes_price": yes_price,
            "probability": yes_price,  # In mock, price = probability
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def execute_order(self, market_id: str, side: str, team: str, 
                           price: float, amount: float) -> Dict[str, Any]:
        """
        Execute a trade order
        
        Args:
            market_id: Market identifier
            side: 'buy' or 'sell'
            team: Team name
            price: Limit price
            amount: Number of contracts
        
        Returns:
            Order execution details
        """
        self.order_counter += 1
        order_id = f"mock_order_{self.order_counter}_{int(datetime.utcnow().timestamp())}"
        
        # In mock mode, orders fill instantly at requested price
        filled_price = price
        filled_amount = amount
        
        # Calculate cost
        cost = filled_price * filled_amount
        
        # Check balance for buys
        if side.lower() == "buy":
            if cost > self.balance:
                logger.error(f"Insufficient balance: ${self.balance:.2f} < ${cost:.2f}")
                return {
                    "success": False,
                    "error": "Insufficient balance"
                }
            
            self.balance -= cost
        else:
            # Selling adds to balance
            self.balance += cost
        
        execution = {
            "success": True,
            "order_id": order_id,
            "market_id": market_id,
            "side": side,
            "team": team,
            "price": filled_price,
            "amount": filled_amount,
            "cost": cost,
            "timestamp": datetime.utcnow().isoformat(),
            "status": "filled"
        }
        
        logger.info(f"Order executed: {side.upper()} {amount} @ ${filled_price:.3f} = ${cost:.2f}")
        logger.info(f"New balance: ${self.balance:.2f}")
        
        return execution
    
    async def get_current_price_for_position(self, market_id: str, team: str) -> float:
        """
        Get current market price for an open position
        Simulates price movement after goal
        """
        # Simulate price movement
        # After a goal, underdog's price typically increases
        # We simulate realistic movement
        
        # Random walk with slight upward bias (since we bought after goal)
        base_movement = random.uniform(0.02, 0.15)  # 2-15% movement
        noise = random.uniform(-0.02, 0.02)
        
        # Get original entry price from position if available
        # For mock, we simulate a new price
        new_price = 0.45 + base_movement + noise
        new_price = max(0.01, min(0.99, new_price))
        
        return new_price
    
    async def close_position(self, market_id: str, team: str, amount: float) -> Dict[str, Any]:
        """
        Close a position by selling
        
        Returns:
            Execution details
        """
        # Get current price
        current_price = await self.get_current_price_for_position(market_id, team)
        
        # Execute sell order
        return await self.execute_order(
            market_id=market_id,
            side="sell",
            team=team,
            price=current_price,
            amount=amount
        )
    
    def get_balance(self) -> float:
        """Get current account balance"""
        return self.balance
    
    async def close(self):
        """Close exchange connection"""
        logger.info(f"Mock Exchange closed. Final balance: ${self.balance:.2f}")
        
        # Calculate P/L
        initial = self.config.mock_initial_balance
        pnl = self.balance - initial
        pnl_pct = (pnl / initial) * 100
        
        logger.info(f"Total P/L: ${pnl:+.2f} ({pnl_pct:+.2f}%)")
