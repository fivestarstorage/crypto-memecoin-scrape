#!/usr/bin/env python3
"""Focused WebSocket monitor that only alerts on specific wallet activity."""
import asyncio
import json
import websockets
import base64
from datetime import datetime
import sys
from typing import Dict


class FocusedWalletMonitor:
    """Monitor only specific wallet activity using Solana WebSocket."""

    def __init__(self, wallet_address: str):
        self.wallet_address = wallet_address
        self.websocket_url = "wss://api.mainnet-beta.solana.com"
        self.ws = None
        self.activity_count = 0
        self.last_sol_balance = None

    async def connect(self):
        """Connect to Solana WebSocket."""
        print(f"🔌 Connecting to Solana WebSocket...")
        try:
            self.ws = await websockets.connect(self.websocket_url)
            print("✅ Connected to Solana WebSocket")
            return True
        except Exception as e:
            print(f"❌ Failed to connect: {e}")
            return False

    async def subscribe_to_wallet(self):
        """Subscribe to specific wallet account changes."""
        subscription_msg = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "accountSubscribe",
            "params": [
                self.wallet_address,
                {
                    "encoding": "base64",
                    "commitment": "confirmed"
                }
            ]
        }

        await self.ws.send(json.dumps(subscription_msg))
        print(f"🎯 Subscribed to wallet: {self.wallet_address[:12]}...")

        # Also subscribe to logs for this wallet (catches all transactions)
        logs_subscription = {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "logsSubscribe",
            "params": [
                {"mentions": [self.wallet_address]},
                {"commitment": "confirmed"}
            ]
        }

        await self.ws.send(json.dumps(logs_subscription))
        print(f"📝 Subscribed to transaction logs for wallet")

    async def handle_message(self, message: str):
        """Handle incoming WebSocket messages."""
        try:
            data = json.loads(message)

            if "method" in data:
                method = data["method"]

                if method == "accountNotification":
                    await self.handle_account_change(data)
                elif method == "logsNotification":
                    await self.handle_transaction_log(data)

            elif "result" in data:
                # Subscription confirmation
                subscription_id = data.get("result")
                print(f"✅ Subscription confirmed: ID {subscription_id}")

        except json.JSONDecodeError:
            pass  # Skip invalid JSON

    async def handle_account_change(self, data: Dict):
        """Handle wallet account balance changes."""
        try:
            account_data = data["params"]["result"]["value"]
            account_info = account_data.get("account", {})
            lamports = account_info.get("lamports", 0)
            sol_balance = lamports / 1_000_000_000

            # Only alert if balance changed significantly
            if self.last_sol_balance is None:
                self.last_sol_balance = sol_balance
                print(f"📊 Initial SOL balance: {sol_balance:.4f} SOL")
                return

            balance_change = sol_balance - self.last_sol_balance
            if abs(balance_change) > 0.0001:  # Only show meaningful changes
                self.activity_count += 1
                timestamp = datetime.now().strftime('%H:%M:%S')

                change_type = "📈 INCREASE" if balance_change > 0 else "📉 DECREASE"

                print(f"\n{'='*60}")
                print(f"🚨 WALLET BALANCE CHANGE! (#{self.activity_count})")
                print(f"{'='*60}")
                print(f"🕐 Time: {timestamp}")
                print(f"💼 Type: {change_type}")
                print(f"💰 SOL Balance: {sol_balance:.4f} SOL")
                print(f"📊 Change: {balance_change:+.4f} SOL")
                print(f"{'='*60}")

                self.last_sol_balance = sol_balance

        except Exception as e:
            print(f"⚠️  Error processing account change: {e}")

    async def handle_transaction_log(self, data: Dict):
        """Handle transaction logs for the wallet."""
        try:
            log_info = data["params"]["result"]["value"]
            signature = log_info.get("signature", "")

            # Only show if there are actual logs (not empty)
            logs = log_info.get("logs", [])
            if logs:
                trade_details = self._parse_trade_details(logs)
                has_trading_activity = self._has_trading_activity(logs)

                if trade_details:
                    self.activity_count += 1
                    timestamp = datetime.now().strftime('%H:%M:%S')

                    print(f"\n{'='*60}")
                    print(f"🚨 TRADE DETAILS! (#{self.activity_count})")
                    print(f"{'='*60}")
                    print(f"🕐 Time: {timestamp}")
                    print(f"🔗 TX: {signature[:16]}...")
                    print(f"🏦 DEX: {trade_details['dex']}")
                    print(f"💼 Type: {trade_details['trade_type']}")

                    # Show what we know about the trade
                    if trade_details['amount'] != 'Unknown':
                        print(f"📊 Amount: {trade_details['amount']}")
                    if trade_details['sol_amount'] != 'Unknown':
                        print(f"💰 SOL Paid: {trade_details['sol_amount']}")
                    if trade_details['price']:
                        print(f"💵 Price: {trade_details['price']}")

                    print(f"📝 Program: {trade_details['program']}")

                    # Provide context about what this trade likely is
                    if trade_details['dex'] == 'DEX (Unknown)' and trade_details['trade_type'] == 'BUY':
                        print(f"🎯 This is a token purchase on an unknown DEX platform")
                    elif trade_details['trade_type'] == 'BUY':
                        print(f"🎯 This is a token purchase on {trade_details['dex']}")

                    # Show debug logs if we have incomplete data
                    if (trade_details['dex'] == 'Unknown' or
                        trade_details['amount'] == 'Unknown' or
                        trade_details['sol_amount'] == 'Unknown'):
                        print(f"🔍 DEBUG - Raw logs (parsing incomplete):")
                        for i, log in enumerate(logs[:8]):  # Show more logs for debugging
                            print(f"  [{i}] {log}")
                        print(f"🔍 END DEBUG")

                    print(f"{'='*60}")

                # Debug: Show first few log lines for any trading activity
                elif has_trading_activity:
                    print(f"\n🔍 DEBUG - Raw logs for TX: {signature[:16]}...")
                    for i, log in enumerate(logs[:8]):
                        print(f"  [{i}] {log}")
                    print(f"🔍 END DEBUG\n")

        except Exception as e:
            # Fallback to basic detection if detailed parsing fails
            self._fallback_trade_detection(data)

    def _parse_trade_details(self, logs: list) -> dict:
        """Parse detailed trade information from transaction logs."""
        trade_info = {
            'dex': 'Unknown',
            'trade_type': 'Unknown',
            'token_symbol': 'Unknown',
            'amount': 'Unknown',
            'sol_amount': 'Unknown',
            'price': None,
            'program': 'Unknown'
        }

        try:
            # Identify DEX from program invocations
            for log in logs:
                log_lower = log.lower()

                # Detect DEX from program invocations
                if '675kpx9mhtj' in log_lower:
                    trade_info['dex'] = 'Raydium'
                    trade_info['program'] = '675kPX9M...'
                elif 'jup6lkbz' in log_lower:
                    trade_info['dex'] = 'Jupiter'
                    trade_info['program'] = 'JUP6LkbZ...'
                elif '9w959dq' in log_lower:
                    trade_info['dex'] = 'Orca'
                    trade_info['program'] = '9W959DqE...'
                elif 'pump' in log_lower:
                    trade_info['dex'] = 'Pump.fun'
                    trade_info['program'] = 'Pump.fun'
                elif 'pammbay6oceh9fjkbrhg' in log_lower:  # pAMMBay6oceH9fJKBRHGP5D4bD4sWpmSwMn52FMfXEA
                    trade_info['dex'] = 'DEX (Unknown)'
                    trade_info['program'] = 'pAMMBay6...'
                elif 'pfeeuxb6jkey1hxd7cs' in log_lower:  # Fee program
                    pass  # This is just fee calculation, not the main DEX

                # Detect trade type and amounts
                if 'instruction: swap' in log_lower:
                    trade_info['trade_type'] = 'SWAP'
                elif 'instruction: buy' in log_lower:
                    trade_info['trade_type'] = 'BUY'
                elif 'instruction: sell' in log_lower:
                    trade_info['trade_type'] = 'SELL'

                # Try to extract amounts (this is approximate parsing)
                # Look for patterns like "Transfer: X tokens" or similar
                import re

                # Extract token amounts
                token_match = re.search(r'transfer[:\s]+([\d.]+)', log_lower)
                if token_match:
                    trade_info['amount'] = token_match.group(1) + ' tokens'

                # Extract SOL amounts (look for lamports)
                sol_match = re.search(r'([\d,]+)\s*lamports', log)
                if sol_match:
                    lamports = int(sol_match.group(1).replace(',', ''))
                    sol_amount = lamports / 1_000_000_000
                    trade_info['sol_amount'] = f"{sol_amount:.4f} SOL"

                # Calculate approximate price if both amounts are available
                if trade_info['amount'] != 'Unknown' and trade_info['sol_amount'] != 'Unknown':
                    try:
                        token_num = float(trade_info['amount'].split()[0])
                        sol_num = float(trade_info['sol_amount'].split()[0])
                        if token_num > 0:
                            price_per_token = sol_num / token_num
                            trade_info['price'] = f"~{price_per_token:.6f} SOL/token"
                    except:
                        pass

        except Exception as e:
            pass

        # Return trade info only if we found at least some meaningful details
        has_meaningful_data = (
            trade_info['dex'] != 'Unknown' or
            trade_info['trade_type'] != 'Unknown' or
            trade_info['amount'] != 'Unknown' or
            trade_info['sol_amount'] != 'Unknown'
        )

        if has_meaningful_data:
            return trade_info

        return None

    def _has_trading_activity(self, logs: list) -> bool:
        """Check if logs contain trading activity indicators."""
        trading_indicators = [
            "Instruction: Transfer",
            "Instruction: Swap",
            "Instruction: Buy",
            "Instruction: Sell",
            "raydium",
            "jupiter",
            "orca",
            "pump"
        ]

        return any(
            any(indicator.lower() in log.lower() for indicator in trading_indicators)
            for log in logs
        )

    async def _fallback_trade_detection(self, data: Dict):
        """Fallback method for basic trade detection when detailed parsing fails."""
        try:
            log_info = data["params"]["result"]["value"]
            signature = log_info.get("signature", "")
            logs = log_info.get("logs", [])

            # Basic trading indicators
            trading_indicators = [
                "Instruction: Transfer",
                "Instruction: Swap",
                "Instruction: Buy",
                "Instruction: Sell",
                "raydium",
                "jupiter",
                "orca"
            ]

            has_trading_activity = any(
                any(indicator.lower() in log.lower() for indicator in trading_indicators)
                for log in logs
            )

            if has_trading_activity:
                self.activity_count += 1
                timestamp = datetime.now().strftime('%H:%M:%S')

                print(f"\n{'='*60}")
                print(f"🚨 TRADING ACTIVITY DETECTED! (#{self.activity_count})")
                print(f"{'='*60}")
                print(f"🕐 Time: {timestamp}")
                print(f"🔗 Signature: {signature[:20]}...")
                print(f"📝 Logs: {len(logs)} entries")
                print(f"⚠️  Detailed parsing unavailable")
                print(f"{'='*60}")

        except Exception as e:
            pass

    async def monitor(self):
        """Main monitoring loop."""
        print("🎯 FOCUSED WALLET WEBSOCKET MONITOR")
        print("=" * 80)
        print(f"👤 Following: {self.wallet_address}")
        print(f"🔌 WebSocket: {self.websocket_url}")
        print("📡 Subscribed to: Wallet account + Transaction logs")
        print("⚡ Real-time updates (no polling!)")
        print("=" * 80)

        # Connect and subscribe
        if not await self.connect():
            return

        await self.subscribe_to_wallet()

        print("\n🎯 Monitoring started! Waiting for wallet activity...")
        print("💡 Press Ctrl+C to stop\n")

        try:
            async for message in self.ws:
                await self.handle_message(message)

        except KeyboardInterrupt:
            print(f"\n\n🛑 Monitoring stopped by user")
            print(f"📊 Total wallet activities detected: {self.activity_count}")
        except Exception as e:
            print(f"\n❌ Monitoring error: {e}")
        finally:
            if self.ws:
                await self.ws.close()
                print("✓ WebSocket closed")


async def main():
    """Main function."""
    # Use the trader wallet or accept custom wallet
    wallet = "6dbezpdTzeY9LKaTnENffgegtEv7ENpDAwU4eT3Uy1M7"

    if len(sys.argv) > 1:
        wallet = sys.argv[1]

    print(f"🎯 Starting focused wallet monitor for: {wallet}")

    monitor = FocusedWalletMonitor(wallet)
    await monitor.monitor()


if __name__ == "__main__":
    asyncio.run(main())
