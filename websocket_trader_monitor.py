#!/usr/bin/env python3
"""Real-time trader monitoring using Solana WebSocket API."""
import asyncio
import json
import websockets
import base64
import struct
from datetime import datetime
import sys
from typing import Dict, List, Optional


class SolanaWebSocketMonitor:
    """Monitor Solana wallet activity using raw WebSocket API."""

    def __init__(self, wallet_address: str):
        self.wallet_address = wallet_address
        self.websocket_url = "wss://api.mainnet-beta.solana.com"
        self.ws = None
        self.trade_count = 0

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

    def create_account_subscription(self, wallet_address: str) -> Dict:
        """Create subscription message for account changes."""
        return {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "accountSubscribe",
            "params": [
                wallet_address,
                {
                    "encoding": "base64",
                    "commitment": "confirmed"
                }
            ]
        }

    def create_program_subscription(self, program_id: str) -> Dict:
        """Create subscription for program account changes (for DEX programs)."""
        return {
            "jsonrpc": "2.0",
            "id": 2,
            "method": "programSubscribe",
            "params": [
                program_id,
                {
                    "commitment": "confirmed",
                    "encoding": "base64",
                    "filters": []
                }
            ]
        }

    async def subscribe_to_wallet(self):
        """Subscribe to wallet account changes."""
        subscription_msg = self.create_account_subscription(self.wallet_address)
        await self.ws.send(json.dumps(subscription_msg))
        print(f"📡 Subscribed to wallet: {self.wallet_address[:8]}...")

        # Also subscribe to common DEX programs to catch token swaps
        dex_programs = [
            "675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8",  # Raydium AMM
            "9W959DqEETiGZocYWCQPaJ6sBmUzgfxXfqGeTEdp3aQP",  # Orca Whirlpool
            "JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4",  # Jupiter
        ]

        for i, program_id in enumerate(dex_programs):
            sub_msg = self.create_program_subscription(program_id)
            sub_msg["id"] = 3 + i
            await self.ws.send(json.dumps(sub_msg))
            print(f"📡 Subscribed to DEX: {program_id[:8]}...")

    def decode_account_data(self, base64_data: str) -> Dict:
        """Decode base64 account data."""
        try:
            # Remove base64 padding if present
            data = base64.b64decode(base64_data)

            # Parse Solana account data (simplified)
            # This would need more sophisticated parsing for different account types
            return {
                "raw_data": data.hex(),
                "data_length": len(data)
            }
        except Exception as e:
            return {"error": str(e)}

    def parse_transaction_signature(self, signature: str) -> str:
        """Parse transaction signature."""
        return signature

    async def handle_message(self, message: str):
        """Handle incoming WebSocket message."""
        try:
            data = json.loads(message)

            if "method" in data and data["method"] == "accountNotification":
                # Account balance/token change
                await self.handle_account_notification(data)

            elif "method" in data and data["method"] == "programNotification":
                # Program account change (DEX activity)
                await self.handle_program_notification(data)

            elif "result" in data:
                # Subscription confirmation
                subscription_id = data.get("result")
                print(f"✅ Subscription confirmed: ID {subscription_id}")

        except json.JSONDecodeError:
            print(f"⚠️  Invalid JSON received: {message[:100]}...")

    async def handle_account_notification(self, data: Dict):
        """Handle account balance/token changes."""
        try:
            account_data = data["params"]["result"]["value"]
            account_info = account_data.get("account", {})
            lamports = account_info.get("lamports", 0)
            sol_balance = lamports / 1_000_000_000  # Convert lamports to SOL

            self.trade_count += 1
            timestamp = datetime.now().strftime('%H:%M:%S')

            print(f"\n{'='*60}")
            print(f"🚨 ACCOUNT CHANGE DETECTED! (#{self.trade_count})")
            print(f"{'='*60}")
            print(f"🕐 Time: {timestamp}")
            print(f"💰 SOL Balance: {sol_balance:.4f} SOL")

            # Try to decode account data
            if "data" in account_info and len(account_info["data"]) >= 2:
                base64_data = account_info["data"][0]
                decoded = self.decode_account_data(base64_data)
                print(f"📊 Account Data: {len(decoded.get('raw_data', ''))//2} bytes")

            print(f"{'='*60}")

        except Exception as e:
            print(f"⚠️  Error processing account notification: {e}")

    async def handle_program_notification(self, data: Dict):
        """Handle DEX program activity."""
        try:
            # This would detect when DEX programs create/modify accounts
            # Could indicate new liquidity pools, trades, etc.
            account_info = data["params"]["result"]["value"]["account"]
            print(f"🔄 DEX Activity Detected - Account size: {len(account_info.get('data', [''])[0])//4//2} bytes")

        except Exception as e:
            pass  # DEX notifications are very verbose, only log important ones

    async def monitor(self):
        """Main monitoring loop."""
        print("🎯 SOLANA WEBSOCKET TRADER MONITOR")
        print("=" * 80)
        print(f"👤 Following: {self.wallet_address}")
        print(f"🔌 WebSocket: {self.websocket_url}")
        print("📡 Subscribed to: Wallet + DEX programs")
        print("⚡ Real-time updates (no polling!)")
        print("=" * 80)

        # Connect and subscribe
        if not await self.connect():
            return

        await self.subscribe_to_wallet()

        print("\n🎯 Monitoring started! Waiting for real-time updates...")
        print("💡 Press Ctrl+C to stop\n")

        try:
            async for message in self.ws:
                await self.handle_message(message)

        except KeyboardInterrupt:
            print(f"\n\n🛑 Monitoring stopped by user")
            print(f"📊 Total events detected: {self.trade_count}")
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

    print(f"🎯 Starting WebSocket trader monitor for: {wallet}")

    monitor = SolanaWebSocketMonitor(wallet)
    await monitor.monitor()


if __name__ == "__main__":
    asyncio.run(main())
