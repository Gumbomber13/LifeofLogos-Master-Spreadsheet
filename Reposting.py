"""
Repost Timing Analyzer
Calculates the optimal number of days to wait before reposting a clip.
"""

import pandas as pd
import numpy as np

INPUT_FILE = 'grouped_inventory.csv'

def analyze_reposts():
    try:
        df = pd.read_csv(INPUT_FILE)
    except FileNotFoundError:
        print(f"❌ Error: {INPUT_FILE} not found. Run group_clips.py first.")
        return

    # Filter for SKUs that have been posted more than once
    reposted_skus = df[df['Repost_Count'] > 1]['SKU_ID'].unique()
    
    if len(reposted_skus) == 0:
        print("⚠️ No reposts found in your inventory yet.")
        return

    print(f"📊 Analyzing {len(reposted_skus)} reposted concepts...")
    
    results = []

    for sku in reposted_skus:
        # Get all videos for this SKU, sorted by date
        group = df[df['SKU_ID'] == sku].sort_values('Publish_Date')
        
        # Loop through the reposts (skip the first one)
        for i in range(1, len(group)):
            current_video = group.iloc[i]
            prev_video = group.iloc[i-1]
            
            # Calculate Time Gap
            date_curr = pd.to_datetime(current_video['Publish_Date'])
            date_prev = pd.to_datetime(prev_video['Publish_Date'])
            gap_days = (date_curr - date_prev).days
            
            # Calculate Performance Ratio (Current Views / Previous Views)
            # We add +1 to avoid division by zero
            ratio = (current_video['View_Count'] + 1) / (prev_video['View_Count'] + 1)
            
            results.append({
                'SKU': sku,
                'Gap_Days': gap_days,
                'Ratio': ratio,
                'Views': current_video['View_Count']
            })

    # Create DataFrame from results
    res_df = pd.DataFrame(results)
    
    # Remove "Same Day" duplicates (often errors or cross-posts)
    res_df = res_df[res_df['Gap_Days'] > 0]

    # Define Time Buckets
    bins = [0, 30, 60, 90, 120, 180, 365, 9999]
    labels = ['0-30 Days', '30-60 Days', '60-90 Days', '90-120 Days', '120-180 Days', '6-12 Months', '1+ Years']
    
    res_df['Bucket'] = pd.cut(res_df['Gap_Days'], bins=bins, labels=labels)
    
    # Aggregate Stats
    summary = res_df.groupby('Bucket', observed=False).agg(
        Count=('Ratio', 'count'),
        Avg_Performance=('Ratio', 'mean'),
        Median_Performance=('Ratio', 'median')
    )
    
    # Formatting
    summary['Avg_Performance'] = (summary['Avg_Performance'] * 100).map('{:.1f}%'.format)
    summary['Median_Performance'] = (summary['Median_Performance'] * 100).map('{:.1f}%'.format)
    
    print("\n🏆 OPTIMAL REPOST WAITING PERIOD:")
    print("-" * 60)
    print(summary)
    print("-" * 60)
    print("Interpreting the Data:")
    print("* Avg_Performance > 100%: The repost got MORE views than the previous one.")
    print("* Avg_Performance < 100%: The repost got FEWER views (Diminishing Returns).")

if __name__ == "__main__":
    analyze_reposts()