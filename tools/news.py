import xml.etree.ElementTree as ET
from urllib.parse import quote

import requests


def _fetch_rss_feed(url, limit):
    """
    Fetch and parse a Google News RSS feed.

    Args:
        url: RSS feed URL
        limit: Maximum number of headlines to return

    Returns:
        List of headline dictionaries, or an error dictionary
    """

    try:
        response = requests.get(
            url,
            timeout=15,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
            }
        )
        response.raise_for_status()

        root = ET.fromstring(response.content)

        headlines = []

        for item in root.findall(".//item")[:limit]:
            headlines.append({
                "title": item.findtext("title", ""),
                "url": item.findtext("link", ""),
                "published": item.findtext("pubDate", ""),
                "source": item.findtext("source", "")
            })

        return headlines

    except Exception as e:
        return {
            "error": f"News fetch failed: {str(e)}",
            "headlines": []
        }


def get_top_headlines(limit=10):
    """
    Get the top news headlines.

    Args:
        limit: Number of headlines to return

    Returns:
        List of headline dictionaries
    """

    url = (
        "https://news.google.com/rss"
        "?hl=en-US&gl=US&ceid=US:en"
    )

    return _fetch_rss_feed(url, limit)


def get_topic_news(query, limit=5):
    """
    Get news headlines for a specific topic.

    Args:
        query: Topic to search for
        limit: Number of headlines to return

    Returns:
        List of headline dictionaries
    """

    url = (
        "https://news.google.com/rss/search"
        f"?q={quote(query)}&hl=en-US&gl=US&ceid=US:en"
    )

    return _fetch_rss_feed(url, limit)
