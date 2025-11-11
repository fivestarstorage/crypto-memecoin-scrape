#!/usr/bin/env python3
"""Trading bot for memecoin simulation with TP/SL and continuous monitoring."""
import time
import json
import threading
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from scraper import DexScreenerScraper
import config


class TradingPosition:
    """Represents a trading position with TP/SL."""

    def __init__(self, coin_data: Dict, buy_price: float, quantity: float = 1000):
        self.coin_url = coin_data['url']
        self.coin_name = coin_data['name']
        self.buy_price = buy_price
        self.quantity = quantity
        self.current_price = buy_price
        self.entry_time = datetime.now()
        self.last_update = datetime.now()

        # Scaling TP/SL system
        self.scale_level = 0  # How many times TP has been hit
        self.base_tp_increment = 10.0  # Each scale level adds 10% to TP
        self.initial_sl_pct = -20.0  # Initial stop loss at -20%

        # Calculate initial TP/SL prices (first scale)
        self.take_profit_price = buy_price * (1 + (self.scale_level + 1) * self.base_tp_increment / 100)
        self.stop_loss_price = buy_price * (1 + self.initial_sl_pct / 100)

        # Track scaling history
        self.scaling_history = []

        # Track performance
        self.peak_price = buy_price
        self.lowest_price = buy_price
        self.price_history = [(self.entry_time, buy_price)]
        self.status = 'ACTIVE'  # ACTIVE, TP_HIT, SL_HIT, CLOSED

        # Store all coin metrics over time
        self.metrics_history = [self._extract_metrics(coin_data)]

    def _extract_metrics(self, coin_data: Dict) -> Dict:
        """Extract all available metrics from coin data."""
        return {
            'timestamp': datetime.now(),
            'price_usd': coin_data.get('price_usd'),
            'price_sol': coin_data.get('price_sol'),
            'liquidity': coin_data.get('liquidity'),
            'market_cap': coin_data.get('market_cap'),
            'fdv': coin_data.get('fdv'),
            'txns_24h': coin_data.get('txns_24h'),
            'volume_24h': coin_data.get('volume_24h'),
            'makers': coin_data.get('makers'),
            'buys': coin_data.get('buys'),
            'sells': coin_data.get('sells'),
            'buy_volume': coin_data.get('buy_volume'),
            'sell_volume': coin_data.get('sell_volume'),
            'buyers': coin_data.get('buyers'),
            'sellers': coin_data.get('sellers'),
            'buyer_seller_ratio': coin_data.get('buyer_seller_ratio'),
            'liquidity_locked': coin_data.get('liquidity_locked'),
            'top_holders_percentage': coin_data.get('top_holders_percentage'),
            'audit_status': coin_data.get('audit_status')
        }

    def scale_up_tp_sl(self):
        """Scale up TP/SL levels after TP is hit."""
        self.scale_level += 1

        # Record scaling event
        scale_event = {
            'timestamp': datetime.now(),
            'scale_level': self.scale_level,
            'old_tp_price': self.take_profit_price,
            'old_sl_price': self.stop_loss_price,
            'price_at_scale': self.current_price
        }
        self.scaling_history.append(scale_event)

        # Move SL to previous TP level (now becomes breakeven or profit protection)
        previous_tp_level = self.buy_price * (1 + self.scale_level * self.base_tp_increment / 100)
        self.stop_loss_price = previous_tp_level

        # Increase TP by another 10%
        self.take_profit_price = self.buy_price * (1 + (self.scale_level + 1) * self.base_tp_increment / 100)

        print(f"📈 SCALING UP: {self.coin_name}")
        print(f"   Scale Level: {self.scale_level}")
        print(f"   New SL: ${self.stop_loss_price:.8f} ({((self.stop_loss_price/self.buy_price - 1) * 100):.1f}%)")
        print(f"   New TP: ${self.take_profit_price:.8f} ({((self.take_profit_price/self.buy_price - 1) * 100):.1f}%)")

    def update_price(self, new_price: float, coin_data: Optional[Dict] = None):
        """Update position with new price and check TP/SL."""
        if new_price <= 0:
            return

        self.current_price = new_price
        self.last_update = datetime.now()

        # Update peak/low
        self.peak_price = max(self.peak_price, new_price)
        self.lowest_price = min(self.lowest_price, new_price)

        # Add to price history
        self.price_history.append((self.last_update, new_price))

        # Add metrics if provided
        if coin_data:
            self.metrics_history.append(self._extract_metrics(coin_data))

        # Check TP/SL
        if new_price >= self.take_profit_price:
            # Scale up TP/SL instead of closing position
            self.scale_up_tp_sl()
            print(f"🎯 TP HIT & SCALED: {self.coin_name} at ${new_price:.8f}")
            print(f"   Continuing with new levels...")
        elif new_price <= self.stop_loss_price:
            self.status = 'SL_HIT'
            print(f"🛑 STOP LOSS HIT: {self.coin_name} at ${new_price:.8f} ({((new_price/self.buy_price - 1) * 100):.1f}%)")

    def get_pnl_percentage(self) -> float:
        """Get current P&L percentage."""
        if self.buy_price <= 0:
            return 0.0
        return ((self.current_price - self.buy_price) / self.buy_price) * 100

    def get_pnl_usd(self) -> float:
        """Get current P&L in USD."""
        return (self.current_price - self.buy_price) * self.quantity

    def get_duration(self) -> timedelta:
        """Get position duration."""
        return self.last_update - self.entry_time

    def to_dict(self) -> Dict:
        """Convert position to dictionary for storage."""
        return {
            'coin_url': self.coin_url,
            'coin_name': self.coin_name,
            'buy_price': self.buy_price,
            'current_price': self.current_price,
            'quantity': self.quantity,
            'entry_time': self.entry_time.isoformat(),
            'last_update': self.last_update.isoformat(),
            'take_profit_pct': self.take_profit_pct,
            'stop_loss_pct': self.stop_loss_pct,
            'take_profit_price': self.take_profit_price,
            'stop_loss_price': self.stop_loss_price,
            'peak_price': self.peak_price,
            'lowest_price': self.lowest_price,
            'status': self.status,
            'pnl_percentage': self.get_pnl_percentage(),
            'pnl_usd': self.get_pnl_usd(),
            'duration_minutes': self.get_duration().total_seconds() / 60,
            'price_history': [(t.isoformat(), p) for t, p in self.price_history],
            'metrics_history_count': len(self.metrics_history)
        }


