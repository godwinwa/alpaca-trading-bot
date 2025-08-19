import os
import time
import logging
from datetime import datetime, timedelta
import pandas as pd
import numpy as np
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import MarketOrderRequest, LimitOrderRequest
from alpaca.trading.enums import OrderSide, TimeInForce, OrderStatus
import yfinance as yf
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('trading_bot.log'),
        logging.StreamHandler()
    ]
)

class ResearchOptimizedTradingBot:
    """
    Research-optimized trading bot with all immediate improvements applied:
    - 25% position sizing (Kelly optimal)
    - Partial profit taking (3.5%, 6%, 10%)
    - 7% stop loss protection
    - Volume confirmation (1.5x average)
    """
    
    def __init__(self, api_key, secret_key, paper=True):
        """Initialize the trading bot"""
        self.api_key = api_key
        self.secret_key = secret_key
        self.paper = paper
        
        # Initialize Alpaca trading client
        self.trading_client = TradingClient(api_key, secret_key, paper=paper)
        
        # Trading parameters - RESEARCH-OPTIMIZED
        self.symbol = "NVDA"  # Volatile tech stock
        
        # 1. REDUCED POSITION SIZE (Kelly Criterion optimal)
        self.position_size = 0.25  # 25% of portfolio per trade (was 100%)
        
        # 2. PARTIAL PROFIT TAKING SYSTEM
        self.profit_targets = [0.035, 0.06, 0.10]  # 3.5%, 6%, 10%
        self.profit_percentages = [0.4, 0.4, 0.2]  # Sell 40%, 40%, 20%
        
        # 3. STOP LOSS PROTECTION (7% research optimal)
        self.stop_loss_pct = 0.07  # 7% stop loss (was none)
        
        # 4. VOLUME CONFIRMATION THRESHOLD
        self.volume_confirmation_factor = 1.5  # 1.5x average volume required
        
        # Track positions and orders
        self.current_position = None
        self.entry_price = None
        self.initial_buy_done = False
        self.partial_sells_completed = []  # Track which targets hit
        
        logging.info(f"Initialized RESEARCH-OPTIMIZED trading bot for {self.symbol}")
        logging.info(f"Paper trading: {self.paper}")
        logging.info("IMPROVEMENTS APPLIED:")
        logging.info(f"✅ Position size: {self.position_size*100}% (was 100%)")
        logging.info(f"✅ Profit targets: {[f'{t*100}%' for t in self.profit_targets]}")
        logging.info(f"✅ Stop loss: {self.stop_loss_pct*100}%")
        logging.info(f"✅ Volume confirmation: {self.volume_confirmation_factor}x average")
        logging.info("Strategy: Partial profit taking + risk management")
        logging.info("Using Yahoo Finance for market data")
        
        # Check for existing positions on startup (RESTART RECOVERY)
        self.check_startup_position()
    
    def check_startup_position(self):
        """Check for existing positions when bot starts (for restart recovery)"""
        try:
            logging.info("🔍 Checking for existing positions (restart recovery)...")
            
            positions = self.trading_client.get_all_positions()
            
            if not positions:
                logging.info("✅ No existing positions found - ready for fresh start")
                self.current_position = None
                self.entry_price = None
                self.initial_buy_done = False
                return
            
            # Look for our target symbol
            target_position = None
            for position in positions:
                if position.symbol == self.symbol:
                    target_position = position
                    break
            
            if target_position:
                self.current_position = int(target_position.qty)
                self.entry_price = float(target_position.avg_entry_price)
                self.initial_buy_done = True  # We have a position, so initial buy was done
                
                current_price = self.get_current_price()
                if current_price:
                    current_value = self.current_position * current_price
                    original_value = self.current_position * self.entry_price
                    current_gain_pct = (current_price / self.entry_price - 1) * 100
                    
                    logging.info("🔄 RESTART RECOVERY - Existing position found!")
                    logging.info(f"📊 Position: {self.current_position} shares of {self.symbol}")
                    logging.info(f"💰 Entry price: ${self.entry_price:.2f}")
                    logging.info(f"📈 Current price: ${current_price:.2f}")
                    logging.info(f"📊 Current gain: {current_gain_pct:.2f}%")
                    logging.info(f"💵 Original value: ${original_value:.2f}")
                    logging.info(f"💵 Current value: ${current_value:.2f}")
                    logging.info(f"💰 Unrealized P&L: ${current_value - original_value:.2f}")
                    
                    # Show current targets status
                    for i, target in enumerate(self.profit_targets):
                        target_pct = target * 100
                        if current_gain_pct >= target_pct:
                            logging.info(f"🎯 Target {i+1} ({target_pct}%) - READY TO SELL")
                        else:
                            needed = target_pct - current_gain_pct
                            logging.info(f"📊 Target {i+1} ({target_pct}%) - Need {needed:.1f}% more")
                    
                    if current_gain_pct <= -self.stop_loss_pct * 100:
                        logging.info("🛡️ Position below stop loss - will sell immediately!")
                    else:
                        logging.info("📊 Position healthy - continuing normal operation")
                else:
                    logging.warning("⚠️ Could not get current price for position analysis")
            else:
                logging.info("✅ No position found for target symbol - ready for fresh start")
                self.current_position = None
                self.entry_price = None
                self.initial_buy_done = False
                
                # Check if we have other positions that might interfere
                if positions:
                    logging.info("ℹ️  Other positions found:")
                    for pos in positions:
                        logging.info(f"   {pos.symbol}: {pos.qty} shares")
                        
        except Exception as e:
            logging.error(f"❌ Error checking startup positions: {e}")
            logging.info("⚠️ Continuing with fresh start assumption")
            self.current_position = None
            self.entry_price = None
            self.initial_buy_done = False
    
    def get_account_info(self):
        """Get account information"""
        try:
            account = self.trading_client.get_account()
            logging.info(f"Account: {account.status}")
            logging.info(f"Buying Power: ${float(account.buying_power):,.2f}")
            logging.info(f"Portfolio Value: ${float(account.portfolio_value):,.2f}")
            return account
        except Exception as e:
            logging.error(f"Error getting account info: {e}")
            return None
    
    def get_current_price(self):
        """Get current price from Yahoo Finance"""
        try:
            ticker = yf.Ticker(self.symbol)
            data = ticker.history(period="1d", interval="1m")
            if not data.empty:
                return data['Close'].iloc[-1]
            return None
        except Exception as e:
            logging.error(f"Error getting current price: {e}")
            return None
    
    def get_market_data_with_volume(self, days=7):
        """Get market data with volume analysis for confirmation"""
        try:
            ticker = yf.Ticker(self.symbol)
            
            # Get hourly data for volume analysis
            df = ticker.history(period="7d", interval="1h")
            
            if df.empty:
                logging.error(f"No data received for {self.symbol}")
                return None
            
            # Reset index and clean columns
            df = df.reset_index()
            df.columns = df.columns.str.lower()
            
            # Rename columns to match expected format
            if 'datetime' in df.columns:
                df = df.rename(columns={'datetime': 'timestamp'})
            elif 'date' in df.columns:
                df = df.rename(columns={'date': 'timestamp'})
            
            # Calculate volume indicators
            df['volume_ma'] = df['volume'].rolling(20).mean()
            df['volume_ratio'] = df['volume'] / df['volume_ma']
            
            # Remove NaN values
            df = df.dropna()
            
            logging.info(f"Retrieved {len(df)} data points with volume analysis")
            return df.tail(50)
            
        except Exception as e:
            logging.error(f"Error getting market data: {e}")
            return None
    
    def check_volume_confirmation(self):
        """Check if current volume supports the trade"""
        try:
            df = self.get_market_data_with_volume()
            if df is None or len(df) < 2:
                logging.warning("Insufficient data for volume confirmation")
                return False, 1.0
            
            latest = df.iloc[-1]
            volume_ratio = latest['volume_ratio']
            
            volume_confirmed = volume_ratio >= self.volume_confirmation_factor
            
            logging.info(f"📊 Volume analysis: {volume_ratio:.1f}x average")
            if volume_confirmed:
                logging.info("✅ Volume confirmation: Strong volume supports move")
            else:
                logging.info(f"❌ Volume confirmation: Need {self.volume_confirmation_factor}x, got {volume_ratio:.1f}x")
            
            return volume_confirmed, volume_ratio
            
        except Exception as e:
            logging.error(f"Error checking volume: {e}")
            return False, 1.0
    
    def calculate_optimized_position_size(self, price):
        """Calculate position size using research-optimal 25% allocation"""
        try:
            account = self.trading_client.get_account()
            buying_power = float(account.buying_power)
            
            # Use 25% of buying power (Kelly Criterion optimal)
            position_value = buying_power * self.position_size
            shares = int(position_value / price)
            
            actual_cost = shares * price
            
            logging.info(f"OPTIMIZED Position Calculation:")
            logging.info(f"  Available cash: ${buying_power:.2f}")
            logging.info(f"  Position size: {self.position_size*100}% = ${position_value:.2f}")
            logging.info(f"  Share price: ${price:.2f}")
            logging.info(f"  Shares to buy: {shares}")
            logging.info(f"  Actual cost: ${actual_cost:.2f}")
            logging.info(f"  Remaining cash: ${buying_power - actual_cost:.2f}")
            
            return shares
        except Exception as e:
            logging.error(f"Error calculating position size: {e}")
            return 0
    
    def place_optimized_buy_order(self, price):
        """Place a buy order with volume confirmation and optimal sizing"""
        try:
            # Check volume confirmation first
            volume_confirmed, volume_ratio = self.check_volume_confirmation()
            if not volume_confirmed:
                logging.info(f"🚫 SKIPPING BUY - Volume too low ({volume_ratio:.1f}x, need {self.volume_confirmation_factor}x)")
                return None
            
            shares = self.calculate_optimized_position_size(price)
            if shares <= 0:
                logging.warning("Cannot calculate valid position size")
                return None
            
            # Place market buy order
            market_order_data = MarketOrderRequest(
                symbol=self.symbol,
                qty=shares,
                side=OrderSide.BUY,
                time_in_force=TimeInForce.DAY
            )
            
            order = self.trading_client.submit_order(market_order_data)
            logging.info(f"🟢 OPTIMIZED BUY ORDER: {shares} shares of {self.symbol} at ~${price:.2f}")
            logging.info(f"💰 Investment: ${shares * price:.2f} ({self.position_size*100}% of capital)")
            logging.info(f"📊 Volume confirmation: {volume_ratio:.1f}x average")
            
            # Track position
            self.current_position = shares
            self.entry_price = price
            self.initial_buy_done = True
            self.partial_sells_completed = []  # Reset partial sells
            
            # Show all profit targets
            for i, target in enumerate(self.profit_targets):
                target_price = price * (1 + target)
                sell_pct = self.profit_percentages[i] * 100
                logging.info(f"🎯 Target {i+1}: ${target_price:.2f} ({target*100}%) - Sell {sell_pct}%")
            
            # Show stop loss
            stop_price = price * (1 - self.stop_loss_pct)
            logging.info(f"🛡️ Stop loss: ${stop_price:.2f} ({self.stop_loss_pct*100}%)")
            
            return order
            
        except Exception as e:
            logging.error(f"Error placing buy order: {e}")
            return None
    
    def check_partial_profit_targets(self, current_price):
        """Check if we've reached any profit targets for partial selling"""
        if not self.current_position or not self.entry_price:
            return False, 0, "", 0
        
        current_gain_pct = (current_price / self.entry_price - 1) * 100
        
        # Check stop loss first (7% research optimal)
        if current_gain_pct <= -self.stop_loss_pct * 100:
            logging.info(f"🛡️ STOP LOSS TRIGGERED: {current_gain_pct:.2f}% loss")
            return True, 1.0, "STOP_LOSS", 0  # Sell 100%
        
        # Check each profit target
        for i, target in enumerate(self.profit_targets):
            target_pct = target * 100
            
            # Only check targets we haven't hit yet
            if i not in self.partial_sells_completed and current_gain_pct >= target_pct:
                sell_percentage = self.profit_percentages[i]
                target_name = f"TARGET_{i+1}_{target_pct:.1f}%"
                
                logging.info(f"🎯 PROFIT TARGET {i+1} HIT: {current_gain_pct:.2f}% >= {target_pct}%")
                logging.info(f"💰 Selling {sell_percentage*100}% of position")
                
                return True, sell_percentage, target_name, i
        
        return False, 0, "", 0
    
    def place_partial_sell_order(self, sell_percentage, reason, target_index):
        """Place partial sell order and track completion"""
        try:
            if not self.current_position:
                return None
            
            shares_to_sell = int(self.current_position * sell_percentage)
            if shares_to_sell <= 0:
                return None
            
            market_order_data = MarketOrderRequest(
                symbol=self.symbol,
                qty=shares_to_sell,
                side=OrderSide.SELL,
                time_in_force=TimeInForce.DAY
            )
            
            order = self.trading_client.submit_order(market_order_data)
            
            # Calculate P&L for this partial sale
            current_price = self.get_current_price()
            if current_price and self.entry_price:
                pnl_per_share = current_price - self.entry_price
                total_pnl = pnl_per_share * shares_to_sell
                pnl_pct = (current_price / self.entry_price - 1) * 100
                total_proceeds = current_price * shares_to_sell
                
                logging.info(f"🔴 PARTIAL SELL: {shares_to_sell} shares - {reason}")
                logging.info(f"💰 Proceeds: ${total_proceeds:.2f}")
                logging.info(f"📈 P&L on sold shares: ${total_pnl:.2f} ({pnl_pct:.1f}%)")
            
            # Update position tracking
            self.current_position -= shares_to_sell
            
            # Mark this target as completed
            if target_index >= 0:
                self.partial_sells_completed.append(target_index)
            
            logging.info(f"📊 Remaining position: {self.current_position} shares")
            
            # If we sold everything, reset position
            if self.current_position <= 0:
                logging.info("✅ Full position sold - ready for new entry")
                self.current_position = None
                self.entry_price = None
                self.partial_sells_completed = []
            
            return order
            
        except Exception as e:
            logging.error(f"Error placing sell order: {e}")
            return None
    
    def get_current_position(self):
        """Get current position for the symbol (during normal operation)"""
        try:
            positions = self.trading_client.get_all_positions()
            for position in positions:
                if position.symbol == self.symbol:
                    # Update position info
                    self.current_position = int(position.qty)
                    self.entry_price = float(position.avg_entry_price)
                    logging.info(f"Current position: {self.current_position} shares at ${self.entry_price:.2f}")
                    return position
            
            # No position found
            if self.current_position is not None:
                logging.info("Position was sold - resetting tracking")
            self.current_position = None
            self.entry_price = None
            return None
        except Exception as e:
            logging.error(f"Error getting position: {e}")
            return None
    
    def run_trading_cycle(self):
        """Execute one trading cycle"""
        logging.info(f"--- Trading Cycle Started at {datetime.now().strftime('%H:%M:%S')} ---")
        
        # Get current position from Alpaca (this will sync with actual account state)
        self.get_current_position()
        
        # Get current price
        current_price = self.get_current_price()
        if current_price is None:
            logging.warning("Could not get current price, skipping cycle")
            return
        
        logging.info(f"📊 Current {self.symbol} price: ${current_price:.2f}")
        
        # STRATEGY LOGIC (with restart recovery):
        # 1. If no position -> BUY with volume confirmation (25% of capital)
        # 2. If have position -> check profit targets and stop loss
        
        if not self.current_position:
            # No position - BUY with volume confirmation
            if not self.initial_buy_done:
                logging.info("🚀 INITIAL OPTIMIZED BUY - Using 25% of available funds")
            else:
                logging.info("🔄 RE-BUYING after partial/full sell")
            
            account = self.get_account_info()
            if account:
                buying_power = float(account.buying_power)
                required_capital = current_price * (buying_power * self.position_size) / current_price
                if buying_power > required_capital:
                    self.place_optimized_buy_order(current_price)
                else:
                    logging.warning(f"⚠️ Insufficient funds: ${buying_power:.2f} available")
            
        else:
            # Have position - check profit targets and stop loss
            current_gain_pct = (current_price / self.entry_price - 1) * 100
            logging.info(f"📊 Current Position: {self.current_position} shares at ${self.entry_price:.2f}")
            logging.info(f"📈 Current gain: {current_gain_pct:.2f}%")
            
            # Check for partial profit taking or stop loss
            should_sell, sell_pct, reason, target_idx = self.check_partial_profit_targets(current_price)
            if should_sell:
                if reason == "STOP_LOSS":
                    logging.info("🛡️ STOP LOSS TRIGGERED - Selling entire position")
                else:
                    logging.info(f"🎯 {reason} - Partial profit taking")
                self.place_partial_sell_order(sell_pct, reason, target_idx)
            else:
                # Show status of all targets
                logging.info("📊 HOLDING POSITION - Target status:")
                for i, target in enumerate(self.profit_targets):
                    target_pct = target * 100
                    if i in self.partial_sells_completed:
                        logging.info(f"   ✅ Target {i+1} ({target_pct}%) - COMPLETED")
                    elif current_gain_pct >= target_pct:
                        logging.info(f"   🎯 Target {i+1} ({target_pct}%) - READY!")
                    else:
                        needed = target_pct - current_gain_pct
                        target_price = self.entry_price * (1 + target)
                        logging.info(f"   📊 Target {i+1} ({target_pct}%) - Need {needed:.1f}% (${target_price:.2f})")
                
                # Show unrealized P&L
                current_value = self.current_position * current_price
                original_value = self.current_position * self.entry_price
                unrealized_pnl = current_value - original_value
                logging.info(f"💵 Unrealized P&L: ${unrealized_pnl:.2f}")
                
                # Show stop loss distance
                stop_price = self.entry_price * (1 - self.stop_loss_pct)
                stop_distance = ((current_price / stop_price) - 1) * 100
                logging.info(f"🛡️ Stop loss: ${stop_price:.2f} ({stop_distance:.1f}% buffer)")
    
    def run(self, cycles=None, interval_minutes=5):
        """Run the trading bot"""
        logging.info("🚀 Starting Research-Optimized Trading Bot")
        logging.info(f"📈 Target: {self.symbol}")
        logging.info(f"⏱️  Cycle interval: {interval_minutes} minutes")
        logging.info("💰 RESEARCH IMPROVEMENTS:")
        logging.info(f"   ✅ Position size: {self.position_size*100}% (Kelly optimal)")
        logging.info(f"   ✅ Profit targets: {[f'{t*100}%' for t in self.profit_targets]} with partial selling")
        logging.info(f"   ✅ Stop loss: {self.stop_loss_pct*100}% protection")
        logging.info(f"   ✅ Volume confirmation: {self.volume_confirmation_factor}x average required")
        logging.info(f"📊 Data source: Yahoo Finance")
        
        # Get initial account info
        account = self.get_account_info()
        if not account:
            logging.error("❌ Could not connect to Alpaca account")
            return
        
        cycle_count = 0
        try:
            while cycles is None or cycle_count < cycles:
                self.run_trading_cycle()
                
                cycle_count += 1
                if cycles and cycle_count >= cycles:
                    break
                
                # Wait for next cycle
                logging.info(f"😴 Sleeping for {interval_minutes} minutes until next cycle...")
                time.sleep(interval_minutes * 60)
                
        except KeyboardInterrupt:
            logging.info("🛑 Trading bot stopped by user")
        except Exception as e:
            logging.error(f"💥 Unexpected error: {e}")
        finally:
            logging.info("✅ Trading bot session finished")


