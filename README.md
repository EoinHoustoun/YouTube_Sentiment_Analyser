# YouTube Sentiment Analyser

![YouTube Sentiment Analyser](docs/screenshot.png)

**AI-powered YouTube comment sentiment analyser.**  
Paste any YouTube video URL and instantly get a visual dashboard showing whether your audience engagement is positive, negative, or neutral — powered by state-of-the-art HuggingFace transformer models.

---

## Screenshots

> _Add your screenshots here after first run_

| Landing Page | Results Dashboard |
|---|---|
| _(screenshot)_ | _(screenshot)_ |

---

## Features

| Feature | Details |
|---|---|
| **Sentiment analysis** | Per-comment Positive / Neutral / Negative using `cardiffnlp/twitter-roberta-base-sentiment-latest` |
| **Emotion detection** | Joy · Anger · Surprise · Sadness · Disgust · Fear using `j-hartmann/emotion-english-distilroberta-base` |
| **Video metadata** | Thumbnail · title · channel · views · likes · comment count |
| **Engagement health score** | 0–100 score with label: Thriving / Healthy / Mixed / Toxic |
| **Top comments** | Top 5 most positive, negative, and controversial comments |
| **Comment timeline** | Bar chart of comment volume over time |
| **Word cloud** | Most frequent words in positive vs negative comments |
| **Export** | Download full report as PDF or CSV |
| **Demo mode** | Works without an API key using pre-loaded sample data |

---

## Tech Stack

- **Backend**: Python 3.11+ · Flask 3.0
- **Sentiment**: `cardiffnlp/twitter-roberta-base-sentiment-latest` (HuggingFace)
- **Emotions**: `j-hartmann/emotion-english-distilroberta-base` (HuggingFace)
- **YouTube data**: YouTube Data API v3 (REST via `requests`)
- **Frontend**: Vanilla HTML + CSS + JavaScript
- **Charts**: Chart.js 4.x
- **Word cloud**: wordcloud2.js
- **PDF export**: fpdf2

---

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/EoinHoustoun/YouTube_Sentiment_Analyser.git
cd YouTube_Sentiment_Analyser
```

### 2. Create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
```

### 3. Install dependencies

**CPU-only (recommended for most users):**
```bash
pip install torch==2.3.0 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
```

**With CUDA (GPU):**
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and add your YouTube API key (see section below).

### 5. Run the app

```bash
python app.py
```

Open [http://localhost:5000](http://localhost:5000) in your browser.

> **First run note**: On first analysis, the two HuggingFace models (~500 MB total) will be  
> downloaded automatically and cached locally. This only happens once.

---

## Getting a YouTube API Key

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project (or select an existing one)
3. Navigate to **APIs & Services → Library**
4. Search for **YouTube Data API v3** and click **Enable**
5. Go to **APIs & Services → Credentials**
6. Click **Create Credentials → API Key**
7. Copy the key and paste it into your `.env` file:
   ```
   YOUTUBE_API_KEY=AIzaSy...your_key_here
   ```

**Free quota**: 10,000 units/day. One video analysis uses ~3 units (1 for video info + ~2 for comment pages).

---

## Demo Mode

If no `YOUTUBE_API_KEY` is set, the app automatically runs in **Demo Mode** — serving pre-loaded analysis data for a sample video so you can preview the full UI immediately.

A yellow banner appears at the top indicating demo mode is active.

---

## Project Structure

```
YT/
├── app.py                    # Flask entry point and API routes
├── config.py                 # Environment variable loading
├── demo_data.py              # Pre-canned demo dataset
├── requirements.txt
├── .env.example
│
├── services/
│   ├── youtube_service.py    # YouTube Data API v3 wrapper
│   ├── sentiment_service.py  # HuggingFace sentiment + emotion inference
│   └── report_service.py     # CSV and PDF export generation
│
├── utils/
│   └── helpers.py            # URL parsing, text cleaning, number formatting
│
├── templates/
│   ├── index.html            # Landing page (URL input hero)
│   └── results.html          # Results dashboard
│
└── static/
    ├── css/styles.css         # Dark dashboard theme
    └── js/
        ├── main.js            # Form handling, results rendering
        ├── charts.js          # Chart.js chart renderers
        └── wordcloud.js       # wordcloud2.js wrapper
```

---

## API Endpoints

| Method | Path | Description |
|---|---|---|
| `GET` | `/` | Landing page |
| `POST` | `/api/analyze` | Analyse a video URL (JSON body: `{ "url": "..." }`) |
| `GET` | `/results` | Results dashboard page |
| `GET` | `/api/result/<video_id>` | Return cached analysis result |
| `GET` | `/api/demo` | Return demo data |
| `GET` | `/export/csv?video_id=` | Download CSV report |
| `GET` | `/export/pdf?video_id=` | Download PDF report |

---

## Performance Notes

- Analysis of 200 comments typically takes **30–90 seconds** on a CPU.
- On a GPU (CUDA), this drops to ~5–15 seconds.
- Reduce `MAX_COMMENTS` in `.env` for faster results on slower hardware.
- Model downloads (~500 MB) happen once on first run, then are cached by HuggingFace.

---

## Future Roadmap

- [ ] Real-time streaming progress via Server-Sent Events
- [ ] Persistent results database (SQLite / PostgreSQL)
- [ ] Multi-video comparison dashboard
- [ ] Comment thread analysis (replies)
- [ ] Language detection and multilingual sentiment
- [ ] Scheduled monitoring — track sentiment over time
- [ ] Shareable result links
- [ ] Browser extension

---

## Licence

MIT — see `LICENSE` for details.
