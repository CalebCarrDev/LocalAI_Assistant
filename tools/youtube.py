from googleapiclient.discovery import build

from config.settings import (
    YOUTUBE_SCOPES,
    YOUTUBE_TOKEN_FILE,
)
from tools.google_auth import get_google_credentials


def get_youtube_service():
    """Build an authenticated YouTube Data API service."""

    credentials = get_google_credentials(
        YOUTUBE_SCOPES,
        YOUTUBE_TOKEN_FILE
    )

    return build("youtube", "v3", credentials=credentials)


def get_channel_stats():
    """
    Get the user's YouTube channel statistics.

    Returns:
        Dictionary with channel name, subscribers, total views,
        and video count.
    """

    service = get_youtube_service()

    response = service.channels().list(
        part="snippet,statistics",
        mine=True
    ).execute()

    items = response.get("items", [])

    if not items:
        return {
            "success": False,
            "error": "No YouTube channel found for this account."
        }

    channel = items[0]
    stats = channel.get("statistics", {})
    snippet = channel.get("snippet", {})

    return {
        "success": True,
        "channel": snippet.get("title", "(Unknown channel)"),
        "subscribers": stats.get("subscriberCount", "0"),
        "total_views": stats.get("viewCount", "0"),
        "video_count": stats.get("videoCount", "0")
    }


def get_latest_videos(max_results=5):
    """
    Get the user's most recent YouTube videos with stats.

    Args:
        max_results: Number of videos to return (max 25)

    Returns:
        List of video dictionaries with title, url, and stats
    """

    max_results = max(1, min(int(max_results), 25))

    service = get_youtube_service()

    # Find the channel's uploads playlist
    channels = service.channels().list(
        part="contentDetails",
        mine=True
    ).execute()

    channel_items = channels.get("items", [])

    if not channel_items:
        return {
            "success": False,
            "error": "No YouTube channel found for this account."
        }

    uploads_playlist = channel_items[0][
        "contentDetails"
    ]["relatedPlaylists"]["uploads"]

    # Get video IDs from the uploads playlist
    playlist = service.playlistItems().list(
        part="snippet",
        playlistId=uploads_playlist,
        maxResults=max_results
    ).execute()

    video_ids = [
        item["snippet"]["resourceId"]["videoId"]
        for item in playlist.get("items", [])
    ]

    if not video_ids:
        return []

    # Get statistics for those videos
    videos = service.videos().list(
        part="snippet,statistics",
        id=",".join(video_ids)
    ).execute()

    results = []

    for video in videos.get("items", []):
        stats = video.get("statistics", {})
        snippet = video.get("snippet", {})

        results.append({
            "title": snippet.get("title", "(Untitled)"),
            "published": snippet.get("publishedAt", ""),
            "url": f"https://youtube.com/watch?v={video['id']}",
            "views": stats.get("viewCount", "0"),
            "likes": stats.get("likeCount", "0"),
            "comments": stats.get("commentCount", "0")
        })

    return results
