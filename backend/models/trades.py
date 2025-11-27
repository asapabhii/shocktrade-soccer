"""
Trade data models
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from enum import Enum


class TradeStatus(Enum):
    """Trade status enumeration"""
    OPEN = "open"
    CLOSED = "closed"
    FAILED = "failed"


class TradeSide(Enum):
    """Trade side enumeration"""
    BUY = "buy"
    SELL = "sell"


@dataclass
class Trade:
    """Represents a trade execution"""
    
    trade_id: str
    event_id: str
    match_id: str
    market_id: Optional[str]
    side: TradeSide
    team: str
    entry_price: float
    entry_amount: float
    entry_time: datetime
    pre_goal_probability: float
    post_goal_probability: Optional[float]
    is_underdog: bool
    status: TradeStatus
    exit_price: Optional[float] = None
    exit_amount: Optional[float] = None
    exit_time: Optional[datetime] = None
    exit_reason: Optional[str] = None
    pnl: Optional[float] = None
    pnl_pct: Optional[float] = None
    
    def to_dict(self):
        """Convert to dictionary for database storage"""
        return {
            "trade_id": self.trade_id,
            "event_id": self.event_id,
            "match_id": self.match_id,
            "market_id": self.market_id,
            "side": self.side.value,
            "team": self.team,
            "entry_price": self.entry_price,
            "entry_amount": self.entry_amount,
            "entry_time": self.entry_time.isoformat(),
            "pre_goal_probability": self.pre_goal_probability,
            "post_goal_probability": self.post_goal_probability,
            "is_underdog": self.is_underdog,
            "status": self.status.value,
            "exit_price": self.exit_price,
            "exit_amount": self.exit_amount,
            "exit_time": self.exit_time.isoformat() if self.exit_time else None,
            "exit_reason": self.exit_reason,
            "pnl": self.pnl,
            "pnl_pct": self.pnl_pct
        }
    
    def calculate_pnl(self, exit_price: float, exit_amount: float):
        """Calculate profit/loss"""
        self.exit_price = exit_price
        self.exit_amount = exit_amount
        
        # PnL calculation
        entry_value = self.entry_price * self.entry_amount
        exit_value = exit_price * exit_amount
        
        self.pnl = exit_value - entry_value
        self.pnl_pct = (self.pnl / entry_value) * 100 if entry_value > 0 else 0
    
    def __str__(self):
        status_str = f"{self.status.value.upper()}"
        pnl_str = f" | PnL: ${self.pnl:.2f} ({self.pnl_pct:+.2f}%)" if self.pnl is not None else ""
        return (f"Trade {self.trade_id[:8]}: {self.side.value.upper()} {self.team} @ ${self.entry_price:.2f} "
                f"[{status_str}]{pnl_str}")
