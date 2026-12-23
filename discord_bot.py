"""
JARVIS Discord Bot
==================

Control JARVIS from Discord. Send the bot a direct message and it
runs the same agent as the terminal app - email, calendar, YouTube,
web search, memory, and all other tools work the same way.

Setup:
    1. Create an application at https://discord.com/developers/applications
    2. Add a Bot, copy the token
    3. Enable the "Message Content" privileged intent
    4. Set DISCORD_BOT_TOKEN in config/settings.py or as an env var
    5. Run: python discord_bot.py

The bot only responds to direct messages by default.
"""

import os

import discord

from agent.agent import run_agent
from brain.prompts import SYSTEM_PROMPT
from config.settings import (
    DISCORD_BOT_TOKEN,
    DISCORD_ALLOWED_USER_ID,
    MAX_CONVERSATION_MESSAGES,
)


# ==========================================================
# DISCORD CLIENT
# ==========================================================

intents = discord.Intents.default()
intents.message_content = True

client = discord.Client(intents=intents)

# Per-user conversation state: {user_id: {"messages": [...], "emails": [...]}}
conversations = {}

MAX_DISCORD_MESSAGE_LENGTH = 2000


def get_conversation(user_id):
    """Get or create a conversation state for a Discord user."""

    if user_id not in conversations:
        conversations[user_id] = {
            "messages": [
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                }
            ],
            "emails": []
        }

    return conversations[user_id]


def chunk_message(text, limit=MAX_DISCORD_MESSAGE_LENGTH):
    """Split a long response into Discord-sized chunks."""

    if len(text) <= limit:
        return [text]

    chunks = []
    remaining = text

    while remaining:
        if len(remaining) <= limit:
            chunks.append(remaining)
            break

        # Try to break at a newline near the limit
        split_at = remaining.rfind("\n", 0, limit)

        if split_at == -1 or split_at < limit // 2:
            split_at = limit

        chunks.append(remaining[:split_at])
        remaining = remaining[split_at:].lstrip("\n")

    return chunks


# ==========================================================
# EVENTS
# ==========================================================

@client.event
async def on_ready():
    print(f"JARVIS Discord bot online as {client.user}")
    print("Send me a direct message to start.")


@client.event
async def on_message(message):
    """Handle incoming Discord messages."""

    # Ignore our own messages
    if message.author == client.user:
        return

    # Only respond to DMs (or guilds if DISCORD_ALLOWED_GUILD_ID is set later)
    if message.guild is not None:
        return

    # Optional user allowlist
    if DISCORD_ALLOWED_USER_ID and message.author.id != DISCORD_ALLOWED_USER_ID:
        await message.channel.send(
            "Sorry, I'm only accepting commands from my owner."
        )
        return

    user_text = message.content.strip()

    if not user_text:
        return

    # Show typing indicator while JARVIS thinks
    async with message.channel.typing():
        try:
            state = get_conversation(message.author.id)

            answer, updated_emails = run_agent(
                user_text,
                state["messages"],
                state["emails"]
            )

            state["emails"] = updated_emails

            # Keep conversation history bounded
            if len(state["messages"]) > MAX_CONVERSATION_MESSAGES:
                state["messages"] = [
                    state["messages"][0]
                ] + state["messages"][-(MAX_CONVERSATION_MESSAGES - 1):]

            # Send response in chunks if needed
            for chunk in chunk_message(answer):
                await message.channel.send(chunk)

        except Exception as e:
            await message.channel.send(
                f"JARVIS error: {e}"
            )


# ==========================================================
# ENTRY POINT
# ==========================================================

def main():
    token = DISCORD_BOT_TOKEN or os.environ.get("DISCORD_BOT_TOKEN")

    if not token:
        print(
            "No Discord bot token found.\n"
            "Set DISCORD_BOT_TOKEN in config/settings.py "
            "or as an environment variable."
        )
        return

    client.run(token)


if __name__ == "__main__":
    main()
