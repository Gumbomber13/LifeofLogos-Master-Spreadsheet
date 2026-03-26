"""
Random Hit Picker
Selects 6 RANDOM videos that:
1. Have hit 1,000,000+ views at least once.
2. Have NOT been posted in the last 8 months.
"""

import pandas as pd
import random
from datetime import datetime, timedelta

INPUT_FILE = 'grouped_inventory.csv'
MIN_VIEWS = 1_000_000
MIN_AGE_MONTHS = 8
DAYS_IN_MONTH = 30

def get_random_picks():
    try:
        df = pd.read_csv(INPUT_FILE)
    except FileNotFoundError:
        print(f"❌ Error: {INPUT_FILE} not found. Run group_clips.py first.")
        return

    # Convert dates (handle mixed formats)
    df['Publish_Date'] = pd.to_datetime(df['Publish_Date'], format='mixed', utc=True)
    today = pd.Timestamp.now(tz='UTC')
    cutoff_date = today - timedelta(days=MIN_AGE_MONTHS * DAYS_IN_MONTH)

    print(f"🔍 Scanning for clips with >{MIN_VIEWS:,} views not posted since {cutoff_date.strftime('%Y-%m-%d')}...")

    candidates = []

    # Group by SKU to look at the "Concept" history
    for sku_id, group in df.groupby('SKU_ID'):
        # 1. Check Peak Performance
        best_view_count = group['View_Count'].max()
        if best_view_count < MIN_VIEWS:
            continue

        # 2. Check Recency (Last time this joke was told)
        last_post_date = group['Publish_Date'].max()
        if last_post_date > cutoff_date:
            continue

        # If we are here, it's a winner
        # Grab the title from the highest viewed version
        best_version = group.sort_values('View_Count', ascending=False).iloc[0]
        
        candidates.append({
            'SKU': sku_id,
            'Title': best_version['Title'],
            'Best_Views': best_view_count,
            'Last_Post': last_post_date,
            'Days_Ago': (today - last_post_date).days
        })

    # 3. Pick Random 6
    if not candidates:
        print("⚠️ No videos matched your criteria.")
        return

    print(f"✅ Found {len(candidates)} eligible 'Sleeping Giants'. Picking 6 random ones...")
    print("=" * 80)
    
    # Shuffle and Pick
    random.shuffle(candidates)
    picks = candidates[:6]

    for i, row in enumerate(picks):
        title = row['Title'][:40] + ".."
        print(f"{i+1}. {title:<42} | {row['Best_Views']:,.0f} Views | Last: {row['Days_Ago']} days ago")

    print("=" * 80)

if __name__ == "__main__":
    get_random_picks()