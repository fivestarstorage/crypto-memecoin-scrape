#!/usr/bin/env python3
"""Main script to run the memecoin scraper."""
import argparse
import os
import pandas as pd
from datetime import datetime
from scraper import DexScreenerScraper
import config


def create_output_directories():
    """Create output directories if they don't exist."""
    os.makedirs(config.RESULTS_DIR, exist_ok=True)
    os.makedirs(config.SCREENSHOTS_DIR, exist_ok=True)


def save_results(analysis_results: list):
    """Save analysis results to CSV files."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Save all analyzed coins
    df_all = pd.DataFrame(analysis_results)
    all_coins_file = os.path.join(config.RESULTS_DIR, f"analysis_log_{timestamp}.csv")
    df_all.to_csv(all_coins_file, index=False)
    print(f"\n📄 All analysis saved to: {all_coins_file}")
    
    # Save only BUY recommendations
    df_buy = df_all[df_all['recommendation'] == 'BUY']
    if len(df_buy) > 0:
        buy_file = os.path.join(config.RESULTS_DIR, f"recommended_coins_{timestamp}.csv")
        df_buy.to_csv(buy_file, index=False)
        print(f"💰 Buy recommendations saved to: {buy_file}")
        
        print("\n" + "="*60)
        print("🎯 BUY RECOMMENDATIONS:")
        print("="*60)
        for _, row in df_buy.iterrows():
            print(f"\n✅ {row['name']}")
            print(f"   URL: {row['url']}")
            print(f"   Liquidity Locked: {row['liquidity_locked']}%")
            print(f"   Top Holders: {row['top_holders_percentage']:.2f}%")
            print(f"   Buyer Ratio: {row['buyer_seller_ratio']:.2f}%")
            print(f"   Audit: {row['audit_status']}")
    else:
        print("\n⚠️  No coins met all criteria for BUY recommendation")
    
    # Print summary statistics
    print("\n" + "="*60)
    print("📊 SUMMARY STATISTICS:")
    print("="*60)
    print(f"Total coins analyzed: {len(df_all)}")
    print(f"Buy recommendations: {len(df_buy)}")
    print(f"Rejected: {len(df_all) - len(df_buy)}")
    
    if len(df_all) > 0:
        print(f"\nRejection reasons:")
        failed_liquidity = len(df_all[df_all['liquidity_locked'] != 100])
        failed_holders = len(df_all[(df_all['liquidity_locked'] == 100) & 
                                     (df_all['top_holders_percentage'] > config.MAX_TOP_HOLDERS_PERCENTAGE)])
        failed_ratio = len(df_all[(df_all['liquidity_locked'] == 100) & 
                                   (df_all['top_holders_percentage'] <= config.MAX_TOP_HOLDERS_PERCENTAGE) &
                                   (df_all['buyer_seller_ratio'] < config.MIN_BUYER_SELLER_RATIO)])
        failed_audit = len(df_all[(df_all['recommendation'] == 'REJECT') & 
                                   (df_all['audit_status'] == 'SKETCHY')])
        
        print(f"  - Failed liquidity lock: {failed_liquidity}")
        print(f"  - Failed holders check: {failed_holders}")
        print(f"  - Failed buyer/seller ratio: {failed_ratio}")
        print(f"  - Failed audit: {failed_audit}")


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(description='Memecoin Scraper for DEXScreener')
    parser.add_argument('--headless', action='store_true', help='Run browser in headless mode')
    parser.add_argument('--max-coins', type=int, default=20, help='Maximum number of coins to analyze')
    args = parser.parse_args()
    
    print("="*60)
    print("🚀 MEMECOIN SCRAPER")
    print("="*60)
    print(f"\n⚙️  Configuration:")
    print(f"   Min Liquidity: ${config.MIN_LIQUIDITY:,.0f}")
    print(f"   Market Cap Range: ${config.MIN_MARKET_CAP:,.0f} - ${config.MAX_MARKET_CAP:,.0f}")
    print(f"   Min 24h Volume: ${config.MIN_24H_VOLUME:,.0f}")
    print(f"   Required Locked Liquidity: {config.REQUIRED_LOCKED_LIQUIDITY}%")
    print(f"   Max Top 10 Holders: {config.MAX_TOP_HOLDERS_PERCENTAGE}%")
    print(f"   Min Buyer Ratio: {config.MIN_BUYER_SELLER_RATIO}%")
    print(f"   Max Coins to Analyze: {args.max_coins}")
    print(f"   Headless Mode: {args.headless}")
    
    create_output_directories()
    
    scraper = DexScreenerScraper(headless=args.headless)
    
    try:
        # Setup browser
        scraper.setup_driver()
        
        # Apply filters
        if not scraper.apply_filters():
            print("❌ Failed to apply filters. Exiting.")
            return
        
        # Get filtered coins
        coin_urls = scraper.get_filtered_coins(max_coins=args.max_coins)
        
        if not coin_urls:
            print("❌ No coins found with the specified filters.")
            return
        
        # Analyze each coin
        analysis_results = []
        for i, coin_url in enumerate(coin_urls, 1):
            print(f"\n{'='*60}")
            print(f"📌 Coin {i}/{len(coin_urls)}")
            print(f"{'='*60}")
            
            try:
                analysis = scraper.analyze_coin(coin_url)
                analysis_results.append(analysis)
            except Exception as e:
                print(f"❌ Error analyzing {coin_url}: {e}")
                continue
        
        # Save results
        if analysis_results:
            save_results(analysis_results)
        else:
            print("\n⚠️  No coins were successfully analyzed")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        scraper.close()
    
    print("\n" + "="*60)
    print("✅ SCRAPER FINISHED")
    print("="*60)


if __name__ == "__main__":
    main()

