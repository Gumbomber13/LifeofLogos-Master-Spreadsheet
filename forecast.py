"""
Data-Driven Lifecycle & Timing Forecast
Analyzes performance based on TWO factors:
1. Repost Iteration (Is this the 1st, 2nd, or 5th time?)
2. Wait Time (Did we wait 4 months or 12 months?)
"""

import pandas as pd
import numpy as np
from dateutil.relativedelta import relativedelta

# ================= CONFIGURATION =================
VIDEOS_PER_MONTH = 147       # 34 videos/week
RPM = 0.32                   # From your budget file

def get_time_bucket(days):
    if days < 120: return "0-4 Months"
    if days < 240: return "4-8 Months"
    if days < 365: return "8-12 Months"
    return "1+ Years"

def analyze_matrix(df):
    """
    Builds a lookup matrix: (Iteration, TimeBucket) -> Median Multiplier
    Answers: "How long should I wait for the 2nd repost?"
    """
    data_points = []
    
    sku_groups = df.groupby('SKU_ID')
    
    for sku, group in sku_groups:
        if len(group) < 2:
            continue
            
        sorted_group = group.sort_values('Publish_Date')
        
        for i in range(1, len(sorted_group)):
            current = sorted_group.iloc[i]
            prev = sorted_group.iloc[i-1]
            
            # Calculate metrics
            ratio = current['View_Count'] / prev['View_Count'] if prev['View_Count'] > 1000 else 1.0
            gap_days = (pd.to_datetime(current['Publish_Date']) - pd.to_datetime(prev['Publish_Date'])).days
            
            if gap_days < 30: continue # Skip accidental duplicates
            
            data_points.append({
                'Iteration': i, # 1 = First Repost
                'Gap_Days': gap_days,
                'Bucket': get_time_bucket(gap_days),
                'Ratio': ratio
            })
            
    matrix_df = pd.DataFrame(data_points)
    
    if matrix_df.empty:
        return {}, matrix_df

    # Group by Iteration and Bucket to find Median Ratio
    stats = matrix_df.groupby(['Iteration', 'Bucket'])['Ratio'].median().reset_index()
    
    # Convert to Dictionary for fast lookup: dict[(iter, bucket)] = ratio
    lookup = {}
    for _, row in stats.iterrows():
        lookup[(row['Iteration'], row['Bucket'])] = row['Ratio']
        
    return lookup, matrix_df

def run_data_driven_simulation():
    try:
        df = pd.read_csv('grouped_inventory.csv')
        print("✅ Loaded Grouped Inventory")
    except FileNotFoundError:
        print("❌ Error: 'grouped_inventory.csv' not found. Run group_clips.py first.")
        return

    df['Publish_Date'] = pd.to_datetime(df['Publish_Date'])
    df['Sim_Used'] = False
    
    # 1. ANALYZE THE MATRIX
    lookup, raw_data = analyze_matrix(df)
    
    # Calculate Outlier Cap (95th Percentile)
    view_cap_95 = df['View_Count'].quantile(0.95)

    print(f"\n🕰️ OPTIMAL WAIT TIMES (Based on History)")
    print("=" * 70)
    print(f"{'ITERATION':<15} | {'WAIT TIME':<15} | {'PERFORMANCE':<15} | {'STRATEGY'}")
    print("-" * 70)
    
    # Display analysis for first 3 iterations
    buckets = ["4-8 Months", "8-12 Months", "1+ Years"]
    for i in range(1, 4):
        best_ratio = 0
        best_bucket = ""
        
        for b in buckets:
            ratio = lookup.get((i, b), 0)
            if ratio > 0:
                print(f"Repost #{i:<8} | {b:<15} | {ratio:.1%} views")
                if ratio > best_ratio:
                    best_ratio = ratio
                    best_bucket = b
        
        if best_ratio > 0:
            print(f"   👉 BEST STRATEGY: Wait {best_bucket} for Repost #{i}")
            print("-" * 70)

    print(f"\n🔮 12-MONTH FORECAST (Selecting Optimal Maturity)")
    print("=" * 80)
    print(f"{'MONTH':<10} | {'STATUS':<15} | {'TOP PICK (Sample)':<25} | {'AGE':<10} | {'EST. REVENUE':<15}")
    print("-" * 80)

    cursor = pd.to_datetime('today')
    total_revenue = 0
    total_views = 0

    # Simplify DataFrame to "Best Version of Each SKU"
    sku_list = []
    for sku, group in df.groupby('SKU_ID'):
        best_vid = group.sort_values('View_Count', ascending=False).iloc[0]
        sku_list.append({
            'SKU_ID': sku,
            'Title': best_vid['Title'],
            'Best_Views': best_vid['View_Count'],
            'Last_Post_Date': group['Publish_Date'].max(),
            'Current_Posts': len(group)
        })
    
    sim_df = pd.DataFrame(sku_list)

    for _ in range(12):
        month_name = cursor.strftime('%Y-%m')
        
        # Find Eligible (>4 months)
        sim_df['Age_Days'] = (cursor - sim_df['Last_Post_Date']).dt.days
        candidates = sim_df[sim_df['Age_Days'] >= 120].copy()
        
        # Calculate Projected Views based on SPECIFIC Age/Iteration Multiplier
        projected_views_list = []
        for idx, row in candidates.iterrows():
            iter_num = row['Current_Posts'] # Next repost iteration
            bucket = get_time_bucket(row['Age_Days'])
            
            # Lookup multiplier (Default to 0.8 if unknown territory)
            multiplier = lookup.get((iter_num, bucket), 0.8)
            
            # Cap the input view count
            base = min(row['Best_Views'], view_cap_95)
            proj = base * multiplier
            projected_views_list.append(proj)
            
        candidates['Projected_Views'] = projected_views_list
        
        # Pick Top 34 based on what they WILL do, not just what they did
        candidates = candidates.sort_values('Projected_Views', ascending=False)
        picks = candidates.head(VIDEOS_PER_MONTH)
        
        if picks.empty:
            print(f"{month_name:<10} | OUT OF STOCK")
            continue
            
        monthly_val = picks['Projected_Views'].sum()
        monthly_rev = (monthly_val / 1000) * RPM
        
        total_views += monthly_val
        total_revenue += monthly_rev
        
        # Update state
        sim_df.loc[picks.index, 'Last_Post_Date'] = cursor
        sim_df.loc[picks.index, 'Current_Posts'] += 1
        
        top_sample = picks.iloc[0]
        top_title = top_sample['Title'][:23] + ".."
        age_months = int(top_sample['Age_Days'] / 30)
        
        print(f"{month_name:<10} | Full Quota      | {top_title:<25} | {age_months} mo old | ${monthly_rev:,.0f}")
        
        cursor += relativedelta(months=1)

    print("=" * 80)
    print(f"📉 MATRIX-ADJUSTED FORECAST")
    print(f"   (Based on optimal wait times per iteration)")
    print(f"   🌊 Total Views:   {total_views:,.0f}")
    print(f"   💵 Total Revenue: ${total_revenue:,.0f} (Avg: ${total_revenue/12:,.0f}/mo)")
    print("=" * 80)

if __name__ == "__main__":
    run_data_driven_simulation()