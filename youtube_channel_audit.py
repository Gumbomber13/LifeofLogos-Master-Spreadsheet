"""
YouTube Channel Revenue & Repost Audit Script
Efficiently fetches all videos from a channel and analyzes performance metrics
"""

import os
import sys
from datetime import datetime, timezone
import pandas as pd
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
import time

# PASTE YOUR API KEY HERE
API_KEY = "AIzaSyDNLPpmQuIOy6xAUGwgwA9fym2C8Y6b6XE"  # Replace with your actual API key
CHANNEL_ID = "UCNrnx5h8mMjZEQqbbVXVMkA"  # Replace with your channel ID

def get_uploads_playlist_id(youtube, channel_id):
    """Get the uploads playlist ID for a channel"""
    try:
        request = youtube.channels().list(
            part="contentDetails",
            id=channel_id
        )
        response = request.execute()

        if response['items']:
            return response['items'][0]['contentDetails']['relatedPlaylists']['uploads']
        else:
            print(f"No channel found with ID: {channel_id}")
            return None
    except HttpError as e:
        print(f"Error getting channel info: {e}")
        return None

def get_all_video_ids(youtube, playlist_id):
    """Fetch all video IDs from the uploads playlist"""
    video_ids = []
    next_page_token = None
    page_count = 0

    print("Fetching video IDs from uploads playlist...")

    while True:
        try:
            request = youtube.playlistItems().list(
                part="contentDetails",
                playlistId=playlist_id,
                maxResults=50,
                pageToken=next_page_token
            )
            response = request.execute()

            # Extract video IDs
            for item in response.get('items', []):
                video_ids.append(item['contentDetails']['videoId'])

            page_count += 1
            print(f"  Page {page_count}: Found {len(response.get('items', []))} videos (Total: {len(video_ids)})")

            # Check for next page
            next_page_token = response.get('nextPageToken')
            if not next_page_token:
                break

            # Small delay to be respectful to API
            time.sleep(0.1)

        except HttpError as e:
            print(f"Error fetching playlist items: {e}")
            break

    print(f"Total video IDs fetched: {len(video_ids)}")
    return video_ids

