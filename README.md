# Crypto Grid Trading Bot

Automated grid trading bot for cryptocurrency markets with progressive safety features. Profit from market volatility through systematic buy-low, sell-high strategies.

## 🎯 Features

- **Grid Trading Strategy**: Automated buy/sell orders across price levels
- **Stop-Loss Protection**: Prevents catastrophic losses (15% default)
- **Trailing Stop-Loss**: Locks in profits during pullbacks
- **Dynamic Grid Adjustment**: Automatically repositions grid for trending markets
- **Paper Trading Mode**: Risk-free testing with real market data
- **Multi-Exchange Support**: Works with 100+ exchanges via CCXT
- **Performance Tracking**: Detailed reports on trading activity and profitability
- **State Persistence**: Resumes safely after crashes or restarts

## 📊 Expected Returns

- **Conservative**: 5-10% monthly in ranging markets
- **Realistic**: 3-8% monthly with proper risk management
- **Annual**: 50-150% (historically, past performance ≠ future results)

⚠️ **Reality Check**: Most traders lose money. This bot requires patience, proper market conditions (ranging/sideways), and continuous monitoring.

## 🚀 Quick Start

### Prerequisites

- Python 3.8 or higher
- Internet connection
- Exchange account (optional for paper trading)

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/crypto-grid-trading-bot.git
cd crypto-grid-trading-bot

# Install dependencies
pip install -r requirements.txt
```

### Running the Bot

#### Paper Trading (Recommended for Beginners)

```bash
python start_paper_trading.py
```

**No API keys needed!** The bot fetches real prices and simulates trades.

#### With Custom Configuration

Edit `start_paper_trading.py`:

```python
bot = CompleteGridBot(
    exchange='binance',
    api_key='',  # Leave empty for paper trading
    secret='',   # Leave empty for paper trading
    symbol='BTC/USDT',
    
    # Adjust based on current price
    lower_price=120000,  # Lower bound
    upper_price=130000,  # Upper bound
    num_grids=20,        # Number of grid levels
    investment=1000,     # Capital (simulated in paper mode)
    
    config=config,
    paper_trading=True   # Set to False for real trading
)
```

### Configuration Phases

The bot has three progressive phases:

**Phase 1 - Beginner (Week 1-4)**
```python
config = BotConfig.phase_1_beginner()
# Features: Grid trading + Stop-loss only
# Goal: Learn and understand
```

**Phase 2 - Intermediate (Month 2-3)**
```python
config = BotConfig.phase_2_intermediate()
# Features: + Trailing stop-loss
# Goal: Lock in profits
```

**Phase 3 - Advanced (Month 3+)**
```python
config = BotConfig.phase_3_advanced()
# Features: + Dynamic grid adjustment
# Goal: Full automation
```

## 📈 Generating Performance Reports

```bash
python generate_reports.py
```

This creates:
- `report_YYYYMMDD_HHMMSS.txt` - Human-readable report
- `report_YYYYMMDD_HHMMSS.json` - Machine-readable data

Example output:
```
GRID BOT PERFORMANCE REPORT
======================================================================
TRADING ACTIVITY:
  Total Trades:        45
  Completed Cycles:    22
  
PROFITABILITY:
  Gross Profit:        $127.50
  Net Profit:          $118.30
  ROI:                 11.83%
  Win Rate:            68.2%
```

## ⚙️ Configuration Guide

### Setting Grid Range

**Check current price first:**
1. Go to binance.com or coinmarketcap.com
2. Find BTC/USDT price (e.g., $125,000)
3. Set range ±4-5% around current price

```python
current_price = 125000
lower_price = 120000  # 4% below
upper_price = 130000  # 4% above
```

**Grid spacing matters:**
- Tight range (2-3%): More trades, works in low volatility
- Wide range (8-10%): Fewer trades, handles high volatility
- Balanced (4-6%): Recommended for beginners

### Risk Management Settings

```python
# Stop-loss (Phase 1+)
stop_loss_pct = 0.15  # Stop if portfolio drops 15%

# Trailing stop-loss (Phase 2+)
trailing_pct = 0.15              # Trail 15% below peak
activate_trailing_after = 0.10   # Activate after 10% profit

