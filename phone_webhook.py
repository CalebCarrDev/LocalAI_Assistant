from flask import Flask, request, Response
from twilio.twiml.voice_response import VoiceResponse, Gather
from config.settings import WEBHOOK_HOST, WEBHOOK_PORT
from tools.phone import make_outbound_call

app = Flask(__name__)

# Store pending email context for inbound calls
pending_email_context = {}


def set_pending_email(email_id: str, email_summary: str):
    """Store email context for when user calls back."""
    pending_email_context[email_id] = email_summary


def get_pending_email(email_id: str) -> str:
    """Retrieve and clear pending email context."""
    return pending_email_context.pop(email_id, None)


@app.route('/twilio/voice', methods=['POST'])
def handle_inbound_call():
    """
    Handle inbound calls from Twilio.
    This is called when:
    1. User calls the Twilio number directly
    2. User presses a digit during an outbound call
    """
    response = VoiceResponse()
    
    # Check if this is a response to an outbound call (digit press)
    digits = request.values.get('Digits', None)
    
    if digits:
        # User pressed a digit - handle their response
        if digits == '1':
            # User wants JARVIS to reply to the email
            response.say("I'll draft a reply for you. What should I say?")
            # In a full implementation, this would trigger the AI to draft a reply
            response.hangup()
        elif digits == '2':
            # User wants to ignore the email
            response.say("Understood. I'll mark this as read.")
            response.hangup()
        else:
            response.say("I didn't understand that choice.")
            response.hangup()
    else:
        # Direct inbound call - user called JARVIS
        response.say("This is JARVIS. How can I help you?")
        gather = Gather(
            num_digits=1,
            action='/twilio/menu',
            method='POST',
            timeout=10
        )
        gather.say("Press 1 to check your email, 2 for system status, or 3 to speak with me.")
        response.append(gather)
        response.say("No response received. Goodbye.")
    
    return Response(str(response), mimetype='text/xml')


@app.route('/twilio/menu', methods=['POST'])
def handle_menu_selection():
    """Handle menu selection from inbound call."""
    response = VoiceResponse()
    digits = request.values.get('Digits', None)
    
    if digits == '1':
        response.say("You have 3 new emails. One is marked urgent from your bank.")
        response.say("Would you like me to read it? Press 1 for yes, 2 for no.")
        gather = Gather(
            num_digits=1,
            action='/twilio/email_action',
            method='POST',
            timeout=10
        )
        response.append(gather)
    elif digits == '2':
        response.say("System is running normally. All services operational.")
        response.hangup()
    elif digits == '3':
        response.say("I'm listening. What would you like me to do?")
        # In a full implementation, this would connect to the AI agent
        response.hangup()
    else:
        response.say("Invalid choice. Goodbye.")
        response.hangup()
    
    return Response(str(response), mimetype='text/xml')


@app.route('/twilio/email_action', methods=['POST'])
def handle_email_action():
    """Handle email action selection."""
    response = VoiceResponse()
    digits = request.values.get('Digits', None)
    
    if digits == '1':
        response.say("The urgent email is from your bank regarding a suspicious transaction.")
        response.say("They're asking you to verify if you made a purchase of 500 dollars.")
        response.say("Press 1 to have me reply that you did not make this purchase, or 2 to ignore.")
        gather = Gather(
            num_digits=1,
            action='/twilio/reply_action',
            method='POST',
            timeout=10
        )
        response.append(gather)
    else:
        response.say("Understood. Goodbye.")
        response.hangup()
    
    return Response(str(response), mimetype='text/xml')


@app.route('/twilio/reply_action', methods=['POST'])
def handle_reply_action():
    """Handle reply action selection."""
    response = VoiceResponse()
    digits = request.values.get('Digits', None)
    
    if digits == '1':
        response.say("I'll send a reply stating you did not authorize this transaction.")
        # In a full implementation, this would actually send the email reply
        response.say("Reply sent. Goodbye.")
    else:
        response.say("Understood. Goodbye.")
    
    response.hangup()
    return Response(str(response), mimetype='text/xml')


def start_webhook_server():
    """Start the Flask webhook server for Twilio."""
    print(f"Starting webhook server on {WEBHOOK_HOST}:{WEBHOOK_PORT}")
    print(f"Webhook URL: http://{WEBHOOK_HOST}:{WEBHOOK_PORT}/twilio/voice")
    app.run(host=WEBHOOK_HOST, port=WEBHOOK_PORT, debug=False)


if __name__ == '__main__':
    start_webhook_server()
