# ShockTrade - Soccer Only Edition

**Backend-only automated trading system for soccer prediction markets**

ShockTrade detects live soccer goals and executes immediate trades on underdog teams, capitalizing on market inefficiencies during rapid price movements.

---

## Core Strategy

1. **Live Goal Detection** - Polls soccer matches every 0.5-1.0 seconds
2. **Underdog Identification** - Checks if scoring team had <50% win probability before goal
3. **Immediate Execution** - Buys YES contracts instantly after goal detection
4. **Automated Exits** - Closes positions via Take Profit (10%), Stop Loss (20%), or Timeout (5 min)

---


---

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` to customize settings (optional - defaults work for mock mode).

### 3. Run

```bash
python backend/main.py
```

---

## Configuration

### Exchange Modes

- **mock** (default) - Simulated trading with instant fills
- **kalshi** - Kalshi exchange (requires API keys)
- **polymarket** - Polymarket/Gamma (future)

### Trading Parameters

| Parameter | Default | Description |
|-----------|---------|-------------|
| `TAKE_PROFIT_PCT` | 10 | Exit when profit reaches this % |
| `STOP_LOSS_PCT` | 20 | Exit when loss reaches this % |
| `TIMEOUT_MINUTES` | 5 | Exit after this many minutes |
| `UNDERDOG_THRESHOLD` | 0.50 | Max pre-goal probability to qualify as underdog |
| `POLLING_INTERVAL` | 1.0 | Seconds between match polls |
| `MOCK_TRADE_AMOUNT` | 100 | Contract amount per trade (mock mode) |

### Monitored Leagues

Default leagues (API-Football IDs):
- **39** - English Premier League
- **140** - La Liga
- **78** - Bundesliga
- **135** - Serie A
- **2** - UEFA Champions League

---

## Database Schema

### `events` Table
Stores all detected goal events with match details, scores, and timestamps.

### `trades` Table
Stores all trade executions with entry/exit prices, P/L, and exit reasons.

---

## API Integration

### API-Football (Optional)

Get free API key: https://www.api-football.com/

Add to `.env`:
```
API_FOOTBALL_KEY=your_key_here
```

Without API key, system uses **mock data provider** with simulated matches.

### Kalshi (Production)

1. Get API credentials from Kalshi
2. Add to `.env`:
```
EXCHANGE_MODE=kalshi
KALSHI_API_KEY=your_key
KALSHI_PRIVATE_KEY=your_private_key
```

---

## Usage Examples

### Mock Mode (Default)
```bash
python backend/main.py
```

Runs with simulated matches and instant-fill mock exchange.

### Production Mode (Kalshi)
```bash
# Set in .env: EXCHANGE_MODE=kalshi
python backend/main.py
```

Connects to real Kalshi API and executes live trades.

---

## Testing

The system includes:
- Mock exchange with realistic price simulation
- Mock football feed with dynamic score changes
- Full database persistence for analysis
- Comprehensive logging with timestamps

---

## Logs

All events are logged with timestamps and color coding:

- **INFO** - System events, trade executions
- **WARNING** - Non-critical issues
- **ERROR** - Failures, exceptions
- **GOAL** - Goal detections
- **TRADE** - Trade executions
- **PROFIT** - Winning exits
- **LOSS** - Losing exits

---

## Future Extensions

The architecture supports easy extension to:
- **NFL** - American football markets
- **NBA** - Basketball markets
- **Tennis** - Tennis match markets
- **Polymarket** - Additional exchange connector

---

## Risk Management

Built-in protections:
- **Stop Loss** - Limits downside risk
- **Take Profit** - Locks in gains
- **Timeout** - Prevents indefinite holds
- **Freshness Check** - Ignores stale goal data
- **Deduplication** - Prevents duplicate trades

---

## System Flow

```
1. Poll live matches (0.5-1.0s interval)
2. Detect score changes → Goal event
3. Fetch market price for scoring team
4. Check if underdog (pre-goal prob < 50%)
5. Execute BUY order immediately
6. Monitor position continuously
7. Exit on TP/SL/Timeout
8. Record P/L to database
```

---

## Data Persistence

All data stored in `shock_trader.db`:
- Goal events with full match context
- Trade executions with entry/exit details
- P/L calculations and exit reasons
- Timestamps for all operations

Query with any SQLite client:
```bash
sqlite3 shock_trader.db "SELECT * FROM trades ORDER BY entry_time DESC LIMIT 10;"
```

---

## Disclaimer

Educational and research purposes only.
Not financial advice.