import re
from datetime import datetime
import matplotlib.pyplot as plt

def analyze_trading_log():
    trades = []
    
    try:
        with open('trading_bot.log', 'r') as f:
            logs = f.read()
            
        # Extract buy/sell orders (simplified parsing)
        buy_orders = re.findall(r'Buy order placed: (\d+) shares.*Price.*\$(\d+\.\d+)', logs)
        sell_orders = re.findall(r'Sell order placed: (\d+) shares.*Price.*\$(\d+\.\d+)', logs)
        
        print(f"Total Buy Orders: {len(buy_orders)}")
        print(f"Total Sell Orders: {len(sell_orders)}")
        
        # Calculate basic statistics
        if buy_orders and sell_orders:
            avg_buy_size = sum([int(order[0]) for order in buy_orders]) / len(buy_orders)
            avg_sell_size = sum([int(order[0]) for order in sell_orders]) / len(sell_orders)
            
            print(f"Average Buy Size: {avg_buy_size:.1f} shares")
            print(f"Average Sell Size: {avg_sell_size:.1f} shares")
        
    except FileNotFoundError:
        print("No trading log found. Run the bot first.")

if __name__ == "__main__":
    analyze_trading_log()