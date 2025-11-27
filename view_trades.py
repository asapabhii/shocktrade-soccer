"""
View trade history and statistics from ShockTrade database
"""
import asyncio
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent / "backend"))

from backend.config import Config
from backend.database import Database
from backend.utils.logging import setup_logger

logger = setup_logger(__name__)


async def view_trades():
    """Display trade history and statistics"""
    
    config = Config()
    db = Database(config.database_path)
    await db.initialize()
    
    print("\n" + "=" * 80)
    print("SHOCKTRADE - TRADE HISTORY & STATISTICS")
    print("=" * 80 + "\n")
    
    # Get statistics
    stats = await db.get_trade_stats()
    
    print("OVERALL STATISTICS")
    print("-" * 80)
    print(f"Total Trades:      {stats.get('total_trades', 0)}")
    print(f"Open Positions:    {stats.get('open_trades', 0)}")
    print(f"Closed Positions:  {stats.get('closed_trades', 0)}")
    print(f"Winning Trades:    {stats.get('winning_trades', 0)}")
    print(f"Losing Trades:     {stats.get('losing_trades', 0)}")
    print(f"Total P/L:         ${stats.get('total_pnl', 0):.2f}")
    print(f"Average P/L:       ${stats.get('avg_pnl', 0):.2f}")
    print(f"Average P/L %:     {stats.get('avg_pnl_pct', 0):.2f}%")
    
    if stats.get('closed_trades', 0) > 0:
        win_rate = (stats.get('winning_trades', 0) / stats.get('closed_trades', 1)) * 100
        print(f"Win Rate:          {win_rate:.1f}%")
    
    print("\n")
    
    # Get recent events
    events = await db.get_recent_events(limit=10)
    
    if events:
        print("RECENT GOAL EVENTS")
        print("-" * 80)
        for event in events:
            detected = datetime.fromisoformat(event['detected_at'])
            print(f"{detected.strftime('%H:%M:%S')} | {event['league_name'] or 'Unknown'}")
            print(f"  {event['home_team']} {event['home_score']}-{event['away_score']} {event['away_team']}")
            print(f"  Goal: {event['scoring_team']} ({event['minute']}')")
            print()
    
    # Get open trades
    open_trades = await db.get_open_trades()
    
    if open_trades:
        print("\nOPEN POSITIONS")
        print("-" * 80)
        for trade in open_trades:
            entry_time = datetime.fromisoformat(trade['entry_time'])
            time_held = datetime.utcnow() - entry_time
            minutes_held = time_held.total_seconds() / 60
            
            print(f"Trade ID: {trade['trade_id'][:16]}...")
            print(f"  Team: {trade['team']}")
            print(f"  Entry: ${trade['entry_price']:.3f} x {trade['entry_amount']}")
            print(f"  Time Held: {minutes_held:.1f} minutes")
            print(f"  Pre-Goal Prob: {trade['pre_goal_probability']:.3f}")
            print()
    
    # Get closed trades
    cursor = await db.conn.execute("""
        SELECT * FROM trades 
        WHERE status = 'closed'
        ORDER BY exit_time DESC
        LIMIT 10
    """)
    rows = await cursor.fetchall()
    closed_trades = [dict(row) for row in rows]
    
    if closed_trades:
        print("\nRECENT CLOSED POSITIONS")
        print("-" * 80)
        for trade in closed_trades:
            exit_time = datetime.fromisoformat(trade['exit_time'])
            result_indicator = "[WIN]" if trade['pnl'] > 0 else "[LOSS]"
            
            print(f"{result_indicator} {exit_time.strftime('%H:%M:%S')} | {trade['team']}")
            print(f"  Entry: ${trade['entry_price']:.3f} → Exit: ${trade['exit_price']:.3f}")
            print(f"  P/L: ${trade['pnl']:+.2f} ({trade['pnl_pct']:+.2f}%)")
            print(f"  Reason: {trade['exit_reason']}")
            print()
    
    await db.close()
    
    print("=" * 80)
    print()


if __name__ == "__main__":
    asyncio.run(view_trades())
