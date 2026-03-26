"""
YouTube Clip Grouper (The DNA Sequencer)
Uses TF-IDF and Cosine Similarity to group videos based on transcript content.
Outputs a 'grouped_inventory.csv' with Lifetime Value per Clip.
"""

import pandas as pd
import os
import glob
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

# ================= CONFIGURATION =================
TRANSCRIPT_DIR = 'transcript_data/text_output'
CSV_FILE = 'channel_inventory.csv'
OUTPUT_FILE = 'grouped_inventory.csv'
SIMILARITY_THRESHOLD = 0.70  # 85% match = Same Clip

def load_transcripts(df):
    print("📂 Loading transcripts from disk...")
    texts = []
    valid_indices = []
    
    # We iterate through the CSV to keep alignment with metadata
    for idx, row in df.iterrows():
        video_id = str(row['Video_ID'])
        file_path = os.path.join(TRANSCRIPT_DIR, f"{video_id}.txt")
        
        if os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read().strip()
                # Filter out empty or "music only" transcripts
                if len(content) > 30: 
                    texts.append(content)
                    valid_indices.append(idx)
    
    return texts, valid_indices

def main():
    # 1. Load Inventory
    if not os.path.exists(CSV_FILE):
        print("❌ Error: channel_inventory.csv not found.")
        return

    df = pd.read_csv(CSV_FILE)
    print(f"📊 Total Videos in CSV: {len(df)}")
    
    # 2. Load Text Data
    texts, valid_indices = load_transcripts(df)
    
    if not texts:
        print("❌ No transcripts found! Did you run harvest.py?")
        return

    print(f"✅ Successfully loaded {len(texts)} transcripts.")

    # 3. Vectorize (Convert Text to Math)
    print("🧬 Sequencing DNA (Calculating TF-IDF)...")
    vectorizer = TfidfVectorizer(stop_words='english')
    try:
        tfidf_matrix = vectorizer.fit_transform(texts)
    except ValueError:
        print("❌ Error: Not enough text data to analyze.")
        return

    # 4. Compute Similarity Matrix (Heavy Calculation)
    print("🔥 Comparing every clip to every other clip...")
    # This creates a matrix of size N x N. For 3700 videos, it's manageable.
    cosine_sim = cosine_similarity(tfidf_matrix, tfidf_matrix)

    # 5. Grouping Logic
    print("🔗 clustering similar clips...")
    
    # Initialize new columns
    df['SKU_ID'] = -1            # Unique ID for the "Joke"
    df['Is_Original'] = False    # Oldest upload of this joke
    df['SKU_Total_Views'] = 0    # Lifetime value of this joke
    df['Repost_Count'] = 0       # How many times you posted it
    
    sku_counter = 1
    processed_indices = set()

    # We map our list of 'texts' back to the original dataframe via 'valid_indices'
    for i in range(len(valid_indices)):
        df_idx = valid_indices[i]
        
        if df_idx in processed_indices:
            continue
            
        # Start a new Group (SKU)
        current_sku = sku_counter
        sku_counter += 1
        
        # Find matches in the similarity matrix
        # cosine_sim[i] is the array of scores for this video against all others
        # We get indices where score > 0.85
        matches = np.where(cosine_sim[i] > SIMILARITY_THRESHOLD)[0]
        
        # Convert list indices back to DataFrame indices
        matched_df_indices = [valid_indices[m] for m in matches]
        
        # Assign SKU to all these rows
        df.loc[matched_df_indices, 'SKU_ID'] = current_sku
        processed_indices.update(matched_df_indices)

    # 6. Post-Processing (Aggregating Data)
    print("🧮 Calculating Lifetime Value & Identifying Originals...")
    
    # We only look at rows that got assigned a SKU (ones with transcripts)
    sku_groups = df[df['SKU_ID'] != -1].groupby('SKU_ID')
    
    for sku, group in sku_groups:
        # Calculate stats
        total_views = group['View_Count'].sum()
        repost_count = len(group)
        
        # Identify the "Original" (Earliest Publish Date)
        # We sort by date, then by views (tiebreaker)
        group = group.sort_values(by=['Publish_Date', 'View_Count'], ascending=[True, False])
        original_idx = group.index[0]
        
        # Update the main DataFrame
        df.loc[group.index, 'SKU_Total_Views'] = total_views
        df.loc[group.index, 'Repost_Count'] = repost_count
        df.loc[original_idx, 'Is_Original'] = True

    # 7. Save & Report
    df.to_csv(OUTPUT_FILE, index=False)
    
    print("\n" + "="*50)
    print(f"🎉 MISSION ACCOMPLISHED")
    print(f"📦 Total Unique Concepts (SKUs): {sku_counter}")
    print(f"💾 Saved analysis to: {OUTPUT_FILE}")
    print("="*50)
    
    # Show me the money
    print("\n🏆 YOUR TOP 10 ASSETS (Lifetime Value):")
    # Filter for 'Is_Original' so we only show each joke once
    top_assets = df[df['Is_Original'] == True].sort_values('SKU_Total_Views', ascending=False).head(10)
    
    for i, (_, row) in enumerate(top_assets.iterrows()):
        print(f"{i+1}. {row['Title'][:40]}...")
        print(f"   💰 Lifetime Views: {row['SKU_Total_Views']:,.0f}")
        print(f"   🔄 Reposted: {row['Repost_Count']} times")
        print(f"   📅 First Posted: {row['Publish_Date']}")
        print("-" * 30)

if __name__ == "__main__":
    main()