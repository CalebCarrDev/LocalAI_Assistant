import time
import threading
from typing import Callable, Optional, List, Dict

from tools.news import get_top_headlines
from brain.model import ask_assistant


class NewsMonitor:
    """
    Background news monitor that periodically checks top headlines
    and notifies the user about stories that may be important to them.
    """

    def __init__(
        self,
        check_interval: int = 3600,
        max_headlines: int = 15,
        notification_callback: Optional[Callable] = None
    ):
        """
        Initialize the news monitor.

        Args:
            check_interval: Seconds between news checks (default: 1 hour)
            max_headlines: Number of top headlines to fetch per check
            notification_callback: Function to call with important headlines
        """
        self.check_interval = check_interval
        self.max_headlines = max_headlines
        self.notification_callback = notification_callback
        self.seen_headlines = set()
        self.running = False
        self.monitor_thread = None

    def check_news(self) -> List[Dict]:
        """
        Fetch top headlines and return ones not seen before.
        """
        headlines = get_top_headlines(self.max_headlines)

        if isinstance(headlines, dict):
            print(f"News fetch error: {headlines.get('error')}")
            return []

        new_headlines = []

        for headline in headlines:
            title = headline.get("title", "")

            if title and title not in self.seen_headlines:
                new_headlines.append(headline)
                self.seen_headlines.add(title)

        # Keep the seen set from growing forever
        if len(self.seen_headlines) > 2000:
            self.seen_headlines = set(
                list(self.seen_headlines)[-1000:]
            )

        return new_headlines

    def _get_user_context(self) -> str:
        """
        Build a short description of the user from stored memories
        so the AI can judge what's relevant to them.
        """
        try:
            from memory.manager import get_memory_manager

            memory_manager = get_memory_manager()
            memories = memory_manager.get_all(active_only=True)

            # Use the 15 most recent memories as user context
            recent = memories[-15:]

            if not recent:
                return "No stored information about the user."

            lines = [
                f"- {memory.content}"
                for memory in recent
            ]

            return "\n".join(lines)

        except Exception:
            return "No stored information about the user."

    def _filter_important(self, headlines: List[Dict]) -> List[Dict]:
        """
        Use AI to decide which headlines are important enough
        to interrupt the user.
        """
        if not headlines:
            return []

        try:
            headline_list = "\n".join(
                f"{i + 1}. {h.get('title', '')}"
                for i, h in enumerate(headlines)
            )

            user_context = self._get_user_context()

            prompt = f"""You are filtering news headlines for JARVIS, a personal assistant.
Decide which headlines are IMPORTANT ENOUGH to notify the user about right now.

ABOUT THE USER:
{user_context}

NEW HEADLINES:
{headline_list}

Mark a headline as important if it is:
- Major breaking news (disasters, major political events, significant tech news)
- Directly relevant to the user's life, work, projects, or interests
- Something the user would plausibly want to know about immediately

Do NOT notify about:
- Routine news, sports scores, celebrity gossip, minor updates
- Anything the user clearly wouldn't care about

Return ONLY the numbers of important headlines, comma-separated.
Example: "1, 4, 7"
If none are important, return "none"."""

            response = ask_assistant([
                {
                    "role": "system",
                    "content": "You are a news importance filter. Respond with only numbers or 'none'."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ])

            response_clean = response.strip().lower()

            if "none" in response_clean:
                return []

            # Extract numbers from the response
            important_indices = []

            for part in response_clean.replace(",", " ").split():
                part = part.strip(".")

                if part.isdigit():
                    index = int(part) - 1

                    if 0 <= index < len(headlines):
                        important_indices.append(index)

            return [
                headlines[i]
                for i in important_indices
            ]

        except Exception as e:
            print(f"News importance filter failed: {e}")
            return []

    def monitor_loop(self):
        """
        Main monitoring loop that runs in a background thread.
        """
        print(
            f"News monitor started. "
            f"Checking every {self.check_interval} seconds."
        )

        while self.running:
            try:
                new_headlines = self.check_news()

                if new_headlines:
                    important = self._filter_important(new_headlines)

                    if important and self.notification_callback:
                        for headline in important:
                            self.notification_callback(headline)

            except Exception as e:
                print(f"Error in news monitor loop: {e}")

            time.sleep(self.check_interval)

    def start(self):
        """
        Start the background news monitoring.
        """
        if self.running:
            print("News monitor is already running.")
            return

        self.running = True
        self.monitor_thread = threading.Thread(
            target=self.monitor_loop,
            daemon=True
        )
        self.monitor_thread.start()

    def stop(self):
        """
        Stop the background news monitoring.
        """
        if not self.running:
            return

        self.running = False

        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)

        print("News monitor stopped.")

    def is_running(self) -> bool:
        """
        Check if the monitor is currently running.
        """
        return self.running
