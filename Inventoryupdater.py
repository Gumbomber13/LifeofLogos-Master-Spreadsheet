"""
Inventory Updater
Fetches ONLY the new videos posted since the last scan and appends them to the master CSV.
"""

import pandas as pd
import os
from googleapiclient.discovery import build
from datetime import datetime, timezone

# ================= CONFIGURATION =================
# PASTE YOUR API KEY HERE
API_KEY = "AIzaSyDNLPpmQuIOy6xAUGwgwA9fym2C8Y6b6XE"

# Your Channel ID (same as in youtube_channel_audit.py)
CHANNEL_ID = "UCNrnx5h8mMjZEQqbbVXVMkA"

CSV_FILE = "channel_inventory.csv"
# =================================================

def get_uploads_playlist_id(youtube, channel_id):
    """Get the uploads playlist ID for a channel"""
    try:
        print(f"🔍 Getting uploads playlist for channel ID: {channel_id}...")
        request = youtube.channels().list(
            part="contentDetails,snippet",
            id=channel_id
        )
        response = request.execute()

        if response['items']:
            channel_title = response['items'][0]['snippet']['title']
            uploads_id = response['items'][0]['contentDetails']['relatedPlaylists']['uploads']
            print(f"   Channel: {channel_title}")
            print(f"   Uploads playlist: {uploads_id}")
            return uploads_id
        else:
            print(f"❌ No channel found with ID: {channel_id}")
            return None
    except Exception as e:
        print(f"❌ Error getting channel info: {e}")
        return None

def main():
    if API_KEY == "YOUR_API_KEY_HERE":
        print("❌ Error: You must paste your API Key into Line 13.")
        return

    # 1. Load Existing Inventory
    if os.path.exists(CSV_FILE):
        try:
            df = pd.read_csv(CSV_FILE)
            df['Publish_Date'] = pd.to_datetime(df['Publish_Date']).dt.tz_localize('UTC')
            existing_ids = set(df['Video_ID'].unique())
            most_recent_date = df['Publish_Date'].max()
            print(f"✅ Loaded inventory: {len(df)} videos currently tracked.")
            print(f"📅 Most recent video: {most_recent_date.strftime('%Y-%m-%d')}")
        except Exception as e:
            print(f"❌ Error reading CSV: {e}")
            return
    else:
        print("⚠️ No inventory found. Creating new.")
        df = pd.DataFrame()
        existing_ids = set()
        most_recent_date = None

    # 2. Connect to YouTube
    youtube = build('youtube', 'v3', developerKey=API_KEY)
    uploads_id = get_uploads_playlist_id(youtube, CHANNEL_ID)

    if not uploads_id:
        print("❌ Could not find uploads playlist.")
        return

    # 3. Fetch New Videos
    print("📥 Checking for new uploads...")
    new_videos = []
    next_page_token = None
    stop_fetching = False
    pages_checked = 0

    while not stop_fetching:
        pages_checked += 1
        print(f"\n🔍 Checking page {pages_checked}...")
        pl_request = youtube.playlistItems().list(
            part="snippet,contentDetails",
            playlistId=uploads_id,
            maxResults=50,
            pageToken=next_page_token
        )
        pl_response = pl_request.execute()

        print(f"   Found {len(pl_response['items'])} videos in this batch")

        vid_ids = []
        for idx, item in enumerate(pl_response['items']):
            vid_id = item['contentDetails']['videoId']
            publish_date = pd.to_datetime(item['snippet']['publishedAt'])

            # Debug: Show first few videos to see what's coming back
            if idx < 3:
                print(f"   Video {idx+1}: {publish_date.strftime('%Y-%m-%d %H:%M')} - {vid_id}")

            # NEW STOP CONDITION: Stop if we've gone back before our most recent known date
            if most_recent_date and publish_date <= most_recent_date:
                # We've reached videos from our last update - safe to stop
                print(f"⏹️ Reached video from {publish_date.strftime('%Y-%m-%d')} (on/before last update). Stopping.")
                stop_fetching = True
                break

            # Only add if it's truly new (not already in our inventory)
            if vid_id not in existing_ids:
                vid_ids.append(vid_id)
            else:
                print(f"⚠️ Found duplicate: {vid_id} from {publish_date.strftime('%Y-%m-%d')} (already in inventory but newer than last update!)")

        if not vid_ids:
            # Continue checking older pages even if this batch had no new videos
            # (in case there are reposts mixed in)
            if not stop_fetching:
                next_page_token = pl_response.get('nextPageToken')
                if not next_page_token:
                    break
                continue
            else:
                break

        # Fetch stats for the new batch
        vid_request = youtube.videos().list(
            part="statistics,snippet,contentDetails",
            id=','.join(vid_ids)
        )
        vid_resp = vid_request.execute()

        for item in vid_resp['items']:
            stats = item['statistics']
            snippet = item['snippet']

            # Calculate basic metrics
            try:
                view_count = int(stats.get('viewCount', 0))
                like_count = int(stats.get('likeCount', 0))
                comment_count = int(stats.get('commentCount', 0))
            except:
                continue # Skip incomplete data

            new_videos.append({
                'Video_ID': item['id'],
                'Title': snippet['title'],
                'Publish_Date': snippet['publishedAt'], # Keep full ISO format
                'View_Count': view_count,
                'Like_Count': like_count,
                'Comment_Count': comment_count,
                'Duration': item['contentDetails']['duration']
            })

        next_page_token = pl_response.get('nextPageToken')
        if not next_page_token:
            break

    # 4. Update CSV
    print(f"\n📄 Checked {pages_checked} pages from YouTube API")

    if new_videos:
        new_df = pd.DataFrame(new_videos)

        # Standardize Date Format (YYYY-MM-DD)
        new_df['Publish_Date'] = pd.to_datetime(new_df['Publish_Date']).dt.strftime('%Y-%m-%d')

        # Append
        updated_df = pd.concat([df, new_df], ignore_index=True)

        # Save
        updated_df.to_csv(CSV_FILE, index=False)
        print(f"\n🎉 Success! Added {len(new_videos)} new videos to {CSV_FILE}.")
        print(f"📊 New Total: {len(updated_df)} videos.")
        print("👉 Next Step: Run 'harvest.py' to get transcripts for these new videos.")
    else:
        print("\n✅ Inventory is already up to date. No new videos found.")

if __name__ == "__main__":
    main()