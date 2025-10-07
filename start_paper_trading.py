from grid_bot import CompleteGridBot, BotConfig

# Phase 1 - Paper Trading (NO API KEYS NEEDED)
config = BotConfig.phase_1_beginner()

bot = CompleteGridBot(
    # Exchange (only for price data, no auth needed)
    exchange='binance',
    api_key='',  # Empty = paper trading
    secret='',   # Empty = paper trading
    symbol='BTC/USDT',
    
    # Grid setup (adjust based on current BTC price)
    lower_price=120000,
    upper_price=130000,
    num_grids=20,
    investment=1000,
    
    # Configuration
    config=config,
    
    # Paper trading enabled
    paper_trading=True
)

# Start the bot
print("\n🎮 Starting Paper Trading Bot...")
print("📊 Fetching real BTC prices, simulating trades")
print("💰 No real money at risk!")
print("⏸️  Press Ctrl+C to stop\n")

bot.start(check_interval=30)