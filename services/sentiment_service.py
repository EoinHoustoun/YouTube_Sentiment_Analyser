"""
ML-based sentiment and emotion analysis using HuggingFace Transformers.

Models (lazy-loaded on first use):
  Sentiment: cardiffnlp/twitter-roberta-base-sentiment-latest
             Labels → Negative | Neutral | Positive
  Emotion  : j-hartmann/emotion-english-distilroberta-base
             Labels → anger | disgust | fear | joy | neutral | sadness | surprise
"""
from __future__ import annotations

import logging
import re
from collections import Counter
from typing import Any

logger = logging.getLogger(__name__)

# Words excluded from word-cloud generation
_STOP_WORDS = frozenset({
    "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
    "of", "with", "by", "from", "is", "was", "are", "were", "be", "been",
    "being", "have", "has", "had", "do", "does", "did", "will", "would",
    "could", "should", "may", "might", "shall", "can", "this", "that",
    "these", "those", "it", "its", "i", "me", "my", "we", "our", "you",
    "your", "he", "him", "his", "she", "her", "they", "them", "their",
    "what", "which", "who", "when", "where", "why", "how", "all", "both",
    "each", "more", "most", "other", "some", "such", "no", "not", "only",
    "same", "so", "than", "too", "very", "just", "about", "up", "out",
    "if", "as", "into", "get", "got", "also", "like", "im", "ive", "dont",
    "cant", "isnt", "wasnt", "wont", "didnt", "doesnt", "couldnt",
    "wouldnt", "http", "https", "www", "com", "video", "watch", "one",
    "even", "still", "really", "never", "ever", "make", "made", "know",
    "think", "see", "look", "go", "going", "come", "way", "time", "people",
    "man", "guy", "someone", "anyone", "thing", "things", "anything",
    "something", "nothing", "every", "always", "now", "here", "there",
    "then", "well", "back", "take", "give", "let", "put", "new", "good",
    "great", "little", "old", "long", "big", "much", "many", "need",
    "want", "use", "used", "say", "said", "its", "thats", "dont",
})


def _preprocess(text: str) -> str:
    """
    Twitter-style preprocessing recommended by the Cardiff NLP model authors.
    Normalises @mentions and raw URLs before tokenisation.
    """
    tokens = []
    for token in text.split():
        token = "@user" if token.startswith("@") and len(token) > 1 else token
        token = "http" if token.startswith("http") else token
        tokens.append(token)
    return " ".join(tokens)


