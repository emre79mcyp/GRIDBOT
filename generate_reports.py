"""
Standalone Report Generator
Reads your bot's state file and generates performance reports

Usage:
    python generate_reports.py
"""

import json
from datetime import datetime
from typing import List, Dict

def load_bot_state(filename='grid_bot_BTC_USDT.json'):
    """Load bot state file"""
    try:
        with open(filename, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"Error: {filename} not found")
        print("Make sure the bot has been running and created the state file")
        return None

def analyze_trades(state):
    """Analyze trades from bot state"""
    if not state:
        return None
    
    filled_orders = state.get('filled_orders', [])
    
    if not filled_orders:
        print("No trades found yet. Let the bot run longer.")
        return None
    
    # Separate buys and sells
    buy_orders = [o for o in filled_orders if o['side'] == 'buy']
    sell_orders = [o for o in filled_orders if o['side'] == 'sell']
    
    # Calculate totals
    total_bought = sum(o['quantity'] * o['price'] for o in buy_orders)
    total_sold = sum(o['quantity'] * o['price'] for o in sell_orders)
    
    # Calculate profits (simplified)
    # Each sell that followed a buy is a completed cycle
    completed_cycles = min(len(buy_orders), len(sell_orders))
    
    cycle_profits = []
    for i in range(completed_cycles):
        buy = buy_orders[i]
        sell = sell_orders[i]
        profit = (sell['price'] - buy['price']) * buy['quantity']
        cycle_profits.append(profit)
    
    gross_profit = sum(cycle_profits) if cycle_profits else 0
    
    # Estimate fees (0.1% per trade)
    fee_rate = 0.001
    total_fees = (total_bought + total_sold) * fee_rate
    net_profit = gross_profit - total_fees
    
    # Win rate
    winning_cycles = [p for p in cycle_profits if p > 0]
    win_rate = len(winning_cycles) / len(cycle_profits) if cycle_profits else 0
    
    return {
        'total_trades': len(filled_orders),
        'buy_trades': len(buy_orders),
        'sell_trades': len(sell_orders),
        'completed_cycles': completed_cycles,
        'total_bought': total_bought,
        'total_sold': total_sold,
        'gross_profit': gross_profit,
        'total_fees': total_fees,
        'net_profit': net_profit,
        'win_rate': win_rate,
        'avg_profit': gross_profit / completed_cycles if completed_cycles > 0 else 0,
        'best_trade': max(cycle_profits) if cycle_profits else 0,
        'worst_trade': min(cycle_profits) if cycle_profits else 0,
        'initial_investment': state.get('initial_investment', 0),
        'current_balance': state.get('current_balance', 0),
        'grid_lower': state.get('grid_lower', 0),
        'grid_upper': state.get('grid_upper', 0),
        'last_updated': state.get('last_updated', '')
    }

