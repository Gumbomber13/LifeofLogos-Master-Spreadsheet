"""
Cookie Tester for Age-Restricted YouTube Videos
Tests if your cookies.txt file can access age-restricted content
"""

import yt_dlp
import os
import sys

# Fix Unicode issues on Windows
# if sys.platform == 'win32':
#     import codecs
#     sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
#     sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

def test_age_restricted_video():
    """Test downloading an age-restricted video with current cookies"""

    # Test with one of your failing video IDs
    test_video_id = "e958ob3M9VQ"  # From your error log
    url = f"https://www.youtube.com/watch?v={test_video_id}"

    print("=" * 60)
    print("Testing Age-Restricted Video Download")
    print("=" * 60)
    print(f"\nTest Video ID: {test_video_id}")
    print(f"URL: {url}\n")

    # Check if cookies file exists
    cookies_path = os.path.abspath('cookies.txt')
    if not os.path.exists(cookies_path):
        print("❌ ERROR: cookies.txt not found!")
        print(f"   Expected location: {cookies_path}")
        return False

    print(f"✅ Cookies file found: {cookies_path}")
    print(f"   File size: {os.path.getsize(cookies_path) / 1024:.1f} KB\n")

    # Test 1: Try with cookies (your current setup)
    print("Test 1: Downloading with cookies.txt")
    print("-" * 60)

    ydl_opts = {
        'format': 'bestaudio[ext=m4a]/bestaudio[ext=webm]/bestaudio/best',
        'cookiefile': cookies_path,
        'age_limit': None,
        'extractor_args': {'youtube': {'player_client': ['android', 'web']}},
        'quiet': False,
        'no_warnings': False,
        'extract_flat': False,
        'skip_download': True,  # Don't actually download, just test access
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            print(f"\n✅ SUCCESS! Video info extracted:")
            print(f"   Title: {info.get('title', 'Unknown')}")
            print(f"   Duration: {info.get('duration', 0)} seconds")
            print(f"   Age restricted: {info.get('age_limit', 'Unknown')}")
            print(f"   Available formats: {len(info.get('formats', []))}")

            # Check if there are audio formats available
            audio_formats = [f for f in info.get('formats', []) if f.get('acodec') != 'none']
            if audio_formats:
                print(f"   Audio formats available: {len(audio_formats)}")
                print(f"\n✅ Your cookies are WORKING for age-restricted videos!")
                return True
            else:
                print(f"\n⚠️  WARNING: No audio formats found. This might be a format issue.")
                return False

    except Exception as e:
        error_str = str(e)
        print(f"\n❌ FAILED: {error_str}")

        if "Sign in to confirm your age" in error_str:
            print("\n🔑 DIAGNOSIS: Your cookies are NOT authenticated properly")
            print("\n📝 SOLUTION: You need to export fresh cookies from YouTube")
            print("   Follow these steps:")
            print("   1. Install a browser extension like 'Get cookies.txt LOCALLY'")
            print("   2. Go to YouTube.com and make sure you're signed in")
            print("   3. Watch an age-restricted video to confirm you can see it")
            print("   4. Use the extension to export cookies as 'cookies.txt'")
            print("   5. Replace the old cookies.txt file with the new one")
            print("\n   IMPORTANT: The cookies must be from a LOGGED-IN session!")

        elif "Requested format is not available" in error_str:
            print("\n🔧 DIAGNOSIS: Cookies work but format selection issue")
            print("   The script has been updated to handle this.")

        return False

    # Test 2: List available formats
    print("\n" + "=" * 60)
    print("Test 2: Checking available formats")
    print("-" * 60)

    ydl_opts_formats = {
        'cookiefile': cookies_path,
        'age_limit': None,
        'extractor_args': {'youtube': {'player_client': ['android', 'web']}},
        'quiet': True,
        'listformats': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts_formats) as ydl:
            ydl.extract_info(url, download=False)
    except Exception as e:
        print(f"Could not list formats: {e}")

if __name__ == "__main__":
    print("\n🧪 YouTube Cookie Authentication Test\n")
    success = test_age_restricted_video()

    print("\n" + "=" * 60)
    if success:
        print("✅ TEST PASSED - Your cookies are working correctly!")
        print("   If Harvest.py still fails, the issue is elsewhere.")
    else:
        print("❌ TEST FAILED - Please follow the instructions above")
        print("   to export fresh cookies from your browser.")
    print("=" * 60)
