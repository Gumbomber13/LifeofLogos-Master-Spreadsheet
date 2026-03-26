# LifeofLogos Master Spreadsheet

YouTube channel analytics and content optimization suite for managing viral content reposts.

## Overview

This system analyzes YouTube channel performance, transcribes content, groups similar videos by content similarity, and forecasts revenue based on optimal repost timing.

## Features

- **Channel Inventory Tracking**: Full and incremental channel scans
- **Audio Transcription**: Automated transcription using Whisper AI
- **Content Similarity Analysis**: TF-IDF clustering to identify content concepts
- **Repost Optimization**: Data-driven timing recommendations
- **Revenue Forecasting**: 12-month projections based on historical performance

## Quick Start

### Prerequisites

```bash
pip install pandas google-api-python-client yt-dlp faster-whisper scikit-learn numpy python-dateutil
```

Also requires:
- ffmpeg (for audio extraction)
- YouTube Data API v3 key
- cookies.txt for YouTube authentication

### Basic Workflow

1. **Initial Channel Scan**:
```bash
python youtube_channel_audit.py
```

2. **Update with New Videos**:
```bash
python Inventoryupdater.py
```

3. **Generate Transcripts**:
```bash
python Harvest.py
```

4. **Analyze Content Similarity**:
```bash
python dna.py
```

5. **Generate Analytics**:
```bash
python Reposting.py
python Lineup.py
python forecast.py
```

## Configuration

Set these variables in the scripts:
- `API_KEY`: Your YouTube Data API key
- `CHANNEL_ID`: Target YouTube channel ID
- `VIDEOS_PER_MONTH`: Publishing quota (default: 147)
- `RPM`: Revenue per 1000 views (default: $0.32)
- `SIMILARITY_THRESHOLD`: Content matching threshold (default: 70%)

## File Structure

```
├── Scripts/
│   ├── youtube_channel_audit.py   # Full channel scan
│   ├── Inventoryupdater.py        # Incremental updates
│   ├── Harvest.py                 # Transcription engine
│   ├── dna.py                     # Content clustering
│   ├── Reposting.py               # Repost timing analysis
│   ├── Lineup.py                  # Sleeping giants selector
│   └── forecast.py                # Revenue forecasting
│
├── Data/
│   ├── channel_inventory.csv      # Video metadata
│   ├── grouped_inventory.csv      # Clustered content
│   └── transcript_data/           # Transcripts
│       └── text_output/
│
└── Documentation/
    ├── CLAUDE.md                   # AI assistant guide
    └── YOUTUBE_FIX_README.md       # Authentication troubleshooting
```

## Key Concepts

### SKU (Stock Keeping Unit)
Each unique content concept gets a SKU_ID. Videos with similar content (>70% similarity) share the same SKU, allowing lifetime value tracking across reposts.

### Performance Metrics
- **Views Per Day**: Daily view velocity
- **Engagement Rate**: (Likes + Comments) / Views
- **SKU Total Views**: Cumulative views across all reposts
- **Performance Ratio**: Repost performance vs. original

### Optimal Timing
Based on historical data:
- Repost #2: Wait 4-8 months
- Repost #3: Wait 8-12 months
- Repost #4+: Wait 12+ months

## Troubleshooting

**API Quota Exceeded**: Wait 24 hours or request quota increase

**Transcription Slow**: Switch to "tiny" Whisper model or enable GPU

**YouTube Authentication**: See YOUTUBE_FIX_README.md for cookies/OAuth setup

**Empty Transcripts**: Check cookies.txt and ensure videos have audio

## License

This project is for educational and analytical purposes. Respect YouTube's Terms of Service and content creator rights.

## Contributing

Pull requests are welcome. For major changes, please open an issue first.