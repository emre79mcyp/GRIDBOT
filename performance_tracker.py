"""
Performance Tracker Module
Tracks and saves daily, weekly, monthly profit reports

Add this to your grid_bot.py file
"""

import json
import csv
from datetime import datetime, timedelta
from typing import Dict, List
from dataclasses import dataclass, asdict
import os

@dataclass
class Trade:
    """Single trade record"""
    timestamp: str
    side: str  # 'buy' or 'sell'
    quantity: float
    price: float
    total_value: float
    profit: float = 0.0
    cycle_complete: bool = False

@dataclass
class PeriodReport:
    """Report for a time period"""
    period: str  # 'daily', 'weekly', 'monthly'
    start_date: str
    end_date: str
    total_trades: int
    buy_trades: int
    sell_trades: int
    total_bought: float  # Total USDT spent
    total_sold: float    # Total USDT received
    gross_profit: float
    net_profit: float    # After fees
    win_rate: float
    avg_profit_per_trade: float
    best_trade: float
    worst_trade: float
    starting_balance: float
    ending_balance: float


class PerformanceTracker:
    """
    Tracks trading performance and generates reports
    
    Usage:
        tracker = PerformanceTracker()
        
        # Record trades
        tracker.record_trade('buy', 0.0004, 125000)
        tracker.record_trade('sell', 0.0004, 125500, profit=0.20)
        
        # Generate reports
        daily = tracker.get_daily_report()
        weekly = tracker.get_weekly_report()
        monthly = tracker.get_monthly_report()
        
        # Save to file
        tracker.save_reports()
    """
    
    def __init__(self, data_dir: str = 'reports'):
        self.data_dir = data_dir
        self.trades: List[Trade] = []
        self.initial_balance = 0
        self.current_balance = 0
        
        # Create reports directory
        os.makedirs(data_dir, exist_ok=True)
        
        # Load existing trades
        self._load_trades()
    
    def record_trade(
        self, 
        side: str, 
        quantity: float, 
        price: float,
        profit: float = 0.0,
        cycle_complete: bool = False
    ):
        """Record a new trade"""
        total_value = quantity * price
        
        trade = Trade(
            timestamp=datetime.now().isoformat(),
            side=side,
            quantity=quantity,
            price=price,
            total_value=total_value,
            profit=profit,
            cycle_complete=cycle_complete
        )
        
        self.trades.append(trade)
        
        # Update balance tracking
        if side == 'buy':
            self.current_balance -= total_value
        else:
            self.current_balance += total_value
        
        # Auto-save after each trade
        self._save_trades()
    
    def set_initial_balance(self, balance: float):
        """Set starting balance"""
        self.initial_balance = balance
        self.current_balance = balance
    
    def get_trades_in_period(
        self, 
        start_date: datetime, 
        end_date: datetime
    ) -> List[Trade]:
        """Get trades within a date range"""
        return [
            trade for trade in self.trades
            if start_date <= datetime.fromisoformat(trade.timestamp) <= end_date
        ]
    
    def calculate_period_stats(
        self,
        trades: List[Trade],
        period_name: str
    ) -> PeriodReport:
        """Calculate statistics for a period"""
        if not trades:
            return PeriodReport(
                period=period_name,
                start_date='',
                end_date='',
                total_trades=0,
                buy_trades=0,
                sell_trades=0,
                total_bought=0,
                total_sold=0,
                gross_profit=0,
                net_profit=0,
                win_rate=0,
                avg_profit_per_trade=0,
                best_trade=0,
                worst_trade=0,
                starting_balance=self.initial_balance,
                ending_balance=self.current_balance
            )
        
        # Basic counts
        buy_trades = [t for t in trades if t.side == 'buy']
        sell_trades = [t for t in trades if t.side == 'sell']
        
        # Totals
        total_bought = sum(t.total_value for t in buy_trades)
        total_sold = sum(t.total_value for t in sell_trades)
        
        # Profits
        completed_cycles = [t for t in trades if t.cycle_complete]
        profits = [t.profit for t in completed_cycles]
        
        gross_profit = sum(profits) if profits else 0
        
        # Assume 0.1% fee per trade
        fee_rate = 0.001
        total_fees = (total_bought + total_sold) * fee_rate
        net_profit = gross_profit - total_fees
        
        # Win rate
        winning_trades = [p for p in profits if p > 0]
        win_rate = len(winning_trades) / len(profits) if profits else 0
        
        # Dates
        start_date = datetime.fromisoformat(trades[0].timestamp).strftime('%Y-%m-%d')
        end_date = datetime.fromisoformat(trades[-1].timestamp).strftime('%Y-%m-%d')
        
        return PeriodReport(
            period=period_name,
            start_date=start_date,
            end_date=end_date,
            total_trades=len(trades),
            buy_trades=len(buy_trades),
            sell_trades=len(sell_trades),
            total_bought=total_bought,
            total_sold=total_sold,
            gross_profit=gross_profit,
            net_profit=net_profit,
            win_rate=win_rate,
            avg_profit_per_trade=gross_profit / len(profits) if profits else 0,
            best_trade=max(profits) if profits else 0,
            worst_trade=min(profits) if profits else 0,
            starting_balance=self.initial_balance,
            ending_balance=self.current_balance
        )
    
    def get_daily_report(self, date: datetime = None) -> PeriodReport:
        """Get report for specific day (default: today)"""
        if date is None:
            date = datetime.now()
        
        start = datetime(date.year, date.month, date.day, 0, 0, 0)
        end = datetime(date.year, date.month, date.day, 23, 59, 59)
        
        trades = self.get_trades_in_period(start, end)
        return self.calculate_period_stats(trades, f'Daily ({date.strftime("%Y-%m-%d")})')
    
    def get_weekly_report(self) -> PeriodReport:
        """Get report for current week"""
        today = datetime.now()
        start = today - timedelta(days=today.weekday())
        start = datetime(start.year, start.month, start.day, 0, 0, 0)
        end = start + timedelta(days=6, hours=23, minutes=59, seconds=59)
        
        trades = self.get_trades_in_period(start, end)
        return self.calculate_period_stats(trades, 'Weekly')
    
    def get_monthly_report(self, year: int = None, month: int = None) -> PeriodReport:
        """Get report for specific month (default: current month)"""
        if year is None or month is None:
            now = datetime.now()
            year = now.year
            month = now.month
        
        start = datetime(year, month, 1, 0, 0, 0)
        
        # Last day of month
        if month == 12:
            end = datetime(year + 1, 1, 1, 0, 0, 0) - timedelta(seconds=1)
        else:
            end = datetime(year, month + 1, 1, 0, 0, 0) - timedelta(seconds=1)
        
        trades = self.get_trades_in_period(start, end)
        return self.calculate_period_stats(trades, f'Monthly ({year}-{month:02d})')
    
    def get_all_time_report(self) -> PeriodReport:
        """Get all-time report"""
        if not self.trades:
            return self.calculate_period_stats([], 'All Time')
        
        start = datetime.fromisoformat(self.trades[0].timestamp)
        end = datetime.fromisoformat(self.trades[-1].timestamp)
        
        trades = self.get_trades_in_period(
            start - timedelta(days=1),
            end + timedelta(days=1)
        )
        return self.calculate_period_stats(trades, 'All Time')
    
    def print_report(self, report: PeriodReport):
        """Print formatted report"""
        print("\n" + "="*70)
        print(f"PERFORMANCE REPORT - {report.period}")
        print("="*70)
        print(f"Period: {report.start_date} to {report.end_date}")
        print()
        print("TRADING ACTIVITY:")
        print(f"  Total Trades:        {report.total_trades}")
        print(f"  Buy Trades:          {report.buy_trades}")
        print(f"  Sell Trades:         {report.sell_trades}")
        print()
        print("VOLUME:")
        print(f"  Total Bought:        ${report.total_bought:,.2f}")
        print(f"  Total Sold:          ${report.total_sold:,.2f}")
        print()
        print("PROFITABILITY:")
        print(f"  Gross Profit:        ${report.gross_profit:,.2f}")
        print(f"  Net Profit:          ${report.net_profit:,.2f}")
        print(f"  Win Rate:            {report.win_rate*100:.1f}%")
        print(f"  Avg Profit/Trade:    ${report.avg_profit_per_trade:.2f}")
        print(f"  Best Trade:          ${report.best_trade:.2f}")
        print(f"  Worst Trade:         ${report.worst_trade:.2f}")
        print()
        print("BALANCE:")
        print(f"  Starting Balance:    ${report.starting_balance:,.2f}")
        print(f"  Ending Balance:      ${report.ending_balance:,.2f}")
        print(f"  Change:              ${report.ending_balance - report.starting_balance:,.2f}")
        print("="*70 + "\n")
    
    def save_report_to_file(self, report: PeriodReport, filename: str = None):
        """Save report to JSON file"""
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{self.data_dir}/report_{report.period.replace(' ', '_')}_{timestamp}.json"
        
        with open(filename, 'w') as f:
            json.dump(asdict(report), f, indent=2)
        
        print(f"Report saved to: {filename}")
    
    def save_report_to_csv(self, report: PeriodReport, filename: str = None):
        """Save report to CSV file"""
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{self.data_dir}/report_{report.period.replace(' ', '_')}_{timestamp}.csv"
        
        with open(filename, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['Metric', 'Value'])
            for key, value in asdict(report).items():
                writer.writerow([key, value])
        
        print(f"CSV report saved to: {filename}")
    
    def save_all_reports(self):
        """Generate and save all reports"""
        print("\nGenerating all reports...")
        
        # Daily
        daily = self.get_daily_report()
        self.print_report(daily)
        self.save_report_to_file(daily, f"{self.data_dir}/daily_latest.json")
        
        # Weekly
        weekly = self.get_weekly_report()
        self.print_report(weekly)
        self.save_report_to_file(weekly, f"{self.data_dir}/weekly_latest.json")
        
        # Monthly
        monthly = self.get_monthly_report()
        self.print_report(monthly)
        self.save_report_to_file(monthly, f"{self.data_dir}/monthly_latest.json")
        
        # All time
        all_time = self.get_all_time_report()
        self.print_report(all_time)
        self.save_report_to_file(all_time, f"{self.data_dir}/all_time_latest.json")
    
    def _save_trades(self):
        """Save trades to file"""
        filename = f"{self.data_dir}/trades.json"
        with open(filename, 'w') as f:
            json.dump({
                'initial_balance': self.initial_balance,
                'current_balance': self.current_balance,
                'trades': [asdict(t) for t in self.trades]
            }, f, indent=2)
    
    def _load_trades(self):
        """Load trades from file"""
        filename = f"{self.data_dir}/trades.json"
        try:
            with open(filename, 'r') as f:
                data = json.load(f)
                self.initial_balance = data.get('initial_balance', 0)
                self.current_balance = data.get('current_balance', 0)
                self.trades = [Trade(**t) for t in data.get('trades', [])]
        except FileNotFoundError:
            pass


