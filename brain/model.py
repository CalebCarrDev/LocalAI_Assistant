import ollama

from config.settings import MODEL
from brain.prompts import EMAIL_SUMMARY_PROMPT


# ==========================================================
# THINKING STATE
# ==========================================================

thinking_enabled = False


def set_thinking_enabled(enabled):
    """Turn deeper reasoning on or off."""

    global thinking_enabled
    thinking_enabled = enabled


def get_thinking_enabled():
    """Return whether deeper reasoning is enabled."""

    return thinking_enabled


# ==========================================================
# RESPONSE HELPERS
# ==========================================================

def get_response_text(response):
    """Get the final answer from an Ollama response."""

    try:
        return response["message"]["content"]

    except (TypeError, KeyError):
        return response.message.content


def get_tool_calls(response):
    """Get tool calls from an Ollama response."""

    try:
        return response["message"].get("tool_calls", [])

    except (TypeError, AttributeError):
        try:
            return response.message.tool_calls or []
        except AttributeError:
            return []


# ==========================================================
# NORMAL CHAT
# ==========================================================

def ask_assistant(messages):

    response = ollama.chat(
        model=MODEL,
        messages=messages,
        think=thinking_enabled
    )

    return get_response_text(response)


# ==========================================================
# TOOL-CALLING CHAT
# ==========================================================

def ask_assistant_with_tools(messages, tools):

    try:
        response = ollama.chat(
            model=MODEL,
            messages=messages,
            tools=tools,
            think=thinking_enabled
        )
        return response
    except Exception as e:
        print(f"Ollama error: {e}")
        print(f"Make sure Ollama is running and model '{MODEL}' is available.")
        print(f"Run: ollama pull {MODEL}")
        raise


# ==========================================================
# EMAIL SUMMARIZATION
# ==========================================================

def summarize_email(email):

    email_text = f"""
EMAIL METADATA
From: {email["from"]}
Subject: {email["subject"]}
Received: {email["received"]}

EMAIL BODY
{email["body"]}
"""

    response = ollama.chat(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": EMAIL_SUMMARY_PROMPT
            },
            {
                "role": "user",
                "content": email_text
            }
        ],
        think=thinking_enabled
    )

    return get_response_text(response)