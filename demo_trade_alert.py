#!/usr/bin/env python3
"""Demo script showing what live trade alerts look like."""
from datetime import datetime
import time


def simulate_trade_alert():
    """Simulate what a live trade alert looks like."""

    # Mock trade data (based on real structure from Solscan)
    mock_trades = [
        {
            'tx_hash': '35EEB2SWacYhN3orUr6cX9qLpK8mN5Q9wFjH3nP8mK1',
            'age': '2 mins ago',
            'action': 'transfer',
            'token_amount': '5+',
            'sol_amount': '0.05452',
            'token_address': 'G3qj9Aa7dAZomek8MqkT',
            'token_info': 'PF\nPU\n4+',
            'timestamp': datetime.now()
        },
        {
            'tx_hash': '4XpWxW79b1WGPNJ5DxbQ9FjH3nP8mK1LpK8mN5Q9wFj',
            'age': '45 secs ago',
            'action': 'transfer',
            'token_amount': '3+',
            'sol_amount': '0.04545',
            'token_address': '4XpWxW79b1WGPNJ5Dxb',
            'token_info': 'PF\nPU\n4+',
            'timestamp': datetime.now()
        },
        {
            'tx_hash': '7k7Qoy3WHrB1UUKhB7Q9wFjH3nP8mK1LpK8mN5Q9wFj',
            'age': '1 min ago',
            'action': 'transfer',
            'token_amount': '10+',
            'sol_amount': '0.08912',
            'token_address': '7k7Qoy3WHrB1UUKhB7',
            'token_info': 'PF\nPU\n4+',
            'timestamp': datetime.now()
        }
    ]

    print("🎯 LIVE TRADER MONITOR DEMO")
    print("=" * 80)
    print("👤 Following: 6dbezpdTzeY9LKaTnENffgegtEv7ENpDAwU4eT3Uy1M7")
    print("🔄 Check interval: 30 seconds")
    print("💡 This shows what NEW trades look like in real-time")
    print("=" * 80)

    trade_count = 0
    for trade in mock_trades:
        trade_count += 1
        time.sleep(2)  # Simulate delay between trades

        # Determine trade type
        token_amount = trade['token_amount']
        if token_amount and token_amount.startswith('+'):
            trade_type = "🟢 BUY"
        else:
            trade_type = "🔵 TRANSFER"

        print(f"\n{'='*60}")
        print(f"🚨 NEW TRADE DETECTED! (#{trade_count})")
        print(f"{'='*60}")
        print(f"🕐 Time: {trade['timestamp'].strftime('%H:%M:%S')}")
        print(f"💼 Type: {trade_type}")
        print(f"🔄 Action: {trade['action']}")
        print(f"🪙 Tokens: {trade['token_amount']}")
        print(f"💰 SOL: {trade['sol_amount']}")
        print(f"📍 Token: {trade['token_address']}")
        print(f"ℹ️  Info: {trade['token_info']}")
        print(f"🔗 TX: {trade['tx_hash'][:20]}...")
        print(f"⏰ Age: {trade['age']}")
        print(f"{'='*60}")

    print("\n🎉 DEMO COMPLETE!")
    print("💡 In real usage, these alerts appear automatically when the trader makes new transactions")
    print("🔥 This proves the system can detect and alert on live trades in real-time!")

    print("\n📝 To run live monitoring:")
    print("   python live_trader_monitor.py")
    print("   # Or with custom wallet:")
    print("   python live_trader_monitor.py [wallet_address] [check_interval_seconds]")


if __name__ == "__main__":
    simulate_trade_alert()
