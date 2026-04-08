"""
Configuration module — loads environment variables and exposes app settings.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Flask
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-change-in-production")
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"

    # YouTube Data API v3
    YOUTUBE_API_KEY: str = os.getenv("YOUTUBE_API_KEY", "")

    # ML analysis
    MAX_COMMENTS: int = int(os.getenv("MAX_COMMENTS", "200"))
    SENTIMENT_BATCH_SIZE: int = int(os.getenv("SENTIMENT_BATCH_SIZE", "16"))

    # Demo mode activates automatically when no API key is configured
    DEMO_MODE: bool = not bool(YOUTUBE_API_KEY)

    # Model IDs (override via env to use alternative models)
    SENTIMENT_MODEL: str = os.getenv(
        "SENTIMENT_MODEL",
        "cardiffnlp/twitter-roberta-base-sentiment-latest",
    )
    EMOTION_MODEL: str = os.getenv(
        "EMOTION_MODEL",
        "j-hartmann/emotion-english-distilroberta-base",
    )
