"""
Exit management engine
Monitors open positions and executes exits based on TP/SL/Timeout
"""
from datetime import datetime, timedelta
from typing import List, Dict, Any
from models.trades import TradeStatus
from utils.logging import setup_logger


logger = setup_logger(__name__)


class ExitEngine:
    """Manages position exits"""
    
    def __init__(self, db, exchange, config):
        self.db = db
        self.exchange = exchange
        self.config = config
    
    async def monitor_positions(self):
        """
        Check all open positions to see if any should be closed
        
        We close positions when:
        1. Take Profit: We've made enough profit (default 10%)
        2. Stop Loss: We're losing too much (default 20%)
        3. Timeout: We've held the position too long (default 5 minutes)
        """
        # Pull all currently open trades from the database
        open_trades = await self.db.get_open_trades()
        
        if not open_trades:
            return
        
        logger.debug(f"Monitoring {len(open_trades)} open position(s)")
        
        for trade_data in open_trades:
            await self._check_exit_conditions(trade_data)
    
    async def _check_exit_conditions(self, trade_data: Dict[str, Any]):
        """Check if a trade should be closed based on our exit rules"""
        
        trade_id = trade_data["trade_id"]
        market_id = trade_data["market_id"]
        team = trade_data["team"]
        entry_price = trade_data["entry_price"]
        entry_amount = trade_data["entry_amount"]
        entry_time = datetime.fromisoformat(trade_data["entry_time"])
        
        # Get the current price to see where we stand
        current_price = await self.exchange.get_current_price_for_position(
            market_id, team
        )
        
        # Calculate how much we're up or down in percentage terms
        pnl_pct = ((current_price - entry_price) / entry_price) * 100
        
        # Figure out if we should exit and why
        exit_reason = None
        
        # Check if we've hit our profit target
        if pnl_pct >= self.config.take_profit_pct:
            exit_reason = f"take_profit_{self.config.take_profit_pct}pct"
            logger.info(f"Take Profit hit for {trade_id[:8]}: {pnl_pct:+.2f}%")
        
        # Check if we've hit our loss limit
        elif pnl_pct <= -self.config.stop_loss_pct:
            exit_reason = f"stop_loss_{self.config.stop_loss_pct}pct"
            logger.info(f"Stop Loss hit for {trade_id[:8]}: {pnl_pct:+.2f}%")
        
        # Check if we've held the position too long
        else:
            time_held = datetime.utcnow() - entry_time
            timeout_threshold = timedelta(minutes=self.config.timeout_minutes)
            
            if time_held >= timeout_threshold:
                exit_reason = f"timeout_{self.config.timeout_minutes}min"
                logger.info(f"Timeout for {trade_id[:8]}: held {time_held.total_seconds()/60:.1f} min")
        
        # If any exit condition was met, close the position
        if exit_reason:
            await self._execute_exit(
                trade_data=trade_data,
                exit_price=current_price,
                exit_reason=exit_reason
            )
    
    async def _execute_exit(self, trade_data: Dict[str, Any], 
                           exit_price: float, exit_reason: str):
        """Close out a position and record the results"""
        
        trade_id = trade_data["trade_id"]
        market_id = trade_data["market_id"]
        team = trade_data["team"]
        entry_price = trade_data["entry_price"]
        entry_amount = trade_data["entry_amount"]
        
        # Sell the position on the exchange
        close_result = await self.exchange.close_position(
            market_id=market_id,
            team=team,
            amount=entry_amount
        )
        
        if not close_result.get("success"):
            logger.error(f"Failed to close position {trade_id}: {close_result.get('error')}")
            return
        
        # Figure out how much we made or lost
        exit_amount = entry_amount
        entry_value = entry_price * entry_amount
        exit_value = exit_price * exit_amount
        pnl = exit_value - entry_value
        pnl_pct = (pnl / entry_value) * 100 if entry_value > 0 else 0
        
        # Save the exit details to the database
        update_data = {
            "status": TradeStatus.CLOSED.value,
            "exit_price": exit_price,
            "exit_amount": exit_amount,
            "exit_time": datetime.utcnow().isoformat(),
            "exit_reason": exit_reason,
            "pnl": pnl,
            "pnl_pct": pnl_pct
        }
        
        await self.db.update_trade(trade_id, update_data)
        
        # Log the result so we can see how we did
        result_type = "PROFIT" if pnl > 0 else "LOSS"
        logger.info(f"POSITION CLOSED ({result_type}): {trade_id[:8]}")
        logger.info(f"   Entry: ${entry_price:.3f} | Exit: ${exit_price:.3f}")
        logger.info(f"   P/L: ${pnl:+.2f} ({pnl_pct:+.2f}%)")
        logger.info(f"   Reason: {exit_reason}")
    
    async def close_all_positions(self):
        """Close all open positions (for shutdown)"""
        open_trades = await self.db.get_open_trades()
        
        if not open_trades:
            return
        
        logger.info(f"Closing {len(open_trades)} open position(s)...")
        
        for trade_data in open_trades:
            market_id = trade_data["market_id"]
            team = trade_data["team"]
            
            current_price = await self.exchange.get_current_price_for_position(
                market_id, team
            )
            
            await self._execute_exit(
                trade_data=trade_data,
                exit_price=current_price,
                exit_reason="shutdown"
            )
