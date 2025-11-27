"""
Database layer for ShockTrade
Uses SQLite with async support via aiosqlite
"""
import aiosqlite
from datetime import datetime
from typing import List, Optional, Dict, Any
from pathlib import Path


class Database:
    """SQLite database manager"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.conn: Optional[aiosqlite.Connection] = None
    
    async def initialize(self):
        """Initialize database connection and create tables"""
        self.conn = await aiosqlite.connect(self.db_path)
        self.conn.row_factory = aiosqlite.Row
        await self._create_tables()
    
    async def _create_tables(self):
        """Create all required tables"""
        
        # Events table - stores all detected goal events
        await self.conn.execute("""
            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_id TEXT UNIQUE NOT NULL,
                match_id TEXT NOT NULL,
                league_id INTEGER NOT NULL,
                league_name TEXT,
                home_team TEXT NOT NULL,
                away_team TEXT NOT NULL,
                scoring_team TEXT NOT NULL,
                minute INTEGER,
                player_name TEXT,
                home_score INTEGER NOT NULL,
                away_score INTEGER NOT NULL,
                detected_at TIMESTAMP NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Trades table - stores all trade executions and results
        await self.conn.execute("""
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                trade_id TEXT UNIQUE NOT NULL,
                event_id TEXT NOT NULL,
                match_id TEXT NOT NULL,
                market_id TEXT,
                side TEXT NOT NULL,
                team TEXT NOT NULL,
                entry_price REAL NOT NULL,
                entry_amount REAL NOT NULL,
                entry_time TIMESTAMP NOT NULL,
                pre_goal_probability REAL NOT NULL,
                post_goal_probability REAL,
                is_underdog BOOLEAN NOT NULL,
                status TEXT NOT NULL,
                exit_price REAL,
                exit_amount REAL,
                exit_time TIMESTAMP,
                exit_reason TEXT,
                pnl REAL,
                pnl_pct REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (event_id) REFERENCES events(event_id)
            )
        """)
        
        # Create indexes for performance
        await self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_events_match_id 
            ON events(match_id)
        """)
        
        await self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_events_detected_at 
            ON events(detected_at)
        """)
        
        await self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_trades_status 
            ON trades(status)
        """)
        
        await self.conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_trades_event_id 
            ON trades(event_id)
        """)
        
        await self.conn.commit()
    
    async def insert_event(self, event_data: Dict[str, Any]) -> int:
        """Insert a new goal event"""
        cursor = await self.conn.execute("""
            INSERT INTO events (
                event_id, match_id, league_id, league_name,
                home_team, away_team, scoring_team, minute, player_name,
                home_score, away_score, detected_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            event_data["event_id"],
            event_data["match_id"],
            event_data["league_id"],
            event_data.get("league_name"),
            event_data["home_team"],
            event_data["away_team"],
            event_data["scoring_team"],
            event_data.get("minute"),
            event_data.get("player_name"),
            event_data["home_score"],
            event_data["away_score"],
            event_data["detected_at"]
        ))
        await self.conn.commit()
        return cursor.lastrowid
    
    async def event_exists(self, event_id: str) -> bool:
        """Check if an event already exists"""
        cursor = await self.conn.execute(
            "SELECT 1 FROM events WHERE event_id = ? LIMIT 1",
            (event_id,)
        )
        result = await cursor.fetchone()
        return result is not None
    
    async def insert_trade(self, trade_data: Dict[str, Any]) -> int:
        """Insert a new trade"""
        cursor = await self.conn.execute("""
            INSERT INTO trades (
                trade_id, event_id, match_id, market_id, side, team,
                entry_price, entry_amount, entry_time,
                pre_goal_probability, post_goal_probability,
                is_underdog, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            trade_data["trade_id"],
            trade_data["event_id"],
            trade_data["match_id"],
            trade_data.get("market_id"),
            trade_data["side"],
            trade_data["team"],
            trade_data["entry_price"],
            trade_data["entry_amount"],
            trade_data["entry_time"],
            trade_data["pre_goal_probability"],
            trade_data.get("post_goal_probability"),
            trade_data["is_underdog"],
            trade_data["status"]
        ))
        await self.conn.commit()
        return cursor.lastrowid
    
    async def update_trade(self, trade_id: str, update_data: Dict[str, Any]):
        """Update an existing trade"""
        update_data["updated_at"] = datetime.utcnow().isoformat()
        
        set_clause = ", ".join(f"{key} = ?" for key in update_data.keys())
        values = list(update_data.values()) + [trade_id]
        
        await self.conn.execute(
            f"UPDATE trades SET {set_clause} WHERE trade_id = ?",
            values
        )
        await self.conn.commit()
    
    async def get_open_trades(self) -> List[Dict[str, Any]]:
        """Get all open trades"""
        cursor = await self.conn.execute("""
            SELECT * FROM trades 
            WHERE status = 'open'
            ORDER BY entry_time ASC
        """)
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    
    async def get_trade_by_id(self, trade_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific trade by ID"""
        cursor = await self.conn.execute(
            "SELECT * FROM trades WHERE trade_id = ?",
            (trade_id,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None
    
    async def get_recent_events(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent goal events"""
        cursor = await self.conn.execute("""
            SELECT * FROM events 
            ORDER BY detected_at DESC 
            LIMIT ?
        """, (limit,))
        rows = await cursor.fetchall()
        return [dict(row) for row in rows]
    
    async def get_trade_stats(self) -> Dict[str, Any]:
        """Get trading statistics"""
        cursor = await self.conn.execute("""
            SELECT 
                COUNT(*) as total_trades,
                SUM(CASE WHEN status = 'closed' THEN 1 ELSE 0 END) as closed_trades,
                SUM(CASE WHEN status = 'open' THEN 1 ELSE 0 END) as open_trades,
                SUM(CASE WHEN pnl > 0 THEN 1 ELSE 0 END) as winning_trades,
                SUM(CASE WHEN pnl < 0 THEN 1 ELSE 0 END) as losing_trades,
                COALESCE(SUM(pnl), 0) as total_pnl,
                COALESCE(AVG(pnl), 0) as avg_pnl,
                COALESCE(AVG(pnl_pct), 0) as avg_pnl_pct
            FROM trades
        """)
        row = await cursor.fetchone()
        return dict(row) if row else {}
    
    async def close(self):
        """Close database connection"""
        if self.conn:
            await self.conn.close()
