import os
import logging
from Harvest import download_audio

# Setup basic logging
logging.basicConfig(filename='test_harvest.log', level=logging.INFO)

video_id = "e958ob3M9VQ"
output_template = "test_download_%(id)s.%(ext)s"

print(f"Testing Harvest.py download_audio for {video_id}...")
success = download_audio(video_id, output_template)

if success:
    print("✅ Download SUCCESS!")
else:
    print("❌ Download FAILED.")