# ============================================================================
# INTEGRATION WITH GRID BOT
# ============================================================================

# Add this to your CompleteGridBot class in grid_bot.py:

"""
In __init__ method, add:

    self.performance_tracker = PerformanceTracker()
    self.performance_tracker.set_initial_balance(self.investment)

In _handle_filled_order method, add after calculating profit:

    # Record trade
    self.performance_tracker.record_trade(
        side=grid_level.side,
        quantity=grid_level.quantity,
        price=grid_level.filled_price or grid_level.price,
        profit=profit if grid_level.side == 'buy' else 0,
        cycle_complete=(grid_level.side == 'sell')
    )

In print_status method, add:

    # Show today's performance
    daily_report = self.performance_tracker.get_daily_report()
    print(f"Today's Profit:      ${daily_report.net_profit:.2f}")
    print(f"Today's Trades:      {daily_report.total_trades}")

Add a new method to generate reports:

    def generate_reports(self):
        self.performance_tracker.save_all_reports()
"""


# ============================================================================
# STANDALONE USAGE EXAMPLE
# ============================================================================

if __name__ == "__main__":
    # Create tracker
    tracker = PerformanceTracker()
    tracker.set_initial_balance(1000)
    
    # Simulate some trades
    print("Simulating trades...\n")
    
    # Day 1
    tracker.record_trade('buy', 0.0004, 125000)
    tracker.record_trade('sell', 0.0004, 125500, profit=0.20, cycle_complete=True)
    
    tracker.record_trade('buy', 0.0004, 124800)
    tracker.record_trade('sell', 0.0004, 125300, profit=0.20, cycle_complete=True)
    
    tracker.record_trade('buy', 0.0004, 125100)
    tracker.record_trade('sell', 0.0004, 125600, profit=0.20, cycle_complete=True)
    
    # Generate reports
    tracker.save_all_reports()
    
    print("\n\nReports saved to 'reports/' directory")
    print("Check daily_latest.json, weekly_latest.json, monthly_latest.json")