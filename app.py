"""
Flask application entry point.
Exposes API routes for video analysis and file export.
"""
from __future__ import annotations

import io
import json
import logging
from collections import OrderedDict

import requests
from flask import Flask, jsonify, render_template, request, send_file

from config import Config
from demo_data import DEMO_DATA
from services.report_service import generate_csv, generate_pdf
from services.sentiment_service import sentiment_service
from services.youtube_service import YouTubeService
from utils.helpers import (
    build_timeline_data,
    clean_text,
    format_number,
    parse_youtube_url,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.secret_key = Config.SECRET_KEY

# ---------------------------------------------------------------------------
# In-memory cache: stores the last MAX_CACHE analysis results keyed by video_id.
# Used to serve PDF/CSV export requests without re-running analysis.
# ---------------------------------------------------------------------------
MAX_CACHE = 20
_cache: OrderedDict = OrderedDict()


def _cache_result(video_id: str, data: dict) -> None:
    if video_id in _cache:
        _cache.move_to_end(video_id)
    _cache[video_id] = data
    if len(_cache) > MAX_CACHE:
        _cache.popitem(last=False)


def _get_cached(video_id: str) -> dict | None:
    return _cache.get(video_id)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Landing page with URL input."""
    return render_template("index.html", demo_mode=Config.DEMO_MODE)


@app.route("/results")
def results():
    """Results dashboard page — data is loaded client-side from sessionStorage."""
    return render_template("results.html", demo_mode=Config.DEMO_MODE)


@app.route("/api/analyze", methods=["POST"])
def analyze():
    """
    Accepts a YouTube URL, fetches comments, runs ML analysis,
    caches the result, and returns JSON.
    """
    body = request.get_json(silent=True) or {}
    url = body.get("url", "").strip()

    if not url:
        return jsonify({"error": "Please provide a YouTube URL."}), 400

    video_id = parse_youtube_url(url)
    if not video_id:
        return jsonify(
            {"error": "Invalid YouTube URL. Please check the link and try again."}
        ), 400

    # ---- Demo mode --------------------------------------------------------
    if Config.DEMO_MODE:
        logger.info("Demo mode: returning pre-canned data")
        _cache_result("demo_video", DEMO_DATA)
        return jsonify(DEMO_DATA)

    # ---- Live analysis ----------------------------------------------------
    try:
        yt = YouTubeService(Config.YOUTUBE_API_KEY)

        logger.info("Fetching video info for %s", video_id)
        video_info = yt.get_video_info(video_id)

        logger.info("Fetching comments for %s (max %d)", video_id, Config.MAX_COMMENTS)
        comments = yt.get_comments(video_id, max_comments=Config.MAX_COMMENTS)

        if not comments:
            return jsonify({"error": "No comments found for this video."}), 404

        # Clean texts
        texts = [clean_text(c["text"]) for c in comments]
        # Remove empty strings but keep the indices aligned
        valid_pairs = [(t, c) for t, c in zip(texts, comments) if t.strip()]
        if not valid_pairs:
            return jsonify({"error": "All comments were empty after cleaning."}), 404
        texts, comments = zip(*valid_pairs)
        texts = list(texts)
        comments = list(comments)

        # --- Sentiment analysis ---
        logger.info("Running sentiment analysis on %d comments", len(texts))
        sentiments = sentiment_service.analyze_batch(
            texts, batch_size=Config.SENTIMENT_BATCH_SIZE
        )

        # --- Emotion analysis (first 100 comments for speed) ---
        emotion_sample = texts[:100]
        logger.info("Running emotion analysis on %d comments", len(emotion_sample))
        emotions_raw = sentiment_service.analyze_emotions_batch(
            emotion_sample, batch_size=Config.SENTIMENT_BATCH_SIZE
        )

        # --- Aggregate ---
        overall_sentiment = sentiment_service.compute_overall_sentiment(sentiments)
        overall_emotions = sentiment_service.compute_overall_emotions(emotions_raw)
        top_comments = sentiment_service.get_top_comments(comments, sentiments)
        wordcloud_data = sentiment_service.build_word_cloud_data(comments, sentiments)
        timeline = build_timeline_data(comments)

        result = {
            "video": {
                **video_info,
                "views_formatted": format_number(video_info["views"]),
                "likes_formatted": format_number(video_info["likes"]),
                "comments_formatted": format_number(video_info["comments"]),
            },
            "sentiment": overall_sentiment,
            "emotions": overall_emotions,
            "top_comments": top_comments,
            "wordcloud": wordcloud_data,
            "timeline": timeline,
            "total_analyzed": len(sentiments),
            "is_demo": False,
        }

        _cache_result(video_id, result)
        logger.info("Analysis complete for %s", video_id)
        return jsonify(result)

    except ValueError as exc:
        logger.warning("ValueError for %s: %s", video_id, exc)
        return jsonify({"error": str(exc)}), 400
    except requests.exceptions.RequestException as exc:
        logger.error("Network error: %s", exc)
        return jsonify({"error": "Network error communicating with YouTube. Please try again."}), 503
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error during analysis of %s", video_id)
        return jsonify({"error": "An unexpected error occurred. Please try again."}), 500


@app.route("/api/result/<video_id>")
def get_result(video_id: str):
    """Return a cached analysis result by video ID."""
    data = _get_cached(video_id)
    if data is None:
        return jsonify({"error": "Result not found. Please re-analyze the video."}), 404
    return jsonify(data)


@app.route("/api/demo")
def demo():
    """Return demo data (used by the demo banner button)."""
    _cache_result("demo_video", DEMO_DATA)
    return jsonify(DEMO_DATA)


@app.route("/export/csv")
def export_csv():
    """Download analysis as a CSV file. Requires ?video_id= query param."""
    video_id = request.args.get("video_id", "")
    data = _get_cached(video_id) or _get_cached("demo_video")
    if data is None:
        return jsonify({"error": "No cached result. Please analyze a video first."}), 400

    csv_bytes = generate_csv(data)
    filename = f"sentiment_{video_id or 'demo'}.csv"
    return send_file(
        io.BytesIO(csv_bytes),
        mimetype="text/csv",
        as_attachment=True,
        download_name=filename,
    )


@app.route("/export/pdf")
def export_pdf():
    """Download analysis as a PDF file. Requires ?video_id= query param."""
    video_id = request.args.get("video_id", "")
    data = _get_cached(video_id) or _get_cached("demo_video")
    if data is None:
        return jsonify({"error": "No cached result. Please analyze a video first."}), 400

    pdf_bytes = generate_pdf(data)
    filename = f"sentiment_{video_id or 'demo'}.pdf"
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


if __name__ == "__main__":
    app.run(debug=Config.DEBUG, host="0.0.0.0", port=5000)
