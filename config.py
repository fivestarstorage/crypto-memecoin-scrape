"""Configuration settings for the memecoin scraper."""
import os
from dotenv import load_dotenv

load_dotenv()

# Browser configuration
HEADLESS_MODE = os.getenv('HEADLESS_MODE', 'True').lower() == 'true'  # Default to headless
BROWSER_TIMEOUT = int(os.getenv('BROWSER_TIMEOUT', '30'))

# DEXScreener URLs
DEXSCREENER_BASE_URL = "https://dexscreener.com"

# Filter criteria
MIN_LIQUIDITY = float(os.getenv('MIN_LIQUIDITY', '10000'))
MIN_MARKET_CAP = float(os.getenv('MIN_MARKET_CAP', '20000'))
MAX_MARKET_CAP = float(os.getenv('MAX_MARKET_CAP', '200000'))
MIN_24H_VOLUME = float(os.getenv('MIN_24H_VOLUME', '45000'))

# Analysis thresholds
REQUIRED_LOCKED_LIQUIDITY = float(os.getenv('REQUIRED_LOCKED_LIQUIDITY', '100'))
MAX_TOP_HOLDERS_COUNT = int(os.getenv('MAX_TOP_HOLDERS_COUNT', '6'))
MAX_TOP_HOLDERS_PERCENTAGE = float(os.getenv('MAX_TOP_HOLDERS_PERCENTAGE', '30'))
MIN_BUYER_SELLER_RATIO = float(os.getenv('MIN_BUYER_SELLER_RATIO', '70'))

# Output directories
RESULTS_DIR = "results"
SCREENSHOTS_DIR = "screenshots"

