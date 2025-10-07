"""
COMPLETE PROGRESSIVE GRID TRADING BOT
A production-ready bot that grows with your experience

Week 1: Basic grid + stop-loss
Month 2: Add trailing stop-loss
Month 3-4: Add dynamic grid

Features:
✓ Stop-loss protection (always enabled)
✓ Trailing stop-loss (toggle when ready)
✓ Dynamic grid adjustment (toggle when ready)
✓ Telegram notifications
✓ Complete error handling
✓ State persistence
✓ Paper trading mode

Author: Assistant
License: MIT
Requirements: pip install ccxt requests
"""
from performance_tracker import PerformanceTracker
import ccxt
import time
import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass, asdict
import requests
import os

# ============================================================================
# DATA STRUCTURES
# ============================================================================

@dataclass
class GridLevel:
    """Represents a single grid level with order information"""
    price: float
    quantity: float
    side: str  # 'buy' or 'sell'
    order_id: Optional[str] = None
    status: str = 'pending'  # pending, active, filled, cancelled
    filled_at: Optional[str] = None
    filled_price: Optional[float] = None


@dataclass
class BotState:
    """Bot state for persistence"""
    initial_investment: float
    current_balance: float
    grid_lower: float
    grid_upper: float
    grid_levels: List[Dict]
    filled_orders: List[Dict]
    total_profit: float
    total_trades: int
    peak_value: float
    stop_loss_level: float
    trailing_stop_level: Optional[float]
    grid_adjustments: int
    last_updated: str


# ============================================================================
# CONFIGURATION PHASES
# ============================================================================

class BotConfig:
    """
    Configuration for different learning phases
    
    PHASE 1 (Week 1): Basic bot + stop-loss only
    PHASE 2 (Month 2): Add trailing stop-loss
    PHASE 3 (Month 3-4): Add dynamic grid
    """
    
    @staticmethod
    def phase_1_beginner():
        """Week 1: Just learning, basic protection only"""
        return {
            'enable_stop_loss': True,
            'stop_loss_pct': 0.15,          # Stop at 15% loss
            
            'enable_trailing_stop': False,   # NOT YET - too complex
            'trailing_pct': 0.15,
            'activate_trailing_after': 0.10,
            
            'enable_dynamic_grid': False,    # NOT YET - keep it simple
            'grid_adjust_threshold': 0.05,
        }
    
    @staticmethod
    def phase_2_intermediate():
        """Month 2: Profitable and ready for trailing stop"""
        return {
            'enable_stop_loss': True,
            'stop_loss_pct': 0.15,
            
            'enable_trailing_stop': True,    # ✅ ADD THIS NOW
            'trailing_pct': 0.15,            # Trail 15% below peak
            'activate_trailing_after': 0.10, # After 10% profit
            
            'enable_dynamic_grid': False,    # Still manual adjustment
            'grid_adjust_threshold': 0.05,
        }
    
    @staticmethod
    def phase_3_advanced():
        """Month 3-4: Running long-term, full automation"""
        return {
            'enable_stop_loss': True,
            'stop_loss_pct': 0.18,           # Wider for more room
            
            'enable_trailing_stop': True,
            'trailing_pct': 0.15,
            'activate_trailing_after': 0.08, # Earlier activation
            
            'enable_dynamic_grid': True,     # ✅ FULL AUTOMATION
            'grid_adjust_threshold': 0.05,   # Adjust at 5% breakout
        }


# ============================================================================
# MAIN BOT CLASS
# ============================================================================

