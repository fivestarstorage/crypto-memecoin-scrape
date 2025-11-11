#!/usr/bin/env python3
"""Debug script to examine table structure in detail."""
import time
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By


def debug_table_structure(wallet_address: str):
    """Debug the table structure on Solscan."""

    options = uc.ChromeOptions()
    options.add_argument('--headless=new')
    options.add_argument('--no-sandbox')
    options.add_argument('--disable-dev-shm-usage')

    driver = uc.Chrome(options=options, version_main=None)

    try:
        url = f"https://solscan.io/account/{wallet_address}"
        driver.get(url)
        time.sleep(10)

        # Find table rows
        rows = driver.find_elements(By.CSS_SELECTOR, "tbody tr")

        print(f"Found {len(rows)} rows")

        for i, row in enumerate(rows[:5]):  # Check first 5 rows
            cells = row.find_elements(By.TAG_NAME, "td")
            print(f"\nRow {i+1}: {len(cells)} cells")

            for j, cell in enumerate(cells):
                text = cell.text.strip()
                print(f"  Cell {j}: '{text}' (length: {len(text)})")

                # Also check for any child elements
                children = cell.find_elements(By.XPATH, ".//*")
                if children:
                    print(f"    Has {len(children)} child elements:")
                    for k, child in enumerate(children[:3]):  # First 3 children
                        print(f"      Child {k}: {child.tag_name} - '{child.text[:50]}...'")

    finally:
        driver.quit()


if __name__ == "__main__":
    wallet = "6dbezpdTzeY9LKaTnENffgegtEv7ENpDAwU4eT3Uy1M7"
    debug_table_structure(wallet)
