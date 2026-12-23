from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from config.settings import CREDENTIALS_FILE


def get_google_credentials(scopes, token_file):
    """
    Get OAuth credentials for a Google API service.

    Each service uses its own token file so Gmail, Calendar,
    and YouTube can be authorized independently.

    The first time this runs for a service, a browser opens so you
    can approve access. Google then creates the token file for
    future sign-ins.

    Args:
        scopes: List of OAuth scopes required by the service
        token_file: Path where the token JSON is stored

    Returns:
        google.oauth2.credentials.Credentials
    """

    credentials = None

    if token_file.exists():
        credentials = Credentials.from_authorized_user_file(
            str(token_file),
            scopes
        )

    if not credentials or not credentials.valid:

        if credentials and credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())

        else:
            if not CREDENTIALS_FILE.exists():
                raise FileNotFoundError(
                    "credentials.json was not found.\n"
                    "Download your Desktop OAuth credential from Google Cloud,\n"
                    "rename it credentials.json, and put it beside this Python file."
                )

            flow = InstalledAppFlow.from_client_secrets_file(
                str(CREDENTIALS_FILE),
                scopes
            )

            credentials = flow.run_local_server(port=0)

        token_file.write_text(
            credentials.to_json(),
            encoding="utf-8"
        )

    return credentials
