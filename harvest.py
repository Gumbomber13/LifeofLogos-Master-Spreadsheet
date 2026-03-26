"""
YouTube Transcript Database Builder (Stealth Mode)
Downloads audio from YouTube videos and transcribes them using faster-whisper.
Includes Anti-Bot detection features (Cookies + Delays).
"""

import os
import sys
import pandas as pd
import yt_dlp
from faster_whisper import WhisperModel
import logging
from pathlib import Path
import shutil
import time
import random

# Fix Unicode issues on Windows
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

# Setup logging for errors
logging.basicConfig(
    filename='errors.log',
    level=logging.ERROR,
    format='%(asctime)s - %(message)s'
)

def setup_directories():
    """Create necessary directories if they don't exist"""
    directories = [
        'transcript_data',
        'transcript_data/audio_temp',
        'transcript_data/text_output'
    ]
    for directory in directories:
        Path(directory).mkdir(parents=True, exist_ok=True)
    print("✅ Directories created/verified")

def download_audio(video_id, output_template):
    """
    Download audio from YouTube video using browser cookies
    output_template should be: path/to/file/%(id)s.%(ext)s

    NOTE: Due to YouTube's anti-bot measures, some videos may fail.
    This is a YouTube restriction, not a script issue.
    """
    url = f"https://www.youtube.com/watch?v={video_id}"

    class MyLogger:
        def debug(self, msg):
            # For compatibility with youtube-dl, both debug and info are passed into debug
            # You can distinguish them by the prefix '[debug] '
            if msg.startswith('[debug] '):
                pass
            else:
                self.info(msg)

        def info(self, msg):
            # Show download progress
            if 'Downloading' in msg or 'ETA' in msg or '[download]' in msg:
                print(f"   📡 {msg}", flush=True)

        def warning(self, msg):
            print(f"   ⚠️ Warning: {msg}", flush=True)

        def error(self, msg):
            logging.error(msg)
            print(f"   ❌ Error: {msg}", flush=True)

    ydl_opts = {
        # Try multiple format fallbacks for maximum compatibility
        'format': 'bestaudio[ext=m4a]/bestaudio[ext=webm]/bestaudio/best',
        'outtmpl': output_template,
        'logger': MyLogger(),
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        # --- BYPASS AGE RESTRICTIONS: Use alternative player clients ---
        # This works without authentication for most age-restricted videos
        'extractor_args': {
            'youtube': {
                'player_client': ['android', 'web', 'tv_embedded'],
                'player_skip': ['webpage', 'configs'],
                'skip': ['hls', 'dash']
            }
        },
        # --- STEALTH SETTINGS ---
        'sleep_interval': 10,
        'max_sleep_interval': 30,
        'nocheckcertificate': True,
        # --- AGE-RESTRICTION BYPASS ---
        'age_limit': None,
        # --- ERROR HANDLING ---
        'quiet': False,  # Show activity
        'no_warnings': False,  # Show warnings
        'extract_flat': False,
        'ignoreerrors': True,  # Continue on errors instead of crashing
        'socket_timeout': 30,  # Timeout after 30 seconds if stuck
        'retries': 3,  # Retry failed downloads
    }

    try:
        print(f"   🔗 Connecting to YouTube...", flush=True)
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        print(f"   ✅ Download complete!", flush=True)
        return True
    except Exception as e:
        error_msg = str(e)
        logging.error(f"Download failed for {video_id}: {error_msg}")
        print(f"   ❌ Download failed: {error_msg[:100]}", flush=True)
        return False

def transcribe_audio(audio_path, model):
    """Transcribe audio file using faster-whisper"""
    try:
        segments, info = model.transcribe(audio_path, beam_size=5)

        # Combine all segments into full text
        full_text = ""
        for segment in segments:
            full_text += segment.text + " "

        return full_text.strip()
    except Exception as e:
        logging.error(f"Transcription failed for {audio_path}: {str(e)}")
        return None

