import os
from twilio.rest import Client

ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
FROM_PHONE = os.getenv("TWILIO_PHONE_NUMBER", "+1XXXXXXXXXX")

def get_twilio_client():
    if ACCOUNT_SID and AUTH_TOKEN:
        try:
            return Client(ACCOUNT_SID, AUTH_TOKEN)
        except Exception as e:
            print(f"[NOTIFIER ERROR] Could not initialize Twilio client: {e}")
    return None

# ---------- SMS ----------
def send_sms(phone, message):
    client = get_twilio_client()
    if client:
        try:
            return client.messages.create(
                body=message,
                from_=FROM_PHONE,
                to=phone
            )
        except Exception as e:
            print(f"[SMS ERROR] Failed to send SMS: {e}")
    else:
        print(f"[SMS MOCK] To: {phone} | Message: {message}")

# ---------- WhatsApp ----------
def send_whatsapp(phone, message):
    client = get_twilio_client()
    if client:
        try:
            return client.messages.create(
                body=message,
                from_="whatsapp:+14155238886",  # Twilio WhatsApp sandbox
                to=f"whatsapp:{phone}"
            )
        except Exception as e:
            print(f"[WHATSAPP ERROR] Failed to send WhatsApp: {e}")
    else:
        print(f"[WHATSAPP MOCK] To: {phone} | Message: {message}")
