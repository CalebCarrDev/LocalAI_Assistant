from brain.model import ask_assistant

from tools.calendar import (
    get_today_events,
    get_upcoming_events,
)
from tools.gmail import get_recent_inbox
from tools.news import get_top_headlines

from memory.retriever import MemoryRetriever

from config.settings import (
    BRIEFING_NEWS_COUNT,
    BRIEFING_EMAIL_COUNT,
    BRIEFING_UPCOMING_DAYS,
)


# ==========================================================
# BRIEFING PROMPT
# ==========================================================

BRIEFING_SYSTEM_PROMPT = """
You are JARVIS, the user's personal AI assistant, delivering a morning briefing.

Using the information provided, write a concise, well-organized briefing with these sections:

1. TODAY'S SCHEDULE - events happening today, with times
2. COMING UP - important events or deadlines in the next week
3. EMAIL - anything that looks urgent or needs attention
4. NEWS - the most important world news, summarized briefly
5. REMINDERS - anything from memory that seems relevant (deadlines, tasks, goals)

Rules:
- Be concise. Use bullet points.
- Lead with what matters most.
- If a section has no information, say so briefly or skip it.
- Do not invent information that isn't in the provided data.
- Keep the whole briefing under 400 words.
"""


# ==========================================================
# DATA GATHERING
# ==========================================================

def _safe_call(func, *args, **kwargs):
    """Call a function and return an empty result on failure."""

    try:
        return func(*args, **kwargs)
    except Exception as e:
        return {"error": str(e)}


def _format_events(events, empty_message="No events"):
    """Format calendar events into readable lines."""

    if isinstance(events, dict):
        return f"Error: {events.get('error', 'unknown error')}"

    if not events:
        return empty_message

    lines = []

    for event in events:
        start = event.get("start", "")
        summary = event.get("summary", "(No title)")
        location = event.get("location", "")

        line = f"- {start}: {summary}"

        if location:
            line += f" ({location})"

        lines.append(line)

    return "\n".join(lines)


def _format_emails(emails):
    """Format email metadata into readable lines."""

    if isinstance(emails, dict):
        return f"Error: {emails.get('error', 'unknown error')}"

    if not emails:
        return "No recent emails found."

    lines = []

    for email in emails[:BRIEFING_EMAIL_COUNT]:
        lines.append(
            f"- {email.get('received', '')}: "
            f"{email.get('subject', '(No subject)')} "
            f"(from {email.get('from', 'unknown')})"
        )

    return "\n".join(lines)


def _format_headlines(headlines):
    """Format news headlines into readable lines."""

    if isinstance(headlines, dict):
        return f"Error: {headlines.get('error', 'unknown error')}"

    if not headlines:
        return "No news available."

    lines = []

    for headline in headlines[:BRIEFING_NEWS_COUNT]:
        title = headline.get("title", "")
        source = headline.get("source", "")

        line = f"- {title}"

        if source:
            line += f" ({source})"

        lines.append(line)

    return "\n".join(lines)


def _format_memories(memories):
    """Format relevant memories into readable lines."""

    if not memories:
        return "No relevant memories found."

    lines = []

    for memory in memories:
        lines.append(f"- {memory.content}")

    return "\n".join(lines)


# ==========================================================
# BRIEFING
# ==========================================================

def gather_briefing_data():
    """
    Collect all data needed for a morning briefing.

    Each source fails independently so one broken integration
    doesn't kill the whole briefing.
    """

    today_events = _safe_call(get_today_events)
    upcoming_events = _safe_call(
        get_upcoming_events,
        days=BRIEFING_UPCOMING_DAYS
    )
    inbox = _safe_call(get_recent_inbox, BRIEFING_EMAIL_COUNT)
    headlines = _safe_call(get_top_headlines, BRIEFING_NEWS_COUNT)

    memories = []

    try:
        retriever = MemoryRetriever()
        memories = retriever.retrieve(
            "deadlines upcoming tasks due dates goals",
            limit=5
        )
    except Exception:
        pass

    return {
        "today_events": today_events,
        "upcoming_events": upcoming_events,
        "inbox": inbox,
        "headlines": headlines,
        "memories": memories
    }


def run_briefing():
    """
    Generate and return a morning briefing string.

    Gathers calendar events, inbox summary, top news,
    and relevant memories, then asks the model to compose
    a readable briefing.
    """

    data = gather_briefing_data()

    context = f"""TODAY'S CALENDAR EVENTS:
{_format_events(data['today_events'], 'No events scheduled today.')}

UPCOMING EVENTS (next {BRIEFING_UPCOMING_DAYS} days):
{_format_events(data['upcoming_events'], 'No upcoming events.')}

RECENT INBOX:
{_format_emails(data['inbox'])}

TOP NEWS HEADLINES:
{_format_headlines(data['headlines'])}

RELEVANT MEMORIES (deadlines, tasks, goals):
{_format_memories(data['memories'])}
"""

    response = ask_assistant([
        {
            "role": "system",
            "content": BRIEFING_SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": context
        }
    ])

    return response
