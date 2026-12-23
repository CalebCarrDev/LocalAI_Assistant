import base64
from datetime import datetime, timezone
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from html.parser import HTMLParser

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from config.settings import (
    CREDENTIALS_FILE,
    TOKEN_FILE,
    GMAIL_SCOPES,
    USER_NAME,
    EMAIL_SIGNATURE,
    INDICATE_JARVIS_SENT,
)


class HTMLTextExtractor(HTMLParser):
    """Turns basic HTML email into readable plain text."""

    def __init__(self):
        super().__init__()
        self.parts = []
        self.ignored_depth = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.ignored_depth += 1

        elif tag in {"br", "p", "div", "li", "tr"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.ignored_depth:
            self.ignored_depth -= 1

    def handle_data(self, data):
        if not self.ignored_depth:
            self.parts.append(data)

    def get_text(self):
        lines = []

        for line in "".join(self.parts).splitlines():
            cleaned_line = " ".join(line.split())

            if cleaned_line:
                lines.append(cleaned_line)

        return "\n".join(lines)


def get_gmail_service():
    """
    Sign in to Gmail if necessary.

    The first time this runs, a browser opens so you can approve access.
    Google then creates token.json for future sign-ins.
    """

    credentials = None

    if TOKEN_FILE.exists():
        credentials = Credentials.from_authorized_user_file(
            TOKEN_FILE,
            GMAIL_SCOPES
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
                CREDENTIALS_FILE,
                GMAIL_SCOPES
            )

            try:
                credentials = flow.run_local_server(port=0)
            except Exception as e:
                if "access_denied" in str(e):
                    raise PermissionError(
                        "Google access was denied.\n"
                        "When the browser opens, click 'Advanced' then "
                        "'Go to app (unsafe)' if you see an unverified-app "
                        "warning, sign in with the correct Google account, "
                        "and click Allow/Continue on the permissions screen."
                    ) from e
                raise

        TOKEN_FILE.write_text(
            credentials.to_json(),
            encoding="utf-8"
        )

    return build("gmail", "v1", credentials=credentials)


def get_header(headers, header_name):
    """Get one email header, such as From or Subject."""

    for header in headers:
        if header["name"].lower() == header_name.lower():
            return header["value"]

    return "(not available)"


def format_received_time(internal_date):
    """Convert Gmail's timestamp into normal readable time."""

    if not internal_date:
        return "(unknown time)"

    timestamp_seconds = int(internal_date) / 1000

    date_time = datetime.fromtimestamp(
        timestamp_seconds,
        tz=timezone.utc
    )

    return date_time.astimezone().strftime("%Y-%m-%d %I:%M %p")


def format_signature():
    """Generate the email signature based on settings."""
    signature = EMAIL_SIGNATURE.format(name=USER_NAME)
    if INDICATE_JARVIS_SENT:
        signature += " (Sent via JARVIS)"
    return signature


def get_message_metadata(service, message_id):
    """Get sender, subject, time, and labels for one email."""

    message = service.users().messages().get(
        userId="me",
        id=message_id,
        format="metadata",
        metadataHeaders=["From", "Subject", "Date"]
    ).execute()

    headers = message.get("payload", {}).get("headers", [])

    return {
        "id": message["id"],
        "from": get_header(headers, "From"),
        "subject": get_header(headers, "Subject"),
        "received": format_received_time(message.get("internalDate")),
        "labels": ", ".join(message.get("labelIds", []))
    }


def list_messages(query, max_results):
    """
    Search Gmail and return a list of email metadata.
    """

    service = get_gmail_service()

    result = service.users().messages().list(
        userId="me",
        q=query,
        maxResults=max_results
    ).execute()

    message_references = result.get("messages", [])

    emails = []

    for message_reference in message_references:
        email = get_message_metadata(
            service,
            message_reference["id"]
        )

        emails.append(email)

    return emails


def get_recent_inbox(max_results):
    """Get newest emails in the Inbox."""

    return list_messages("in:inbox", max_results)


def decode_gmail_text(data):
    """Decode Gmail's URL-safe base64 email body format."""

    padding = "=" * (-len(data) % 4)

    return base64.urlsafe_b64decode(
        data + padding
    ).decode("utf-8", errors="replace")


def find_body_part(payload, wanted_mime_type):
    """
    Search through an email's parts for text/plain or text/html.
    """

    if payload.get("mimeType") == wanted_mime_type:
        data = payload.get("body", {}).get("data")

        if data:
            return decode_gmail_text(data)

    for part in payload.get("parts", []):
        found_text = find_body_part(
            part,
            wanted_mime_type
        )

        if found_text:
            return found_text

    return ""


def html_to_text(html):
    """Turn an HTML-only email body into readable text."""

    extractor = HTMLTextExtractor()
    extractor.feed(html)

    return extractor.get_text()


def get_email(message_id):
    """
    Read one full email body.

    Attachments are intentionally not downloaded in this version.
    """

    service = get_gmail_service()

    message = service.users().messages().get(
        userId="me",
        id=message_id,
        format="full"
    ).execute()

    headers = message.get("payload", {}).get("headers", [])

    plain_text = find_body_part(
        message.get("payload", {}),
        "text/plain"
    )

    if plain_text:
        body = plain_text

    else:
        html = find_body_part(
            message.get("payload", {}),
            "text/html"
        )

        if html:
            body = html_to_text(html)

        else:
            body = "(No readable email body was found.)"

    return {
        "id": message["id"],
        "from": get_header(headers, "From"),
        "subject": get_header(headers, "Subject"),
        "received": format_received_time(message.get("internalDate")),
        "labels": ", ".join(message.get("labelIds", [])),
        "body": body.strip()
    }


def create_message(to, subject, body, cc=None, bcc=None):
    """
    Create a MIME message for sending.
    """
    message = MIMEMultipart()
    message["to"] = to
    message["subject"] = subject
    
    if cc:
        message["cc"] = cc
    if bcc:
        message["bcc"] = bcc
    
    message.attach(MIMEText(body, "plain"))
    
    return {"raw": base64.urlsafe_b64encode(message.as_bytes()).decode()}


def send_email(to, subject, body, cc=None, bcc=None):
    """
    Send a new email.
    """
    service = get_gmail_service()
    
    # Append signature if body doesn't already end with it
    signature = format_signature()
    if not body.strip().endswith(signature):
        body = f"{body}\n\n{signature}"
    
    message = create_message(to, subject, body, cc, bcc)
    
    sent_message = service.users().messages().send(
        userId="me",
        body=message
    ).execute()
    
    return {
        "success": True,
        "id": sent_message["id"],
        "to": to,
        "subject": subject
    }


def reply_to_email(message_id, body, cc=None, bcc=None):
    """
    Reply to an existing email.
    """
    service = get_gmail_service()
    
    original_message = service.users().messages().get(
        userId="me",
        id=message_id,
        format="metadata",
        metadataHeaders=["From", "Subject", "Message-ID", "References"]
    ).execute()
    
    headers = original_message.get("payload", {}).get("headers", [])
    
    from_header = get_header(headers, "From")
    subject = get_header(headers, "Subject")
    message_id_header = get_header(headers, "Message-ID")
    references = get_header(headers, "References")
    
    # Append signature if body doesn't already end with it
    signature = format_signature()
    if not body.strip().endswith(signature):
        body = f"{body}\n\n{signature}"
    
    # Create reply message
    message = MIMEMultipart()
    message["to"] = from_header
    message["subject"] = f"Re: {subject}" if not subject.lower().startswith("re:") else subject
    message["In-Reply-To"] = message_id_header
    
    if references:
        message["References"] = f"{references} {message_id_header}"
    else:
        message["References"] = message_id_header
    
    if cc:
        message["cc"] = cc
    if bcc:
        message["bcc"] = bcc
    
    message.attach(MIMEText(body, "plain"))
    
    raw_message = {"raw": base64.urlsafe_b64encode(message.as_bytes()).decode()}
    
    sent_message = service.users().messages().send(
        userId="me",
        body=raw_message
    ).execute()
    
    return {
        "success": True,
        "id": sent_message["id"],
        "to": from_header,
        "subject": message["subject"]
    }


def forward_email(message_id, to, additional_body=None, cc=None, bcc=None):
    """
    Forward an existing email to someone else.
    """
    service = get_gmail_service()
    
    original_message = get_email(message_id)
    
    # Create forward message
    message = MIMEMultipart()
    message["to"] = to
    message["subject"] = f"Fwd: {original_message['subject']}" if not original_message['subject'].lower().startswith("fwd:") else original_message['subject']
    
    if cc:
        message["cc"] = cc
    if bcc:
        message["bcc"] = bcc
    
    # Build forwarded content
    forward_body = f"""
---------- Forwarded message ----------
From: {original_message['from']}
Subject: {original_message['subject']}
Date: {original_message['received']}

{original_message['body']}
"""
    
    if additional_body:
        # Append signature to additional body if it doesn't already end with it
        signature = format_signature()
        if not additional_body.strip().endswith(signature):
            additional_body = f"{additional_body}\n\n{signature}"
        final_body = f"{additional_body}\n\n{forward_body}"
    else:
        final_body = forward_body
    
    message.attach(MIMEText(final_body, "plain"))
    
    raw_message = {"raw": base64.urlsafe_b64encode(message.as_bytes()).decode()}
    
    sent_message = service.users().messages().send(
        userId="me",
        body=raw_message
    ).execute()
    
    return {
        "success": True,
        "id": sent_message["id"],
        "to": to,
        "subject": message["subject"]
    }