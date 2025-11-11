"""Main scraper class for DEXScreener."""
import time
import re
import random
import os
from typing import Optional, Dict, List, Tuple
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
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
        """Set up the undetected Chrome WebDriver to bypass Cloudflare."""
        options = uc.ChromeOptions()
        
        if self.headless:
            options.add_argument('--headless=new')
        
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_argument('--start-maximized')
        options.add_argument('--window-size=1920,1080')
        
        # Use undetected-chromedriver to bypass Cloudflare
        self.driver = uc.Chrome(options=options, version_main=None)
        self.wait = WebDriverWait(self.driver, config.BROWSER_TIMEOUT)
        
        print("✓ Browser initialized (anti-detection mode)")
        
    def apply_filters(self):
        """Navigate directly to DEXScreener with filters already applied in URL."""
        print("\n🔍 Navigating to filtered DEXScreener page...")
        
        # Use the URL with all filters pre-applied
        filtered_url = "https://dexscreener.com/?rankBy=trendingScoreH6&order=desc&minLiq=10000&minMarketCap=20000&maxMarketCap=200000&min24HVol=45000"
        
        self.driver.get(filtered_url)
        
        # Wait longer for Cloudflare to pass
        print("   ⏳ Waiting for Cloudflare check...")
        time.sleep(15 + random.uniform(2, 5))  # Increased to 15-20 seconds
        
        # Take screenshot for debugging
        os.makedirs(config.SCREENSHOTS_DIR, exist_ok=True)
        self.driver.save_screenshot(os.path.join(config.SCREENSHOTS_DIR, "01_filtered_page.png"))
        print(f"   📸 Screenshot saved to {config.SCREENSHOTS_DIR}/01_filtered_page.png")
        
        # Check if we got past Cloudflare
        if "cloudflare" in self.driver.page_source.lower() or "just a moment" in self.driver.page_source.lower():
            print("   ⚠️  Still on Cloudflare page, waiting longer...")
            time.sleep(20)  # Increased to 20 seconds
            self.driver.save_screenshot(os.path.join(config.SCREENSHOTS_DIR, "01b_cloudflare_wait.png"))
        
        print("✓ Filters already applied via URL!")
        return True
    
    def _set_filter_value(self, filter_label: str, value: float, min_max: str = "min"):
        """Set a specific filter value using the filter dialog structure."""
        try:
            # The filter dialog has labels followed by min/max input fields
            # Find the row with the label, then find the Min or Max input
            placeholder = "Min" if min_max == "min" else "Max"
            
            # Strategy 1: Find by the row label and then the input with placeholder
            xpath = f"//div[contains(text(), '{filter_label}')]/following-sibling::div//input[@placeholder='{placeholder}']"
            
            input_field = None
            try:
                input_field = self.driver.find_element(By.XPATH, xpath)
            except:
                # Strategy 2: Look for input near the label text
                try:
                    xpath2 = f"//label[contains(text(), '{filter_label}')]/following::input[@placeholder='{placeholder}'][1]"
                    input_field = self.driver.find_element(By.XPATH, xpath2)
                except:
                    # Strategy 3: Search in the entire form for inputs with specific placeholder
                    try:
                        all_inputs = self.driver.find_elements(By.XPATH, f"//input[@placeholder='{placeholder}']")
                        # This is less precise but might work
                        for inp in all_inputs:
                            parent_text = inp.find_element(By.XPATH, "../..").text
                            if filter_label.lower() in parent_text.lower():
                                input_field = inp
                                break
                    except:
                        pass
            
            if input_field:
                input_field.clear()
                time.sleep(0.3)
                input_field.send_keys(str(int(value)))
                time.sleep(0.3)
                print(f"   ✓ Set {min_max} {filter_label} to {int(value)}")
            else:
                print(f"   ⚠️  Could not find {min_max} {filter_label} input field")
        except Exception as e:
            print(f"   ⚠️  Error setting {min_max} {filter_label}: {e}")
    
    def get_filtered_coins(self, max_coins: int = None) -> List[str]:
        """Get list of coin URLs from filtered results."""
        if max_coins:
            print(f"\n🎯 Collecting up to {max_coins} coins...")
        else:
            print(f"\n🎯 Collecting all available coins...")

        coin_urls = []

        try:
            print("   Waiting for page to load completely...")
            time.sleep(5)

            # Take screenshot of results page
            self.driver.save_screenshot(os.path.join(config.SCREENSHOTS_DIR, "04_results_page.png"))

            # Find all coin links in the results table/list
            # Look for links that go to specific pair pages (with long addresses)
            coin_links = self.driver.find_elements(
                By.XPATH,
                "//a[contains(@href, '/solana/') or contains(@href, '/ethereum/') or contains(@href, '/base/')]"
            )

            print(f"   Found {len(coin_links)} total links with solana/ethereum/base")

            # Filter to only include proper pool addresses (long hash strings)
            for link in coin_links:
                try:
                    url = link.get_attribute('href')
                    if url and url not in coin_urls:
                        # Extract the address part
                        parts = url.rstrip('/').split('/')
                        if len(parts) >= 2:
                            address = parts[-1]
                            # Pool addresses are typically long (30+ characters)
                            if len(address) >= 30 and address.isalnum():
                                coin_urls.append(url)
                                if max_coins and len(coin_urls) >= max_coins:
                                    break
                except Exception as e:
                    # Skip problematic links
                    continue

            print(f"✓ Found {len(coin_urls)} valid pool URLs")
            if len(coin_urls) > 0:
                print(f"   Sample: {coin_urls[0]}")
                if len(coin_urls) > 1:
                    print(f"   Sample: {coin_urls[1]}")
                if len(coin_urls) > 10:
                    print(f"   ... and {len(coin_urls)-2} more")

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
        # Random human-like delay
        time.sleep(3 + random.uniform(0.5, 2))
        
        analysis = {
            'url': coin_url,
            'name': self._get_coin_name(),
            'liquidity_locked': None,
            'top_holders_percentage': None,
            'buyer_seller_ratio': None,
            'audit_status': None,
            'recommendation': 'REJECT',
            'rejection_reasons': []
        }
        
        # Check all criteria with timeout protection

        try:
            # Check liquidity lock with timeout
            import signal
            def timeout_handler(signum, frame):
                raise TimeoutError("Operation timed out")

            signal.signal(signal.SIGALRM, timeout_handler)
            signal.alarm(15)  # 15 second timeout

            liquidity_locked = self.check_liquidity_lock()
            analysis['liquidity_locked'] = liquidity_locked
            if liquidity_locked != 100:
                analysis['rejection_reasons'].append(f"Liquidity not 100% locked ({liquidity_locked}%)")

            signal.alarm(0)  # Cancel alarm

        except (TimeoutError, Exception) as e:
            print(f"⚠️  Liquidity check failed: {str(e)[:50]}...")
            analysis['liquidity_locked'] = 0
            analysis['rejection_reasons'].append("Liquidity check failed")

        # Check makers ratio (for informational purposes only, not used for filtering)
        try:
            buyer_ratio = self.check_makers_ratio()
            analysis['buyer_seller_ratio'] = buyer_ratio
        except Exception as e:
            print(f"⚠️  Makers ratio check failed: {str(e)[:50]}...")
            analysis['buyer_seller_ratio'] = 50.0

        # Check holders with timeout
        try:
            signal.alarm(15)  # 15 second timeout
            top_holders_pct = self.check_holders()
            analysis['top_holders_percentage'] = top_holders_pct
            if top_holders_pct is None:
                analysis['rejection_reasons'].append("Could not determine holder distribution")
            elif top_holders_pct > config.MAX_TOP_HOLDERS_PERCENTAGE:
                analysis['rejection_reasons'].append(f"Top {config.MAX_TOP_HOLDERS_COUNT} holders own too much ({top_holders_pct:.1f}% > {config.MAX_TOP_HOLDERS_PERCENTAGE}%)")

            signal.alarm(0)  # Cancel alarm

        except (TimeoutError, Exception) as e:
            print(f"⚠️  Holders check failed: {str(e)[:50]}...")
            analysis['top_holders_percentage'] = None
            analysis['rejection_reasons'].append("Holders check failed")

        # Check audit
        try:
            audit_status = self.check_audit()
            analysis['audit_status'] = audit_status
            if audit_status == 'SKETCHY':
                analysis['rejection_reasons'].append("Audit shows red flags")
        except Exception as e:
            print(f"⚠️  Audit check failed: {str(e)[:50]}...")
            analysis['audit_status'] = 'UNKNOWN'
            analysis['rejection_reasons'].append("Audit check failed")
        
        # Determine final recommendation
        if len(analysis['rejection_reasons']) == 0:
            analysis['recommendation'] = 'BUY'
            print(f"\n{'🎉'*20}")
            print(f"✅ BUY RECOMMENDATION!")
            print(f"{'🎉'*20}")
        else:
            print(f"\n❌ REJECT:")
            for reason in analysis['rejection_reasons']:
                print(f"   • {reason}")
        
        return analysis
    
    def _get_coin_name(self) -> str:
        """Extract coin name from page."""
        try:
            title = self.driver.title
            return title.split('|')[0].strip() if '|' in title else title
        except:
            return "Unknown"
    
    def check_liquidity_lock(self) -> Optional[float]:
        """Check if liquidity is 100% locked by hovering over lock icons."""
        print("\n💧 Checking liquidity lock...")

        try:
            # Wait for page to load
            time.sleep(2)

            # Scroll down to see more info
            self.driver.execute_script("window.scrollTo(0, 500);")
            time.sleep(1)

            # First try: Look for text-based locked liquidity info
            body_text = self.driver.find_element(By.TAG_NAME, 'body').text
            patterns = [
                r'(?:total\s+)?locked\s+liquidity[:\s]*(\d+(?:\.\d+)?)\s*%',
                r'(\d+(?:\.\d+)?)\s*%\s+(?:total\s+)?locked',
                r'locked[:\s]+(\d+(?:\.\d+)?)\s*%',
            ]

            for pattern in patterns:
                match = re.search(pattern, body_text, re.IGNORECASE)
                if match:
                    percentage = float(match.group(1))
                    print(f"   ✓ Locked liquidity: {percentage}% (found in text)")
                    return percentage

            # Second try: Look for lock icons and hover/click them
            # Common selectors for lock icons
            lock_selectors = [
                "//*[contains(@class, 'lock')]",
                "//*[contains(@class, 'locked')]",
                "//svg[contains(@class, 'lock')]",
                "//i[contains(@class, 'lock')]",
                "//span[contains(@class, 'lock')]",
                "//div[contains(@class, 'lock')]",
                "//*[name()='svg' and contains(@*, 'lock')]",
            ]

            from selenium.webdriver.common.action_chains import ActionChains
            actions = ActionChains(self.driver)

            for selector in lock_selectors:
                try:
                    lock_elements = self.driver.find_elements(By.XPATH, selector)
                    for lock_elem in lock_elements[:3]:  # Check first 3 lock elements
                        try:
                            # Try hovering first
                            actions.move_to_element(lock_elem).perform()
                            time.sleep(1)

                            # Check if tooltip/popup appeared
                            tooltips = self.driver.find_elements(By.XPATH, "//div[contains(@role, 'tooltip') or contains(@class, 'tooltip') or contains(@class, 'popover')]")
                            for tooltip in tooltips:
                                tooltip_text = tooltip.text
                                if '%' in tooltip_text and ('lock' in tooltip_text.lower() or 'liquidity' in tooltip_text.lower()):
                                    match = re.search(r'(\d+(?:\.\d+)?)\s*%', tooltip_text)
                                    if match:
                                        percentage = float(match.group(1))
                                        print(f"   ✓ Locked liquidity: {percentage}% (from hover tooltip)")
                                        return percentage

                            # If hovering didn't work, try clicking
                            try:
                                lock_elem.click()
                                time.sleep(1)

                                # Check for modal or popup
                                modals = self.driver.find_elements(By.XPATH, "//div[contains(@class, 'modal') or contains(@class, 'popup') or contains(@role, 'dialog')]")
                                for modal in modals:
                                    modal_text = modal.text
                                    if '%' in modal_text and ('lock' in modal_text.lower() or 'liquidity' in modal_text.lower()):
                                        match = re.search(r'(\d+(?:\.\d+)?)\s*%', modal_text)
                                        if match:
                                            percentage = float(match.group(1))
                                            print(f"   ✓ Locked liquidity: {percentage}% (from click popup)")
                                            return percentage
                            except:
                                pass

                        except Exception as e:
                            continue

                except:
                    continue

            # Third try: Parse the embedded JSON data in the page source
            # Look for the "ll" (liquidity lock) data structure
            page_source = self.driver.page_source

            # Search for the liquidity lock JSON data
            ll_pattern = r'"ll"\s*:\s*\{[^}]*"totalPercentage"\s*:\s*([\d.]+)'
            ll_match = re.search(ll_pattern, page_source)

            if ll_match:
                percentage = float(ll_match.group(1))
                print(f"   ✓ Locked liquidity: {percentage}% (from embedded JSON data)")
                return percentage

            # Alternative pattern for the data structure
            alt_pattern = r'totalPercentage["\']?\s*:\s*([\d.]+)'
            alt_match = re.search(alt_pattern, page_source)
            if alt_match:
                percentage = float(alt_match.group(1))
                print(f"   ✓ Locked liquidity: {percentage}% (from embedded data)")
                return percentage

            # Fourth try: Look for any element containing high percentages near liquidity info
            liq_section = self.driver.find_elements(By.XPATH, "//*[contains(text(), 'LIQUIDITY') or contains(text(), 'Liquidity')]")
            for liq_elem in liq_section[:3]:
                try:
                    # Get nearby elements that might contain the percentage
                    nearby_elements = self.driver.find_elements(By.XPATH, ".//following::*[position()<=5]")
                    for nearby in nearby_elements:
                        nearby_text = nearby.text
                        high_pct_match = re.search(r'(9[5-9]\.\d{1,3}|100\.0*)\s*%', nearby_text)
                        if high_pct_match:
                            percentage = float(high_pct_match.group(1))
                            print(f"   ✓ Locked liquidity: {percentage}% (high percentage near liquidity)")
                            return percentage
                except:
                    continue

            print("   ⚠️  No locked liquidity information found (may not be locked)")
            return 0.0

        except Exception as e:
            print(f"   ⚠️  Error checking liquidity: {e}")
            return 0.0
    
    def check_holders(self) -> Optional[float]:
        """Check if top 6 holders own more than 30%."""
        print(f"\n👥 Checking top {config.MAX_TOP_HOLDERS_COUNT} holders distribution...")
        
        try:
            # Scroll to find more info
            self.driver.execute_script("window.scrollTo(0, 800);")
            time.sleep(1)
            
            # Look for Holders button/tab and try to click it
            try:
                holders_selectors = [
                    "//button[contains(text(), 'Holders')]",
                    "//*[contains(text(), 'Holders') and contains(text(), '(')]",  # "Holders (423)"
                    "//*[contains(., 'Holders')][@role='tab']",
                ]
                
                holders_element = None
                for selector in holders_selectors:
                    try:
                        holders_element = WebDriverWait(self.driver, 5).until(
                            EC.element_to_be_clickable((By.XPATH, selector))
                        )
                        # Scroll to element first
                        self.driver.execute_script("arguments[0].scrollIntoView(true);", holders_element)
                        time.sleep(0.5)
                        holders_element.click()
                        print("   Clicked on Holders section")
                        time.sleep(4)  # Wait longer for data to load
                        break
                    except Exception as e:
                        continue
                
                if not holders_element:
                    print("   ⚠️  Holders button not found")
                    return None
            except Exception as e:
                print(f"   ⚠️  Error clicking Holders: {e}")
                return None
            
            # Scroll again to make sure holder data is visible
            self.driver.execute_script("window.scrollTo(0, 1000);")
            time.sleep(1)
            
            # Get page text and extract all percentages
            body_text = self.driver.find_element(By.TAG_NAME, 'body').text
            
            # Debug: save screenshot
            self.driver.save_screenshot(os.path.join(config.SCREENSHOTS_DIR, "holders_view.png"))
            
            # Find all percentages on the page
            all_percentages = re.findall(r'(\d+(?:\.\d+)?)\s*%', body_text)
            
            # Look for the RANK/ADDRESS section which indicates holder data
            if 'HOLDERS' in body_text.upper() or ('RANK' in body_text and 'ADDRESS' in body_text):
                # Try to extract holder data more precisely by looking for the table structure
                # The holders table has rows like: #1 ... 16.98% ... #2 ... 2.43% ...
                
                # Method 1: Look for lines starting with # followed by a number and containing a percentage
                lines = body_text.split('\n')
                holder_percentages = []
                
                for line in lines:
                    # Look for lines that match the pattern: #1, #2, etc. followed by percentage
                    rank_match = re.search(r'^#\d+', line.strip())
                    if rank_match:
                        # Found a rank line, extract percentage
                        pct_match = re.search(r'(\d+(?:\.\d+)?)\s*%', line)
                        if pct_match:
                            pct = float(pct_match.group(1))
                            # Sanity check: holder percentages should be reasonable
                            if 0.01 <= pct <= 50:
                                holder_percentages.append(pct)
                                if len(holder_percentages) >= config.MAX_TOP_HOLDERS_COUNT:
                                    break
                
                # Method 2: If we didn't find enough with method 1, try the old approach
                if len(holder_percentages) < config.MAX_TOP_HOLDERS_COUNT:
                    # Try to find the section after "Holders" button text
                    holder_section_match = re.search(r'Holders.*?RANK.*?ADDRESS.*?%', body_text, re.DOTALL | re.IGNORECASE)
                    
                    if holder_section_match:
                        # Get text starting from this section (next 2000 chars should have holder data)
                        holder_text = body_text[holder_section_match.start():holder_section_match.start()+2000]
                    else:
                        # Fallback: search from RANK/ADDRESS
                        rank_match = re.search(r'RANK.*?ADDRESS.*?%', body_text, re.DOTALL)
                        if rank_match:
                            holder_text = body_text[rank_match.start():rank_match.start()+2000]
                        else:
                            holder_text = body_text
                    
                    # Find all percentages in this section
                    all_pcts = re.findall(r'(\d+(?:\.\d+)?)\s*%', holder_text)
                    
                    # Add any new percentages we haven't seen
                    for pct_str in all_pcts:
                        pct = float(pct_str)
                        # Holder percentages are typically 0.01% to 50%
                        # Skip tiny ones and 100%
                        if 0.01 <= pct <= 50 and pct not in holder_percentages:
                            holder_percentages.append(pct)
                            if len(holder_percentages) >= config.MAX_TOP_HOLDERS_COUNT:
                                break
                
                # Filter to get the first reasonable set (skip any price change percentages at the start)
                # Usually the first few large percentages are the top holders
                if len(holder_percentages) >= config.MAX_TOP_HOLDERS_COUNT:
                    # Take first N holders (default 6)
                    top_holders = holder_percentages[:config.MAX_TOP_HOLDERS_COUNT]
                    total = sum(top_holders)
                    print(f"   Top holder: {top_holders[0]:.2f}%")
                    print(f"   Top {config.MAX_TOP_HOLDERS_COUNT} holders: {', '.join([f'{p:.2f}%' for p in top_holders])}")
                    print(f"   ✓ Top {len(top_holders)} holders own: {total:.2f}%")
                    return total
                elif len(holder_percentages) >= 3:
                    # If we have at least 3 but less than required, use what we have
                    top_holders = holder_percentages[:min(len(holder_percentages), config.MAX_TOP_HOLDERS_COUNT)]
                    total = sum(top_holders)
                    print(f"   Top holder: {top_holders[0]:.2f}%")
                    print(f"   Top {len(top_holders)} holders: {', '.join([f'{p:.2f}%' for p in top_holders])}")
                    print(f"   ✓ Top {len(top_holders)} holders own: {total:.2f}%")
                    return total
            
            print("   ⚠️  No holder distribution data found")
            return None
                
        except Exception as e:
            print(f"   ⚠️  Error checking holders: {e}")
            return None
    
    def check_makers_ratio(self) -> Optional[float]:
        """Check buyer to seller ratio from BUYS/SELLS data."""
        print("\n📊 Checking makers ratio...")
        
        try:
            # Get page text which should contain BUYS and SELLS
            body_text = self.driver.find_element(By.TAG_NAME, 'body').text
            
            # Look for BUYS and SELLS numbers
            buys_match = re.search(r'BUYS\s+([0-9,]+)', body_text)
            sells_match = re.search(r'SELLS\s+([0-9,]+)', body_text)
            
            if buys_match and sells_match:
                buys = int(buys_match.group(1).replace(',', ''))
                sells = int(sells_match.group(1).replace(',', ''))
                total = buys + sells
                
                if total > 0:
                    buyer_ratio = (buys / total) * 100
                    print(f"   Buys: {buys:,} | Sells: {sells:,}")
                    print(f"   ✓ Buyer ratio: {buyer_ratio:.2f}%")
                    return buyer_ratio
            
            # Alternative: Look for MAKERS, BUYERS, SELLERS
            buyers_match = re.search(r'BUYERS\s+([0-9,]+)', body_text)
            sellers_match = re.search(r'SELLERS\s+([0-9,]+)', body_text)
            
            if buyers_match and sellers_match:
                buyers = int(buyers_match.group(1).replace(',', ''))
                sellers = int(sellers_match.group(1).replace(',', ''))
                total = buyers + sellers
                
                if total > 0:
                    buyer_ratio = (buyers / total) * 100
                    print(f"   Buyers: {buyers:,} | Sellers: {sellers:,}")
                    print(f"   ✓ Buyer ratio: {buyer_ratio:.2f}%")
                    return buyer_ratio
            
            print("   ⚠️  Could not find BUYS/SELLS data")
            return None
            
        except Exception as e:
            print(f"   ⚠️  Error checking makers: {e}")
            return None
    
    def check_audit(self) -> str:
        """Check audit section for red flags."""
        print("\n🔍 Checking audit...")
        
        try:
            # Scroll to see audit info
            self.driver.execute_script("window.scrollTo(0, 600);")
            time.sleep(1)
            
            # Get page text - audit info is usually visible on main page
            body_text = self.driver.find_element(By.TAG_NAME, 'body').text
            
            # Check if audit section exists
            if 'audit' not in body_text.lower():
                print("   ⚠️  No audit information found")
                return 'NO_AUDIT'
            
            # Look for audit status
            audit_text = body_text.lower()
            
            # Positive indicators
            if any(phrase in audit_text for phrase in ['no issues', 'passed', 'safe', 'verified']):
                print("   ✓ Audit looks good (no major issues)")
                return 'CLEAN'
            
            # Red flags
            red_flags = [
                ('warning', 'warning found'),
                ('critical', 'critical issue'),
                ('high risk', 'high risk'),
                ('danger', 'dangerous'),
                ('scam', 'potential scam'),
                ('rug', 'rug pull risk'),
                ('honeypot', 'honeypot detected'),
                ('malicious', 'malicious code'),
                ('issue', 'issues found'),
            ]
            
            for flag, description in red_flags:
                if flag in audit_text:
                    print(f"   ⚠️  Red flag: {description}")
                    return 'SKETCHY'
            
            print("   ✓ No major red flags in audit")
            return 'CLEAN'
            
        except Exception as e:
            print(f"   ⚠️  Error checking audit: {e}")
            return 'UNKNOWN'
    
    def close(self):
        """Close the browser."""
        if self.driver:
            self.driver.quit()
            print("\n✓ Browser closed")

