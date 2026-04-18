import os
import time
import threading
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import feedparser
from flask import Flask, jsonify, render_template

app = Flask(__name__)

NEWS_FEEDS = [
    "https://news.google.com/rss/search?q=NRL+rugby+league&hl=en-AU&gl=AU&ceid=AU:en",
    "https://www.nrl.com/news/rss",
]

REFRESH_INTERVAL_SECONDS = int(os.environ.get("REFRESH_INTERVAL_SECONDS", "120"))

_cache_lock = threading.Lock()
_cache = {"items": [], "fetched_at": None}


def _parse_published(entry):
    for key in ("published", "updated", "pubDate"):
        value = entry.get(key)
        if not value:
            continue
        try:
            return parsedate_to_datetime(value).astimezone(timezone.utc)
        except (TypeError, ValueError):
            continue
    return None


def fetch_news():
    seen_links = set()
    items = []
    for url in NEWS_FEEDS:
        parsed = feedparser.parse(url)
        for entry in parsed.entries:
            link = entry.get("link")
            if not link or link in seen_links:
                continue
            seen_links.add(link)
            published = _parse_published(entry)
            items.append(
                {
                    "title": entry.get("title", "Untitled"),
                    "link": link,
                    "source": entry.get("source", {}).get("title")
                    or parsed.feed.get("title", "Unknown"),
                    "summary": entry.get("summary", ""),
                    "published": published.isoformat() if published else None,
                    "published_ts": published.timestamp() if published else 0,
                }
            )
    items.sort(key=lambda x: x["published_ts"], reverse=True)
    return items


def _refresh_cache():
    try:
        items = fetch_news()
        with _cache_lock:
            _cache["items"] = items
            _cache["fetched_at"] = datetime.now(timezone.utc).isoformat()
    except Exception as exc:
        app.logger.exception("Failed to refresh NRL news feed: %s", exc)


def _background_refresher():
    while True:
        _refresh_cache()
        time.sleep(REFRESH_INTERVAL_SECONDS)


@app.route("/")
def index():
    return render_template("index.html", refresh_interval=REFRESH_INTERVAL_SECONDS)


@app.route("/api/news")
def api_news():
    with _cache_lock:
        payload = {
            "items": _cache["items"],
            "fetched_at": _cache["fetched_at"],
            "refresh_interval_seconds": REFRESH_INTERVAL_SECONDS,
        }
    if not payload["items"]:
        _refresh_cache()
        with _cache_lock:
            payload = {
                "items": _cache["items"],
                "fetched_at": _cache["fetched_at"],
                "refresh_interval_seconds": REFRESH_INTERVAL_SECONDS,
            }
    return jsonify(payload)


@app.route("/healthz")
def healthz():
    return {"status": "ok"}, 200


def _start_background_thread():
    thread = threading.Thread(target=_background_refresher, daemon=True)
    thread.start()


_start_background_thread()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    app.run(host="0.0.0.0", port=port)
