#!/usr/bin/env python3
"""Simple position viewer that reads from CSV file."""
import os
import csv
from datetime import datetime


class PositionViewer:
    """Simple viewer that reads positions from CSV."""

    def __init__(self):
        self.positions_file = "results/current_positions.csv"
        self.status_file = "results/bot_status.txt"

    def load_positions(self):
        """Load positions from CSV file."""
        if not os.path.exists(self.positions_file):
            return []

        positions = []
        try:
            with open(self.positions_file, 'r') as csvfile:
                reader = csv.DictReader(csvfile)
                for row in reader:
                    # Convert string values to appropriate types
                    position = {
                        'coin_name': row['coin_name'],
                        'status': row['status'],
                        'scale_level': int(row['scale_level']),
                        'buy_price': float(row['buy_price']),
                        'current_price': float(row['current_price']),
                        'pnl_percentage': float(row['pnl_percentage']),
                        'pnl_usd': float(row['pnl_usd']),
                        'quantity': float(row['quantity']),
                        'entry_time': row['entry_time'],
                        'last_update': row['last_update'],
                        'take_profit_price': float(row['take_profit_price']),
                        'stop_loss_price': float(row['stop_loss_price']),
                        'scale_level_detail': row['scale_level_detail']
                    }
                    positions.append(position)
        except Exception as e:
            print(f"Error reading positions CSV: {e}")

        return positions

    def load_status(self):
        """Load status from text file."""
        status = {
            'bot_status': 'UNKNOWN',
            'active_positions': 0,
            'scaled_positions': 0,
            'closed_positions': 0,
            'total_pnl': 0.0,
            'last_updated': 'Never'
        }

        if not os.path.exists(self.status_file):
            return status

        try:
            with open(self.status_file, 'r') as f:
                for line in f:
                    if ':' in line:
                        key, value = line.split(':', 1)
                        key = key.strip()
                        value = value.strip()

                        if key == 'Bot Status':
                            status['bot_status'] = value
                        elif key == 'Active Positions':
                            status['active_positions'] = int(value)
                        elif key == 'Scaled Positions':
                            status['scaled_positions'] = int(value)
                        elif key == 'Closed Positions':
                            status['closed_positions'] = int(value)
                        elif key == 'Total P&L':
                            status['total_pnl'] = float(value.replace('$', ''))
                        elif key == 'Last Updated':
                            status['last_updated'] = value
        except Exception as e:
            print(f"Error reading status file: {e}")

        return status

    def display_status(self):
        """Display current bot status and positions."""
        print("🤖 MEMECOIN BOT POSITION VIEWER")
        print("="*60)

        # Load data
        positions = self.load_positions()
        status = self.load_status()

        if not positions and status['bot_status'] == 'UNKNOWN':
            print("❌ No bot data found. Is the bot running?")
            print("   Run the bot first: python3 main.py --max-positions 3 --position-size 1000")
            return

        # Display status summary
        print("📊 BOT STATUS:")
        print(f"   Status: {status['bot_status']}")
        print(f"   Active Positions: {status['active_positions']}")
        print(f"   Scaled Positions: {status['scaled_positions']}")
        print(f"   Closed Positions: {status['closed_positions']}")
        print(".2f")
        print(f"   Last Updated: {status['last_updated']}")

        # Display positions
        if positions:
            print("\n📋 CURRENT POSITIONS:")
            print("-" * 60)

            for position in positions:
                # Status emoji
                status_emoji = {
                    'ACTIVE': '🟢',
                    'SL_HIT': '🛑'
                }.get(position['status'], '❓')

                print(f"{status_emoji} {position['coin_name']}")
                print(f"   Status: {position['status']}")
                print(f"   Scale Level: {position['scale_level']} ({position['scale_level_detail']})")
                print(".8f")
                print(".8f")
                print(".2f")
                print(".2f")

                # Calculate duration
                try:
                    entry_time = datetime.fromisoformat(position['entry_time'])
                    duration_minutes = (datetime.now() - entry_time).total_seconds() / 60
                    print(".1f")
                except:
                    print("   Duration: Unknown")

                print()

        if status['active_positions'] > 0:
            print("✅ Bot is ACTIVE and positions are being monitored!")
        else:
            print("🏁 All positions closed - session completed.")


def main():
    """Main function."""
    viewer = PositionViewer()
    viewer.display_status()


if __name__ == "__main__":
    main()
