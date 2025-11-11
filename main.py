#!/usr/bin/env python3
"""Main script to run the memecoin trading bot."""
import argparse
import os
from trading_bot import MemecoinTradingBot
import config


def create_output_directories():
    """Create output directories if they don't exist."""
    os.makedirs(config.RESULTS_DIR, exist_ok=True)
    os.makedirs(config.SCREENSHOTS_DIR, exist_ok=True)


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(description='Memecoin Trading Bot for DEXScreener')
    parser.add_argument('--duration', type=int, default=30, help='Monitoring duration in minutes (ignored in TP/SL mode)')
    parser.add_argument('--max-positions', type=int, default=10, help='Maximum concurrent positions')
    parser.add_argument('--position-size', type=int, default=1000, help='Position size in USD')
    parser.add_argument('--test-mode', action='store_true', help='Run in test mode (no actual trading)')
    parser.add_argument('--until-tp-sl', action='store_true', default=True, help='Run until TP or SL is hit (default)')
    parser.add_argument('--time-based', action='store_true', help='Run for fixed duration instead of until TP/SL')
    args = parser.parse_args()

    print("="*60)
    print("🚀 MEMECOIN TRADING BOT")
    print("="*60)
    print(f"\n⚙️  Configuration:")
    print(f"   Min Liquidity: ${config.MIN_LIQUIDITY:,.0f}")
    print(f"   Market Cap Range: ${config.MIN_MARKET_CAP:,.0f} - ${config.MAX_MARKET_CAP:,.0f}")
    print(f"   Min 24h Volume: ${config.MIN_24H_VOLUME:,.0f}")
    print(f"   Required Locked Liquidity: {config.REQUIRED_LOCKED_LIQUIDITY}%")
    print(f"   Max Top {config.MAX_TOP_HOLDERS_COUNT} Holders: {config.MAX_TOP_HOLDERS_PERCENTAGE}%")
    print(f"   TP/SL: Scaling System (+10% increments / -20% initial)")
    print(f"   Max Positions: {args.max_positions}")
    print(f"   Position Size: ${args.position_size}")
    print(f"   Duration: {args.duration} minutes (ignored in TP/SL mode)")
    print(f"   Test Mode: {args.test_mode}")
    print(f"   TP/SL Mode: {args.until_tp_sl}")

    create_output_directories()

    # Initialize trading bot
    bot = MemecoinTradingBot()
    bot.max_positions = args.max_positions
    bot.position_size_usd = args.position_size

    if args.test_mode:
        print("\n🧪 TEST MODE - No real trading will occur")
        # In test mode, just run a quick scan
        bot.start_scraper()
        bought_count = bot.find_and_buy_coins()
        print(f"\n✅ Would have bought {bought_count} coins")
        bot.stop_scraper()
    else:
        # Run trading session based on mode
        if args.time_based:
            # Time-based mode
            bot.run_trading_session(duration_minutes=args.duration)
        else:
            # Default: TP/SL mode
            bot.run_trading_session_until_tp_sl()


if __name__ == "__main__":
    main()

