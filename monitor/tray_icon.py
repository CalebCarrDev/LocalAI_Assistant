import threading
import sys

try:
    import pystray
    from PIL import Image, ImageDraw, ImageFont
    PYSTRAY_AVAILABLE = True
except ImportError:
    PYSTRAY_AVAILABLE = False


class TrayIcon:
    """
    System tray icon for JARVIS background service.
    Provides quick access to stop the service and view status.
    """

    def __init__(self, background_service):
        """
        Initialize the tray icon.

        Args:
            background_service: The BackgroundService instance to control
        """
        if not PYSTRAY_AVAILABLE:
            print("pystray not available. Install with: pip install pystray pillow")
            return

        self.service = background_service
        self.icon = None
        self.running = False

    def create_icon_image(self):
        """
        Create a simple icon image for JARVIS.
        """
        # Create a simple blue square with "J" for JARVIS
        image = Image.new('RGB', (64, 64), color='blue')
        draw = ImageDraw.Draw(image)

        # Draw a "J" for JARVIS
        try:
            font = ImageFont.truetype("arial.ttf", 48)
        except:
            font = ImageFont.load_default()

        draw.text((20, 5), "J", fill='white', font=font)

        return image

    def on_exit(self, icon, item):
        """
        Callback when user clicks exit in tray menu.
        """
        self.service.stop()
        self.running = False
        icon.stop()

    def on_status(self, icon, item):
        """
        Callback when user clicks status in tray menu.
        """
        status = "Running" if self.service.is_running() else "Stopped"
        print(f"\nJARVIS Status: {status}")
        print(f"Email Monitor: {'Active' if self.service.email_monitor.is_running() else 'Inactive'}")

    def create_menu(self):
        """
        Create the tray icon menu.
        """
        return pystray.Menu(
            pystray.MenuItem("Status", self.on_status),
            pystray.MenuItem("Exit", self.on_exit)
        )

    def start(self):
        """
        Start the tray icon in a separate thread.
        """
        if not PYSTRAY_AVAILABLE:
            return False

        if self.running:
            return True

        try:
            icon_image = self.create_icon_image()
            self.icon = pystray.Icon(
                "jarvis",
                icon_image,
                "JARVIS - AI Assistant",
                menu=self.create_menu()
            )

            self.running = True

            # Run icon in separate thread
            icon_thread = threading.Thread(
                target=self.icon.run,
                daemon=True
            )
            icon_thread.start()

            return True

        except Exception as e:
            print(f"Error starting tray icon: {e}")
            return False

    def stop(self):
        """
        Stop the tray icon.
        """
        if self.icon and self.running:
            self.running = False
            self.icon.stop()
