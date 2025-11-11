#!/usr/bin/env python3
"""Live trader monitoring - follow trades in real-time."""
import time
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from datetime import datetime
import sys


class LiveTraderMonitor:
    """Monitor a trader's activity in real-time."""

    def __init__(self, wallet_address: str, headless: bool = False):
        self.wallet_address = wallet_address
        self.headless = headless
        self.driver = None
        self.wait = None
        self.last_transaction_hash = None
        self.trades_found = 0

    def setup_driver(self):
        """Set up the browser."""
        options = uc.ChromeOptions()

        if self.headless:
            options.add_argument('--headless=new')

        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--start-maximized')
        options.add_argument('--window-size=1920,1080')

        self.driver = uc.Chrome(options=options, version_main=None)
        self.wait = WebDriverWait(self.driver, 30)

        print("✓ Browser initialized for live monitoring")

    def parse_transaction_row(self, row):
        """Parse a single transaction row."""
        try:
            cells = row.find_elements(By.TAG_NAME, "td")
            if len(cells) >= 7:
                tx_hash = cells[1].text.strip()
                age = cells[2].text.strip()
                action_amount = cells[3].text.strip()
                token_address = cells[4].text.strip()
                sol_amount = cells[5].text.strip()
                token_info = cells[6].text.strip()

                # Parse action and amount
                action_parts = action_amount.split('\n')
                action = action_parts[0] if action_parts else 'transfer'
                token_amount = action_parts[1] if len(action_parts) > 1 else ''

                return {
                    'tx_hash': tx_hash,
                    'age': age,
                    'action': action,
                    'token_amount': token_amount,
                    'sol_amount': sol_amount,
                    'token_address': token_address,
                    'token_info': token_info,
                    'timestamp': datetime.now()
                }
        except Exception as e:
            return None

    def check_for_new_trades(self):
        """Check for new trades since last check."""
        try:
            # Find all transaction rows
            tx_rows = self.driver.find_elements(By.CSS_SELECTOR, "tbody tr")

            if not tx_rows:
                return []

            # Get the most recent transaction
            latest_row = tx_rows[0]  # First row is most recent
            latest_tx = self.parse_transaction_row(latest_row)

            if not latest_tx or not latest_tx['tx_hash']:
                return []

            # Check if this is a new transaction
            if latest_tx['tx_hash'] != self.last_transaction_hash:
                self.last_transaction_hash = latest_tx['tx_hash']
                self.trades_found += 1
                return [latest_tx]

            return []

        except Exception as e:
            print(f"⚠️  Error checking for new trades: {e}")
            return []

    def display_trade(self, trade):
        """Display a trade in a nice format."""
        timestamp = trade['timestamp'].strftime('%H:%M:%S')

        # Determine if it's a buy or sell
        action = trade['action'].lower()
        if any(word in action for word in ['buy', 'purchase', 'acquire', 'receive', 'mint']):
            trade_type = "🟢 BUY"
        elif any(word in action for word in ['sell', 'transfer out', 'send', 'burn']):
            trade_type = "🔴 SELL"
        else:
            # Check amounts for buy/sell indication
            token_amount = trade['token_amount']
            if token_amount and token_amount.startswith('+'):
                trade_type = "🟢 BUY"
            elif token_amount and token_amount.startswith('-'):
                trade_type = "🔴 SELL"
            else:
                trade_type = "🔵 TRANSFER"

        print(f"\n{'='*60}")
        print(f"🚨 NEW TRADE DETECTED! (#{self.trades_found})")
        print(f"{'='*60}")
        print(f"🕐 Time: {timestamp}")
        print(f"💼 Type: {trade_type}")
        print(f"🔄 Action: {trade['action']}")
        print(f"🪙 Tokens: {trade['token_amount']}")
        print(f"💰 SOL: {trade['sol_amount']}")
        print(f"📍 Token: {trade['token_address']}")
        print(f"ℹ️  Info: {trade['token_info']}")
        print(f"🔗 TX: {trade['tx_hash'][:20]}...")
        print(f"⏰ Age: {trade['age']}")
        print(f"{'='*60}")

    def start_monitoring(self, check_interval: int = 30):
        """Start live monitoring of trader activity."""
        print(f"\n🔍 Starting LIVE trader monitoring...")
        print(f"👤 Wallet: {self.wallet_address}")
        print(f"🔄 Check interval: {check_interval} seconds")
        print(f"{'='*80}")

        # Setup browser and navigate
        self.setup_driver()
        url = f"https://solscan.io/account/{self.wallet_address}"
        print(f"📡 Connecting to: {url}")

        self.driver.get(url)
        time.sleep(8)  # Wait for page to load

        # Get initial transaction to establish baseline
        initial_trades = self.check_for_new_trades()
        if initial_trades:
            latest_tx = initial_trades[0]
            print(f"📊 Baseline established - Latest TX: {latest_tx['tx_hash'][:20]}...")
        else:
            print("⚠️  No transactions found initially")

        print(f"\n🎯 Monitoring started! Waiting for new trades...")
        print(f"Press Ctrl+C to stop\n")

        try:
            while True:
                new_trades = self.check_for_new_trades()

                for trade in new_trades:
                    self.display_trade(trade)

                    # Optional: Could add alerts, notifications, etc.

                # Wait before next check
                time.sleep(check_interval)

        except KeyboardInterrupt:
            print(f"\n\n🛑 Monitoring stopped by user")
            print(f"📊 Total trades detected: {self.trades_found}")
        except Exception as e:
            print(f"\n❌ Monitoring error: {e}")
        finally:
            if self.driver:
                self.driver.quit()
                print("✓ Browser closed")


def main():
    """Main function for live trader monitoring."""
    # Use the trader wallet from your example
    trader_wallet = "6dbezpdTzeY9LKaTnENffgegtEv7ENpDAwU4eT3Uy1M7"

    # Check if user provided custom wallet
    if len(sys.argv) > 1:
        trader_wallet = sys.argv[1]

    # Check interval (default 30 seconds)
    check_interval = 30
    if len(sys.argv) > 2:
        try:
            check_interval = int(sys.argv[2])
        except:
            pass

    print(f"🎯 LIVE TRADER MONITOR")
    print(f"👤 Following: {trader_wallet}")
    print(f"🔄 Update every: {check_interval} seconds")
    print(f"💡 Press Ctrl+C to stop")

    monitor = LiveTraderMonitor(trader_wallet, headless=False)  # Keep browser visible
    monitor.start_monitoring(check_interval)


if __name__ == "__main__":
    main()
