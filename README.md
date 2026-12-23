# Creator Discovery Dashboard

A small browser-based MVP for discovering creators from public YouTube search results and analyzing text from video titles/descriptions. It also accepts CSV exports for TikTok or other platforms when you have permission to use those data.

## Features

- Search YouTube videos by style, niche, or topic using the official YouTube Data API v3.
- Show creator/channel names, publicly available subscriber counts, video views/likes, publication date, and links.
- Summarize frequent words from video titles and descriptions.
- Import TikTok or other platform data from CSV, including descriptions or transcripts, and analyze common topic words.
- Export results to CSV.

This MVP analyzes metadata and text you provide; it does not download videos, fetch private data, or bypass platform access controls. YouTube may hide subscriber counts. TikTok's official search/research API access is limited, so the app does not automatically scrape TikTok.

## Run locally

Requires Python 3.10+.

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit. Create a YouTube Data API v3 key in Google Cloud and enter it in the app's sidebar. The key is used for API requests and is not written to the project files.

## Run with Docker

```bash
docker build -t creator-discovery-dashboard .
docker run --rm -p 8501:8501 creator-discovery-dashboard
```

Open `http://localhost:8501`. To make it available from any computer, deploy this container to a hosting service you control and configure HTTPS and access protection. Do not publish your API key in the repository.

## TikTok CSV format

Upload a CSV containing any fields you have, such as:

```csv
platform,creator,username,followers,video_url,views,likes,description,transcript
TikTok,Example Creator,example,125000,https://www.tiktok.com/@example/video/123,24000,1800,"Sample video description","Optional transcript"
```

The app displays the provided rows and extracts frequent topic words from columns named `video_title`, `description`, `transcript`, `caption`, or `content`.
