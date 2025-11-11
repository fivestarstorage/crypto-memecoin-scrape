"""Main scraper class for DEXScreener."""
import time
import re
from typing import Optional, Dict, List, Tuple
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from webdriver_manager.chrome import ChromeDriverManager
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import config


class DexScreenerScraper:
    """Scraper for DEXScreener website."""
    
    def __init__(self, headless: bool = None):
        """Initialize the scraper with browser settings."""
        self.headless = headless if headless is not None else config.HEADLESS_MODE
        self.driver = None
        self.wait = None
        
    def setup_driver(self):
        """Set up the Selenium WebDriver."""
        chrome_options = Options()
        
        if self.headless:
            chrome_options.add_argument('--headless')
        
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-blink-features=AutomationControlled')
        chrome_options.add_argument('--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        self.wait = WebDriverWait(self.driver, config.BROWSER_TIMEOUT)
        
        print("✓ Browser initialized")
        
    def apply_filters(self):
        """Navigate to DEXScreener and apply the specified filters."""
        print("\n🔍 Navigating to DEXScreener...")
        self.driver.get(config.DEXSCREENER_BASE_URL)
        time.sleep(3)
        
        try:
            # Click on filters button
            print("📊 Opening filters...")
            filters_button = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Filters') or contains(@class, 'filter')]"))
            )
            filters_button.click()
            time.sleep(2)
            
            # Apply liquidity filter
            print(f"💧 Setting liquidity ≥ ${config.MIN_LIQUIDITY:,.0f}...")
            self._set_filter_value("liquidity", config.MIN_LIQUIDITY, min_max="min")
            
            # Apply market cap filters
            print(f"💰 Setting market cap ${config.MIN_MARKET_CAP:,.0f} - ${config.MAX_MARKET_CAP:,.0f}...")
            self._set_filter_value("market cap", config.MIN_MARKET_CAP, min_max="min")
            self._set_filter_value("market cap", config.MAX_MARKET_CAP, min_max="max")
            
            # Apply 24h volume filter
            print(f"📈 Setting 24h volume ≥ ${config.MIN_24H_VOLUME:,.0f}...")
            self._set_filter_value("volume", config.MIN_24H_VOLUME, min_max="min")
            
            # Click Apply button
            print("✓ Applying filters...")
            apply_button = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Apply')]"))
            )
            apply_button.click()
            time.sleep(3)
            
            print("✓ Filters applied successfully!")
            return True
            
        except TimeoutException:
            print("❌ Timeout while applying filters")
            return False
        except Exception as e:
            print(f"❌ Error applying filters: {e}")
            return False
    
    def _set_filter_value(self, filter_name: str, value: float, min_max: str = "min"):
        """Set a specific filter value."""
        try:
            # Find the input field for the filter
            input_xpath = f"//input[contains(@placeholder, '{filter_name}') and contains(@placeholder, '{min_max}')]"
            input_field = self.driver.find_element(By.XPATH, input_xpath)
            input_field.clear()
            input_field.send_keys(str(int(value)))
            time.sleep(0.5)
        except NoSuchElementException:
            print(f"⚠️  Could not find {min_max} {filter_name} input field")
    
    def get_filtered_coins(self, max_coins: int = 20) -> List[str]:
        """Get list of coin URLs from filtered results."""
        print(f"\n🎯 Collecting up to {max_coins} coins...")
        coin_urls = []
        
        try:
            time.sleep(3)
            
            # Find all coin links in the results
            coin_links = self.driver.find_elements(
                By.XPATH, 
                "//a[contains(@href, '/solana/') or contains(@href, '/ethereum/') or contains(@href, '/base/')]"
            )
            
            for link in coin_links[:max_coins]:
                url = link.get_attribute('href')
                if url and url not in coin_urls:
                    coin_urls.append(url)
            
            print(f"✓ Found {len(coin_urls)} coins")
            return coin_urls
            
        except Exception as e:
            print(f"❌ Error getting coin list: {e}")
            return []
    
    def analyze_coin(self, coin_url: str) -> Dict:
        """Analyze a single coin for all criteria."""
        print(f"\n{'='*60}")
        print(f"🔎 Analyzing: {coin_url}")
        print(f"{'='*60}")
        
        self.driver.get(coin_url)
        time.sleep(3)
        
        analysis = {
            'url': coin_url,
            'name': self._get_coin_name(),
            'liquidity_locked': None,
            'top_holders_percentage': None,
            'buyer_seller_ratio': None,
            'audit_status': None,
            'recommendation': 'REJECT'
        }
        
        # Check liquidity lock
        liquidity_locked = self.check_liquidity_lock()
        analysis['liquidity_locked'] = liquidity_locked
        
        if liquidity_locked != 100:
            print(f"❌ REJECT: Liquidity locked is {liquidity_locked}%, not 100%")
            return analysis
        
        # Check holders
        top_holders_pct = self.check_holders()
        analysis['top_holders_percentage'] = top_holders_pct
        
        if top_holders_pct is None or top_holders_pct > config.MAX_TOP_HOLDERS_PERCENTAGE:
            print(f"❌ REJECT: Top 10 holders own {top_holders_pct}% (max allowed: {config.MAX_TOP_HOLDERS_PERCENTAGE}%)")
            return analysis
        
        # Check makers ratio
        buyer_ratio = self.check_makers_ratio()
        analysis['buyer_seller_ratio'] = buyer_ratio
        
        if buyer_ratio is None or buyer_ratio < config.MIN_BUYER_SELLER_RATIO:
            print(f"❌ REJECT: Buyer ratio is {buyer_ratio}% (min required: {config.MIN_BUYER_SELLER_RATIO}%)")
            return analysis
        
        # Check audit
        audit_status = self.check_audit()
        analysis['audit_status'] = audit_status
        
        if audit_status == 'SKETCHY':
            print(f"❌ REJECT: Audit shows red flags")
            return analysis
        
        # All checks passed!
        analysis['recommendation'] = 'BUY'
        print(f"\n{'🎉'*20}")
        print(f"✅ BUY RECOMMENDATION!")
        print(f"{'🎉'*20}")
        
        return analysis
    
    def _get_coin_name(self) -> str:
        """Extract coin name from page."""
        try:
            title = self.driver.title
            return title.split('|')[0].strip() if '|' in title else title
        except:
            return "Unknown"
    
    def check_liquidity_lock(self) -> Optional[float]:
        """Check if liquidity is 100% locked."""
        print("\n💧 Checking liquidity lock...")
        
        try:
            # Look for locked liquidity text
            liquidity_section = self.driver.find_element(
                By.XPATH, 
                "//div[contains(text(), 'Liquidity') or contains(text(), 'liquidity')]"
            )
            
            # Find locked percentage
            locked_text = self.driver.find_elements(
                By.XPATH,
                "//div[contains(text(), 'locked') or contains(text(), 'Locked')]"
            )
            
            for elem in locked_text:
                text = elem.text
                if 'locked' in text.lower():
                    # Extract percentage
                    match = re.search(r'(\d+(?:\.\d+)?)\s*%', text)
                    if match:
                        percentage = float(match.group(1))
                        print(f"   Locked liquidity: {percentage}%")
                        return percentage
            
            print("   ⚠️  Could not find locked liquidity percentage")
            return 0.0
            
        except NoSuchElementException:
            print("   ⚠️  Liquidity section not found")
            return 0.0
        except Exception as e:
            print(f"   ⚠️  Error checking liquidity: {e}")
            return 0.0
    
    def check_holders(self) -> Optional[float]:
        """Check if top 10 holders own more than 20%."""
        print("\n👥 Checking holders distribution...")
        
        try:
            # Click on Holders tab
            holders_tab = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Holders') or contains(text(), 'holders')]"))
            )
            holders_tab.click()
            time.sleep(2)
            
            # Find top 10 holders and sum their percentages
            holder_percentages = self.driver.find_elements(
                By.XPATH,
                "//tr[position()<=10]//td[contains(text(), '%')]"
            )
            
            total_percentage = 0.0
            count = 0
            
            for holder in holder_percentages[:10]:
                text = holder.text
                match = re.search(r'(\d+(?:\.\d+)?)\s*%', text)
                if match:
                    pct = float(match.group(1))
                    total_percentage += pct
                    count += 1
            
            if count > 0:
                print(f"   Top {count} holders own: {total_percentage:.2f}%")
                return total_percentage
            else:
                print("   ⚠️  Could not parse holder percentages")
                return None
                
        except TimeoutException:
            print("   ⚠️  Holders tab not found")
            return None
        except Exception as e:
            print(f"   ⚠️  Error checking holders: {e}")
            return None
    
    def check_makers_ratio(self) -> Optional[float]:
        """Check buyer to seller ratio in Makers."""
        print("\n📊 Checking makers ratio...")
        
        try:
            # Click on Makers tab
            makers_tab = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Makers') or contains(text(), 'makers')]"))
            )
            makers_tab.click()
            time.sleep(2)
            
            # Look for buyer/seller ratio information
            page_text = self.driver.find_element(By.TAG_NAME, 'body').text
            
            # Try to find patterns like "70% buyers" or "70:30"
            ratio_patterns = [
                r'(\d+)\s*%\s*buy',
                r'buy.*?(\d+)\s*%',
                r'(\d+)\s*:\s*\d+',
            ]
            
            for pattern in ratio_patterns:
                match = re.search(pattern, page_text, re.IGNORECASE)
                if match:
                    buyer_pct = float(match.group(1))
                    print(f"   Buyer ratio: {buyer_pct}%")
                    return buyer_pct
            
            print("   ⚠️  Could not find buyer/seller ratio")
            return None
            
        except TimeoutException:
            print("   ⚠️  Makers tab not found")
            return None
        except Exception as e:
            print(f"   ⚠️  Error checking makers: {e}")
            return None
    
    def check_audit(self) -> str:
        """Check audit tab for red flags."""
        print("\n🔍 Checking audit...")
        
        try:
            # Click on Audit tab
            audit_tab = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[contains(text(), 'Audit') or contains(text(), 'audit')]"))
            )
            audit_tab.click()
            time.sleep(2)
            
            # Look for red flags
            page_text = self.driver.find_element(By.TAG_NAME, 'body').text.lower()
            
            red_flags = [
                'warning', 'critical', 'high risk', 'dangerous',
                'scam', 'rug pull', 'honeypot', 'malicious'
            ]
            
            for flag in red_flags:
                if flag in page_text:
                    print(f"   ⚠️  Found red flag: {flag}")
                    return 'SKETCHY'
            
            print("   ✓ No major red flags found")
            return 'CLEAN'
            
        except TimeoutException:
            print("   ⚠️  Audit tab not found - assuming no audit")
            return 'NO_AUDIT'
        except Exception as e:
            print(f"   ⚠️  Error checking audit: {e}")
            return 'UNKNOWN'
    
    def close(self):
        """Close the browser."""
        if self.driver:
            self.driver.quit()
            print("\n✓ Browser closed")

