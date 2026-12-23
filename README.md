# JARVIS — Local AI Personal Assistant

A fully local, tool-using AI assistant that runs on your own hardware via
[Ollama](https://ollama.com). No cloud APIs for the brain — your conversations
never leave your machine. JARVIS manages your email, calendar, YouTube
analytics, remembers what matters to you, monitors the news in the
background, and can even be reached from Discord.

![Python](https://img.shields.io/badge/python-3.12+-blue)
![Ollama](https://img.shields.io/badge/ollama-qwen3-000000)
![License](https://img.shields.io/badge/license-MIT-green)

## Features

- **Gmail integration** — read, search, summarize, send, reply, and forward
  email with natural language. Urgent-email keyword + AI detection.
- **Google Calendar** — "what's on my schedule today / this week", deadline
  awareness pulled from memory.
- **YouTube Analytics** — channel stats and per-video views/likes/comments
  for your own channel via the YouTube Data API.
- **Morning briefing** (`/briefing`) — schedule, upcoming deadlines, inbox
  highlights, top world news, and relevant memories in one summary.
- **Long-term memory** — SQLite-backed semantic memory with importance
  scoring, deduplication, and automatic extraction of facts, preferences,
  habits, and projects from every conversation.
- **Web search** — DuckDuckGo search and page reading/summarization with no
  API key required.
- **Voice mode** — local speech-to-text (`faster-whisper`) and
  text-to-speech (`pyttsx3`). Toggle with `/voice`.
- **Background mode** (`python main.py --background`) — system-tray
  resident service that watches your inbox for urgent mail and periodically
  scans top news headlines, notifying you only about stories relevant to
  your stored interests.
- **Discord bot** (`python discord_bot.py`) — full assistant access from
  Discord DMs with per-user conversation state.
- **Tool-calling agent loop** — the model decides which tools to invoke,
  executes them, and composes a final answer, with bounded conversation
  history for speed on consumer GPUs.

## Architecture

```
main.py                  Terminal UI loop, commands, voice wiring
agent/
  agent.py               Tool-calling agent loop + JARVIS system prompt
  tools.py               Tool schemas (Ollama format) + dispatch
  briefing.py            Morning briefing composer
brain/
  model.py               Ollama chat / tool-calling / summarization
  prompts.py             System prompts
memory/
  manager.py             Memory CRUD + SQLite persistence
  extractor.py           LLM-based memory extraction after each turn
  retriever.py           Relevance-ranked memory retrieval
  scoring.py             Importance/confidence scoring
  prompts.py             Extraction & consolidation prompts
monitor/
  background_service.py  Service orchestrator + tray icon
  email_monitor.py       Periodic urgent-email scanner
  news_monitor.py        Periodic news scanner with AI relevance filter
  notifications.py       Cross-platform desktop notifications
  tray_icon.py           System tray controls
tools/
  gmail.py               Gmail API (list/read/send/reply/forward)
  calendar.py            Google Calendar API
  youtube.py             YouTube Data API v3
  news.py                Google News RSS
  web.py                 DuckDuckGo search + page reader
  google_auth.py         Shared OAuth helper (per-service token files)
  time.py                Current date/time tool
voice/
  stt.py                 faster-whisper speech-to-text
  tts.py                 pyttsx3 text-to-speech
discord_bot.py           Optional Discord DM interface
phone_webhook.py         Optional Twilio voice webhook (experimental)
config/settings.py       All configuration in one place
```

## Requirements

- Python 3.12+
- [Ollama](https://ollama.com) running locally with a model pulled:

  ```bash
  ollama pull qwen3:8b
  ```

  `qwen3:8b` runs comfortably on an 8 GB GPU. The model name is configurable
  in `config/settings.py`.

- A Google Cloud OAuth client (`credentials.json`) for Gmail, Calendar, and
  YouTube. See **Setup** below.

## Setup

```bash
git clone <your-repo>
cd LocalAI
python -m venv .venv
.venv\Scripts\activate        # Windows
# source .venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
ollama pull qwen3:8b
```

### Google OAuth (Gmail / Calendar / YouTube)

1. Go to [Google Cloud Console](https://console.cloud.google.com) and create
   a project.
2. Enable the **Gmail API**, **Google Calendar API**, and
   **YouTube Data API v3**.
3. Configure the **OAuth consent screen** (External) and add yourself as a
   test user.
4. Create **OAuth 2.0 Client ID** (Desktop app) and download the JSON.
5. Rename it to `credentials.json` and place it in the project root.

The first time each service is used, a browser window opens for
authorization. Tokens are cached in `token*.json` files (git-ignored).

> **Tip:** If your OAuth app is in "Testing" mode, refresh tokens expire
> after 7 days. Publish the app or re-authenticate when needed.

### Optional: Discord bot

1. Create an app at <https://discord.com/developers/applications>
2. Add a Bot and copy its token
3. Enable the **Message Content** privileged gateway intent
4. Set `DISCORD_BOT_TOKEN` in `config/settings.py` (or the
   `DISCORD_BOT_TOKEN` environment variable)
5. Run `python discord_bot.py` and DM the bot

## Usage

```bash
python main.py                  # interactive terminal assistant
python main.py --background     # background monitor + system tray
python discord_bot.py           # Discord interface
```

### Commands

| Command | Description |
|---|---|
| `/help` | Show all commands |
| `/briefing` | Morning briefing: schedule, deadlines, inbox, news |
| `/inbox [n]` | List n newest inbox emails |
| `/all [n]` | List n newest emails across all mail |
| `/search <query>` | Search Gmail |
| `/read <n>` | Read an email from the latest list |
| `/summarize <n>` | AI-summarize an email |
| `/think` | Toggle deeper reasoning mode |
| `/voice` | Toggle voice mode |
| `/clear` | Clear chat history |
| `/exit` | Quit |

You can also just talk naturally — "check my inbox", "what's on my calendar
this week", "how are my YouTube videos doing", "remember that my deadline
is Friday", "send an email to ... saying ...".

## Configuration

Everything lives in `config/settings.py`: model name, thinking mode, email
monitoring intervals, news check frequency, briefing sizes, voice settings,
email signature, and Discord token.

## Design Notes

- **Local-first brain** — Ollama hosts the LLM; only tool calls (Gmail,
  Calendar, etc.) touch external services, each behind its own OAuth scope.
- **Bounded context** — conversation history is capped (`MAX_AGENT_HISTORY_MESSAGES`)
  so responses stay fast on consumer GPUs.
- **Memory pipeline** — after each turn, an extractor scores candidate
  memories (importance + confidence), deduplicates against existing entries,
  and stores them in SQLite. Retrieval blends semantic overlap, importance,
  recency, and access frequency.
- **Proactive monitoring** — background threads for email and news never
  block the main loop; the news monitor uses the LLM itself to filter
  headlines against your stored interests before notifying.
- **Graceful degradation** — every external integration fails independently;
  the briefing reports per-source errors rather than collapsing.

## License

MIT — see [LICENSE](LICENSE).
