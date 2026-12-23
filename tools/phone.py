from twilio.rest import Client
from twilio.twiml.voice_response import VoiceResponse, Gather
from config.settings import (
    TWILIO_ACCOUNT_SID,
    TWILIO_AUTH_TOKEN,
    TWILIO_PHONE_NUMBER,
    USER_PHONE_NUMBER,
    WEBHOOK_URL,
)


def make_outbound_call(message: str):
    """
    Make an outbound call to the user's phone with a voice message.
    
    Args:
        message: The message to speak when the call is answered
        
    Returns:
        dict with success status and call SID
    """
    if not all([TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_PHONE_NUMBER, USER_PHONE_NUMBER]):
        return {
            "success": False,
            "error": "Twilio credentials not configured in settings.py"
        }
    
    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        
        # Create TwiML for the message
        twiml = VoiceResponse()
        twiml.say(message)
        twiml.gather(
            num_digits=1,
            action=WEBHOOK_URL,
            method="POST",
            timeout=10
        )
        twiml.say("No response received. Goodbye.")
        
        call = client.calls.create(
            twiml=str(twiml),
            to=USER_PHONE_NUMBER,
            from_=TWILIO_PHONE_NUMBER
        )
        
        return {
            "success": True,
            "call_sid": call.sid,
            "status": call.status
        }
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }


def make_urgent_email_alert_call(email_summary: str):
    """
    Make an outbound call to alert about an urgent email.
    
    Args:
        email_summary: Summary of the urgent email
        
    Returns:
        dict with success status and call SID
    """
    message = (
        f"JARVIS here. You have an urgent email. "
        f"{email_summary} "
        f"Press 1 to have me reply, or 2 to ignore."
    )
    
    return make_outbound_call(message)
