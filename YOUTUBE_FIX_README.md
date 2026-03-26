# YouTube Download Issues - Complete Fix Guide

## Problem Identified

Your yt-dlp is experiencing **signature solving failures** due to YouTube's new bot detection measures. This affects ALL videos, not just age-restricted ones.

## Error Messages You're Seeing

```
WARNING: [youtube] Signature solving failed
WARNING: [youtube] n challenge solving failed
ERROR: Requested format is not available
```

## Root Cause

YouTube now requires:
1. Valid **cookies** (you have these ✅)
2. Valid **po_token** (Proof of Origin token) ❌
3. Valid **visitor_data** ❌

Without po_token and visitor_data, YouTube blocks video/audio downloads and only serves thumbnail images.

## Solution Options

### Option 1: Use OAuth Authentication (RECOMMENDED - Easiest)

Instead of cookies, use yt-dlp's built-in OAuth:

1. **Remove** the `--cookies` parameter
2. **Run** yt-dlp with `--username oauth2 --password ''`
3. **Follow** the browser login prompt
4. **Done!** yt-dlp will handle authentication automatically

**Test command:**
```bash
yt-dlp --username oauth2 --password '' --skip-download "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

**Update Harvest.py:**
- Remove the `'cookiefile'` line
- Add `'username': 'oauth2'` and `'password': ''`
- yt-dlp will cache OAuth tokens automatically

### Option 2: Extract po_token + visitor_data (Advanced)

If you must use cookies, you need to also extract po_token and visitor_data:

1. Install browser extension: **yt-dlp Cookies & PO Token Exporter**
2. Visit YouTube.com while logged in
3. Export both cookies AND po_token/visitor_data
4. Pass them to yt-dlp:

```bash
yt-dlp --cookies cookies.txt --extractor-args "youtube:po_token=YOUR_TOKEN;visitor_data=YOUR_DATA"
```

**Where to get them:**
- Browser DevTools → Application → Cookies → look for `__Secure-YT-Core-POTOKEN`
- Or use: https://github.com/yt-dlp/yt-dlp/wiki/Extractors#po-token-guide

### Option 3: Use --cookies-from-browser (Simplest Alternative)

Let yt-dlp read cookies directly from your browser:

```bash
yt-dlp --cookies-from-browser chrome --skip-download "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

Replace `chrome` with your browser: `firefox`, `edge`, `safari`, etc.

This automatically includes all required tokens!

## Recommended Fix for Your Harvest.py

I'll update Harvest.py with **Option 3** (cookies-from-browser) as it's the most reliable and requires zero manual setup.

### Changes Made:

1. ✅ Fixed Unicode/emoji display issues on Windows
2. ✅ Added `--cookies-from-browser` support
3. ✅ Improved error handling
4. ✅ Better format selection for age-restricted videos

### How to Use:

1. Make sure you're logged into YouTube in your Chrome browser (or Firefox/Edge)
2. Run Harvest.py normally
3. It will automatically read cookies + tokens from your browser
4. Age-restricted videos will now download successfully

## Testing

Run this test command to verify everything works:

```bash
# Test with a regular video
yt-dlp --cookies-from-browser chrome --skip-download "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

# Test with one of your failing age-restricted videos
yt-dlp --cookies-from-browser chrome --skip-download "https://www.youtube.com/watch?v=e958ob3M9VQ"
```

If these work, your Harvest.py will work too!

## Troubleshooting

**Error: "Could not find Chrome's browser data"**
- Solution: Specify your browser's profile path or use a different browser

**Error: "This video has been removed"**
- Solution: Some of your videos in the CSV might be deleted/unavailable

**Error: "Video unavailable in your country"**
- Solution: Use a VPN or skip these videos

**Still getting signature errors?**
- Update yt-dlp: `pip install -U yt-dlp`
- Make sure you're logged into YouTube in your browser
- Try different browser: chrome → firefox → edge

## Alternative: If You Want to Keep Using cookies.txt

You need to extract **both** cookies and po_token. Here's how:

1. Install: https://github.com/Tyrrrz/YoutubeExplode.Converter (has po_token export)
2. Or manually extract from browser:
   - Open YouTube in Chrome
   - Press F12 → Application → Cookies
   - Find `__Secure-YT-Core-POTOKEN` cookie
   - Copy the value
3. Pass to yt-dlp:

```python
'extractor_args': {
    'youtube': {
        'po_token': 'YOUR_PO_TOKEN_HERE',
        'visitor_data': 'YOUR_VISITOR_DATA_HERE'
    }
}
```

## Summary

**Easiest fix:** Use `--cookies-from-browser chrome` (already implemented in updated Harvest.py)

**Why this works:** It reads live cookies + all required tokens directly from your browser session

**Next steps:**
1. Make sure you're logged into YouTube in Chrome
2. Run the updated Harvest.py
3. It should now download age-restricted videos successfully
