import pandas as pd
import numpy as np
import yfinance as yf
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime, timedelta
import warnings
warnings.filterwarnings('ignore')

class EnhancedTradingBot:
    """
    Enhanced Trading Bot with strategies optimized for 5%+ returns
    """
    
    def __init__(self, initial_capital=1000, symbol="NVDA"):
        """Initialize enhanced backtest parameters"""
        self.initial_capital = initial_capital
        self.symbol = symbol
        
        # AGGRESSIVE PARAMETERS FOR HIGHER RETURNS
        self.position_size = 0.40  # 40% of portfolio per trade (increased)
        self.stop_loss_pct = 0.15  # 15% stop loss (wider for volatility)
        self.take_profit_pct = 0.08  # 8% take profit (quicker exits)
        self.rsi_period = 9  # Shorter RSI for faster signals
        self.ma_short = 2  # Ultra-short MA
        self.ma_long = 5   # Short MA for quick crossovers
        
        # Results tracking
        self.trades = []
        self.portfolio_value = []
        self.signals_log = []
        
    def calculate_rsi(self, prices, period=14):
        """Calculate RSI indicator"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def calculate_bollinger_bands(self, prices, period=20, std_dev=2):
        """Calculate Bollinger Bands"""
        ma = prices.rolling(window=period).mean()
        std = prices.rolling(window=period).std()
        upper_band = ma + (std * std_dev)
        lower_band = ma - (std * std_dev)
        return upper_band, ma, lower_band
    
    def calculate_macd(self, prices):
        """Calculate MACD indicator"""
        exp1 = prices.ewm(span=12, adjust=False).mean()
        exp2 = prices.ewm(span=26, adjust=False).mean()
        macd = exp1 - exp2
        signal = macd.ewm(span=9, adjust=False).mean()
        histogram = macd - signal
        return macd, signal, histogram
    
    def get_historical_data(self, days=100):
        """Get historical data for backtesting"""
        print(f"📊 Downloading {days} days of {self.symbol} data...")
        
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days + 10)  # Extra days for indicators
        
        try:
            ticker = yf.Ticker(self.symbol)
            # Try to get 30-minute data for more trading opportunities
            df = ticker.history(start=start_date, end=end_date, interval="30m")
            
            if df.empty:
                # Fallback to hourly data
                df = ticker.history(start=start_date, end=end_date, interval="1h")
            
            if df.empty:
                print(f"❌ No data available for {self.symbol}")
                return None
            
            df = df.reset_index()
            df.columns = df.columns.str.lower()
            
            if 'datetime' in df.columns:
                df = df.rename(columns={'datetime': 'timestamp'})
            elif 'date' in df.columns:
                df = df.rename(columns={'date': 'timestamp'})
            
            print(f"✅ Downloaded {len(df)} data points")
            return df
            
        except Exception as e:
            print(f"❌ Error downloading data: {e}")
            return None
    
    def calculate_indicators(self, df):
        """Calculate enhanced technical indicators"""
        print("📈 Calculating enhanced indicators...")
        
        # Basic indicators with shorter periods
        df['rsi'] = self.calculate_rsi(df['close'], self.rsi_period)
        df['ma_short'] = df['close'].rolling(self.ma_short).mean()
        df['ma_long'] = df['close'].rolling(self.ma_long).mean()
        df['volume_ma'] = df['volume'].rolling(5).mean()
        
        # Additional indicators for better signals
        df['bb_upper'], df['bb_middle'], df['bb_lower'] = self.calculate_bollinger_bands(df['close'], 10, 2)
        df['macd'], df['macd_signal'], df['macd_hist'] = self.calculate_macd(df['close'])
        
        # Price action indicators
        df['high_5'] = df['high'].rolling(5).max()
        df['low_5'] = df['low'].rolling(5).min()
        df['price_change_pct'] = df['close'].pct_change() * 100
        df['volatility'] = df['price_change_pct'].rolling(5).std()
        
        # Volume indicators
        df['volume_spike'] = df['volume'] / df['volume_ma']
        
        # Remove NaN values
        df = df.dropna()
        
        print(f"✅ Enhanced indicators calculated for {len(df)} data points")
        return df
    
    def generate_signals(self, df, strategy_type="scalping"):
        """Generate buy/sell signals based on enhanced strategies"""
        print(f"🔍 Generating signals using {strategy_type} strategy...")
        
        signals = []
        
        for i in range(1, len(df)):
            current = df.iloc[i]
            previous = df.iloc[i-1]
            
            signal_data = {
                'timestamp': current['timestamp'],
                'price': current['close'],
                'rsi': current['rsi'],
                'signal': 'HOLD',
                'confidence': 0
            }
            
            if strategy_type == "scalping":
                # HIGH-FREQUENCY SCALPING - Quick in and out
                price_move = current['price_change_pct']
                rsi_oversold = current['rsi'] < 35
                rsi_overbought = current['rsi'] > 65
                
                # BUY signals - multiple conditions
                if (rsi_oversold and price_move < -0.5) or \
                   (current['close'] < current['bb_lower'] and current['volume_spike'] > 1.2) or \
                   (current['macd_hist'] > previous['macd_hist'] and current['macd_hist'] > 0):
                    signal_data['signal'] = 'BUY'
                    signal_data['confidence'] = 0.85
                
                # SELL signals - quick profits
                elif (rsi_overbought and price_move > 0.5) or \
                     (current['close'] > current['bb_upper']) or \
                     (current['macd_hist'] < previous['macd_hist'] and current['macd_hist'] < 0):
                    signal_data['signal'] = 'SELL'
                    signal_data['confidence'] = 0.85
            
            elif strategy_type == "mean_reversion":
                # MEAN REVERSION - Trade extremes
                bb_width = current['bb_upper'] - current['bb_lower']
                price_position = (current['close'] - current['bb_lower']) / bb_width if bb_width > 0 else 0.5
                
                # Strong oversold - BUY
                if price_position < 0.1 and current['rsi'] < 30:
                    signal_data['signal'] = 'BUY'
                    signal_data['confidence'] = 0.95
                # Moderate oversold - BUY
                elif current['close'] < current['bb_lower'] * 1.01:
                    signal_data['signal'] = 'BUY'
                    signal_data['confidence'] = 0.8
                
                # Strong overbought - SELL
                elif price_position > 0.9 and current['rsi'] > 70:
                    signal_data['signal'] = 'SELL'
                    signal_data['confidence'] = 0.95
                # Moderate overbought - SELL
                elif current['close'] > current['bb_upper'] * 0.99:
                    signal_data['signal'] = 'SELL'
                    signal_data['confidence'] = 0.8
            
            elif strategy_type == "momentum_surge":
                # MOMENTUM SURGE - Ride strong moves
                strong_momentum = abs(current['price_change_pct']) > 1.0
                volume_confirmation = current['volume_spike'] > 1.5
                
                # Upward surge
                if current['price_change_pct'] > 0.8 and \
                   (volume_confirmation or current['macd_hist'] > 0):
                    signal_data['signal'] = 'BUY'
                    signal_data['confidence'] = 0.9
                
                # Downward surge (for shorting or exit)
                elif current['price_change_pct'] < -0.8 and \
                     (volume_confirmation or current['macd_hist'] < 0):
                    signal_data['signal'] = 'SELL'
                    signal_data['confidence'] = 0.9
            
            elif strategy_type == "breakout_pullback":
                # BREAKOUT WITH PULLBACK - Higher probability trades
                if i >= 10:
                    # Identify breakout
                    recent_high = df['high'].iloc[i-10:i].max()
                    recent_low = df['low'].iloc[i-10:i].min()
                    
                    # Breakout happened in last 3 bars
                    breakout_up = any(df['close'].iloc[i-3:i] > recent_high * 1.01)
                    breakout_down = any(df['close'].iloc[i-3:i] < recent_low * 0.99)
                    
                    # Pullback after breakout (best entry)
                    if breakout_up and current['close'] < recent_high * 1.005:
                        signal_data['signal'] = 'BUY'
                        signal_data['confidence'] = 0.92
                    
                    elif breakout_down and current['close'] > recent_low * 0.995:
                        signal_data['signal'] = 'SELL'
                        signal_data['confidence'] = 0.92
            
            elif strategy_type == "compound":
                # COMPOUND STRATEGY - Combine best of all
                buy_signals = 0
                sell_signals = 0
                
                # Check multiple conditions
                if current['rsi'] < 40: buy_signals += 1
                if current['close'] < current['bb_lower']: buy_signals += 1
                if current['macd_hist'] > previous['macd_hist']: buy_signals += 1
                if current['price_change_pct'] < -1.0: buy_signals += 1
                if current['volume_spike'] > 1.3: buy_signals += 0.5
                
                if current['rsi'] > 60: sell_signals += 1
                if current['close'] > current['bb_upper']: sell_signals += 1
                if current['macd_hist'] < previous['macd_hist']: sell_signals += 1
                if current['price_change_pct'] > 1.0: sell_signals += 1
                if current['volume_spike'] > 1.3: sell_signals += 0.5
                
                # Need strong consensus
                if buy_signals >= 2.5:
                    signal_data['signal'] = 'BUY'
                    signal_data['confidence'] = min(1.0, buy_signals / 4)
                elif sell_signals >= 2.5:
                    signal_data['signal'] = 'SELL'
                    signal_data['confidence'] = min(1.0, sell_signals / 4)
            
            elif strategy_type == "grid":
                # GRID TRADING - Regular intervals
                if i >= 5:
                    avg_price = df['close'].iloc[i-5:i].mean()
                    price_diff_pct = ((current['close'] - avg_price) / avg_price) * 100
                    
                    # Buy on dips
                    if price_diff_pct < -1.0:
                        signal_data['signal'] = 'BUY'
                        signal_data['confidence'] = min(1.0, abs(price_diff_pct) / 3)
                    # Sell on rises
                    elif price_diff_pct > 1.0:
                        signal_data['signal'] = 'SELL'
                        signal_data['confidence'] = min(1.0, abs(price_diff_pct) / 3)
            
            signals.append(signal_data)
        
        signals_df = pd.DataFrame(signals)
        buy_signals = len(signals_df[signals_df['signal'] == 'BUY'])
        sell_signals = len(signals_df[signals_df['signal'] == 'SELL'])
        
        print(f"✅ Generated {buy_signals} BUY and {sell_signals} SELL signals")
        return signals_df
    
    def simulate_trading_enhanced(self, signals_df):
        """Enhanced trading simulation with dynamic position sizing"""
        print("💰 Simulating enhanced trading...")
        
        capital = self.initial_capital
        position = 0
        entry_price = 0
        trades = []
        portfolio_values = []
        consecutive_losses = 0
        consecutive_wins = 0
        
        for i, (_, signal) in enumerate(signals_df.iterrows()):
            current_price = signal['price']
            timestamp = signal['timestamp']
            
            # Calculate current portfolio value
            portfolio_value = capital + (position * current_price) if position > 0 else capital
            
            portfolio_values.append({
                'timestamp': timestamp,
                'portfolio_value': portfolio_value,
                'price': current_price,
                'position': position,
                'cash': capital
            })
            
            # Dynamic position sizing based on confidence and streak
            if consecutive_wins > 2:
                position_multiplier = 1.2  # Increase position after wins
            elif consecutive_losses > 2:
                position_multiplier = 0.8  # Decrease position after losses
            else:
                position_multiplier = 1.0
            
            # BUY signal processing
            if signal['signal'] == 'BUY' and position == 0:
                # Calculate position size with confidence adjustment
                confidence = signal.get('confidence', 0.5)
                adjusted_position_size = self.position_size * confidence * position_multiplier
                position_value = capital * adjusted_position_size
                
                shares_to_buy = max(1, int(position_value / current_price))
                
                if capital >= shares_to_buy * current_price:
                    cost = shares_to_buy * current_price
                    capital -= cost
                    position = shares_to_buy
                    entry_price = current_price
                    
                    trade = {
                        'type': 'BUY',
                        'timestamp': timestamp,
                        'price': current_price,
                        'shares': shares_to_buy,
                        'cost': cost,
                        'confidence': confidence
                    }
                    trades.append(trade)
                    print(f"📈 BUY: {shares_to_buy} shares at ${current_price:.2f} (Confidence: {confidence:.0%})")
            
            # SELL signal or exit conditions
            elif position > 0:
                should_sell = False
                sell_reason = ""
                
                # Check for SELL signal
                if signal['signal'] == 'SELL':
                    should_sell = True
                    sell_reason = "SIGNAL"
                
                # Dynamic stop loss (tighter after wins)
                stop_loss_adj = self.stop_loss_pct * (0.8 if consecutive_wins > 2 else 1.0)
                if current_price <= entry_price * (1 - stop_loss_adj):
                    should_sell = True
                    sell_reason = "STOP_LOSS"
                
                # Dynamic take profit (let winners run after consecutive wins)
                take_profit_adj = self.take_profit_pct * (1.5 if consecutive_wins > 1 else 1.0)
                if current_price >= entry_price * (1 + take_profit_adj):
                    should_sell = True
                    sell_reason = "TAKE_PROFIT"
                
                # Time-based exit (prevent holding too long)
                if i > 0 and (i % 48 == 0):  # Exit after ~2 days if using hourly data
                    if current_price > entry_price:
                        should_sell = True
                        sell_reason = "TIME_EXIT"
                
                if should_sell:
                    proceeds = position * current_price
                    capital += proceeds
                    
                    pnl = proceeds - (position * entry_price)
                    pnl_pct = (current_price / entry_price - 1) * 100
                    
                    # Track consecutive wins/losses
                    if pnl > 0:
                        consecutive_wins += 1
                        consecutive_losses = 0
                    else:
                        consecutive_losses += 1
                        consecutive_wins = 0
                    
                    trade = {
                        'type': 'SELL',
                        'timestamp': timestamp,
                        'price': current_price,
                        'shares': position,
                        'proceeds': proceeds,
                        'pnl': pnl,
                        'pnl_pct': pnl_pct,
                        'reason': sell_reason,
                        'confidence': signal.get('confidence', 0)
                    }
                    trades.append(trade)
                    print(f"📉 SELL: {position} shares at ${current_price:.2f} - {sell_reason} - P&L: ${pnl:.2f} ({pnl_pct:.1f}%)")
                    
                    position = 0
                    entry_price = 0
        
        # Force close any open position at end
        if position > 0:
            final_price = signals_df.iloc[-1]['price']
            proceeds = position * final_price
            capital += proceeds
            pnl = proceeds - (position * entry_price)
            pnl_pct = (final_price / entry_price - 1) * 100
            
            trade = {
                'type': 'SELL',
                'timestamp': signals_df.iloc[-1]['timestamp'],
                'price': final_price,
                'shares': position,
                'proceeds': proceeds,
                'pnl': pnl,
                'pnl_pct': pnl_pct,
                'reason': 'FORCED_EXIT'
            }
            trades.append(trade)
            print(f"📉 FINAL SELL: {position} shares at ${final_price:.2f} - P&L: ${pnl:.2f} ({pnl_pct:.1f}%)")
        
        self.trades = trades
        self.portfolio_values = portfolio_values
        
        # Calculate final metrics
        final_value = capital
        total_return = final_value - self.initial_capital
        total_return_pct = (final_value / self.initial_capital - 1) * 100
        
        print(f"\n✅ Enhanced simulation complete!")
        print(f"📊 Total trades: {len(trades)}")
        print(f"💰 Final portfolio value: ${final_value:.2f}")
        print(f"📈 Total return: ${total_return:.2f} ({total_return_pct:.1f}%)")
        
        return final_value
    
    def run_enhanced_backtest(self, days=100, strategy_type="scalping"):
        """Run enhanced backtest"""
        print(f"\n🚀 Starting Enhanced {self.symbol} Trading Bot")
        print(f"💰 Initial Capital: ${self.initial_capital:,.2f}")
        print(f"📅 Analysis Period: Last {days} days")
        print(f"🎯 Strategy: {strategy_type.upper()}")
        print("="*50)
        
        # Get data
        df = self.get_historical_data(days)
        if df is None:
            return None
        
        # Calculate indicators
        df = self.calculate_indicators(df)
        
        # Generate signals
        signals_df = self.generate_signals(df, strategy_type)
        
        # Simulate trading
        final_value = self.simulate_trading_enhanced(signals_df)
        
        return final_value


def test_enhanced_strategies(initial_capital=1000, symbol="NVDA", days=100):
    """Test all enhanced strategies"""
    print("\n🔥 TESTING ENHANCED HIGH-RETURN STRATEGIES")
    print("="*60)
    
    strategies = [
        "scalping",          # High-frequency quick trades
        "mean_reversion",    # Trade extremes
        "momentum_surge",    # Ride strong moves
        "breakout_pullback", # High probability entries
        "compound",          # Best of all strategies
        "grid"              # Regular interval trading
    ]
    
    results = {}
    
    for strategy in strategies:
        print(f"\n🎯 Testing {strategy.upper()} strategy...")
        bot = EnhancedTradingBot(initial_capital, symbol)
        final_value = bot.run_enhanced_backtest(days, strategy)
        
        if final_value and bot.trades:
            sell_trades = [t for t in bot.trades if t['type'] == 'SELL']
            total_pnl = sum([t['pnl'] for t in sell_trades]) if sell_trades else 0
            
            results[strategy] = {
                'final_value': final_value,
                'total_return': final_value - initial_capital,
                'return_pct': ((final_value / initial_capital) - 1) * 100,
                'total_trades': len(sell_trades),
                'win_rate': (len([t for t in sell_trades if t['pnl'] > 0]) / len(sell_trades) * 100) if sell_trades else 0
            }
        else:
            results[strategy] = {
                'final_value': initial_capital,
                'total_return': 0,
                'return_pct': 0,
                'total_trades': 0,
                'win_rate': 0
            }
    
    # Print results
    print("\n" + "="*80)
    print("🎯 ENHANCED STRATEGY RESULTS - TARGET: 5%+ RETURNS")
    print("="*80)
    print("Strategy          Final Value  Return $   Return %  Trades  Win Rate  Status")
    print("-" * 80)
    
    for strategy, data in results.items():
        status = "✅ TARGET MET!" if data['return_pct'] >= 5 else f"📈 {5 - data['return_pct']:.1f}% to go"
        print(f"{strategy:<16} ${data['final_value']:>9,.0f}   ${data['total_return']:>7,.0f}   {data['return_pct']:>6.1f}%     {data['total_trades']:>3}    {data['win_rate']:>6.1f}%  {status}")
    
    # Find best strategy
    best_strategy = max(results.keys(), key=lambda x: results[x]['return_pct'])
    best_return = results[best_strategy]['return_pct']
    
    print(f"\n🏆 BEST STRATEGY: {best_strategy.upper()}")
    print(f"💰 Return: ${results[best_strategy]['total_return']:.0f} ({best_return:.1f}%)")
    
    if best_return >= 5:
        print("🎉 SUCCESS! 5%+ target achieved!")
    else:
        print(f"\n💡 SUGGESTIONS TO REACH 5%+ RETURNS:")
        print("1. Try extending to 45-60 days for more opportunities")
        print("2. Test with more volatile stocks (TSLA, AMD, COIN)")
        print("3. Combine multiple strategies (run 2-3 in parallel)")
        print("4. Adjust position sizing up to 50% per trade")
    
    return results


def optimize_for_target(initial_capital=1000, target_return_pct=5.0):
    """Find best combination to achieve target return"""
    print(f"\n🎯 OPTIMIZING FOR {target_return_pct}%+ RETURNS")
    print("="*60)
    
    # Test different stocks and timeframes
    test_configs = [
        {"symbol": "NVDA", "days": 100},
        {"symbol": "NVDA", "days": 45},
        {"symbol": "AMD", "days": 100},
        {"symbol": "TSLA", "days": 100},
    ]
    
    best_result = None
    best_return = 0
    
    for config in test_configs:
        print(f"\nTesting {config['symbol']} for {config['days']} days...")
        
        # Test compound strategy (usually best)
        bot = EnhancedTradingBot(initial_capital, config['symbol'])
        final_value = bot.run_enhanced_backtest(config['days'], 'compound')
        
        if final_value:
            return_pct = ((final_value / initial_capital) - 1) * 100
            if return_pct > best_return:
                best_return = return_pct
                best_result = {
                    'symbol': config['symbol'],
                    'days': config['days'],
                    'strategy': 'compound',
                    'final_value': final_value,
                    'return_pct': return_pct
                }
            
            print(f"Result: {return_pct:.1f}% return")
            
            if return_pct >= target_return_pct:
                print(f"✅ TARGET ACHIEVED with {config['symbol']}!")
                break
    
    if best_result:
        print(f"\n🏆 BEST CONFIGURATION:")
        print(f"Symbol: {best_result['symbol']}")
        print(f"Days: {best_result['days']}")
        print(f"Strategy: {best_result['strategy']}")
        print(f"Return: {best_result['return_pct']:.1f}%")
        print(f"Final Value: ${best_result['final_value']:.2f}")
    
    return best_result


# Main execution
if __name__ == "__main__":
    print("🚀 ENHANCED TRADING BOT - 5%+ RETURN TARGET")
    print("="*60)
    
    # Test all enhanced strategies
    results = test_enhanced_strategies(1000, "NVDA", 30)
    
    # If no strategy hits 5%, try optimization
    max_return = max(r['return_pct'] for r in results.values())
    if max_return < 5:
        print("\n🔄 Running optimization to find 5%+ returns...")
        optimize_for_target(1000, 5.0)