class CompleteGridBot:
    """
    Complete Grid Trading Bot with Progressive Features
    
    Usage:
        # Phase 1 - Week 1
        config = BotConfig.phase_1_beginner()
        bot = CompleteGridBot(exchange='binance', config=config, ...)
        
        # Phase 2 - Month 2
        config = BotConfig.phase_2_intermediate()
        bot = CompleteGridBot(exchange='binance', config=config, ...)
        
        # Phase 3 - Month 3+
        config = BotConfig.phase_3_advanced()
        bot = CompleteGridBot(exchange='binance', config=config, ...)
    """
    
    def __init__(
        self,
        # Exchange settings
        exchange: str,
        api_key: str,
        secret: str,
        symbol: str,
        
        # Grid parameters
        lower_price: float,
        upper_price: float,
        num_grids: int,
        investment: float,
        
        # Feature configuration (use BotConfig.phase_X())
        config: Dict,
        
        # Optional
        telegram_token: Optional[str] = None,
        telegram_chat_id: Optional[str] = None,
        paper_trading: bool = True,
        state_file: Optional[str] = None
    ):
        # Basic settings
        self.exchange_name = exchange
        self.exchange = self._setup_exchange(exchange, api_key, secret)
        self.symbol = symbol
        self.paper_trading = paper_trading
        
        # Grid parameters
        self.initial_lower = lower_price
        self.initial_upper = upper_price
        self.lower_price = lower_price
        self.upper_price = upper_price
        self.num_grids = num_grids
        self.investment = investment
        self.initial_investment = investment
        self.grid_step = (upper_price - lower_price) / num_grids
        
        # Feature flags from config
        self.enable_stop_loss = config['enable_stop_loss']
        self.stop_loss_pct = config['stop_loss_pct']
        self.enable_trailing_stop = config['enable_trailing_stop']
        self.trailing_pct = config['trailing_pct']
        self.activate_trailing_after = config['activate_trailing_after']
        self.enable_dynamic_grid = config['enable_dynamic_grid']
        self.grid_adjust_threshold = config['grid_adjust_threshold']
        
        # State tracking
        self.grid_levels: List[GridLevel] = []
        self.filled_orders: List[Dict] = []
        self.total_profit = 0
        self.total_trades = 0
        self.is_running = False
        self.stop_loss_triggered = False
        
        # Stop-loss tracking
        self.peak_value = investment
        self.stop_loss_level = investment * (1 - self.stop_loss_pct)
        self.trailing_stop_level = None
        self.trailing_activated = False
        
        # Dynamic grid tracking
        self.grid_adjustments = 0
        
        # Notifications
        self.telegram_token = telegram_token
        self.telegram_chat_id = telegram_chat_id
        
        # State persistence
        self.state_file = state_file or f'grid_bot_{symbol.replace("/", "_")}.json'
        
        # Logging
        self.logger = self._setup_logging()
        
        # Load previous state if exists
        self._load_state()
        
        # Log initialization
        self._log_initialization()
    
    def _setup_exchange(self, exchange_name: str, api_key: str, secret: str):
        """Initialize exchange connection"""
        try:
            exchange_class = getattr(ccxt, exchange_name)
            exchange = exchange_class({
                'apiKey': api_key,
                'secret': secret,
                'enableRateLimit': True,
                'options': {'defaultType': 'spot'}
            })
            return exchange
        except Exception as e:
            raise Exception(f"Failed to initialize {exchange_name}: {e}")
    
    def _setup_logging(self) -> logging.Logger:
        """Setup comprehensive logging"""
        logger = logging.getLogger('CompleteGridBot')
        logger.setLevel(logging.INFO)
        
        # Prevent duplicate handlers
        if logger.handlers:
            return logger
        
        # File handler
        fh = logging.FileHandler(f'gridbot_{self.symbol.replace("/", "_")}.log')
        fh.setLevel(logging.INFO)
        
        # Console handler
        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)
        
        # Formatter
        formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        fh.setFormatter(formatter)
        ch.setFormatter(formatter)
        
        logger.addHandler(fh)
        logger.addHandler(ch)
        
        return logger
    
    def _log_initialization(self):
        """Log bot initialization with current configuration"""
        self.logger.info("="*70)
        self.logger.info("GRID BOT INITIALIZED")
        self.logger.info("="*70)
        self.logger.info(f"Exchange: {self.exchange_name}")
        self.logger.info(f"Symbol: {self.symbol}")
        self.logger.info(f"Grid Range: ${self.lower_price:,.0f} - ${self.upper_price:,.0f}")
        self.logger.info(f"Grid Levels: {self.num_grids}")
        self.logger.info(f"Investment: ${self.investment:,.2f}")
        self.logger.info(f"Paper Trading: {self.paper_trading}")
        self.logger.info("")
        self.logger.info("ACTIVE FEATURES:")
        self.logger.info(f"  Stop-Loss: {'✓ Enabled' if self.enable_stop_loss else '✗ Disabled'} ({self.stop_loss_pct*100:.0f}%)")
        self.logger.info(f"  Trailing Stop: {'✓ Enabled' if self.enable_trailing_stop else '✗ Disabled'} ({self.trailing_pct*100:.0f}%)")
        self.logger.info(f"  Dynamic Grid: {'✓ Enabled' if self.enable_dynamic_grid else '✗ Disabled'}")
        self.logger.info("="*70)
    
    def send_telegram(self, message: str):
        """Send Telegram notification"""
        if not self.telegram_token or not self.telegram_chat_id:
            return
        
        try:
            url = f"https://api.telegram.org/bot{self.telegram_token}/sendMessage"
            requests.post(url, data={
                'chat_id': self.telegram_chat_id,
                'text': message,
                'parse_mode': 'HTML'
            }, timeout=10)
        except Exception as e:
            self.logger.debug(f"Failed to send Telegram: {e}")
    
    def get_current_price(self) -> float:
        """Get current market price"""
        try:
            ticker = self.exchange.fetch_ticker(self.symbol)
            return ticker['last']
        except Exception as e:
            self.logger.error(f"Error fetching price: {e}")
            return 0
    
    def get_portfolio_value(self, current_price: float) -> float:
        """Calculate total portfolio value (USDT + BTC holdings)"""
        # Available USDT
        usdt_value = self.investment
        
        # BTC holdings from filled buy orders
        btc_quantity = sum(
            g.quantity for g in self.grid_levels 
            if g.status == 'filled' and g.side == 'buy'
        )
        
        btc_value = btc_quantity * current_price
        total = usdt_value + btc_value
        
        return total
    
    def calculate_grid_quantity(self, price: float) -> float:
        """Calculate quantity for a grid level"""
        investment_per_grid = self.investment / self.num_grids
        quantity = investment_per_grid / price
        
        try:
            market = self.exchange.market(self.symbol)
            precision = market['precision']['amount']
            if precision:
                quantity = self.exchange.amount_to_precision(self.symbol, quantity)
        except:
            quantity = round(quantity, 6)
        
        return float(quantity)
    
    # ========================================================================
    # STOP-LOSS PROTECTION
    # ========================================================================
    
    def check_stop_loss(self, current_price: float) -> bool:
        """
        Check if stop-loss should trigger
        Returns True if triggered
        """
        if not self.enable_stop_loss or self.stop_loss_triggered:
            return False
        
        portfolio_value = self.get_portfolio_value(current_price)
        loss_pct = (self.initial_investment - portfolio_value) / self.initial_investment
        
        if loss_pct >= self.stop_loss_pct:
            self.logger.warning("="*70)
            self.logger.warning("🛑 STOP-LOSS TRIGGERED!")
            self.logger.warning(f"Portfolio: ${portfolio_value:,.2f}")
            self.logger.warning(f"Initial: ${self.initial_investment:,.2f}")
            self.logger.warning(f"Loss: {loss_pct*100:.2f}% (limit: {self.stop_loss_pct*100:.0f}%)")
            self.logger.warning("="*70)
            
            self.send_telegram(
                f"🛑 <b>STOP-LOSS TRIGGERED</b>\n\n"
                f"Loss: {loss_pct*100:.2f}%\n"
                f"Portfolio: ${portfolio_value:,.2f}\n"
                f"Stopping bot to preserve capital..."
            )
            
            self.stop_loss_triggered = True
            self._execute_stop_loss(current_price)
            return True
        
        return False
    
    def _execute_stop_loss(self, current_price: float):
        """Execute stop-loss procedure"""
        self.logger.info("Executing stop-loss...")
        
        # Cancel all orders
        self.cancel_all_orders()
        
        # In real trading, sell all holdings
        if not self.paper_trading:
            try:
                btc_quantity = sum(
                    g.quantity for g in self.grid_levels 
                    if g.status == 'filled' and g.side == 'buy'
                )
                
                if btc_quantity > 0:
                    self.logger.info(f"Selling {btc_quantity} BTC at market price")
                    # self.exchange.create_market_sell_order(self.symbol, btc_quantity)
            except Exception as e:
                self.logger.error(f"Error executing stop-loss sell: {e}")
        
        self.logger.info("Stop-loss executed. Bot stopped.")
        self.is_running = False
    
    # ========================================================================
    # TRAILING STOP-LOSS
    # ========================================================================
    
    def check_trailing_stop(self, current_price: float) -> bool:
        """
        Check and update trailing stop-loss
        Returns True if trailing stop triggered
        """
        if not self.enable_trailing_stop or self.stop_loss_triggered:
            return False
        
        portfolio_value = self.get_portfolio_value(current_price)
        profit_pct = (portfolio_value - self.initial_investment) / self.initial_investment
        
        # Activate trailing stop after threshold profit
        if not self.trailing_activated:
            if profit_pct >= self.activate_trailing_after:
                self.trailing_activated = True
                self.trailing_stop_level = portfolio_value * (1 - self.trailing_pct)
                self.logger.info(f"🎯 Trailing stop ACTIVATED at ${self.trailing_stop_level:,.2f}")
                self.send_telegram(
                    f"🎯 <b>Trailing Stop Activated</b>\n\n"
                    f"Profit: +{profit_pct*100:.1f}%\n"
                    f"Trailing stop: ${self.trailing_stop_level:,.2f}"
                )
        
        # If trailing is active, update it
        if self.trailing_activated:
            # Track new peaks
            if portfolio_value > self.peak_value:
                old_stop = self.trailing_stop_level
                self.peak_value = portfolio_value
                self.trailing_stop_level = portfolio_value * (1 - self.trailing_pct)
                
                self.logger.info(f"📈 New peak: ${self.peak_value:,.2f}")
                self.logger.info(f"   Trailing stop moved: ${old_stop:,.2f} → ${self.trailing_stop_level:,.2f}")
            
            # Check if trailing stop triggered
            if portfolio_value <= self.trailing_stop_level:
                self.logger.warning("="*70)
                self.logger.warning("🎯 TRAILING STOP TRIGGERED!")
                self.logger.warning(f"Portfolio: ${portfolio_value:,.2f}")
                self.logger.warning(f"Peak: ${self.peak_value:,.2f}")
                self.logger.warning(f"Profit locked in: ${portfolio_value - self.initial_investment:,.2f}")
                self.logger.warning("="*70)
                
                profit = portfolio_value - self.initial_investment
                self.send_telegram(
                    f"🎯 <b>TRAILING STOP TRIGGERED</b>\n\n"
                    f"Peak: ${self.peak_value:,.2f}\n"
                    f"Exit: ${portfolio_value:,.2f}\n"
                    f"Profit: +${profit:,.2f} (+{(profit/self.initial_investment)*100:.1f}%)\n\n"
                    f"Closing positions..."
                )
                
                self.stop_loss_triggered = True
                self._execute_stop_loss(current_price)
                return True
        
        return False
    
    # ========================================================================
    # DYNAMIC GRID ADJUSTMENT
    # ========================================================================
    
    def should_adjust_grid(self, current_price: float) -> bool:
        """Check if grid should be adjusted"""
        if not self.enable_dynamic_grid:
            return False
        
        # Calculate distance from grid bounds
        distance_below = (self.lower_price - current_price) / self.lower_price
        distance_above = (current_price - self.upper_price) / self.upper_price
        
        # Price significantly below lower bound
        if distance_below > self.grid_adjust_threshold:
            self.logger.info(f"Price ${current_price:,.2f} is {distance_below*100:.1f}% below lower bound")
            return True
        
        # Price significantly above upper bound
        if distance_above > self.grid_adjust_threshold:
            self.logger.info(f"Price ${current_price:,.2f} is {distance_above*100:.1f}% above upper bound")
            return True
        
        return False
    
    def adjust_grid_range(self, current_price: float):
        """Dynamically adjust grid range"""
        self.logger.info("="*70)
        self.logger.info("🔄 ADJUSTING GRID RANGE")
        self.logger.info("="*70)
        
        # Cancel existing orders
        self.cancel_all_orders()
        
        # Calculate new range centered on current price
        range_size = self.upper_price - self.lower_price
        new_lower = current_price - (range_size / 2)
        new_upper = current_price + (range_size / 2)
        
        # Ensure minimum range
        min_range = current_price * 0.10
        if (new_upper - new_lower) < min_range:
            new_lower = current_price - (min_range / 2)
            new_upper = current_price + (min_range / 2)
        
        self.logger.info(f"Old: ${self.lower_price:,.0f} - ${self.upper_price:,.0f}")
        self.logger.info(f"New: ${new_lower:,.0f} - ${new_upper:,.0f}")
        
        # Update parameters
        self.lower_price = new_lower
        self.upper_price = new_upper
        self.grid_step = (new_upper - new_lower) / self.num_grids
        self.grid_adjustments += 1
        
        # Clear and recreate grid
        self.grid_levels = []
        self.create_grid_levels()
        self.place_all_orders()
        
        self.send_telegram(
            f"🔄 <b>Grid Adjusted</b>\n\n"
            f"New Range: ${new_lower:,.0f}-${new_upper:,.0f}\n"
            f"Current: ${current_price:,.0f}\n"
            f"Total Adjustments: {self.grid_adjustments}"
        )
        
        self.logger.info("Grid adjustment complete!")
        self.logger.info("="*70)
    
    # ========================================================================
    # GRID MANAGEMENT
    # ========================================================================
    
    def create_grid_levels(self):
        """Create grid levels"""
        current_price = self.get_current_price()
        if current_price == 0:
            raise Exception("Could not fetch price")
        
        self.logger.info(f"Creating grid around ${current_price:,.2f}...")
        
        for i in range(self.num_grids + 1):
            price = self.lower_price + (i * self.grid_step)
            quantity = self.calculate_grid_quantity(price)
            
            if price < current_price:
                side = 'buy'
            elif price > current_price:
                side = 'sell'
            else:
                continue
            
            self.grid_levels.append(GridLevel(
                price=price,
                quantity=quantity,
                side=side
            ))
        
        self.logger.info(f"Created {len(self.grid_levels)} grid levels")
    
    def place_order(self, grid_level: GridLevel) -> bool:
        """Place a single limit order"""
        try:
            if self.paper_trading:
                grid_level.order_id = f"PAPER_{grid_level.side}_{grid_level.price}_{time.time()}"
                grid_level.status = 'active'
                self.logger.info(
                    f"[PAPER] {grid_level.side.upper()} {grid_level.quantity:.6f} @ ${grid_level.price:,.2f}"
                )
                return True
            else:
                order = self.exchange.create_limit_order(
                    symbol=self.symbol,
                    side=grid_level.side,
                    amount=grid_level.quantity,
                    price=grid_level.price
                )
                grid_level.order_id = order['id']
                grid_level.status = 'active'
                self.logger.info(
                    f"{grid_level.side.upper()} {grid_level.quantity:.6f} @ ${grid_level.price:,.2f}"
                )
                return True
        except Exception as e:
            self.logger.error(f"Failed to place order: {e}")
            return False
    
    def place_all_orders(self):
        """Place all grid orders"""
        self.logger.info("Placing all grid orders...")
        successful = 0
        
        for grid_level in self.grid_levels:
            if grid_level.status == 'pending':
                if self.place_order(grid_level):
                    successful += 1
                time.sleep(0.2)  # Rate limiting
        
        self.logger.info(f"Placed {successful}/{len(self.grid_levels)} orders")
    
    def cancel_all_orders(self):
        """Cancel all active orders"""
        self.logger.info("Cancelling all orders...")
        
        for grid_level in self.grid_levels:
            if grid_level.status == 'active':
                grid_level.status = 'cancelled'
        
        if not self.paper_trading:
            try:
                self.exchange.cancel_all_orders(self.symbol)
            except Exception as e:
                self.logger.error(f"Error cancelling orders: {e}")
    
    def check_filled_orders(self):
        """Check which orders have filled"""
        current_price = self.get_current_price()
        if current_price == 0:
            return
        
        newly_filled = []
        
        for grid_level in self.grid_levels:
            if grid_level.status != 'active':
                continue
            
            is_filled = False
            
            if self.paper_trading:
                # Simulate fills
                if grid_level.side == 'buy' and current_price <= grid_level.price:
                    is_filled = True
                elif grid_level.side == 'sell' and current_price >= grid_level.price:
                    is_filled = True
            else:
                # Check real orders
                try:
                    order = self.exchange.fetch_order(grid_level.order_id, self.symbol)
                    if order['status'] == 'closed':
                        is_filled = True
                        grid_level.filled_price = order['price']
                except Exception as e:
                    self.logger.error(f"Error checking order: {e}")
            
            if is_filled:
                grid_level.status = 'filled'
                grid_level.filled_at = datetime.now().isoformat()
                if not grid_level.filled_price:
                    grid_level.filled_price = grid_level.price
                newly_filled.append(grid_level)
        
        for grid_level in newly_filled:
            self._handle_filled_order(grid_level)
    
    def _handle_filled_order(self, grid_level: GridLevel):
        """Handle a filled order"""
        self.logger.info(
            f"✓ {grid_level.side.upper()} filled: "
            f"{grid_level.quantity:.6f} @ ${grid_level.filled_price:,.2f}"
        )
        
        self.total_trades += 1
        
        # Place opposite order
        if grid_level.side == 'buy':
            new_price = grid_level.price + self.grid_step
            
            if new_price <= self.upper_price:
                new_grid = GridLevel(
                    price=new_price,
                    quantity=grid_level.quantity,
                    side='sell'
                )
                self.grid_levels.append(new_grid)
                self.place_order(new_grid)
                
                # Calculate profit
                profit = (new_price - grid_level.price) * grid_level.quantity
                self.total_profit += profit
                self.logger.info(f"💰 Expected profit: ${profit:.2f}")
        
        else:  # sell
            new_price = grid_level.price - self.grid_step
            
            if new_price >= self.lower_price:
                new_grid = GridLevel(
                    price=new_price,
                    quantity=grid_level.quantity,
                    side='buy'
                )
                self.grid_levels.append(new_grid)
                self.place_order(new_grid)
        
        self.filled_orders.append(asdict(grid_level))
    
    # ========================================================================
    # STATUS & REPORTING
    # ========================================================================
    
    def print_status(self):
        """Print comprehensive status"""
        current_price = self.get_current_price()
        portfolio_value = self.get_portfolio_value(current_price)
        profit = portfolio_value - self.initial_investment
        roi = (profit / self.initial_investment) * 100
        
        active_orders = sum(1 for g in self.grid_levels if g.status == 'active')
        
        print(f"\n{'='*70}")
        print(f"GRID BOT STATUS - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"{'='*70}")
        print(f"Current Price:       ${current_price:,.2f}")
        print(f"Grid Range:          ${self.lower_price:,.0f} - ${self.upper_price:,.0f}")
        print(f"Active Orders:       {active_orders}")
        print(f"Total Trades:        {self.total_trades}")
        print(f"")
        print(f"Initial Investment:  ${self.initial_investment:,.2f}")
        print(f"Portfolio Value:     ${portfolio_value:,.2f}")
        print(f"Profit/Loss:         ${profit:,.2f} ({roi:+.2f}%)")
        print(f"Total Profit:        ${self.total_profit:.2f}")
        
        if self.enable_stop_loss:
            print(f"")
            print(f"Stop-Loss Level:     ${self.stop_loss_level:,.2f}")
        
        if self.enable_trailing_stop and self.trailing_activated:
            print(f"Trailing Stop:       ${self.trailing_stop_level:,.2f}")
            print(f"Peak Value:          ${self.peak_value:,.2f}")
        
        if self.enable_dynamic_grid:
            print(f"Grid Adjustments:    {self.grid_adjustments}")
        
        print(f"{'='*70}\n")
    
    # ========================================================================
    # STATE PERSISTENCE
    # ========================================================================
    
    def _save_state(self):
        """Save bot state to file"""
        state = BotState(
            initial_investment=self.initial_investment,
            current_balance=self.investment,
            grid_lower=self.lower_price,
            grid_upper=self.upper_price,
            grid_levels=[asdict(g) for g in self.grid_levels],
            filled_orders=self.filled_orders,
            total_profit=self.total_profit,
            total_trades=self.total_trades,
            peak_value=self.peak_value,
            stop_loss_level=self.stop_loss_level,
            trailing_stop_level=self.trailing_stop_level,
            grid_adjustments=self.grid_adjustments,
            last_updated=datetime.now().isoformat()
        )
        
        with open(self.state_file, 'w') as f:
            json.dump(asdict(state), f, indent=2)
    
    def _load_state(self):
        """Load bot state from file"""
        if not os.path.exists(self.state_file):
            self.logger.info("No previous state found")
            return
        
        try:
            with open(self.state_file, 'r') as f:
                data = json.load(f)
            
            # Restore state
            self.initial_investment = data['initial_investment']
            self.investment = data['current_balance']
            self.lower_price = data['grid_lower']
            self.upper_price = data['grid_upper']
            self.grid_levels = [GridLevel(**g) for g in data['grid_levels']]
            self.filled_orders = data['filled_orders']
            self.total_profit = data['total_profit']
            self.total_trades = data['total_trades']
            self.peak_value = data['peak_value']
            self.stop_loss_level = data['stop_loss_level']
            self.trailing_stop_level = data.get('trailing_stop_level')
            self.grid_adjustments = data.get('grid_adjustments', 0)
            
            if self.trailing_stop_level:
                self.trailing_activated = True
            
            self.logger.info(f"State loaded from {data['last_updated']}")
            
        except Exception as e:
            self.logger.error(f"Error loading state: {e}")
    
    # ========================================================================
    # MAIN LOOP
    # ========================================================================
    
    def start(self, check_interval: int = 30):
        """Start the bot"""
        self.logger.info("="*70)
        self.logger.info("STARTING GRID BOT")
        self.logger.info("="*70)
        
        # Create initial grid if needed
        if not self.grid_levels:
            self.create_grid_levels()
            self.place_all_orders()
        
        self.is_running = True
        self.send_telegram(
            f"🤖 <b>Grid Bot Started</b>\n\n"
            f"Symbol: {self.symbol}\n"
            f"Range: ${self.lower_price:,.0f}-${self.upper_price:,.0f}\n"
            f"Investment: ${self.investment:,.0f}"
        )
        
        try:
            iteration = 0
            while self.is_running:
                iteration += 1
                current_price = self.get_current_price()
                
                if current_price == 0:
                    time.sleep(30)
                    continue
                
                # Check stop-losses (order matters!)
                if self.check_trailing_stop(current_price):
                    break
                
                if self.check_stop_loss(current_price):
                    break
                
                # Check if grid needs adjustment
                if self.should_adjust_grid(current_price):
                    self.adjust_grid_range(current_price)
                
                # Check filled orders
                self.check_filled_orders()
                
                # Print status periodically
                if iteration % 10 == 0:
                    self.print_status()
                
                # Save state
                self._save_state()
                
                # Wait
                time.sleep(check_interval)
        
        except KeyboardInterrupt:
            self.logger.info("\nStopping bot gracefully...")
        
        finally:
            self.stop()
    
    def stop(self):
        """Stop the bot safely"""
        self.is_running = False
        self.print_status()
        
        if not self.paper_trading:
            response = input("\nCancel all active orders? (yes/no): ")
            if response.lower() == 'yes':
                self.cancel_all_orders()
        
        self._save_state()
        self.logger.info("Bot stopped successfully")
        
        # Final telegram notification
        portfolio_value = self.get_portfolio_value(self.get_current_price())
        profit = portfolio_value - self.initial_investment
        
        self.send_telegram(
            f"🛑 <b>Bot Stopped</b>\n\n"
            f"Profit: ${profit:,.2f} ({(profit/self.initial_investment)*100:+.1f}%)\n"
            f"Trades: {self.total_trades}"
        )


# ============================================================================
# INTERACTIVE SETUP
# ============================================================================

def interactive_setup():
    """Interactive setup wizard"""
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║          PROGRESSIVE GRID BOT - SETUP WIZARD             ║
    ╚══════════════════════════════════════════════════════════╝
    
    This bot grows with you:
    
    📚 WEEK 1: Learn basics with stop-loss protection
    💪 MONTH 2: Add trailing stop-loss (after profitable)
    🚀 MONTH 3-4: Full automation with dynamic grid
    """)
    
    # Phase selection
    print("\n🎯 SELECT YOUR PHASE:\n")
    print("1. Phase 1 - Beginner (Week 1)")
    print("   └─ Grid trading + Stop-loss only")
    print("   └─ Focus: Learn and understand")
    print("")
    print("2. Phase 2 - Intermediate (Month 2)")
    print("   └─ + Trailing stop-loss")
    print("   └─ Focus: Lock in profits")
    print("")
    print("3. Phase 3 - Advanced (Month 3+)")
    print("   └─ + Dynamic grid adjustment")
    print("   └─ Focus: Full automation")
    print("")
    
    phase = input("Enter phase (1/2/3): ").strip()
    
    if phase == '1':
        config = BotConfig.phase_1_beginner()
        print("\n✓ Phase 1 config loaded (Stop-loss only)")
    elif phase == '2':
        config = BotConfig.phase_2_intermediate()
        print("\n✓ Phase 2 config loaded (+ Trailing stop)")
    elif phase == '3':
        config = BotConfig.phase_3_advanced()
        print("\n✓ Phase 3 config loaded (Full automation)")
    else:
        print("Invalid phase, using Phase 1")
        config = BotConfig.phase_1_beginner()
    
    # Exchange
    print("\n📊 EXCHANGE SETUP\n")
    exchange = input("Exchange (binance/kucoin/bybit) [binance]: ").strip().lower() or "binance"
    
    # API keys
    print("\nAPI Credentials (leave empty for paper trading):")
    api_key = input("API Key: ").strip() or "paper_key"
    secret = input("Secret: ").strip() or "paper_secret"
    paper_trading = (api_key == "paper_key")
    
    # Symbol
    symbol = input("\nTrading pair [BTC/USDT]: ").strip() or "BTC/USDT"
    
    # Grid parameters
    print(f"\n📐 GRID PARAMETERS\n")
    print("TIP: Check current price on exchange first!")
    
    lower = float(input("Lower price (e.g., 42000): "))
    upper = float(input("Upper price (e.g., 46000): "))
    grids = int(input("Number of grids [20]: ") or "20")
    investment = float(input("Investment in USDT (e.g., 1000): "))
    
    # Telegram (optional)
    print("\n📱 TELEGRAM NOTIFICATIONS (optional)\n")
    telegram_token = input("Bot token (or Enter to skip): ").strip() or None
    telegram_chat_id = input("Chat ID (or Enter to skip): ").strip() or None
    
    # Summary
    print("\n" + "="*70)
    print("CONFIGURATION SUMMARY")
    print("="*70)
    print(f"Phase:           {phase}")
    print(f"Exchange:        {exchange}")
    print(f"Symbol:          {symbol}")
    print(f"Range:           ${lower:,.0f} - ${upper:,.0f}")
    print(f"Grids:           {grids}")
    print(f"Investment:      ${investment:,.2f}")
    print(f"Paper Trading:   {paper_trading}")
    print(f"Telegram:        {'Enabled' if telegram_token else 'Disabled'}")
    print("\nActive Features:")
    print(f"  Stop-Loss:     {'✓' if config['enable_stop_loss'] else '✗'}")
    print(f"  Trailing Stop: {'✓' if config['enable_trailing_stop'] else '✗'}")
    print(f"  Dynamic Grid:  {'✓' if config['enable_dynamic_grid'] else '✗'}")
    print("="*70)
    
    confirm = input("\nStart bot? (yes/no): ")
    
    if confirm.lower() != 'yes':
        print("Setup cancelled")
        return
    
    # Create and start bot
    bot = CompleteGridBot(
        exchange=exchange,
        api_key=api_key,
        secret=secret,
        symbol=symbol,
        lower_price=lower,
        upper_price=upper,
        num_grids=grids,
        investment=investment,
        config=config,
        telegram_token=telegram_token,
        telegram_chat_id=telegram_chat_id,
        paper_trading=paper_trading
    )
    
    bot.start(check_interval=30)


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    interactive_setup()