def main():
    """Main function to run the trading bot"""
    
    # Get API credentials from environment
    API_KEY = os.getenv('ALPACA_API_KEY')
    SECRET_KEY = os.getenv('ALPACA_SECRET_KEY')
    
    # WARNING: Set paper=True for testing!
    PAPER_TRADING = True
    
    if not API_KEY or not SECRET_KEY:
        print("❌ API credentials not found in .env file!")
        print("✓ Make sure your .env file contains:")
        print("   ALPACA_API_KEY=PKXXXXXXXXXXXXXXXX")
        print("   ALPACA_SECRET_KEY=XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX")
        return
    
    if not API_KEY.startswith('PK'):
        print("❌ Wrong API key type! You need Paper Trading keys.")
        print("✓ Go to https://app.alpaca.markets/paper/dashboard/overview")
        print("✓ Generate Paper Trading keys (start with PK)")
        return
    
    print("✅ API credentials found!")
    print(f"✅ Using Paper Trading keys: {API_KEY[:8]}...")
    
    # Test connection first
    try:
        test_client = TradingClient(API_KEY, SECRET_KEY, paper=True)
        account = test_client.get_account()
        print(f"✅ Connection successful!")
        print(f"Account Status: {account.status}")
        print(f"Buying Power: ${float(account.buying_power):,.2f}")
    except Exception as e:
        print(f"❌ Connection failed: {e}")
        return
    
    print("\n🚀 Starting RESEARCH-OPTIMIZED trading bot...")
    print("💰 IMPROVEMENTS APPLIED:")
    print("   ✅ Position size: 25% (was 100%) - Kelly optimal")
    print("   ✅ Profit targets: 3.5%, 6%, 10% with partial selling") 
    print("   ✅ Stop loss: 7% (research optimal)")
    print("   ✅ Volume confirmation: 1.5x average required")
    print("🔄 RESTART SAFE: Bot will resume existing positions")
    print("📊 Monitoring every 5 minutes")
    print("📝 Check trading_bot.log for detailed activity")
    print("\n⚠️  PAPER TRADING MODE - No real money at risk")
    print("✅ RISK REDUCED: 25% position size vs 100%")
    print("✅ PROFIT OPTIMIZED: Multiple targets vs single target")
    print("Press Ctrl+C to stop\n")
    
    # Initialize and run the bot
    trader = ResearchOptimizedTradingBot(
        api_key=API_KEY,
        secret_key=SECRET_KEY,
        paper=PAPER_TRADING
    )
    
    # Run continuously (or specify cycles for testing)
    trader.run(interval_minutes=5)  # Run continuously


if __name__ == "__main__":
    main()