import threading
import time
from typing import Optional

from monitor.email_monitor import EmailMonitor
from monitor.news_monitor import NewsMonitor
from monitor.notifications import NotificationSystem
from monitor.tray_icon import TrayIcon


class BackgroundService:
    """
    Main background service that runs JARVIS in the background.
    Handles email monitoring, notifications, and can be extended for other background tasks.
    """

    def __init__(
        self,
        email_check_interval: int = 300,
        urgent_keywords: Optional[list] = None,
        enable_tray_icon: bool = True,
        max_email_age_hours: int = 2,
        news_check_interval: int = 3600,
        news_max_headlines: int = 15,
        news_enabled: bool = True
    ):
        """
        Initialize the background service.

        Args:
            email_check_interval: Seconds between email checks (default: 5 minutes)
            urgent_keywords: Keywords that mark emails as urgent
            enable_tray_icon: Whether to show system tray icon
            max_email_age_hours: Only check emails received within this many hours
            news_check_interval: Seconds between news checks (default: 1 hour)
            news_max_headlines: Number of top headlines to fetch per news check
            news_enabled: Whether to monitor news for important stories
        """
        self.notification_system = NotificationSystem()
        self.email_monitor = EmailMonitor(
            check_interval=email_check_interval,
            urgent_keywords=urgent_keywords,
            notification_callback=self._handle_urgent_email,
            max_email_age_hours=max_email_age_hours
        )
        self.news_monitor = NewsMonitor(
            check_interval=news_check_interval,
            max_headlines=news_max_headlines,
            notification_callback=self._handle_important_news
        ) if news_enabled else None
        self.tray_icon = TrayIcon(self) if enable_tray_icon else None
        self.running = False
        self.service_thread = None

    def _handle_urgent_email(self, email: dict):
        """
        Callback when an urgent email is detected.
        """
        print(f"\n🚨 URGENT EMAIL DETECTED:")
        print(f"From: {email.get('from')}")
        print(f"Subject: {email.get('subject')}")
        print(f"Received: {email.get('received')}\n")

        # Send desktop notification
        self.notification_system.send_urgent_email_notification(email)

    def _handle_important_news(self, headline: dict):
        """
        Callback when an important news headline is detected.
        """
        title = headline.get("title", "(No title)")
        source = headline.get("source", "")

        print(f"\n📰 IMPORTANT NEWS:")
        print(f"{title}")
        if source:
            print(f"Source: {source}")
        print()

        self.notification_system.send_notification(
            "📰 Important News",
            title
        )

    def start(self):
        """
        Start the background service.
        """
        if self.running:
            print("Background service is already running.")
            return

        print("Starting JARVIS background service...")
        self.running = True

        # Start email monitoring
        self.email_monitor.start()

        # Start news monitoring
        if self.news_monitor:
            self.news_monitor.start()

        # Start tray icon if available
        if self.tray_icon:
            tray_started = self.tray_icon.start()
            if tray_started:
                print("System tray icon enabled.")
            else:
                print("System tray icon not available (install pystray and pillow).")

        print("JARVIS background service is now running.")
        print("JARVIS will monitor your inbox for urgent emails and notify you.")
        print("Press Ctrl+C to stop the service.\n")

        try:
            # Keep the main thread alive
            while self.running:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n\nShutting down JARVIS background service...")
            self.stop()

    def stop(self):
        """
        Stop the background service.
        """
        if not self.running:
            return

        print("Stopping JARVIS background service...")
        self.running = False

        # Stop email monitoring
        self.email_monitor.stop()

        # Stop news monitoring
        if self.news_monitor:
            self.news_monitor.stop()

        # Stop tray icon
        if self.tray_icon:
            self.tray_icon.stop()

        print("JARVIS background service stopped.")

    def is_running(self) -> bool:
        """
        Check if the service is currently running.
        """
        return self.running


def run_background_service(
    email_check_interval: int = 300,
    urgent_keywords: Optional[list] = None,
    enable_tray_icon: bool = True,
    max_email_age_hours: int = 2,
    news_check_interval: int = 3600,
    news_max_headlines: int = 15,
    news_enabled: bool = True
):
    """
    Convenience function to run the background service.

    Args:
        email_check_interval: Seconds between email checks
        urgent_keywords: Keywords that mark emails as urgent
        enable_tray_icon: Whether to show system tray icon
        max_email_age_hours: Only check emails received within this many hours
        news_check_interval: Seconds between news checks
        news_max_headlines: Number of top headlines to fetch per news check
        news_enabled: Whether to monitor news for important stories
    """
    service = BackgroundService(
        email_check_interval=email_check_interval,
        urgent_keywords=urgent_keywords,
        enable_tray_icon=enable_tray_icon,
        max_email_age_hours=max_email_age_hours,
        news_check_interval=news_check_interval,
        news_max_headlines=news_max_headlines,
        news_enabled=news_enabled
    )
    service.start()
