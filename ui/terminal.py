import itertools
import sys
import threading
import time


def thinking_animation(stop_event, message="AI is working"):
    """Display a small animation while a slow task runs."""

    for dots in itertools.cycle([".", "..", "..."]):

        if stop_event.is_set():
            break

        sys.stdout.write(f"\r{message}{dots}   ")
        sys.stdout.flush()

        time.sleep(0.5)

    sys.stdout.write("\r" + " " * 45 + "\r")
    sys.stdout.flush()


def run_with_animation(function, message):
    """Run a function while the animation is visible."""

    stop_event = threading.Event()

    animation = threading.Thread(
        target=thinking_animation,
        args=(stop_event, message),
        daemon=True
    )

    animation.start()

    try:
        return function()

    finally:
        stop_event.set()
        animation.join()


def show_help():
    print("""
Chat commands:

/help                 Show commands
/clear                Clear chat history
/think                Toggle deeper reasoning
/briefing             Get a morning briefing (schedule, email, news)
/voice                Toggle voice mode
/exit                 Close the assistant

Gmail commands:

/inbox                List newest Inbox emails
/inbox 20             List 20 newest Inbox emails
/all 20               List newest emails across all Gmail
/search <query>       Search Gmail
/read <number>        Read an email from the latest list
/summarize <number>   Summarize an email with local Qwen

Examples:

/search is:unread newer_than:7d
/search from:teacher@example.com
/search subject:assignment
""")


def parse_email_count(parts, default_count, max_count):
    """Read an optional number after /inbox or /all."""

    if len(parts) == 1:
        return default_count

    if len(parts) != 2:
        raise ValueError("Use /inbox 10 or /all 20.")

    try:
        count = int(parts[1])

    except ValueError:
        raise ValueError(
            "Email count must be a whole number."
        ) from None

    if count < 1 or count > max_count:
        raise ValueError(
            f"Choose a number from 1 to {max_count}."
        )

    return count


def print_email_list(emails, heading):
    """Print a numbered email list."""

    print(f"\n{heading}\n")

    if not emails:
        print("No emails found.\n")
        return

    for number, email in enumerate(emails, start=1):
        print(f"{number}. {email['subject']}")
        print(f"   From: {email['from']}")
        print(f"   Received: {email['received']}")
        print(f"   Labels: {email['labels']}\n")

    print("Use /read <number> or /summarize <number>.\n")


def get_selected_email_id(parts, listed_emails):
    """Convert a displayed list number into Gmail's message ID."""

    if not listed_emails:
        raise ValueError(
            "Run /inbox, /all, or /search before choosing an email."
        )

    if len(parts) != 2:
        raise ValueError(
            "Use /read 1 or /summarize 1."
        )

    try:
        number = int(parts[1])

    except ValueError:
        raise ValueError(
            "Email number must be a whole number."
        ) from None

    if number < 1 or number > len(listed_emails):
        raise ValueError(
            "That email number is not in the latest list."
        )

    return listed_emails[number - 1]["id"]


def print_full_email(email):
    """Print one complete email body."""

    print("\n" + "=" * 65)
    print(f"From: {email['from']}")
    print(f"Subject: {email['subject']}")
    print(f"Received: {email['received']}")
    print("=" * 65)
    print(email["body"])
    print("=" * 65 + "\n")