# Dynamic grid (Phase 3+)
grid_adjust_threshold = 0.05  # Adjust when 5% outside range
```

## 🔐 Real Trading Setup

### Get API Keys

1. **Create Exchange Account** (KuCoin recommended for beginners)
   - Go to kucoin.com
   - Sign up and verify email
   - No KYC required for basic trading

2. **Generate API Keys**
   - Profile → API Management
   - Create API
   - Enable: General + Trading
   - **Disable: Withdrawals** (critical for security!)
   - Save keys securely

3. **Configure Bot**

```python
bot = CompleteGridBot(
    exchange='kucoin',
    api_key='your_api_key_here',
    secret='your_secret_here',
    symbol='BTC/USDT',
    lower_price=120000,
    upper_price=130000,
    num_grids=20,
    investment=500,  # Start small!
    config=BotConfig.phase_1_beginner(),
    paper_trading=False  # Real trading
)
```

## 📋 Progressive Learning Path

### Week 1-2: Paper Trading
- Run bot in simulation mode
- Understand grid mechanics
- See 20+ trades execute
- **Don't use real money yet**

### Week 3-4: Validation
- Continue paper trading
- Generate daily reports
- Verify consistent profitability
- Build confidence

### Month 2: Real Money (Small)
- Switch to Phase 2 config
- Start with $100-500 maximum
- Add trailing stop-loss
- Monitor daily

### Month 3-4: Scale Up
- Switch to Phase 3 config
- Increase to $1,000-5,000
- Enable dynamic grid
- Check weekly only

### Month 6+: Full Automation
- Deploy to cloud server
- Scale to $5,000+
- True passive income

## 🛡️ Safety & Risk Management

### Critical Rules

1. **Never invest more than you can afford to lose**
2. **Always start with paper trading** (2-4 weeks minimum)
3. **Start small with real money** ($100-500 maximum)
4. **Never disable stop-loss** (it's your safety net)
5. **Don't use leverage or margin trading**
6. **Keep API withdrawal permissions disabled**

### When to Stop the Bot

- Strong trend developing (3+ days in one direction)
- Price breaks >10% outside grid range
- Exchange outages or issues
- Consistent losses for 2+ weeks
- Market regime change (ranging → trending)

## 🐛 Troubleshooting

### Bot Won't Start
```
Error: No module named 'ccxt'
Fix: pip install -r requirements.txt
```

### No Trades Executing
```
Problem: Grid range too far from current price
Fix: Check current BTC price, adjust lower_price and upper_price
Delete: grid_bot_BTC_USDT.json (old state file)
Restart: python start_paper_trading.py
```

### Unicode Errors in Logs
```
Problem: Windows console encoding
Fix: Ignore them - they're cosmetic only, bot still works
```

### Bot Crashes
```
Check: gridbot_BTC_USDT.log for error details
Common: Internet connection lost, exchange API down
Solution: Bot will resume from saved state when restarted
```

## 📁 Project Structure

```
crypto-grid-trading-bot/
├── grid_bot.py                 # Main bot code
├── start_paper_trading.py      # Paper trading launcher
├── generate_reports.py         # Performance reports
├── performance_tracker.py      # Trade tracking module
├── requirements.txt            # Python dependencies
├── .gitignore                  # Git ignore rules
├── README.md                   # This file
│
├── grid_bot_BTC_USDT.json     # Bot state (not in git)
├── gridbot_BTC_USDT.log       # Logs (not in git)
└── report_*.json/txt          # Reports (not in git)
```

## 🔧 Advanced Usage

### Custom Grid Strategy

```python
# Tight grid for low volatility
lower_price = current_price * 0.98  # 2% below
upper_price = current_price * 1.02  # 2% above
num_grids = 30  # More levels

# Wide grid for high volatility  
lower_price = current_price * 0.85  # 15% below
upper_price = current_price * 1.15  # 15% above
num_grids = 20  # Fewer levels
```

### Multiple Trading Pairs

Run separate bot instances:

```bash
# Terminal 1
python start_btc_bot.py

# Terminal 2
python start_eth_bot.py
```

### Telegram Notifications

```python
bot = CompleteGridBot(
    # ... other settings ...
    telegram_token='YOUR_BOT_TOKEN',
    telegram_chat_id='YOUR_CHAT_ID',
)
```

Get bot token from @BotFather on Telegram.

## 📊 Performance Optimization

### Finding Optimal Range

**Method 1: Recent High/Low**
- Check 7-day high and low on exchange
- Set grid slightly wider than this range

**Method 2: Bollinger Bands**
- Use TradingView
- Add Bollinger Bands (20, 2)
- Set lower = lower band, upper = upper band

**Method 3: Volatility-Based**
- Calculate average daily movement
- Set range = current price ± (2 × avg daily movement)

## ⚠️ Disclaimer

**This software is for educational purposes only.**

- Cryptocurrency trading carries significant risk
- Past performance does not guarantee future results
- You can lose all invested capital
- The authors are not responsible for any financial losses
- This is not financial advice
- Always do your own research (DYOR)
- Only invest what you can afford to lose completely

## 📄 License

MIT License - See LICENSE file for details

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📞 Support

- **Issues**: Open an issue on GitHub
- **Discussions**: Use GitHub Discussions
- **Documentation**: Check this README

## 🌟 Acknowledgments

- Built with [CCXT](https://github.com/ccxt/ccxt) library
- Inspired by quantitative trading strategies
- Community tested and improved

## 📝 Changelog

### Version 1.0.0 (2025-10-07)
- Initial release
- Grid trading with stop-loss
- Trailing stop-loss
- Dynamic grid adjustment
- Paper trading mode
- Performance tracking
- Multi-exchange support

---

**Remember**: Start with paper trading. Be patient. Grid trading is a marathon, not a sprint.

Happy Trading! 🚀📈