def main():
    """Main processing function"""
    # 1. Check Prerequisites
    csv_path = 'channel_inventory.csv'
    if not os.path.exists(csv_path):
        print(f"❌ Error: {csv_path} not found!")
        return

    print("ℹ️  Using alternative player clients to bypass age restrictions")
    print("ℹ️  This method works WITHOUT authentication for most videos!")
    print("⚠️  NOTE: A small percentage of videos may still fail - this is normal.")
    print("   The script will automatically skip failed videos and continue.")

    # Setup directories
    setup_directories()

    # Load the CSV
    print("📊 Loading channel inventory...")
    df = pd.read_csv(csv_path)
    total_videos = len(df)
    print(f"   Found {total_videos} videos to process")

    # Initialize the Whisper model
    print("\n🤖 Loading Whisper model...")
    # Note: If you have an NVIDIA GPU, change device="cpu" to device="cuda" and compute_type="float16"
    model = WhisperModel("small", device="cpu", compute_type="int8")
    print("   Model loaded successfully!")

    # Process statistics
    processed = 0
    skipped = 0
    failed = 0

    print("\n🚀 Starting transcription process (Stealth Mode Active)...")
    print("=" * 60)

    for index, row in df.iterrows():
        video_id = row['Video_ID']
        title = str(row.get('Title', 'Unknown'))[:50]

        # Check if already processed
        text_output_path = f'transcript_data/text_output/{video_id}.txt'
        if os.path.exists(text_output_path):
            skipped += 1
            # Update progress every 10 skips just to show life
            if skipped % 50 == 0:
                print(f"⏩ Skipped {skipped} existing files...")
            continue

        # Define Paths
        # We use a template so yt-dlp handles the extension correcty
        output_template = f'transcript_data/audio_temp/{video_id}.%(ext)s'
        expected_audio_path = f'transcript_data/audio_temp/{video_id}.mp3'

        print(f"\n🎬 Processing {index + 1}/{total_videos}: {title}", flush=True)
        print(f"   Video ID: {video_id}", flush=True)

        # Add timestamp for tracking
        import datetime
        start_time = datetime.datetime.now()
        print(f"   ⏰ Started at: {start_time.strftime('%H:%M:%S')}", flush=True)

        if not download_audio(video_id, output_template):
            failed += 1
            print(f"   ❌ Failed to download - moving to next video", flush=True)
            continue

        # Check if audio file was created
        if not os.path.exists(expected_audio_path):
            failed += 1
            logging.error(f"Audio file not created for {video_id}")
            print(f"   ❌ Audio file not found: {expected_audio_path}", flush=True)
            continue

        # Transcribe
        print(f"   🎙️  Transcribing audio (this may take 1-3 minutes)...", flush=True)
        transcript = transcribe_audio(expected_audio_path, model)

        if transcript:
            # Check if transcript is too short (likely music-only)
            if len(transcript) < 30:
                print(f"   ⚠️ Transcript too short ({len(transcript)} chars) - likely music/silent video", flush=True)
                failed += 1
            else:
                # Save transcript
                with open(text_output_path, 'w', encoding='utf-8') as f:
                    f.write(transcript)
                processed += 1

                # Calculate elapsed time
                elapsed = (datetime.datetime.now() - start_time).total_seconds()
                print(f"   ✅ Success! ({int(elapsed)}s total, {len(transcript)} chars)", flush=True)
        else:
            failed += 1
            print(f"   ❌ Transcription failed", flush=True)

        # Cleanup audio file immediately
        try:
            os.remove(expected_audio_path)
            print(f"   🗑️  Cleaned up temp audio file", flush=True)
        except Exception as e:
            print(f"   ⚠️ Could not remove temp file: {e}", flush=True)

    # Final summary
    print("\n" + "=" * 60)
    print("📊 TRANSCRIPTION COMPLETE!")
    print(f"   ✅ Successfully processed: {processed}")
    print(f"   ⏩ Skipped (already done): {skipped}")
    print(f"   ❌ Failed: {failed}")
    
    if failed > 0:
        print(f"\n   ⚠️ Check errors.log for details. If all failed, your cookies might be expired.")

if __name__ == "__main__":
    main()