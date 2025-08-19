import pandas as pd
import yfinance as yf
import matplotlib.pyplot as plt
from datetime import datetime, timedelta

def simple_backtest():
    # Get 3 months of NVDA data
    end_date = datetime.now()
    start_date = end_date - timedelta(days=90)
    
    # Download data
    data = yf.download("NVDA", start=start_date, end=end_date, interval="1h")
    
    # Calculate indicators (simplified version)
    data['RSI'] = calculate_simple_rsi(data['Close'], 14)
    data['MA_short'] = data['Close'].rolling(9).mean()
    data['MA_long'] = data['Close'].rolling(21).mean()
    
    # Simple strategy: buy when RSI < 35 and MA_short > MA_long
    data['Signal'] = 0
    data.loc[(data['RSI'] < 35) & (data['MA_short'] > data['MA_long']), 'Signal'] = 1
    data.loc[(data['RSI'] > 70) | (data['MA_short'] < data['MA_long']), 'Signal'] = -1
    
    # Calculate returns
    data['Returns'] = data['Close'].pct_change()
    data['Strategy_Returns'] = data['Signal'].shift(1) * data['Returns']
    
    # Performance metrics
    total_return = (1 + data['Strategy_Returns']).prod() - 1
    win_rate = len(data[data['Strategy_Returns'] > 0]) / len(data[data['Strategy_Returns'] != 0])
    
    print(f"Backtest Results (3 months):")
    print(f"Total Return: {total_return:.2%}")
    print(f"Win Rate: {win_rate:.2%}")
    print(f"Total Trades: {len(data[data['Signal'] != 0])}")
    
    # Plot results
    plt.figure(figsize=(12, 6))
    plt.subplot(2, 1, 1)
    plt.plot(data.index, data['Close'], label='NVDA Price')
    plt.plot(data.index, data['MA_short'], label='MA Short', alpha=0.7)
    plt.plot(data.index, data['MA_long'], label='MA Long', alpha=0.7)
    plt.legend()
    plt.title('Price and Moving Averages')
    
    plt.subplot(2, 1, 2)
    plt.plot(data.index, data['RSI'], label='RSI')
    plt.axhline(y=70, color='r', linestyle='--', alpha=0.7)
    plt.axhline(y=30, color='g', linestyle='--', alpha=0.7)
    plt.legend()
    plt.title('RSI Indicator')
    plt.tight_layout()
    plt.show()

def calculate_simple_rsi(prices, window=14):
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

if __name__ == "__main__":
    simple_backtest()