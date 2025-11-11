#!/usr/bin/env python3
"""Analyze individual trader accounts on Solscan for memecoin trading insights."""
import time
import json
import requests
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import pandas as pd
import re


class TraderAnalyzer:
    """Analyze individual trader accounts for trading patterns and insights."""

    def __init__(self, headless: bool = True):
        self.headless = headless
        self.driver = None
        self.wait = None
        self.session = requests.Session()

    def setup_driver(self):
        """Set up the undetected Chrome WebDriver."""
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

        print("✓ Browser initialized for trader analysis")

    def close_driver(self):
        """Close the browser."""
        if self.driver:
            self.driver.quit()
            print("✓ Browser closed")

    def get_account_transactions(self, wallet_address: str, limit: int = 50) -> List[Dict]:
        """Get recent transactions for a wallet address using web scraping."""
        if not self.driver:
            self.setup_driver()

        url = f"https://solscan.io/account/{wallet_address}"
        print(f"📡 Loading Solscan page for {wallet_address[:8]}...")

        try:
            self.driver.get(url)
            time.sleep(5)  # Wait for page to load

            # Wait for transactions table to load
            try:
                # Look for transaction rows using the correct selector
                tx_rows = self.wait.until(
                    EC.presence_of_all_elements_located((By.CSS_SELECTOR, "tbody tr"))
                )

                transactions = []
                for row in tx_rows[:limit]:  # Limit to specified number
                    try:
                        cells = row.find_elements(By.TAG_NAME, "td")
                        if len(cells) >= 7:  # We need at least 7 cells based on the structure
                            # Cell 0: empty/button
                            tx_hash = cells[1].text.strip()  # Cell 1: transaction hash
                            age = cells[2].text.strip()      # Cell 2: age
                            action_amount = cells[3].text.strip()  # Cell 3: action\namount
                            token_address = cells[4].text.strip()  # Cell 4: token address
                            sol_amount = cells[5].text.strip()     # Cell 5: SOL amount
                            token_info = cells[6].text.strip()     # Cell 6: token symbol\namount

                            # Parse action and amount from cell 3
                            action_parts = action_amount.split('\n')
                            action = action_parts[0] if action_parts else 'transfer'
                            token_amount = action_parts[1] if len(action_parts) > 1 else ''

                            transaction = {
                                'txHash': tx_hash,
                                'age': age,
                                'action': action,
                                'token_amount': token_amount,
                                'sol_amount': sol_amount,
                                'token_address': token_address,
                                'token_info': token_info,
                                'timestamp': self._parse_age_to_timestamp(age)
                            }
                            transactions.append(transaction)
                    except Exception as e:
                        continue

                print(f"✓ Found {len(transactions)} transactions")
                # Debug: print first transaction
                if transactions:
                    print(f"  Sample: {transactions[0]['action']} | {transactions[0]['token_amount']} tokens | {transactions[0]['sol_amount']} SOL")
                return transactions

            except TimeoutException:
                print("⚠️  No transactions table found")
                return []

        except Exception as e:
            print(f"❌ Error loading Solscan page: {e}")
            return []

    def get_account_tokens(self, wallet_address: str) -> Dict:
        """Get token balances for a wallet using web scraping."""
        if not self.driver:
            self.setup_driver()

        url = f"https://solscan.io/account/{wallet_address}#portfolio"
        print(f"📡 Loading portfolio for {wallet_address[:8]}...")

        try:
            self.driver.get(url)
            time.sleep(5)

            # Try to find token holdings
            try:
                # Look for portfolio table
                portfolio_rows = self.driver.find_elements(By.CSS_SELECTOR, "tr.ant-table-row")

                tokens = []
                for row in portfolio_rows:
                    try:
                        cells = row.find_elements(By.TAG_NAME, "td")
                        if len(cells) >= 3:
                            token_name = cells[0].text.strip()
                            balance = cells[1].text.strip()
                            value = cells[2].text.strip()

                            token_info = {
                                'tokenName': token_name,
                                'balance': balance,
                                'value': value
                            }
                            tokens.append(token_info)
                    except Exception as e:
                        continue

                return {'data': tokens, 'total_tokens': len(tokens)}

            except Exception as e:
                print(f"⚠️  Error parsing portfolio: {e}")
                return {'data': [], 'total_tokens': 0}

        except Exception as e:
            print(f"❌ Error loading portfolio: {e}")
            return {'data': [], 'total_tokens': 0}

    def _parse_age_to_timestamp(self, age_str: str) -> Optional[float]:
        """Convert age string (e.g., '2 mins ago') to timestamp."""
        try:
            # Handle different age formats
            age_str = age_str.lower().strip()

            if 'sec' in age_str:
                seconds = int(re.search(r'(\d+)', age_str).group(1))
            elif 'min' in age_str:
                seconds = int(re.search(r'(\d+)', age_str).group(1)) * 60
            elif 'hour' in age_str:
                seconds = int(re.search(r'(\d+)', age_str).group(1)) * 3600
            elif 'day' in age_str:
                seconds = int(re.search(r'(\d+)', age_str).group(1)) * 86400
            else:
                return None

            return time.time() - seconds
        except:
            return None

    def analyze_trader_profile(self, wallet_address: str) -> Dict:
        """Analyze a trader's profile and trading patterns."""
        print(f"\n🔍 Analyzing trader: {wallet_address}")

        # Get recent transactions
        transactions = self.get_account_transactions(wallet_address, limit=100)
        tokens = self.get_account_tokens(wallet_address)

        analysis = {
            'wallet': wallet_address,
            'total_transactions': len(transactions),
            'memecoin_trades': [],
            'trading_stats': {},
            'portfolio': {},
            'insights': []
        }

        # Analyze transactions for memecoin patterns
        memecoin_trades = self._identify_memecoin_trades(transactions)
        analysis['memecoin_trades'] = memecoin_trades

        # Calculate trading statistics
        analysis['trading_stats'] = self._calculate_trading_stats(memecoin_trades)

        # Analyze current portfolio
        analysis['portfolio'] = self._analyze_portfolio(tokens)

        # Generate insights
        analysis['insights'] = self._generate_insights(memecoin_trades, analysis['trading_stats'])

        return analysis

    def _identify_memecoin_trades(self, transactions: List[Dict]) -> List[Dict]:
        """Identify memecoin-related trades from transactions."""
        memecoin_trades = []

        print(f"🔍 Analyzing {len(transactions)} transactions for memecoin trades...")

        for tx in transactions:
            try:
                action = tx.get('action', '').lower()
                token_amount = tx.get('token_amount', '')
                sol_amount = tx.get('sol_amount', '')
                token_address = tx.get('token_address', '')
                token_info = tx.get('token_info', '')

                # Create trade info with detailed data
                trade_info = {
                    'timestamp': tx.get('timestamp'),
                    'signature': tx.get('txHash'),
                    'type': action,
                    'token_address': token_address,
                    'token_amount': token_amount,
                    'sol_amount': sol_amount,
                    'token_info': token_info,
                    'value_usd': 0,
                    'is_buy': self._determine_if_buy(action, token_amount, sol_amount)
                }

                # Consider this a memecoin trade if it involves tokens
                # Most Solana transactions are token-related, so be inclusive
                if token_amount or sol_amount:
                    memecoin_trades.append(trade_info)
                    if len(memecoin_trades) <= 3:  # Debug first few
                        buy_sell = "BUY" if trade_info['is_buy'] else "SELL"
                        print(f"  ✓ {buy_sell}: {action} | {token_amount} tokens | {sol_amount} SOL")

            except Exception as e:
                continue

        print(f"✓ Found {len(memecoin_trades)} potential memecoin trades")
        return memecoin_trades

    def _determine_if_buy(self, action: str, token_amount: str = "", sol_amount: str = "") -> bool:
        """Determine if a transaction represents a buy based on action and amounts."""
        action_lower = action.lower()

        # Direct indicators
        if any(word in action_lower for word in ['buy', 'purchase', 'acquire', 'receive', 'mint']):
            return True
        if any(word in action_lower for word in ['sell', 'transfer out', 'send', 'burn']):
            return False

        # Amount-based heuristics
        # Positive token amounts often indicate receives/buys
        # Negative SOL amounts often indicate buys (paying SOL for tokens)
        try:
            if token_amount and token_amount.strip().startswith('+'):
                return True
            if sol_amount and sol_amount.strip().startswith('-'):
                return True
            if token_amount and token_amount.strip().startswith('-'):
                return False
        except:
            pass

        # For transfer actions, check if amounts suggest receiving tokens
        if action_lower == 'transfer':
            # If we have positive token amount, likely a receive/buy
            if token_amount and not token_amount.startswith('-'):
                return True

        # Default to buy for unknown cases (most memecoin activity is buying)
        return True

    def _is_potential_memecoin(self, token_address: str) -> bool:
        """Check if a token address looks like a potential memecoin."""
        if not token_address:
            return False

        # Common memecoin patterns:
        # - Newer tokens (shorter addresses sometimes indicate newer deployments)
        # - Known memecoin token addresses
        # - Could integrate with DEXScreener API to check market cap

        # For now, we'll be broad and analyze all token trades
        # In production, you'd want to filter by market cap, age, etc.
        return len(token_address) > 30  # Most Solana token addresses are long

    def _calculate_trading_stats(self, trades: List[Dict]) -> Dict:
        """Calculate trading statistics from trade history."""
        if not trades:
            return {'total_trades': 0}

        stats = {
            'total_trades': len(trades),
            'buy_trades': len([t for t in trades if t['is_buy']]),
            'sell_trades': len([t for t in trades if not t['is_buy']]),
            'avg_trade_frequency': 0,
            'most_active_day': None,
            'preferred_entry_timing': None
        }

        # Calculate trade frequency
        if len(trades) > 1:
            timestamps = sorted([t['timestamp'] for t in trades if t['timestamp']])
            if timestamps:
                time_span = timestamps[-1] - timestamps[0]
                if time_span > 0:
                    stats['avg_trade_frequency'] = (time_span / len(trades)) / 3600  # hours

        # Find most active day
        day_counts = {}
        for trade in trades:
            if trade['timestamp']:
                day = datetime.fromtimestamp(trade['timestamp']).strftime('%A')
                day_counts[day] = day_counts.get(day, 0) + 1

        if day_counts:
            stats['most_active_day'] = max(day_counts.items(), key=lambda x: x[1])[0]

        return stats

    def _analyze_portfolio(self, tokens: Dict) -> Dict:
        """Analyze current token holdings."""
        portfolio = {
            'total_tokens': 0,
            'high_value_holdings': [],
            'memecoin_holdings': []
        }

        try:
            token_list = tokens.get('data', [])
            portfolio['total_tokens'] = len(token_list)

            for token in token_list:
                token_name = token.get('tokenName', '')
                balance = token.get('balance', '0')
                value = token.get('value', '0')

                if balance and balance != '0':
                    token_info = {
                        'name': token_name,
                        'balance': balance,
                        'value': value
                    }

                    # Check if it might be a memecoin (exclude major tokens)
                    if not any(major in token_name.upper() for major in ['SOL', 'USDC', 'USDT', 'WETH']):
                        portfolio['memecoin_holdings'].append(token_info)
                    else:
                        portfolio['high_value_holdings'].append(token_info)

        except Exception as e:
            print(f"Error analyzing portfolio: {e}")

        return portfolio

    def _generate_insights(self, trades: List[Dict], stats: Dict) -> List[str]:
        """Generate trading insights from the data."""
        insights = []

        if stats.get('total_trades', 0) == 0:
            insights.append("No recent memecoin trades found")
            return insights

        # Trading frequency insights
        trade_freq = stats.get('avg_trade_frequency', 0)
        if trade_freq < 1:
            insights.append("Very active trader - trades multiple times per hour")
        elif trade_freq < 24:
            insights.append("Active trader - trades daily")
        else:
            insights.append("Conservative trader - infrequent trades")

        # Trading pattern insights
        buy_ratio = stats.get('buy_trades', 0) / stats.get('total_trades', 1)
        if buy_ratio > 0.7:
            insights.append("Aggressive buyer - prefers accumulating positions")
        elif buy_ratio < 0.3:
            insights.append("Profit taker - focuses on selling positions")

        # Timing insights
        most_active_day = stats.get('most_active_day')
        if most_active_day:
            insights.append(f"Most active on {most_active_day}s")

        # Success pattern insights (would need price data to calculate)
        insights.append("Consider tracking P&L to identify successful patterns")

        return insights

    def compare_traders(self, wallet_addresses: List[str]) -> pd.DataFrame:
        """Compare multiple traders' performance and patterns."""
        results = []

        for wallet in wallet_addresses:
            analysis = self.analyze_trader_profile(wallet)
            summary = {
                'wallet': wallet[:8] + '...',
                'total_trades': analysis['trading_stats'].get('total_trades', 0),
                'buy_ratio': analysis['trading_stats'].get('buy_trades', 0) / max(analysis['trading_stats'].get('total_trades', 1), 1),
                'trade_frequency_hours': analysis['trading_stats'].get('avg_trade_frequency', 0),
                'most_active_day': analysis['trading_stats'].get('most_active_day'),
                'total_tokens': analysis['portfolio'].get('total_tokens', 0)
            }
            results.append(summary)

        return pd.DataFrame(results)