class SentimentService:
    """
    Lazy-loading wrapper around two HuggingFace pipelines.
    Models are downloaded and cached on first inference call.
    """

    def __init__(self) -> None:
        self._sentiment_pipe = None
        self._emotion_pipe = None

    # ------------------------------------------------------------------
    # Pipeline accessors (lazy-load on first use)
    # ------------------------------------------------------------------

    def _sentiment_pipeline(self):
        if self._sentiment_pipe is None:
            from transformers import pipeline  # noqa: PLC0415

            logger.info("Loading sentiment model (first run — downloading if needed)…")
            self._sentiment_pipe = pipeline(
                "text-classification",
                model="cardiffnlp/twitter-roberta-base-sentiment-latest",
                top_k=None,
                truncation=True,
                max_length=512,
            )
            logger.info("Sentiment model loaded.")
        return self._sentiment_pipe

    def _emotion_pipeline(self):
        if self._emotion_pipe is None:
            from transformers import pipeline  # noqa: PLC0415

            logger.info("Loading emotion model (first run — downloading if needed)…")
            self._emotion_pipe = pipeline(
                "text-classification",
                model="j-hartmann/emotion-english-distilroberta-base",
                top_k=None,
                truncation=True,
                max_length=512,
            )
            logger.info("Emotion model loaded.")
        return self._emotion_pipe

    # ------------------------------------------------------------------
    # Public inference methods
    # ------------------------------------------------------------------

    def analyze_batch(
        self, texts: list[str], batch_size: int = 16
    ) -> list[dict[str, Any]]:
        """
        Run sentiment classification on a list of texts.

        Returns a list of dicts, each containing:
          label       – dominant sentiment ('positive' | 'neutral' | 'negative')
          positive    – probability score for positive
          neutral     – probability score for neutral
          negative    – probability score for negative
          confidence  – score of the dominant label
        """
        pipe = self._sentiment_pipeline()
        raw: list[list[dict]] = []

        for i in range(0, len(texts), batch_size):
            batch = [_preprocess(t) for t in texts[i : i + batch_size]]
            raw.extend(pipe(batch, batch_size=batch_size, truncation=True))

        results = []
        for label_scores in raw:
            scores = {item["label"].lower(): item["score"] for item in label_scores}
            pos = scores.get("positive", 0.0)
            neu = scores.get("neutral", 0.0)
            neg = scores.get("negative", 0.0)

            if pos >= neu and pos >= neg:
                dominant, conf = "positive", pos
            elif neg >= pos and neg >= neu:
                dominant, conf = "negative", neg
            else:
                dominant, conf = "neutral", neu

            results.append(
                {
                    "label": dominant,
                    "positive": pos,
                    "neutral": neu,
                    "negative": neg,
                    "confidence": conf,
                }
            )

        return results

    def analyze_emotions_batch(
        self, texts: list[str], batch_size: int = 16
    ) -> list[dict[str, float]]:
        """
        Run emotion classification on a list of texts.

        Returns a list of dicts mapping emotion name → probability score.
        """
        pipe = self._emotion_pipeline()
        raw: list[list[dict]] = []

        for i in range(0, len(texts), batch_size):
            batch = texts[i : i + batch_size]
            raw.extend(pipe(batch, batch_size=batch_size, truncation=True))

        return [
            {item["label"].lower(): item["score"] for item in label_scores}
            for label_scores in raw
        ]

    # ------------------------------------------------------------------
    # Aggregation helpers
    # ------------------------------------------------------------------

    def compute_overall_sentiment(
        self, sentiments: list[dict[str, Any]]
    ) -> dict[str, Any]:
        """
        Aggregate per-comment sentiments into overall percentages and a
        0-100 engagement health score.
        """
        if not sentiments:
            return {"positive": 0, "negative": 0, "neutral": 0,
                    "health_score": 0, "health_label": "Unknown"}

        total = len(sentiments)
        pos = sum(1 for s in sentiments if s["label"] == "positive")
        neg = sum(1 for s in sentiments if s["label"] == "negative")

        pos_pct = round(pos / total * 100, 1)
        neg_pct = round(neg / total * 100, 1)
        neu_pct = round(100.0 - pos_pct - neg_pct, 1)

        # Health score: reward positive, penalise negative
        raw = (pos_pct * 1.0 + neu_pct * 0.4 - neg_pct * 1.5) / 1.5
        health = max(0, min(100, int(raw)))

        if health >= 75:
            label = "Thriving"
        elif health >= 50:
            label = "Healthy"
        elif health >= 25:
            label = "Mixed"
        else:
            label = "Toxic"

        return {
            "positive": pos_pct,
            "negative": neg_pct,
            "neutral": neu_pct,
            "health_score": health,
            "health_label": label,
        }

    def compute_overall_emotions(
        self, emotions: list[dict[str, float]]
    ) -> dict[str, float]:
        """Average emotion probabilities across all comments → percentages."""
        if not emotions:
            return {}

        keys = ["joy", "anger", "surprise", "sadness", "disgust", "fear", "neutral"]
        totals: dict[str, float] = {k: 0.0 for k in keys}
        for e in emotions:
            for k in keys:
                totals[k] += e.get(k, 0.0)

        count = len(emotions)
        return {k: round(v / count * 100, 1) for k, v in totals.items()}

    def get_top_comments(
        self,
        comments: list[dict],
        sentiments: list[dict[str, Any]],
        n: int = 5,
    ) -> dict[str, list[dict]]:
        """
        Merge comments with their sentiment scores and return top-N in each
        of three categories:
          positive     – highest positive probability
          negative     – highest negative probability
          controversial – high like count + low model confidence (most debated)
        """
        enriched = [{**c, **s} for c, s in zip(comments, sentiments)]

        top_pos = sorted(
            (e for e in enriched if e["label"] == "positive"),
            key=lambda x: x["positive"],
            reverse=True,
        )[:n]

        top_neg = sorted(
            (e for e in enriched if e["label"] == "negative"),
            key=lambda x: x["negative"],
            reverse=True,
        )[:n]

        # Controversial: engagement (likes) × uncertainty (1 − confidence)
        top_con = sorted(
            enriched,
            key=lambda x: (x.get("like_count", 0) + 1) * (1.0 - x["confidence"]),
            reverse=True,
        )[:n]

        return {"positive": top_pos, "negative": top_neg, "controversial": top_con}

    def build_word_cloud_data(
        self, comments: list[dict], sentiments: list[dict[str, Any]]
    ) -> dict[str, list[dict]]:
        """
        Extract word frequencies from positive and negative comments separately.
        Stop words and short tokens are filtered out.
        Returns dicts with keys 'positive' and 'negative', each a list of
        {'word': str, 'count': int} sorted by frequency descending.
        """
        pos_words: list[str] = []
        neg_words: list[str] = []

        for comment, sentiment in zip(comments, sentiments):
            text = comment.get("text", "").lower()
            words = re.findall(r"\b[a-z]{3,}\b", text)
            words = [w for w in words if w not in _STOP_WORDS]

            if sentiment["label"] == "positive":
                pos_words.extend(words)
            elif sentiment["label"] == "negative":
                neg_words.extend(words)

        return {
            "positive": [
                {"word": w, "count": c}
                for w, c in Counter(pos_words).most_common(80)
            ],
            "negative": [
                {"word": w, "count": c}
                for w, c in Counter(neg_words).most_common(80)
            ],
        }


# Module-level singleton — import this everywhere
sentiment_service = SentimentService()
