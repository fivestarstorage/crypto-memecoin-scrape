#!/usr/bin/env python3
"""Test script to examine Solscan page structure."""
import time
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By


def test_solscan_page(wallet_address: str):
    """Test loading a Solscan page and examine its structure."""

    # Set up browser
    options = uc.ChromeOptions()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')

    driver = uc.Chrome(options=options, version_main=None)

    try:
        url = f"https://solscan.io/account/{wallet_address}"
        print(f"Loading: {url}")

        driver.get(url)
        time.sleep(10)  # Wait longer for page to load

        # Take screenshot
        driver.save_screenshot("solscan_test.png")
        print("✓ Screenshot saved as solscan_test.png")

        # Examine page structure
        print("\nPage Title:", driver.title)

        # Look for any tables
        tables = driver.find_elements(By.TAG_NAME, "table")
        print(f"Found {len(tables)} tables")

        # Look for transaction-related elements
        tx_indicators = [
            "tr.ant-table-row",
            ".ant-table-row",
            "[data-testid*='transaction']",
            ".transaction",
            "tbody tr"
        ]

        for selector in tx_indicators:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    print(f"✓ Found {len(elements)} elements with selector: {selector}")
                    if len(elements) > 0:
                        print(f"  Sample text: {elements[0].text[:100]}...")
                        break
            except:
                continue

        # Look for any text containing transaction keywords
        body_text = driver.find_element(By.TAG_NAME, 'body').text
        tx_keywords = ['transaction', 'transfer', 'swap', 'buy', 'sell']
        found_keywords = [kw for kw in tx_keywords if kw.lower() in body_text.lower()]

        print(f"\nKeywords found in page: {found_keywords}")

        # Check if page loaded properly
        if "account" in driver.current_url:
            print("✓ Page appears to have loaded (URL contains 'account')")
        else:
            print(f"⚠️  Page may not have loaded properly. Current URL: {driver.current_url}")

        # Look for error messages
        error_indicators = ["not found", "error", "invalid", "doesn't exist"]
        for indicator in error_indicators:
            if indicator in body_text.lower():
                print(f"⚠️  Found error indicator: '{indicator}' in page text")
                break

    finally:
        driver.quit()
        print("\n✓ Browser closed")


if __name__ == "__main__":
    wallet = "6dbezpdTzeY9LKaTnENffgegtEv7ENpDAwU4eT3Uy1M7"
    test_solscan_page(wallet)