def print_report(stats):
    """Print formatted report"""
    if not stats:
        return
    
    print("\n" + "="*70)
    print("GRID BOT PERFORMANCE REPORT")
    print("="*70)
    print(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Data as of: {stats['last_updated'][:19]}")
    print()
    
    print("GRID CONFIGURATION:")
    print(f"  Price Range:         ${stats['grid_lower']:,.0f} - ${stats['grid_upper']:,.0f}")
    print(f"  Initial Investment:  ${stats['initial_investment']:,.2f}")
    print()
    
    print("TRADING ACTIVITY:")
    print(f"  Total Trades:        {stats['total_trades']}")
    print(f"  Buy Orders:          {stats['buy_trades']}")
    print(f"  Sell Orders:         {stats['sell_trades']}")
    print(f"  Completed Cycles:    {stats['completed_cycles']}")
    print()
    
    print("VOLUME:")
    print(f"  Total Bought:        ${stats['total_bought']:,.2f} USDT")
    print(f"  Total Sold:          ${stats['total_sold']:,.2f} USDT")
    print()
    
    print("PROFITABILITY:")
    print(f"  Gross Profit:        ${stats['gross_profit']:,.2f}")
    print(f"  Trading Fees:        ${stats['total_fees']:,.2f}")
    print(f"  Net Profit:          ${stats['net_profit']:,.2f}")
    print(f"  ROI:                 {(stats['net_profit']/stats['initial_investment'])*100:.2f}%")
    print()
    
    print("PERFORMANCE METRICS:")
    print(f"  Win Rate:            {stats['win_rate']*100:.1f}%")
    print(f"  Avg Profit/Cycle:    ${stats['avg_profit']:.2f}")
    print(f"  Best Trade:          ${stats['best_trade']:.2f}")
    print(f"  Worst Trade:         ${stats['worst_trade']:.2f}")
    print()
    
    print("BALANCE:")
    print(f"  Starting:            ${stats['initial_investment']:,.2f}")
    print(f"  Current:             ${stats['current_balance']:,.2f}")
    print(f"  Change:              ${stats['current_balance'] - stats['initial_investment']:,.2f}")
    
    print("="*70)
    print()

def save_report(stats, filename='report.txt'):
    """Save report to file"""
    if not stats:
        return
    
    with open(filename, 'w') as f:
        f.write("="*70 + "\n")
        f.write("GRID BOT PERFORMANCE REPORT\n")
        f.write("="*70 + "\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Data as of: {stats['last_updated'][:19]}\n\n")
        
        f.write("GRID CONFIGURATION:\n")
        f.write(f"  Price Range:         ${stats['grid_lower']:,.0f} - ${stats['grid_upper']:,.0f}\n")
        f.write(f"  Initial Investment:  ${stats['initial_investment']:,.2f}\n\n")
        
        f.write("TRADING ACTIVITY:\n")
        f.write(f"  Total Trades:        {stats['total_trades']}\n")
        f.write(f"  Buy Orders:          {stats['buy_trades']}\n")
        f.write(f"  Sell Orders:         {stats['sell_trades']}\n")
        f.write(f"  Completed Cycles:    {stats['completed_cycles']}\n\n")
        
        f.write("VOLUME:\n")
        f.write(f"  Total Bought:        ${stats['total_bought']:,.2f} USDT\n")
        f.write(f"  Total Sold:          ${stats['total_sold']:,.2f} USDT\n\n")
        
        f.write("PROFITABILITY:\n")
        f.write(f"  Gross Profit:        ${stats['gross_profit']:,.2f}\n")
        f.write(f"  Trading Fees:        ${stats['total_fees']:,.2f}\n")
        f.write(f"  Net Profit:          ${stats['net_profit']:,.2f}\n")
        f.write(f"  ROI:                 {(stats['net_profit']/stats['initial_investment'])*100:.2f}%\n\n")
        
        f.write("PERFORMANCE METRICS:\n")
        f.write(f"  Win Rate:            {stats['win_rate']*100:.1f}%\n")
        f.write(f"  Avg Profit/Cycle:    ${stats['avg_profit']:.2f}\n")
        f.write(f"  Best Trade:          ${stats['best_trade']:.2f}\n")
        f.write(f"  Worst Trade:         ${stats['worst_trade']:.2f}\n\n")
        
        f.write("BALANCE:\n")
        f.write(f"  Starting:            ${stats['initial_investment']:,.2f}\n")
        f.write(f"  Current:             ${stats['current_balance']:,.2f}\n")
        f.write(f"  Change:              ${stats['current_balance'] - stats['initial_investment']:,.2f}\n")
        
        f.write("="*70 + "\n")
    
    print(f"Report saved to: {filename}")

def save_report_json(stats, filename='report.json'):
    """Save report as JSON"""
    if not stats:
        return
    
    with open(filename, 'w') as f:
        json.dump(stats, f, indent=2)
    
    print(f"JSON report saved to: {filename}")

def main():
    print("\nGrid Bot Report Generator")
    print("="*70)
    
    # Load bot state
    print("Loading bot state file...")
    state = load_bot_state()
    
    if not state:
        return
    
    # Analyze trades
    print("Analyzing trades...")
    stats = analyze_trades(state)
    
    if not stats:
        return
    
    # Print report
    print_report(stats)
    
    # Save reports
    print("Saving reports...")
    save_report(stats, f'report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.txt')
    save_report_json(stats, f'report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.json')
    
    print("\nDone! Check the report files in your GridBot folder.")

if __name__ == "__main__":
    main()