import sys

from brain.model import (
    set_thinking_enabled,
    get_thinking_enabled,
)

from brain.prompts import SYSTEM_PROMPT

from agent.agent import run_agent
from agent.briefing import run_briefing

from monitor.background_service import run_background_service

from config.settings import (
    MODEL,
    DEFAULT_EMAIL_COUNT,
    MAX_EMAIL_COUNT,
    MAX_SUMMARY_BODY_LENGTH,
    EMAIL_CHECK_INTERVAL,
    URGENT_KEYWORDS,
    ENABLE_TRAY_ICON,
    MAX_EMAIL_AGE_HOURS,
    VOICE_ENABLED,
    NEWS_CHECK_INTERVAL,
    NEWS_MAX_HEADLINES,
    NEWS_CHECK_ENABLED,
    STT_MODEL,
    STT_LANGUAGE,
    TTS_VOICE_INDEX,
    TTS_RATE,
    TTS_VOLUME,
    MAX_CONVERSATION_MESSAGES,
)

from tools.gmail import (
    get_recent_inbox,
    list_messages,
    get_email,
)

from ui.terminal import (
    run_with_animation,
    show_help,
    parse_email_count,
    print_email_list,
    get_selected_email_id,
    print_full_email,
)

from voice.stt import VoiceInput
from voice.tts import VoiceOutput


# ==========================================================
# CONVERSATION
# ==========================================================

def create_messages():
    """Create fresh conversation memory."""

    return [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]


# ==========================================================
# VOICE HELPERS
# ==========================================================

def init_voice_modules():
    """Create voice input and output modules."""

    voice_input = VoiceInput(
        model=STT_MODEL,
        language=STT_LANGUAGE
    )

    voice_output = VoiceOutput(
        voice_index=TTS_VOICE_INDEX,
        rate=TTS_RATE,
        volume=TTS_VOLUME
    )

    return voice_input, voice_output


# ==========================================================
# MAIN
# ==========================================================

