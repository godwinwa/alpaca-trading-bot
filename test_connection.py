import os
from dotenv import load_dotenv
from alpaca.trading.client import TradingClient

def debug_connection():
    print("🔍 Debugging Alpaca Connection...")
    
    # Load environment
    load_dotenv()
    
    # Check environment variables
    api_key = os.getenv('ALPACA_API_KEY')
    secret_key = os.getenv('ALPACA_SECRET_KEY')
    
    print(f"✓ API Key found: {bool(api_key)} (length: {len(api_key) if api_key else 0})")
    print(f"✓ Secret Key found: {bool(secret_key)} (length: {len(secret_key) if secret_key else 0})")
    
    if api_key:
        print(f"✓ API Key starts with: {api_key[:8]}...")
    if secret_key:
        print(f"✓ Secret Key starts with: {secret_key[:8]}...")
    
    if not api_key or not secret_key:
        print("❌ Missing API credentials in .env file")
        return False
    
    # Test connection with detailed error info
    try:
        print("\n🔗 Testing connection...")
        trading_client = TradingClient(api_key, secret_key, paper=True)
        account = trading_client.get_account()
        
        print("✅ Connection successful!")
        print(f"Account Status: {account.status}")
        print(f"Buying Power: ${float(account.buying_power):,.2f}")
        return True
        
    except Exception as e:
        print(f"❌ Connection failed:")
        print(f"Error type: {type(e).__name__}")
        print(f"Error message: {str(e)}")
        
        # Specific troubleshooting
        if "40110000" in str(e):
            print("\n🔧 Troubleshooting suggestions:")
            print("1. Verify you're using PAPER trading keys (not live)")
            print("2. Check for extra spaces/characters in your keys")
            print("3. Regenerate your API keys in Alpaca dashboard")
            print("4. Make sure your Alpaca account is fully activated")
        
        return False

if __name__ == "__main__":
    debug_connection()