def get_video_details_batch(youtube, video_ids):
    """Fetch video details in batches of 50"""
    all_videos = []
    batch_size = 50
    total_batches = (len(video_ids) + batch_size - 1) // batch_size

    print(f"\nFetching video details in {total_batches} batches...")

    for i in range(0, len(video_ids), batch_size):
        batch = video_ids[i:i+batch_size]
        batch_num = (i // batch_size) + 1

        try:
            request = youtube.videos().list(
                part="snippet,statistics,contentDetails",
                id=','.join(batch)
            )
            response = request.execute()

            for video in response.get('items', []):
                video_data = {
                    'Video_ID': video['id'],
                    'Title': video['snippet'].get('title', ''),
                    'Publish_Date': video['snippet'].get('publishedAt', ''),
                    'View_Count': int(video['statistics'].get('viewCount', 0)),
                    'Like_Count': int(video['statistics'].get('likeCount', 0)),
                    'Comment_Count': int(video['statistics'].get('commentCount', 0)),
                    'Duration': video['contentDetails'].get('duration', '')
                }
                all_videos.append(video_data)

            print(f"  Batch {batch_num}/{total_batches}: Fetched {len(response.get('items', []))} videos")

            # Small delay between batches
            time.sleep(0.2)

        except HttpError as e:
            print(f"Error fetching batch {batch_num}: {e}")
            continue

    print(f"Total videos with details fetched: {len(all_videos)}")
    return all_videos

def process_data(videos_data):
    """Convert to DataFrame and add calculated columns"""
    df = pd.DataFrame(videos_data)

    if df.empty:
        return df

    # Convert Publish_Date to datetime and format
    df['Publish_Date'] = pd.to_datetime(df['Publish_Date'])
    df['Publish_Date_Formatted'] = df['Publish_Date'].dt.strftime('%Y-%m-%d')

    # Calculate Days_Live
    today = pd.Timestamp.now(tz=timezone.utc)
    df['Days_Live'] = (today - df['Publish_Date']).dt.days

    # Calculate Views_Per_Day (avoid division by zero)
    df['Views_Per_Day'] = df.apply(
        lambda row: row['View_Count'] / row['Days_Live'] if row['Days_Live'] > 0 else 0,
        axis=1
    ).round(2)

    # Calculate Engagement_Rate (avoid division by zero)
    df['Engagement_Rate'] = df.apply(
        lambda row: ((row['Like_Count'] + row['Comment_Count']) / row['View_Count'] * 100)
        if row['View_Count'] > 0 else 0,
        axis=1
    ).round(3)

    # Select and reorder columns for final output
    final_columns = [
        'Video_ID', 'Title', 'Publish_Date_Formatted', 'View_Count',
        'Like_Count', 'Comment_Count', 'Duration', 'Days_Live',
        'Views_Per_Day', 'Engagement_Rate'
    ]

    # Rename Publish_Date_Formatted to Publish_Date for output
    df = df[final_columns].rename(columns={'Publish_Date_Formatted': 'Publish_Date'})

    # Sort by Views_Per_Day descending to surface high performers
    df = df.sort_values('Views_Per_Day', ascending=False)

    return df

def main():
    """Main execution function"""
    # Check if API key is set
    if API_KEY == "YOUR_API_KEY_HERE":
        print("\n⚠️  Please paste your YouTube API key in the script (line 14)")
        print("   API_KEY = \"your-actual-api-key-here\"")
        return

    if CHANNEL_ID == "YOUR_CHANNEL_ID_HERE":
        print("\n⚠️  Please paste your channel ID in the script (line 15)")
        print("   CHANNEL_ID = \"your-channel-id-here\"")
        print("\n   You can find your channel ID by:")
        print("   1. Going to YouTube Studio")
        print("   2. Click on 'Customization' in the left menu")
        print("   3. Click on 'Basic info'")
        print("   4. Your Channel ID is shown there")
        return

    print("\n🚀 Starting YouTube Channel Audit...")
    print(f"   Channel ID: {CHANNEL_ID}")

    try:
        # Initialize YouTube API
        youtube = build('youtube', 'v3', developerKey=API_KEY)

        # Step 1: Get uploads playlist ID
        print("\n📋 Step 1: Getting uploads playlist ID...")
        uploads_playlist_id = get_uploads_playlist_id(youtube, CHANNEL_ID)
        if not uploads_playlist_id:
            print("Failed to get uploads playlist ID. Please check your channel ID.")
            return
        print(f"   Uploads playlist ID: {uploads_playlist_id}")

        # Step 2: Get all video IDs
        print("\n📹 Step 2: Fetching all video IDs...")
        video_ids = get_all_video_ids(youtube, uploads_playlist_id)
        if not video_ids:
            print("No videos found in the channel.")
            return

        # Step 3: Get video details in batches
        print("\n📊 Step 3: Fetching video details...")
        videos_data = get_video_details_batch(youtube, video_ids)

        # Step 4: Process data and create DataFrame
        print("\n🔄 Step 4: Processing data and calculating metrics...")
        df = process_data(videos_data)

        # Step 5: Save to CSV
        output_file = 'channel_inventory.csv'
        df.to_csv(output_file, index=False, encoding='utf-8-sig')

        print("\n📈 Summary Statistics:")
        print(f"   Total Videos: {len(df)}")
        print(f"   Total Views: {df['View_Count'].sum():,}")
        print(f"   Average Views: {df['View_Count'].mean():,.0f}")
        print(f"   Average Views/Day: {df['Views_Per_Day'].mean():,.2f}")
        print(f"   Average Engagement Rate: {df['Engagement_Rate'].mean():.2f}%")

        print("\n🏆 Top 5 Videos by Views Per Day:")
        top_videos = df.nlargest(5, 'Views_Per_Day')[['Title', 'Views_Per_Day', 'Days_Live']]
        for idx, row in top_videos.iterrows():
            print(f"   • {row['Title'][:50]}... - {row['Views_Per_Day']:.1f} views/day ({row['Days_Live']} days old)")

        print(f"\n✅ Done! Saved to {output_file}")

    except Exception as e:
        print(f"\n❌ An error occurred: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()