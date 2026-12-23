from tools.gmail import (
    get_recent_inbox,
    list_messages,
    get_email,
    send_email,
    reply_to_email,
    forward_email,
)

from tools.time import get_current_time

from tools.calendar import (
    get_today_events,
    get_upcoming_events,
)

from tools.youtube import (
    get_channel_stats,
    get_latest_videos,
)

from tools.web import (
    search_web,
    read_web_page,
    search_and_summarize,
)

from memory.manager import get_memory_manager
from memory.models import Memory, MemoryType, MemoryCategory


# ==========================================================
# TOOL DEFINITIONS
# ==========================================================

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "gmail_list_inbox",
            "description": (
                "Get the user's newest Gmail inbox emails. "
                "Use this when the user asks to check, review, "
                "see, or inspect their inbox."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "count": {
                        "type": "integer",
                        "description": "Number of emails to retrieve. Maximum 50.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "gmail_search",
            "description": (
                "Search the user's Gmail using Gmail search syntax. "
                "Use this when the user asks to find specific emails."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": (
                            "Gmail search query, such as "
                            "from:google.com, subject:security, "
                            "after:2026/09/01, or is:unread."
                        ),
                    },
                    "count": {
                        "type": "integer",
                        "description": "Number of matching emails to retrieve.",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "gmail_read_email",
            "description": (
                "Read a specific email. "
                "The email can be selected by its number from the "
                "current email list or by Gmail message ID."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "email_index": {
                        "type": "integer",
                        "description": (
                            "The numbered email from the most recent "
                            "email list, starting at 1."
                        ),
                    },
                    "message_id": {
                        "type": "string",
                        "description": "A Gmail message ID if one is already known.",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "gmail_summarize_email",
            "description": (
                "Read and summarize a specific email. "
                "Use this when the user asks what an email is about, "
                "asks for a summary, or asks whether an email is important."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "email_index": {
                        "type": "integer",
                        "description": (
                            "The numbered email from the current email list, "
                            "starting at 1."
                        ),
                    },
                    "message_id": {
                        "type": "string",
                        "description": "A Gmail message ID if already known.",
                    },
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_current_time",
            "description": (
                "Get the current local date and time on the computer. "
                "Use this whenever the user asks what time or date it is."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "gmail_send_email",
            "description": (
                "Send a new email to someone. "
                "Use this when the user asks to send, write, or compose an email."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {
                        "type": "string",
                        "description": "The recipient's email address.",
                    },
                    "subject": {
                        "type": "string",
                        "description": "The email subject line.",
                    },
                    "body": {
                        "type": "string",
                        "description": "The email body content.",
                    },
                    "cc": {
                        "type": "string",
                        "description": "Optional CC recipient email address.",
                    },
                    "bcc": {
                        "type": "string",
                        "description": "Optional BCC recipient email address.",
                    },
                },
                "required": ["to", "subject", "body"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "gmail_reply_email",
            "description": (
                "Reply to an existing email. "
                "Use this when the user asks to reply to an email they've received."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "email_index": {
                        "type": "integer",
                        "description": (
                            "The numbered email from the current email list to reply to, "
                            "starting at 1."
                        ),
                    },
                    "message_id": {
                        "type": "string",
                        "description": "A Gmail message ID if already known.",
                    },
                    "body": {
                        "type": "string",
                        "description": "The reply message content.",
                    },
                    "cc": {
                        "type": "string",
                        "description": "Optional CC recipient email address.",
                    },
                    "bcc": {
                        "type": "string",
                        "description": "Optional BCC recipient email address.",
                    },
                },
                "required": ["body"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "gmail_forward_email",
            "description": (
                "Forward an existing email to someone else. "
                "Use this when the user asks to forward an email."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "email_index": {
                        "type": "integer",
                        "description": (
                            "The numbered email from the current email list to forward, "
                            "starting at 1."
                        ),
                    },
                    "message_id": {
                        "type": "string",
                        "description": "A Gmail message ID if already known.",
                    },
                    "to": {
                        "type": "string",
                        "description": "The recipient's email address to forward to.",
                    },
                    "additional_body": {
                        "type": "string",
                        "description": "Optional additional message to add before the forwarded content.",
                    },
                    "cc": {
                        "type": "string",
                        "description": "Optional CC recipient email address.",
                    },
                    "bcc": {
                        "type": "string",
                        "description": "Optional BCC recipient email address.",
                    },
                },
                "required": ["to"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": (
                "Search the web for information. "
                "Use this when the user asks to search, look up, research, or find information online."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query to search for.",
                    },
                    "num_results": {
                        "type": "integer",
                        "description": "Number of search results to return (default: 5).",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_read_page",
            "description": (
                "Read and extract text content from a web page. "
                "Use this when the user asks to read, summarize, or get information from a specific URL."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "The URL of the web page to read.",
                    },
                    "max_length": {
                        "type": "integer",
                        "description": "Maximum characters to return (default: 5000).",
                    },
                },
                "required": ["url"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "web_search_and_summarize",
            "description": (
                "Search the web and return summarized search results. "
                "Use this when the user wants a quick overview of search results."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search query to search for.",
                    },
                    "num_results": {
                        "type": "integer",
                        "description": "Number of search results to fetch (default: 3).",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calendar_list_events",
            "description": (
                "Get events from the user's Google Calendar. "
                "Use this when the user asks about their schedule, "
                "what's happening today, upcoming events, deadlines, "
                "or anything on their calendar."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "days": {
                        "type": "integer",
                        "description": (
                            "Number of days ahead to look. "
                            "1 = today only, 7 = the upcoming week. "
                            "Default is 1."
                        )
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "youtube_channel_stats",
            "description": (
                "Get the user's YouTube channel statistics: "
                "subscriber count, total views, and video count. "
                "Use this when the user asks about their YouTube channel overall."
            ),
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "youtube_latest_videos",
            "description": (
                "Get the user's most recent YouTube videos with "
                "view, like, and comment counts. "
                "Use this when the user asks how their videos are doing, "
                "about recent uploads, or video performance."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "count": {
                        "type": "integer",
                        "description": (
                            "Number of videos to return. "
                            "Default is 5, maximum is 25."
                        )
                    }
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "memory_store",
            "description": (
                "Store a memory explicitly. Use this when the user asks to remember something. "
                "The memory should be concise and worth remembering long-term."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "The information to remember (concise representation)",
                    },
                    "category": {
                        "type": "string",
                        "description": "Category: preference, personal, project, goal, fact, decision, event, configuration",
                    },
                    "importance": {
                        "type": "integer",
                        "description": "Importance score 0-5 (4-5 for important memories)",
                    },
                },
                "required": ["content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memory_search",
            "description": (
                "Search stored memories. Use this when the user asks what JARVIS remembers "
                "or wants to recall specific information."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Search query to find relevant memories",
                    },
                "category": {
                        "type": "string",
                        "description": "Optional category filter",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memory_forget",
            "description": (
                "Delete or invalidate a memory. Use this when the user asks to forget something "
                "or remove a memory."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Query to identify the memory to forget",
                    },
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memory_list",
            "description": (
                "List all stored memories. Use this when the user asks what JARVIS remembers "
                "or wants to see all memories."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
]


# ==========================================================
# TOOL EXECUTION
# ==========================================================

def _get_email_from_arguments(arguments, listed_emails):
    """
    Resolve an email either by numbered position or message ID.
    """

    email_index = arguments.get("email_index")
    message_id = arguments.get("message_id")

    if email_index is not None:

        if not listed_emails:
            return None, (
                "There is no current email list. "
                "Get the inbox first."
            )

        try:
            email_index = int(email_index)
        except (TypeError, ValueError):
            return None, "The email number must be a number."

        if email_index < 1 or email_index > len(listed_emails):
            return None, (
                f"Email number {email_index} is not available. "
                f"The current list contains {len(listed_emails)} emails."
            )

        selected = listed_emails[email_index - 1]

        return selected, None

    if message_id:
        return {
            "id": message_id
        }, None

    return None, (
        "I need to know which email you mean. "
        "You can refer to it by its number, such as 'the first one'."
    )


def execute_tool(name, arguments, listed_emails):
    """
    Execute one JARVIS tool.

    Returns:
        (result, updated_email_list)
    """

    if arguments is None:
        arguments = {}

    # ======================================================
    # LIST INBOX
    # ======================================================

    if name == "gmail_list_inbox":

        count = arguments.get("count", 10)

        try:
            count = int(count)
        except (TypeError, ValueError):
            count = 10

        count = max(1, min(count, 50))

        emails = get_recent_inbox(count)

        return {
            "success": True,
            "type": "email_list",
            "emails": emails,
        }, emails

    # ======================================================
    # SEARCH
    # ======================================================

    if name == "gmail_search":

        query = arguments.get("query")

        if not query:
            return {
                "success": False,
                "error": "No Gmail search query was provided."
            }, listed_emails

        count = arguments.get("count", 10)

        try:
            count = int(count)
        except (TypeError, ValueError):
            count = 10

        count = max(1, min(count, 50))

        emails = list_messages(query, count)

        return {
            "success": True,
            "type": "email_list",
            "query": query,
            "emails": emails,
        }, emails

    # ======================================================
    # READ EMAIL
    # ======================================================

    if name == "gmail_read_email":

        selected, error = _get_email_from_arguments(
            arguments,
            listed_emails
        )

        if error:
            return {
                "success": False,
                "error": error
            }, listed_emails

        message_id = selected.get("id")

        if not message_id:
            return {
                "success": False,
                "error": "The selected email does not have a Gmail message ID."
            }, listed_emails

        email = get_email(message_id)

        return {
            "success": True,
            "type": "email",
            "email": email,
        }, listed_emails

    # ======================================================
    # SUMMARIZE EMAIL
    # ======================================================

    if name == "gmail_summarize_email":

        selected, error = _get_email_from_arguments(
            arguments,
            listed_emails
        )

        if error:
            return {
                "success": False,
                "error": error
            }, listed_emails

        message_id = selected.get("id")

        if not message_id:
            return {
                "success": False,
                "error": "The selected email does not have a Gmail message ID."
            }, listed_emails

        email = get_email(message_id)

        return {
            "success": True,
            "type": "email_to_summarize",
            "email": email,
        }, listed_emails

    # ======================================================
    # GET CURRENT TIME
    # ======================================================

    if name == "get_current_time":

        time_info = get_current_time()

        return {
            "success": True,
            "type": "time_info",
            "time": time_info
        }, listed_emails

    # ======================================================
    # SEND EMAIL
    # ======================================================

    if name == "gmail_send_email":

        to = arguments.get("to")
        subject = arguments.get("subject")
        body = arguments.get("body")
        cc = arguments.get("cc")
        bcc = arguments.get("bcc")

        if not to or not subject or not body:
            return {
                "success": False,
                "error": "Email requires to, subject, and body."
            }, listed_emails

        result = send_email(to, subject, body, cc, bcc)

        return result, listed_emails

    # ======================================================
    # REPLY EMAIL
    # ======================================================

    if name == "gmail_reply_email":

        selected, error = _get_email_from_arguments(
            arguments,
            listed_emails
        )

        if error:
            return {
                "success": False,
                "error": error
            }, listed_emails

        message_id = selected.get("id")

        if not message_id:
            return {
                "success": False,
                "error": "The selected email does not have a Gmail message ID."
            }, listed_emails

        body = arguments.get("body")
        cc = arguments.get("cc")
        bcc = arguments.get("bcc")

        if not body:
            return {
                "success": False,
                "error": "Reply requires a body message."
            }, listed_emails

        result = reply_to_email(message_id, body, cc, bcc)

        return result, listed_emails

    # ======================================================
    # FORWARD EMAIL
    # ======================================================

    if name == "gmail_forward_email":

        selected, error = _get_email_from_arguments(
            arguments,
            listed_emails
        )

        if error:
            return {
                "success": False,
                "error": error
            }, listed_emails

        message_id = selected.get("id")

        if not message_id:
            return {
                "success": False,
                "error": "The selected email does not have a Gmail message ID."
            }, listed_emails

        to = arguments.get("to")
        additional_body = arguments.get("additional_body")
        cc = arguments.get("cc")
        bcc = arguments.get("bcc")

        if not to:
            return {
                "success": False,
                "error": "Forward requires a recipient (to)."
            }, listed_emails

        result = forward_email(message_id, to, additional_body, cc, bcc)

        return result, listed_emails

    # ======================================================
    # WEB SEARCH
    # ======================================================

    if name == "web_search":

        query = arguments.get("query")
        num_results = arguments.get("num_results", 5)

        if not query:
            return {
                "success": False,
                "error": "Web search requires a query."
            }, listed_emails

        try:
            num_results = int(num_results)
        except (TypeError, ValueError):
            num_results = 5

        num_results = max(1, min(num_results, 10))

        results = search_web(query, num_results)

        return {
            "success": True,
            "type": "web_search_results",
            "query": query,
            "results": results
        }, listed_emails

    # ======================================================
    # WEB READ PAGE
    # ======================================================

    if name == "web_read_page":

        url = arguments.get("url")
        max_length = arguments.get("max_length", 5000)

        if not url:
            return {
                "success": False,
                "error": "Reading a web page requires a URL."
            }, listed_emails

        try:
            max_length = int(max_length)
        except (TypeError, ValueError):
            max_length = 5000

        max_length = max(100, min(max_length, 50000))

        page_content = read_web_page(url, max_length)

        return page_content, listed_emails

    # ======================================================
    # WEB SEARCH AND SUMMARIZE
    # ======================================================

    if name == "web_search_and_summarize":

        query = arguments.get("query")
        num_results = arguments.get("num_results", 3)

        if not query:
            return {
                "success": False,
                "error": "Web search requires a query."
            }, listed_emails

        try:
            num_results = int(num_results)
        except (TypeError, ValueError):
            num_results = 3

        num_results = max(1, min(num_results, 10))

        results = search_and_summarize(query, num_results)

        return results, listed_emails

    # ======================================================
    # CALENDAR EVENTS
    # ======================================================

    if name == "calendar_list_events":

        days = arguments.get("days", 1)

        try:
            days = int(days)
        except (TypeError, ValueError):
            days = 1

        days = max(1, min(days, 30))

        try:
            if days <= 1:
                events = get_today_events()
                period = "today"
            else:
                events = get_upcoming_events(days=days)
                period = f"next {days} days"

            return {
                "success": True,
                "type": "calendar_events",
                "period": period,
                "events": events
            }, listed_emails

        except Exception as e:
            return {
                "success": False,
                "error": f"Calendar error: {str(e)}"
            }, listed_emails

    # ======================================================
    # YOUTUBE CHANNEL STATS
    # ======================================================

    if name == "youtube_channel_stats":

        try:
            stats = get_channel_stats()

            return {
                "success": stats.get("success", True),
                "type": "youtube_channel_stats",
                **stats
            }, listed_emails

        except Exception as e:
            return {
                "success": False,
                "error": f"YouTube error: {str(e)}"
            }, listed_emails

    # ======================================================
    # YOUTUBE LATEST VIDEOS
    # ======================================================

    if name == "youtube_latest_videos":

        count = arguments.get("count", 5)

        try:
            count = int(count)
        except (TypeError, ValueError):
            count = 5

        count = max(1, min(count, 25))

        try:
            videos = get_latest_videos(count)

            if isinstance(videos, dict):
                return videos, listed_emails

            return {
                "success": True,
                "type": "youtube_videos",
                "videos": videos
            }, listed_emails

        except Exception as e:
            return {
                "success": False,
                "error": f"YouTube error: {str(e)}"
            }, listed_emails

    # ======================================================
    # MEMORY STORE
    # ======================================================

    if name == "memory_store":

        content = arguments.get("content")
        category_str = arguments.get("category", "fact")
        importance = arguments.get("importance", 5)

        if not content:
            return {
                "success": False,
                "error": "Memory requires content."
            }, listed_emails

        try:
            importance = int(importance)
        except (TypeError, ValueError):
            importance = 5

        importance = max(0, min(importance, 5))

        # Map category string to enum
        try:
            category = MemoryCategory(category_str.lower())
        except ValueError:
            category = MemoryCategory.FACT

        memory = Memory(
            content=content,
            memory_type=MemoryType.SEMANTIC,
            category=category,
            importance=importance,
            confidence=1.0,
            source="user"
        )

        memory_manager = get_memory_manager()
        success = memory_manager.store(memory)

        if success:
            return {
                "success": True,
                "message": "Memory stored successfully."
            }, listed_emails
        else:
            return {
                "success": False,
                "error": "Memory was not stored (may not meet importance threshold)."
            }, listed_emails

    # ======================================================
    # MEMORY SEARCH
    # ======================================================

    if name == "memory_search":

        query = arguments.get("query")
        category_str = arguments.get("category")

        if not query:
            return {
                "success": False,
                "error": "Memory search requires a query."
            }, listed_emails

        memory_manager = get_memory_manager()

        category = None
        if category_str:
            try:
                category = MemoryCategory(category_str.lower())
            except ValueError:
                pass

        memories = memory_manager.search(
            query=query,
            category=category,
            limit=10
        )

        return {
            "success": True,
            "query": query,
            "count": len(memories),
            "memories": [
                {
                    "content": m.content,
                    "category": m.category.value,
                    "importance": m.importance,
                    "created_at": m.created_at.isoformat()
                }
                for m in memories
            ]
        }, listed_emails

    # ======================================================
    # MEMORY FORGET
    # ======================================================

    if name == "memory_forget":

        query = arguments.get("query")

        if not query:
            return {
                "success": False,
                "error": "Memory forget requires a query."
            }, listed_emails

        memory_manager = get_memory_manager()

        # Search for matching memories
        memories = memory_manager.search(query=query, limit=10)

        if not memories:
            return {
                "success": False,
                "error": "No matching memories found."
            }, listed_emails

        # Delete all matching memories
        deleted_count = 0
        for memory in memories:
            if memory_manager.delete(memory.id):
                deleted_count += 1

        return {
            "success": True,
            "deleted": deleted_count,
            "message": f"Deleted {deleted_count} memories matching '{query}'."
        }, listed_emails

    # ======================================================
    # MEMORY LIST
    # ======================================================

    if name == "memory_list":

        memory_manager = get_memory_manager()
        memories = memory_manager.get_all(active_only=True)

        return {
            "success": True,
            "count": len(memories),
            "memories": [
                {
                    "content": m.content,
                    "category": m.category.value,
                    "importance": m.importance,
                    "created_at": m.created_at.isoformat()
                }
                for m in memories
            ]
        }, listed_emails

    # ======================================================
    # UNKNOWN TOOL
    # ======================================================

    return {
        "success": False,
        "error": f"Unknown tool: {name}"
    }, listed_emails