def main():

    # Check if running in background mode
    if len(sys.argv) > 1 and sys.argv[1] == "--background":
        print("Starting JARVIS in background mode...")
        run_background_service(
            email_check_interval=EMAIL_CHECK_INTERVAL,
            urgent_keywords=URGENT_KEYWORDS,
            enable_tray_icon=ENABLE_TRAY_ICON,
            max_email_age_hours=MAX_EMAIL_AGE_HOURS,
            news_check_interval=NEWS_CHECK_INTERVAL,
            news_max_headlines=NEWS_MAX_HEADLINES,
            news_enabled=NEWS_CHECK_ENABLED
        )
        return

    messages = create_messages()

    listed_emails = []

    # Voice mode
    voice_mode = VOICE_ENABLED
    voice_input = None
    voice_output = None

    if voice_mode:
        try:
            voice_input, voice_output = init_voice_modules()
        except Exception as e:
            print(f"Voice initialization failed: {e}\n")
            voice_mode = False

    print("=" * 50)
    print("        LOCAL AI ASSISTANT")
    print("=" * 50)
    print(f"Model: {MODEL}")
    print("Mode: Fast answers")
    print("Type /help for commands.")
    print("Run 'python main.py --background' for background monitoring mode.\n")
    
    if voice_mode:
        print("Voice mode: ENABLED")
        print("Press Ctrl+C to stop voice input.\n")
    else:
        print("Voice mode: DISABLED (type /voice to enable)\n")

    while True:

        try:
            if voice_mode and voice_input:
                # Voice input mode
                if not voice_input.is_active():
                    print("Listening... (speak now)")
                    voice_input.start()
                
                user_input = voice_input.get_text(timeout=2.0)
                
                if user_input:
                    print(f"You (voice): {user_input}\n")
                    # Pause listening while AI processes
                    voice_input.pause()
                else:
                    # No voice input yet, continue loop
                    continue
            else:
                # Text input mode
                user_input = input("You: ").strip()

        except KeyboardInterrupt:
            print("\n\nExiting...")
            if voice_input:
                voice_input.stop()
            break

        if not user_input:
            continue

        parts = user_input.split()
        command = parts[0].lower()

        # ==================================================
        # BASIC COMMANDS
        # ==================================================

        if command == "/exit":
            print("Goodbye!")
            break

        if command == "/help":
            show_help()
            continue

        if command == "/clear":

            messages = create_messages()
            listed_emails = []

            print("Conversation history cleared.\n")
            continue

        if command == "/think":

            new_state = not get_thinking_enabled()

            set_thinking_enabled(
                new_state
            )

            if new_state:
                print(
                    "Deeper reasoning enabled.\n"
                )

            else:
                print(
                    "Fast-answer mode enabled.\n"
                )

            continue

        if command == "/briefing":

            briefing = run_with_animation(
                run_briefing,
                "Preparing your briefing"
            )

            print(
                f"\n{briefing}\n"
            )

            continue

        if command == "/voice":

            voice_mode = not voice_mode

            if voice_mode:
                print("Voice mode enabled.\n")
                # Show available audio devices
                VoiceInput.list_devices()
                # Initialize voice modules
                try:
                    voice_input, voice_output = init_voice_modules()
                    print("Voice modules initialized. Speak now...\n")
                except Exception as e:
                    print(f"Voice initialization failed: {e}\n")
                    voice_mode = False
            else:
                print("Voice mode disabled.\n")
                if voice_input:
                    voice_input.stop()
                    voice_input = None
                voice_output = None

            continue

        # ==================================================
        # DIRECT GMAIL COMMANDS
        # ==================================================

        try:

            if command == "/inbox":

                count = parse_email_count(
                    parts,
                    DEFAULT_EMAIL_COUNT,
                    MAX_EMAIL_COUNT
                )

                listed_emails = run_with_animation(
                    lambda: get_recent_inbox(count),
                    "Checking Gmail"
                )

                print_email_list(
                    listed_emails,
                    "Newest Inbox emails"
                )

                continue

            if command == "/all":

                count = parse_email_count(
                    parts,
                    DEFAULT_EMAIL_COUNT,
                    MAX_EMAIL_COUNT
                )

                listed_emails = run_with_animation(
                    lambda: list_messages(
                        "in:anywhere",
                        count
                    ),
                    "Checking Gmail"
                )

                print_email_list(
                    listed_emails,
                    "Newest emails from all mail"
                )

                continue

            if command == "/search":

                query = user_input[
                    len("/search"):
                ].strip()

                if not query:

                    raise ValueError(
                        "Example: /search from:google.com"
                    )

                listed_emails = run_with_animation(
                    lambda: list_messages(
                        query,
                        DEFAULT_EMAIL_COUNT
                    ),
                    "Searching Gmail"
                )

                print_email_list(
                    listed_emails,
                    f"Search results for: {query}"
                )

                continue

            if command == "/read":

                message_id = get_selected_email_id(
                    parts,
                    listed_emails
                )

                email = run_with_animation(
                    lambda: get_email(message_id),
                    "Reading email"
                )

                print_full_email(email)

                continue

            if command == "/summarize":

                message_id = get_selected_email_id(
                    parts,
                    listed_emails
                )

                email = run_with_animation(
                    lambda: get_email(message_id),
                    "Reading email"
                )

                original_length = len(
                    email["body"]
                )

                email = dict(email)
                email["body"] = email["body"][
                    :MAX_SUMMARY_BODY_LENGTH
                ]

                from brain.model import summarize_email

                summary = run_with_animation(
                    lambda: summarize_email(email),
                    "Summarizing with local AI"
                )

                print(
                    f"\n{summary}\n"
                )

                if original_length > MAX_SUMMARY_BODY_LENGTH:

                    print(
                        "Note: The email was shortened before "
                        "summarizing to keep the model fast.\n"
                    )

                continue

        except Exception as error:

            print(
                f"\nGmail error:\n{error}\n"
            )

            continue

        # ==================================================
        # JARVIS AGENT
        # ==================================================

        try:

            ai_response, listed_emails = run_with_animation(
                lambda: run_agent(
                    user_input,
                    messages,
                    listed_emails
                ),
                "JARVIS is working"
            )

        except Exception as error:

            print(
                f"\nJARVIS error:\n{error}\n"
            )

            continue

        # ==================================================
        # SAVE CONVERSATION
        # ==================================================

        messages.append(
            {
                "role": "user",
                "content": user_input
            }
        )

        messages.append(
            {
                "role": "assistant",
                "content": ai_response
            }
        )

        # Keep memory from growing forever.
        if len(messages) > MAX_CONVERSATION_MESSAGES:

            messages = [
                messages[0]
            ] + messages[-(MAX_CONVERSATION_MESSAGES - 1):]

        print(
            f"AI: {ai_response}\n"
        )

        # Voice output if enabled
        if voice_mode and voice_output:
            voice_output.speak(ai_response, block=False)
            # Resume listening after speaking starts
            if voice_input:
                voice_input.resume()


# ==========================================================
# ENTRY POINT
# ==========================================================

if __name__ == "__main__":
    main()