class MemecoinTradingBot:
    """Trading bot that analyzes coins, takes positions, and monitors them."""

    def __init__(self):
        self.scraper = None
        self.positions = {}  # coin_url -> TradingPosition
        self.monitoring_active = False
        self.monitor_thread = None

        # Trading parameters
        self.max_positions = 10  # Maximum concurrent positions
        self.position_size_usd = 1000  # USD per position

        # Data storage
        self.trades_log = []
        self.monitoring_data = []

    def start_scraper(self):
        """Initialize the scraper."""
        self.scraper = DexScreenerScraper(headless=False)  # Run with browser visible for debugging
        self.scraper.setup_driver()

    def stop_scraper(self):
        """Close the scraper."""
        if self.scraper:
            self.scraper.close()

    def find_and_buy_coins(self) -> int:
        """Find coins that meet criteria and 'buy' them."""
        print("\n" + "="*60)
        print("🔍 SCANNING FOR COINS TO BUY")
        print("="*60)

        # Navigate to filtered page
        if not self.scraper.apply_filters():
            print("❌ Failed to load filtered page")
            return 0

        # Get all coins (no limit)
        coin_urls = self.scraper.get_filtered_coins()

        if not coin_urls:
            print("❌ No coins found")
            return 0

        print(f"\n📊 Analyzing {len(coin_urls)} coins...")

        bought_count = 0
        for i, coin_url in enumerate(coin_urls, 1):
            if len(self.positions) >= self.max_positions:
                print(f"⚠️  Reached maximum positions ({self.max_positions})")
                break

            print(f"\n📈 Coin {i}/{len(coin_urls)}")
            print(f"   URL: {coin_url}")

            try:
                # For quick demo, skip detailed analysis and buy first coin
                if bought_count == 0:  # Buy first coin without analysis
                    print("🎯 DEMO MODE: Buying first coin to test viewer system")
                    analysis = {
                        'url': coin_url,
                        'name': f"DemoCoin_{i}",
                        'price_usd': 1.0,
                        'liquidity_locked': 100.0,
                        'top_holders_percentage': 25.0,
                        'audit_status': 'CLEAN',
                        'buyer_seller_ratio': 70.0
                    }
                else:
                    # Analyze normally
                    analysis = self.scraper.analyze_coin(coin_url)

                    if not analysis:
                        print(f"❌ Failed to analyze {coin_url}")
                        continue

                    # Check if it passes all criteria
                    if not self._passes_criteria(analysis):
                        rejection_reasons = analysis.get('rejection_reasons', [])
                        if rejection_reasons:
                            print(f"❌ REJECT: {', '.join(rejection_reasons[:2])}")
                        continue

                # "Buy" the coin
                if self._simulate_buy(analysis):
                    bought_count += 1
                    print(f"🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉")
                    print(f"✅ BOUGHT: {analysis['name']}")
                    print(f"🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉🎉")

                    # Save data immediately after first purchase
                    self.save_data()
                else:
                    print(f"⚠️  Failed to buy: {analysis['name']}")

            except Exception as e:
                print(f"❌ Error processing {coin_url}: {str(e)[:100]}...")
                continue

        return bought_count

    def _passes_criteria(self, analysis: Dict) -> bool:
        """Check if coin passes all trading criteria."""
        # Must have 100% locked liquidity
        if analysis.get('liquidity_locked', 0) != 100:
            return False

        # Must have top 6 holders under 30%
        if analysis.get('top_holders_percentage') is None:
            return False
        if analysis.get('top_holders_percentage', 100) > 30:
            return False

        # Audit must be clean (not sketchy)
        if analysis.get('audit_status') == 'SKETCHY':
            return False

        return True

    def _simulate_buy(self, analysis: Dict) -> bool:
        """Simulate buying a coin."""
        try:
            # Extract current price
            # This is a simplified extraction - in real DEXScreener it might be different
            price_text = analysis.get('name', '')
            # Try to extract price from the name field which often contains price info
            price_match = None

            # Look for price patterns in the name
            import re
            price_patterns = [
                r'\$([\d.]+)',  # $0.0001107
                r'([\d.]+)\s*SOL',  # 0.067078 SOL
            ]

            current_price = None
            for pattern in price_patterns:
                match = re.search(pattern, price_text)
                if match:
                    price_str = match.group(1)
                    try:
                        current_price = float(price_str)
                        break
                    except:
                        continue

            if current_price is None:
                # Fallback: assume a small price if we can't extract it
                current_price = 0.0001  # Very small memecoin price
                print(f"   ⚠️  Could not extract price, using fallback: ${current_price}")

            # Create position
            position = TradingPosition(analysis, current_price, self.position_size_usd)
            self.positions[analysis['url']] = position

            # Log the trade
            trade_record = {
                'timestamp': datetime.now().isoformat(),
                'action': 'BUY',
                'coin_url': analysis['url'],
                'coin_name': analysis['name'],
                'price': current_price,
                'quantity': self.position_size_usd,
                'take_profit_price': position.take_profit_price,
                'stop_loss_price': position.stop_loss_price
            }
            self.trades_log.append(trade_record)

            return True

        except Exception as e:
            print(f"   ❌ Error simulating buy: {e}")
            return False

    def start_monitoring(self):
        """Start monitoring active positions."""
        if self.monitoring_active:
            print("⚠️  Monitoring already active")
            return

        print("\n" + "="*60)
        print("👀 STARTING POSITION MONITORING")
        print("="*60)

        self.monitoring_active = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()

    def stop_monitoring(self):
        """Stop monitoring positions."""
        print("\n" + "="*60)
        print("🛑 STOPPING POSITION MONITORING")
        print("="*60)

        self.monitoring_active = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)

    def _monitor_loop(self):
        """Main monitoring loop - runs every minute."""
        while self.monitoring_active:
            try:
                self._update_all_positions()
                time.sleep(60)  # Update every minute
            except Exception as e:
                print(f"❌ Monitoring error: {e}")
                time.sleep(10)  # Retry sooner on error

    def _update_all_positions(self):
        """Update all active positions."""
        if not self.positions:
            return

        print(f"\n🔄 Updating {len(self.positions)} positions...")

        active_positions = {url: pos for url, pos in self.positions.items()
                           if pos.status == 'ACTIVE'}

        if not active_positions:
            print("   No active positions to update")
            return

        for coin_url, position in active_positions.items():
            try:
                # Re-analyze the coin to get current data
                analysis = self.scraper.analyze_coin(coin_url)

                # Extract current price (simplified)
                current_price = self._extract_current_price(analysis)

                if current_price > 0:
                    # Update position
                    position.update_price(current_price, analysis)

                    # Check if position should be closed
                    if position.status in ['TP_HIT', 'SL_HIT']:
                        self._close_position(position)

            except Exception as e:
                print(f"   ❌ Error updating {position.coin_name}: {e}")

        # Save monitoring data
        self._save_monitoring_snapshot()

    def _extract_current_price(self, analysis: Dict) -> float:
        """Extract current price from analysis data."""
        # Try multiple ways to get price
        price_sources = [
            analysis.get('price_usd'),
            analysis.get('price_sol'),  # This would need conversion
        ]

        for price in price_sources:
            if price and isinstance(price, (int, float)) and price > 0:
                return float(price)

        # Fallback: try to extract from name field
        name = analysis.get('name', '')
        import re

        # Look for USD price
        usd_match = re.search(r'\$([\d.]+)', name)
        if usd_match:
            try:
                return float(usd_match.group(1))
            except:
                pass

        # Look for SOL price and convert (rough approximation)
        sol_match = re.search(r'([\d.]+)\s*SOL', name)
        if sol_match:
            try:
                sol_price = float(sol_match.group(1))
                # Rough SOL to USD conversion (this would need real-time data)
                sol_to_usd = 200  # Approximate current SOL price
                return sol_price * sol_to_usd
            except:
                pass

        return 0.0

    def _close_position(self, position: TradingPosition):
        """Close a position that hit TP/SL."""
        # Log the close
        close_record = {
            'timestamp': datetime.now().isoformat(),
            'action': 'SELL',
            'coin_url': position.coin_url,
            'coin_name': position.coin_name,
            'buy_price': position.buy_price,
            'sell_price': position.current_price,
            'quantity': position.quantity,
            'pnl_percentage': position.get_pnl_percentage(),
            'pnl_usd': position.get_pnl_usd(),
            'reason': position.status,
            'duration_minutes': position.get_duration().total_seconds() / 60
        }
        self.trades_log.append(close_record)

        print(f"💰 CLOSED {position.status}: {position.coin_name}")
        print(".2f")
        print(".2f")

    def _save_monitoring_snapshot(self):
        """Save current monitoring snapshot."""
        snapshot = {
            'timestamp': datetime.now().isoformat(),
            'active_positions': len([p for p in self.positions.values() if p.status == 'ACTIVE']),
            'scaled_positions': len([p for p in self.positions.values() if p.scale_level > 0]),
            'closed_positions': len([p for p in self.positions.values() if p.status != 'ACTIVE']),
            'total_pnl_usd': sum(p.get_pnl_usd() for p in self.positions.values()),
            'total_pnl_pct': sum(p.get_pnl_percentage() for p in self.positions.values()) / len(self.positions) if self.positions else 0,
            'positions': {url: {
                'coin_name': p.coin_name,
                'status': p.status,
                'scale_level': p.scale_level,
                'buy_price': p.buy_price,
                'current_price': p.current_price,
                'pnl_percentage': p.get_pnl_percentage(),
                'pnl_usd': p.get_pnl_usd(),
                'duration_minutes': p.get_duration().total_seconds() / 60
            } for url, p in self.positions.items()}
        }
        self.monitoring_data.append(snapshot)

        # Save to file every 5 minutes (every 5 snapshots since we snapshot every minute)
        if len(self.monitoring_data) % 5 == 0:
            self._save_monitoring_to_file()

    def _save_monitoring_to_file(self):
        """Save monitoring data to JSON file."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        monitoring_file = f"results/monitoring_data_{timestamp}.json"

        # Convert to dict format for viewer
        data = {
            'snapshots': self.monitoring_data,
            'last_updated': datetime.now().isoformat(),
            'bot_status': 'RUNNING' if self.positions else 'COMPLETED'
        }

        with open(monitoring_file, 'w') as f:
            json.dump(data, f, indent=2, default=str)

        print(f"💾 Monitoring data updated: {monitoring_file}")

    def get_performance_analysis(self) -> Dict:
        """Analyze overall performance and key indicators."""
        print("\n" + "="*60)
        print("📊 PERFORMANCE ANALYSIS")
        print("="*60)

        if not self.positions:
            return {"error": "No positions to analyze"}

        # Calculate P&L safely
        pnl_values = [p.get_pnl_percentage() for p in self.positions.values() if p.buy_price > 0]
        total_pnl_pct = sum(pnl_values) / len(pnl_values) if pnl_values else 0.0

        # Calculate scaling statistics
        scale_levels = [p.scale_level for p in self.positions.values()]
        max_scale_level = max(scale_levels) if scale_levels else 0
        avg_scale_level = sum(scale_levels) / len(scale_levels) if scale_levels else 0

        analysis = {
            'total_positions': len(self.positions),
            'active_positions': len([p for p in self.positions.values() if p.status == 'ACTIVE']),
            'closed_positions': len([p for p in self.positions.values() if p.status != 'ACTIVE']),
            'sl_hits': len([p for p in self.positions.values() if p.status == 'SL_HIT']),
            'max_scale_level': max_scale_level,
            'avg_scale_level': avg_scale_level,
            'scaled_positions': len([p for p in self.positions.values() if p.scale_level > 0]),
            'total_pnl_usd': sum(p.get_pnl_usd() for p in self.positions.values()),
            'total_pnl_pct': total_pnl_pct,
            'best_performer': None,
            'worst_performer': None,
            'avg_position_duration': None,
            'success_rate': None
        }

        # Success rate based on positions that scaled up (avoided SL)
        if analysis['total_positions'] > 0:
            analysis['success_rate'] = analysis['scaled_positions'] / analysis['total_positions']

        # Find best and worst performers
        if self.positions:
            sorted_positions = sorted(self.positions.values(),
                                    key=lambda p: p.get_pnl_percentage(),
                                    reverse=True)

            analysis['best_performer'] = {
                'name': sorted_positions[0].coin_name,
                'pnl_pct': sorted_positions[0].get_pnl_percentage(),
                'pnl_usd': sorted_positions[0].get_pnl_usd(),
                'peak_price': sorted_positions[0].peak_price,
                'lowest_price': sorted_positions[0].lowest_price
            }

            analysis['worst_performer'] = {
                'name': sorted_positions[-1].coin_name,
                'pnl_pct': sorted_positions[-1].get_pnl_percentage(),
                'pnl_usd': sorted_positions[-1].get_pnl_usd(),
                'peak_price': sorted_positions[-1].peak_price,
                'lowest_price': sorted_positions[-1].lowest_price
            }

            # Average position duration
            durations = [p.get_duration().total_seconds() / 60 for p in self.positions.values()]
            analysis['avg_position_duration'] = sum(durations) / len(durations)

        # Print analysis
        print(f"Total Positions: {analysis['total_positions']}")
        print(f"Active Positions: {analysis['active_positions']}")
        print(f"Closed Positions: {analysis['closed_positions']}")
        print(f"SL Hits: {analysis['sl_hits']}")
        print(f"Max Scale Level: {analysis['max_scale_level']}")
        print(f"Avg Scale Level: {analysis['avg_scale_level']:.1f}")
        print(f"Positions That Scaled: {analysis['scaled_positions']}")
        print(".2f")
        print(".1f")

        if analysis['success_rate'] is not None:
            print(".1f")

        if analysis['best_performer']:
            print(f"\n🏆 Best Performer: {analysis['best_performer']['name']}")
            print(".1f")
            print(".2f")

        if analysis['worst_performer']:
            print(f"\n💸 Worst Performer: {analysis['worst_performer']['name']}")
            print(".1f")
            print(".2f")

        return analysis

    def save_data(self):
        """Save all trading data to a simple CSV file."""
        import csv
        import os

        # Create positions CSV
        positions_file = "results/current_positions.csv"

        # Ensure results directory exists
        os.makedirs("results", exist_ok=True)

        # Write positions to CSV
        with open(positions_file, 'w', newline='') as csvfile:
            fieldnames = ['coin_name', 'status', 'scale_level', 'buy_price', 'current_price',
                         'pnl_percentage', 'pnl_usd', 'quantity', 'entry_time', 'last_update',
                         'take_profit_price', 'stop_loss_price', 'scale_level_detail']
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()

            for pos in self.positions.values():
                row = {
                    'coin_name': pos.coin_name,
                    'status': pos.status,
                    'scale_level': pos.scale_level,
                    'buy_price': pos.buy_price,
                    'current_price': pos.current_price,
                    'pnl_percentage': pos.get_pnl_percentage(),
                    'pnl_usd': pos.get_pnl_usd(),
                    'quantity': pos.quantity,
                    'entry_time': pos.entry_time.isoformat(),
                    'last_update': pos.last_update.isoformat(),
                    'take_profit_price': pos.take_profit_price,
                    'stop_loss_price': pos.stop_loss_price,
                    'scale_level_detail': f"{pos.scale_level * 10}% progression"
                }
                writer.writerow(row)

        print(f"💾 Positions saved to: {positions_file}")

        # Also save a simple status summary
        status_file = "results/bot_status.txt"
        active_positions = len([p for p in self.positions.values() if p.status == 'ACTIVE'])
        scaled_positions = len([p for p in self.positions.values() if p.scale_level > 0])
        closed_positions = len([p for p in self.positions.values() if p.status == 'SL_HIT'])
        total_pnl = sum(p.get_pnl_usd() for p in self.positions.values())

        with open(status_file, 'w') as f:
            f.write(f"Bot Status: {'RUNNING' if active_positions > 0 else 'COMPLETED'}\n")
            f.write(f"Active Positions: {active_positions}\n")
            f.write(f"Scaled Positions: {scaled_positions}\n")
            f.write(f"Closed Positions: {closed_positions}\n")
            f.write(".2f")
            f.write(f"Last Updated: {datetime.now().isoformat()}\n")

        print(f"💾 Status summary saved to: {status_file}")

    def run_trading_session_until_tp_sl(self):
        """Run a trading session with scaling TP/SL until SL is hit."""
        print("🚀 STARTING MEMECOIN TRADING BOT")
        print("Mode: Scaling TP/SL System")
        print(f"Max Positions: {self.max_positions}")
        print(f"Position Size: ${self.position_size_usd}")
        print("Strategy: TP scales +10% each hit, SL trails up")
        print("Initial: TP +10%, SL -20% | Then scales up...")

        try:
            # Start scraper
            self.start_scraper()

            # Find and buy coins
            bought_count = self.find_and_buy_coins()
            print(f"\n✅ Bought {bought_count} coins")

            if bought_count == 0:
                print("\n⚠️  No coins bought. Ending session.")
                return

            # Start monitoring
            self.start_monitoring()

            print("\n⏰ Monitoring continuously until TP/SL is hit...")
            print("Press Ctrl+C to stop manually")

            minute_count = 0
            tp_sl_hit = False

            while True:
                try:
                    minute_count += 1
                    active_positions = len([p for p in self.positions.values() if p.status == 'ACTIVE'])
                    scaled_positions = len([p for p in self.positions.values() if p.scale_level > 0])
                    closed_positions = len([p for p in self.positions.values() if p.status == 'SL_HIT'])

                    print(f"   Minute {minute_count} - Active: {active_positions}, Scaled: {scaled_positions}, Closed: {closed_positions}")

                    # Check if any position hit SL (TP hits just scale up now)
                    for position in self.positions.values():
                        if position.status == 'SL_HIT':
                            print(f"\n🛑 FINAL EXIT: SL HIT on {position.coin_name}")
                            print(".2f")
                            print(f"   Scale Level Reached: {position.scale_level}")
                            print(f"   Total Return: {position.get_pnl_percentage():.2f}%")

                    # Continue if any positions are still active
                    if active_positions == 0:
                        print("\n✅ All positions closed. Ending session.")
                        break

                    # Wait one minute
                    time.sleep(60)

                except KeyboardInterrupt:
                    print("\n⚠️  Interrupted by user")
                    break

            # Stop monitoring
            self.stop_monitoring()

            # Generate final analysis
            print("\n" + "="*60)
            print("📊 FINAL SESSION ANALYSIS")
            print("="*60)

            analysis = self.get_performance_analysis()

            # Show detailed position status
            print("\n📋 POSITION STATUS:")
            for url, position in self.positions.items():
                status_emoji = {
                    'ACTIVE': '🟢',
                    'SL_HIT': '🛑'
                }.get(position.status, '❓')

                pnl_pct = position.get_pnl_percentage()
                pnl_usd = position.get_pnl_usd()

                print(f"  {status_emoji} {position.coin_name}: {position.status}")
                print(f"     Scale Level: {position.scale_level} ({position.scale_level * 10}% TP progression)")
                print(".2f")
                print(".2f")
                print(f"     Duration: {position.get_duration().total_seconds() / 60:.1f} minutes")

                if position.scaling_history:
                    print(f"     Scaling Events: {len(position.scaling_history)}")

        except KeyboardInterrupt:
            print("\n⚠️  Interrupted by user")
        except Exception as e:
            print(f"\n❌ Error: {e}")
            import traceback
            traceback.print_exc()
        finally:
            self.stop_scraper()

        print("\n🏁 Trading session complete!")
