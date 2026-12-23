import time
import threading
from datetime import datetime, timedelta
from typing import Callable, Optional, List, Dict
import re

from tools.gmail import get_recent_inbox
from brain.model import ask_assistant


class EmailMonitor:
    """
    Background email monitor that checks for urgent emails and notifies the user.
    """

    def __init__(
        self,
        check_interval: int = 300,
        urgent_keywords: Optional[List[str]] = None,
        notification_callback: Optional[Callable] = None,
        max_email_age_hours: int = 2
    ):
        """
        Initialize the email monitor.

        Args:
            check_interval: Seconds between email checks (default: 5 minutes)
            urgent_keywords: Keywords that mark emails as urgent
            notification_callback: Function to call when urgent email is found
            max_email_age_hours: Only check emails received within this many hours
        """
        self.check_interval = check_interval
        self.urgent_keywords = urgent_keywords or [
            "urgent",
            "emergency",
            "asap",
            "immediately",
            "critical"
        ]
        self.notification_callback = notification_callback
        self.last_check_time = None
        self.last_seen_message_ids = set()
        self.running = False
        self.monitor_thread = None
        self.max_email_age_hours = max_email_age_hours

    def is_urgent(self, email: Dict) -> bool:
        """
        Determine if an email is urgent based on AI analysis and keywords.
        """
        subject = email.get("subject", "").lower()
        from_address = email.get("from", "").lower()
        body = email.get("body", "").lower()

        # First check for urgent keywords (fast path)
        for keyword in self.urgent_keywords:
            if keyword in subject or keyword in from_address or keyword in body:
                return True

        # Use AI to analyze context for time-sensitive content
        return self._analyze_urgency_with_ai(subject, body)

    def _analyze_urgency_with_ai(self, subject: str, body: str) -> bool:
        """
        Use AI to determine if email is urgent based on context.
        """
        try:
            email_content = f"Subject: {subject}\n\nBody: {body[:1000]}"

            prompt = f"""Analyze this email and determine if it's URGENT and requires IMMEDIATE attention.

Email content:
{email_content}

Mark as URGENT if:
- Meeting/event happening soon (within next few hours)
- Subject mentions time frames like "in 5", "in 5 minutes", "NOW", "today", "ASAP"
- Deadline that must be met today or sooner
- Emergency situation requiring immediate action
- Explicit request for immediate response or action
- Time-sensitive action needed

Do NOT mark as urgent if:
- General announcements
- Marketing/promotional content
- Informational updates
- Routine notifications
- Old security alerts

Return ONLY "yes" if urgent, or "no" if not urgent."""

            response = ask_assistant([
                {"role": "system", "content": "You are an email urgency analyzer. Be aggressive about detecting time-sensitive content like meetings and deadlines. Respond with only 'yes' or 'no'."},
                {"role": "user", "content": prompt}
            ])

            response_lower = response.strip().lower()
            is_urgent = "yes" in response_lower

            if is_urgent:
                print(f"AI determined email is urgent")

            return is_urgent

        except Exception as e:
            print(f"AI urgency analysis failed: {e}, falling back to keyword check")
            return False

    def check_for_new_emails(self) -> List[Dict]:
        """
        Check for new emails and return urgent ones.
        """
        try:
            emails = get_recent_inbox(20)
        except Exception as e:
            print(f"Error checking emails: {e}")
            return []

        new_urgent_emails = []
        cutoff_time = datetime.now() - timedelta(hours=self.max_email_age_hours)

        for email in emails:
            message_id = email.get("id")
            subject = email.get("subject", "")
            received_str = email.get("received", "")

            # Skip if we've already seen this email
            if message_id in self.last_seen_message_ids:
                continue

            # Parse received date and skip if too old
            try:
                received_date = datetime.strptime(received_str, "%Y-%m-%d %I:%M %p")
                if received_date < cutoff_time:
                    continue
            except Exception:
                # If date parsing fails, skip the email to be safe
                continue

            # Add to seen emails
            self.last_seen_message_ids.add(message_id)

            # Check if urgent
            is_urgent = self.is_urgent(email)

            if is_urgent:
                new_urgent_emails.append(email)

        # Keep only recent message IDs to prevent memory growth
        if len(self.last_seen_message_ids) > 1000:
            # Keep the 500 most recent
            self.last_seen_message_ids = set(list(self.last_seen_message_ids)[-500:])

        return new_urgent_emails

    def monitor_loop(self):
        """
        Main monitoring loop that runs in background thread.
        """
        print(f"Email monitor started. Checking every {self.check_interval} seconds.")

        while self.running:
            try:
                urgent_emails = self.check_for_new_emails()

                if urgent_emails and self.notification_callback:
                    for email in urgent_emails:
                        self.notification_callback(email)

                self.last_check_time = datetime.now()

            except Exception as e:
                print(f"Error in email monitor loop: {e}")

            # Sleep for the check interval
            time.sleep(self.check_interval)

    def start(self):
        """
        Start the background email monitoring.
        """
        if self.running:
            print("Email monitor is already running.")
            return

        self.running = True
        self.monitor_thread = threading.Thread(
            target=self.monitor_loop,
            daemon=True
        )
        self.monitor_thread.start()

    def stop(self):
        """
        Stop the background email monitoring.
        """
        if not self.running:
            return

        self.running = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=5)

        print("Email monitor stopped.")

    def is_running(self) -> bool:
        """
        Check if the monitor is currently running.
        """
        return self.running
