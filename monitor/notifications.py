import platform
import subprocess
from typing import Dict


class NotificationSystem:
    """
    Cross-platform desktop notification system.
    """

    def __init__(self):
        self.system = platform.system()

    def send_notification(self, title: str, message: str):
        """
        Send a desktop notification based on the operating system.
        """
        if self.system == "Windows":
            self._send_windows_notification(title, message)
        elif self.system == "Darwin":  # macOS
            self._send_macos_notification(title, message)
        elif self.system == "Linux":
            self._send_linux_notification(title, message)
        else:
            print(f"Notification: {title} - {message}")

    def _send_windows_notification(self, title: str, message: str):
        """
        Send notification on Windows using PowerShell.
        """
        try:
            powershell_command = f'''
            Add-Type -AssemblyName System.Windows.Forms
            $notify = New-Object System.Windows.Forms.NotifyIcon
            $notify.Icon = [System.Drawing.SystemIcons]::Information
            $notify.BalloonTipIcon = [System.Windows.Forms.ToolTipIcon]::Info
            $notify.BalloonTipTitle = "{title}"
            $notify.BalloonTipText = "{message}"
            $notify.Visible = $true
            $notify.ShowBalloonTip(5000)
            Start-Sleep -Seconds 5
            $notify.Dispose()
            '''
            subprocess.run(
                ["powershell", "-Command", powershell_command],
                capture_output=True,
                timeout=10
            )
        except Exception as e:
            print(f"Windows notification error: {e}")
            print(f"Notification: {title} - {message}")

    def _send_macos_notification(self, title: str, message: str):
        """
        Send notification on macOS using osascript.
        """
        try:
            script = f'display notification "{message}" with title "{title}"'
            subprocess.run(
                ["osascript", "-e", script],
                capture_output=True,
                timeout=10
            )
        except Exception as e:
            print(f"macOS notification error: {e}")
            print(f"Notification: {title} - {message}")

    def _send_linux_notification(self, title: str, message: str):
        """
        Send notification on Linux using notify-send.
        """
        try:
            subprocess.run(
                ["notify-send", title, message],
                capture_output=True,
                timeout=10
            )
        except Exception as e:
            print(f"Linux notification error: {e}")
            print(f"Notification: {title} - {message}")

    def send_urgent_email_notification(self, email: Dict):
        """
        Send a notification for an urgent email.
        """
        subject = email.get("subject", "(No subject)")
        from_address = email.get("from", "(Unknown sender)")

        title = "📧 Urgent Email from JARVIS"
        message = f"From: {from_address}\nSubject: {subject}"

        self.send_notification(title, message)
