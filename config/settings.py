from pathlib import Path

# ==========================================================
# AI SETTINGS
# ==========================================================

MODEL = "qwen3:8b"

# False = faster normal answers.
# True = deeper reasoning.
THINKING_ENABLED = False

# ==========================================================
# PROJECT PATHS
# ==========================================================

BASE_DIR = Path(__file__).resolve().parent.parent

CREDENTIALS_FILE = BASE_DIR / "credentials.json"
TOKEN_FILE = BASE_DIR / "token.json"

# ==========================================================
# GMAIL SETTINGS
# ==========================================================

GMAIL_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.send"
]

DEFAULT_EMAIL_COUNT = 10
MAX_EMAIL_COUNT = 50

# Avoid sending extremely long emails to the model.
MAX_SUMMARY_BODY_LENGTH = 12_000

# ==========================================================
# BACKGROUND MONITORING SETTINGS
# ==========================================================

# Seconds between email checks in background mode (default: 5 minutes)
# Set to 30 for testing, 300 for production
EMAIL_CHECK_INTERVAL = 200

# Only check emails received within this many hours (default: 2 hours)
# This prevents alerting on old emails
MAX_EMAIL_AGE_HOURS = 2

# Keywords that mark emails as urgent (conservative list)
# AI analysis will handle context for time-sensitive content
URGENT_KEYWORDS = [
    "urgent",
    "emergency",
    "asap",
    "immediately",
    "critical"
]

# Enable system tray icon in background mode
ENABLE_TRAY_ICON = True

# ==========================================================
# GOOGLE CALENDAR SETTINGS
# ==========================================================

CALENDAR_SCOPES = [
    "https://www.googleapis.com/auth/calendar.readonly"
]

CALENDAR_TOKEN_FILE = BASE_DIR / "token_calendar.json"

# ==========================================================
# YOUTUBE SETTINGS
# ==========================================================

YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.readonly"
]

YOUTUBE_TOKEN_FILE = BASE_DIR / "token_youtube.json"

# ==========================================================
# NEWS MONITORING SETTINGS (background mode)
# ==========================================================

# Check for important news while running in background
NEWS_CHECK_ENABLED = True

# Seconds between news checks (default: 1 hour)
NEWS_CHECK_INTERVAL = 3600

# Number of top headlines to fetch per check
NEWS_MAX_HEADLINES = 15

# ==========================================================
# BRIEFING SETTINGS
# ==========================================================

# Number of news headlines in the morning briefing
BRIEFING_NEWS_COUNT = 10

# Number of inbox emails to summarize in the briefing
BRIEFING_EMAIL_COUNT = 10

# Days ahead to look for upcoming events/deadlines
BRIEFING_UPCOMING_DAYS = 7

# ==========================================================
# WEB SEARCH SETTINGS
# ==========================================================

# Web search provider (duckduckgo, google, bing)
# DuckDuckGo doesn't require an API key
WEB_SEARCH_PROVIDER = "duckduckgo"

# Maximum web search results to return
MAX_WEB_SEARCH_RESULTS = 10

# Maximum characters to read from a web page
MAX_WEB_PAGE_LENGTH = 10000

# Web request timeout in seconds
WEB_REQUEST_TIMEOUT = 15

# ==========================================================
# EMAIL SIGNATURE SETTINGS
# ==========================================================

# Your name for email signatures
USER_NAME = "Caleb"

# Email signature format
# Use {name} as a placeholder for your name
# Examples: "Thanks, {name}", "Best regards, {name}", "Regards, {name}"
EMAIL_SIGNATURE = "Thanks, {name}"

# Whether to indicate the email was sent via JARVIS
# If True, signature will be: "Thanks, {name} (Sent via JARVIS)"
# If False, signature will be: "Thanks, {name}"
INDICATE_JARVIS_SENT = True

# ==========================================================
# DISCORD BOT SETTINGS (optional)
# ==========================================================

# Bot token from https://discord.com/developers/applications
# Leave empty to disable the Discord bot
DISCORD_BOT_TOKEN = ""

# Optional: only respond to this Discord user ID (your user ID)
# Set to 0 to allow anyone who DMs the bot
DISCORD_ALLOWED_USER_ID = 0

# ==========================================================
# VOICE SETTINGS
# ==========================================================

# Enable voice mode by default
VOICE_ENABLED = False

# Speech-to-Text settings
STT_MODEL = "base"  # tiny, base, small, medium, large
STT_LANGUAGE = "en"  # Language code

# Text-to-Speech settings
TTS_VOICE_INDEX = 0  # Index of voice to use (0 = default)
TTS_RATE = 150  # Speech rate (words per minute)
TTS_VOLUME = 1.0  # Volume level (0.0 to 1.0)

# ==========================================================
# CONVERSATION SETTINGS
# ==========================================================

# Maximum messages kept in the main conversation loop
MAX_CONVERSATION_MESSAGES = 25

# Maximum recent messages sent to the agent per request
MAX_AGENT_HISTORY_MESSAGES = 12

# ==========================================================
# MEMORY SETTINGS
# ==========================================================

# Enable long-term memory system
MEMORY_ENABLED = True

# Importance threshold for storing memories (0-5 scale)
# Only memories scoring >= this threshold will be stored
MEMORY_IMPORTANCE_THRESHOLD = 4

# Maximum number of memories to store
MAX_MEMORIES = 1000

# Maximum number of memories to retrieve for context
MAX_MEMORY_RESULTS = 5

# Maximum tokens for memory context in prompts
MAX_MEMORY_CONTEXT_TOKENS = 500

# Number of workflow observations required before learning
WORKFLOW_OBSERVATION_THRESHOLD = 3

# Enable debug mode for memory operations (shows evaluation decisions)
MEMORY_DEBUG_MODE = True