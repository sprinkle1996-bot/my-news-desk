import json
import os
from datetime import datetime, timezone
import feedparser
import requests

FEEDS = {
    "BBC": "https://feeds.bbci.co.uk/news/rss.xml",
    "WSJ": "https://feeds.content.dowjones.io/public/rss/RSSWorldNews",
    "Reuters": "https://news.google.com/rss/search?q=site:reuters.com+when:1d&hl=en-US&gl=US&ceid=US:en",
    "AP": "https://news.google.com/rss/search?q=site:apnews.com+when:1d&hl=en-US&gl=US&ceid=US:en",
    "The Athletic": "https://news.google.com/rss/search?q=site:nytimes.com/athletic+when:1d&hl=en-US&gl=US&ceid=US:en",
}

MAX_PER_SOURCE = 12


def get_archive_url(url: str) -> dict:
    """Check Wayback Machine availability for direct publisher URLs."""
    # Google News RSS uses encoded redirect links that don't match publisher URLs in archive.org
    if "news.google.com" in url:
        return {"available": False, "url": None}

    try:
        resp = requests.get(
            "https://archive.org/wayback/available",
            params={"url": url},
            timeout=5,
        )
        data = resp.json()
        closest = data.get("archived_snapshots", {}).get("closest", {})
        if closest.get("available") and closest.get("url"):
            return {"available": True, "url": closest["url"]}
    except Exception:
        pass

    # Fallback: link to Wayback's calendar/save page for that URL
    return {
        "available": False,
        "url": f"https://web.archive.org/web/*/{url}",
    }


def main():
    articles = []

    for source, feed_url in FEEDS.items():
        parsed = feedparser.parse(feed_url)
        for entry in parsed.entries[:MAX_PER_SOURCE]:
            link = entry.get("link", "")
            published = entry.get("published", "")
            published_ts = 0
            if entry.get("published_parsed"):
                published_ts = int(
                    datetime(*entry.published_parsed[:6], tzinfo=timezone.utc).timestamp()
                )

            archive_info = get_archive_url(link)

            articles.append({
                "source": source,
                "title": entry.get("title", "Untitled"),
                "link": link,
                "published": published,
                "timestamp": published_ts,
                "archive_available": archive_info["available"],
                "archive_url": archive_info["url"],
            })

    # Sort newest first across all outlets
    articles.sort(key=lambda x: x["timestamp"], reverse=True)

    os.makedirs("data", exist_ok=True)
    payload = {
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "articles": articles,
    }

    with open("data/news.json", "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    main()
