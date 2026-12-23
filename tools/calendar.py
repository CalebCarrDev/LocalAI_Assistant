from datetime import datetime, timedelta

from googleapiclient.discovery import build

from config.settings import (
    CALENDAR_SCOPES,
    CALENDAR_TOKEN_FILE,
)
from tools.google_auth import get_google_credentials


def get_calendar_service():
    """Build an authenticated Google Calendar service."""

    credentials = get_google_credentials(
        CALENDAR_SCOPES,
        CALENDAR_TOKEN_FILE
    )

    return build("calendar", "v3", credentials=credentials)


def _format_event(event):
    """Convert a Calendar API event into a simple dictionary."""

    start = event.get("start", {})
    end = event.get("end", {})

    start_time = start.get("dateTime") or start.get("date", "")
    end_time = end.get("dateTime") or end.get("date", "")

    return {
        "summary": event.get("summary", "(No title)"),
        "start": start_time,
        "end": end_time,
        "location": event.get("location", ""),
        "description": (event.get("description") or "")[:500],
        "html_link": event.get("htmlLink", "")
    }


def _list_events(time_min, time_max, max_results=20):
    """
    List calendar events between two datetimes.

    Args:
        time_min: Start of the window (timezone-aware datetime)
        time_max: End of the window (timezone-aware datetime)
        max_results: Maximum number of events to return

    Returns:
        List of event dictionaries
    """

    service = get_calendar_service()

    result = service.events().list(
        calendarId="primary",
        timeMin=time_min.isoformat(),
        timeMax=time_max.isoformat(),
        singleEvents=True,
        orderBy="startTime",
        maxResults=max_results
    ).execute()

    return [
        _format_event(event)
        for event in result.get("items", [])
    ]


def get_today_events():
    """Get all events on the user's calendar for today."""

    now = datetime.now().astimezone()
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end_of_day = start_of_day + timedelta(days=1)

    return _list_events(start_of_day, end_of_day)


def get_upcoming_events(days=7, max_results=20):
    """
    Get events from now through the next N days.

    Args:
        days: How many days ahead to look
        max_results: Maximum number of events to return

    Returns:
        List of event dictionaries
    """

    now = datetime.now().astimezone()
    end = now + timedelta(days=days)

    return _list_events(now, end, max_results)