# Example usage
if __name__ == "__main__":
    analyzer = TraderAnalyzer()

    # Analyze the trader you mentioned
    trader_wallet = "6dbezpdTzeY9LKaTnENffgegtEv7ENpDAwU4eT3Uy1M7"
    analysis = analyzer.analyze_trader_profile(trader_wallet)

    print("\n" + "="*60)
    print("TRADER ANALYSIS RESULTS")
    print("="*60)
    print(f"Wallet: {analysis['wallet']}")
    print(f"Total Transactions: {analysis['total_transactions']}")
    print(f"Memecoin Trades: {len(analysis['memecoin_trades'])}")

    print("\nTrading Stats:")
    for key, value in analysis['trading_stats'].items():
        print(f"  {key}: {value}")

    print("\nInsights:")
    for insight in analysis['insights']:
        print(f"  • {insight}")

    print("\nPortfolio:")
    print(f"  Total tokens: {analysis['portfolio']['total_tokens']}")

    # Compare with other traders (you can add more wallets)
    print("\n" + "="*60)
    print("TRADER COMPARISON")
    print("="*60)

    traders = [
        "6dbezpdTzeY9LKaTnENffgegtEv7ENpDAwU4eT3Uy1M7",
        # Add more successful trader wallets here
    ]

    comparison = analyzer.compare_traders(traders)
    print(comparison.to_string(index=False))

    # Clean up
    analyzer.close_driver()
