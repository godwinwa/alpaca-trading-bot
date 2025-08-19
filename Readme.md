# Research-Optimized Trading Bot

A scientifically-backed automated trading bot using Alpaca API.

## Features
- 25% position sizing (Kelly Criterion optimal)
- Partial profit taking (3.5%, 6%, 10%)
- 7% stop loss protection
- Volume confirmation (1.5x average)
- Restart-safe operation

## Setup
1. Copy `.env.example` to `.env`
2. Add your Alpaca Paper Trading API keys
3. Install dependencies: `pip install -r requirements.txt`
4. Run: `python research_trading_bot.py`

## Risk Warning
This bot is for educational purposes. Only use paper trading initially.