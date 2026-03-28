import os
import logging
from mcp.server.fastmcp import FastMCP
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

mcp = FastMCP("youtube-creator-tools")


def _get_youtube_client():
    api_key = os.environ.get("YOUTUBE_API_KEY")
    if not api_key:
        raise ValueError("YOUTUBE_API_KEY environment variable is not set.")
    return build("youtube", "v3", developerKey=api_key)


@mcp.tool()
def search_youtube_creators(
    query: str,
    max_results: int = 10,
    region_code: str = "",
    relevance_language: str = "en",
) -> dict:
    """
    Search YouTube for creator channels relevant to a brand's sponsorship needs.

    Args:
        query: Search query combining brand type, target audience, and content
               direction. Example: "fitness workout supplement review Southeast Asia"
        max_results: Number of results to return (1-25, default 10).
        region_code: ISO 3166-1 alpha-2 country code to bias results.
                     Example: "SG" for Singapore. Leave empty for global.
        relevance_language: ISO 639-1 language code. Default "en".

    Returns:
        dict with 'channels' list containing channel_id, title, description, thumbnail_url
    """
    try:
        youtube = _get_youtube_client()
        search_params = {
            "part": "snippet",
            "q": query,
            "type": "channel",
            "maxResults": min(max_results, 25),
            "relevanceLanguage": relevance_language,
            "order": "relevance",
        }
        if region_code:
            search_params["regionCode"] = region_code

        response = youtube.search().list(**search_params).execute()

        channels = []
        for item in response.get("items", []):
            snippet = item.get("snippet", {})
            channels.append({
                "channel_id": item["id"].get("channelId", ""),
                "title": snippet.get("title", ""),
                "description": snippet.get("description", ""),
                "thumbnail_url": snippet.get("thumbnails", {}).get("high", {}).get("url", ""),
                "published_at": snippet.get("publishedAt", ""),
            })

        return {
            "total_results": response.get("pageInfo", {}).get("totalResults", 0),
            "channels": channels,
        }
    except HttpError as e:
        logger.error(f"YouTube API error: {e}")
        return {"error": f"YouTube API error: {e.resp.status} - {e.content.decode()}"}
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return {"error": str(e)}


@mcp.tool()
def get_channel_details(channel_id: str) -> dict:
    """
    Get detailed statistics and metadata for a specific YouTube channel.

    Args:
        channel_id: The YouTube channel ID (e.g., "UC..." format).

    Returns:
        dict with title, description, subscriber_count, video_count,
        view_count, country, topics, channel_url
    """
    try:
        youtube = _get_youtube_client()
        response = youtube.channels().list(
            part="snippet,statistics,brandingSettings,topicDetails",
            id=channel_id,
        ).execute()

        items = response.get("items", [])
        if not items:
            return {"error": f"No channel found with ID: {channel_id}"}

        channel = items[0]
        snippet = channel.get("snippet", {})
        stats = channel.get("statistics", {})
        branding = channel.get("brandingSettings", {}).get("channel", {})
        topics = channel.get("topicDetails", {}).get("topicCategories", [])
        topic_names = [t.split("/")[-1].replace("_", " ") for t in topics]

        return {
            "channel_id": channel_id,
            "title": snippet.get("title", ""),
            "description": snippet.get("description", ""),
            "custom_url": snippet.get("customUrl", ""),
            "country": snippet.get("country", "Unknown"),
            "created_at": snippet.get("publishedAt", ""),
            "subscriber_count": int(stats.get("subscriberCount", 0)),
            "video_count": int(stats.get("videoCount", 0)),
            "total_view_count": int(stats.get("viewCount", 0)),
            "thumbnail_url": snippet.get("thumbnails", {}).get("high", {}).get("url", ""),
            "keywords": branding.get("keywords", ""),
            "topics": topic_names,
            "channel_url": f"https://www.youtube.com/channel/{channel_id}",
        }
    except HttpError as e:
        logger.error(f"YouTube API error: {e}")
        return {"error": f"YouTube API error: {e.resp.status} - {e.content.decode()}"}
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return {"error": str(e)}


@mcp.tool()
def get_channel_videos(channel_id: str, max_results: int = 5) -> dict:
    """
    Get recent videos from a YouTube channel to assess content and engagement.

    Args:
        channel_id: The YouTube channel ID.
        max_results: Number of recent videos to return (1-10, default 5).

    Returns:
        dict with 'videos' list containing video_id, title, view_count,
        like_count, comment_count, video_url
    """
    try:
        youtube = _get_youtube_client()
        search_response = youtube.search().list(
            part="snippet",
            channelId=channel_id,
            type="video",
            order="date",
            maxResults=min(max_results, 10),
        ).execute()

        video_ids = [
            item["id"]["videoId"]
            for item in search_response.get("items", [])
            if item["id"].get("videoId")
        ]

        if not video_ids:
            return {"videos": [], "message": "No recent videos found."}

        videos_response = youtube.videos().list(
            part="snippet,statistics",
            id=",".join(video_ids),
        ).execute()

        videos = []
        for item in videos_response.get("items", []):
            snippet = item.get("snippet", {})
            stats = item.get("statistics", {})
            vid_id = item["id"]
            videos.append({
                "video_id": vid_id,
                "title": snippet.get("title", ""),
                "description": snippet.get("description", "")[:300],
                "published_at": snippet.get("publishedAt", ""),
                "view_count": int(stats.get("viewCount", 0)),
                "like_count": int(stats.get("likeCount", 0)),
                "comment_count": int(stats.get("commentCount", 0)),
                "thumbnail_url": snippet.get("thumbnails", {}).get("high", {}).get("url", ""),
                "video_url": f"https://www.youtube.com/watch?v={vid_id}",
            })

        return {"channel_id": channel_id, "videos": videos}
    except HttpError as e:
        logger.error(f"YouTube API error: {e}")
        return {"error": f"YouTube API error: {e.resp.status} - {e.content.decode()}"}
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return {"error": str(e)}


if __name__ == "__main__":
    mcp.run(transport="stdio")
