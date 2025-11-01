#!/usr/bin/env python3
"""
WhatsApp Client Utility for Twilio Integration
"""

from twilio.rest import Client
from dotenv import load_dotenv
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WhatsAppClient:
    def __init__(self):
        load_dotenv()
        self.account_sid = os.environ.get('twilio_sid')
        self.auth_token = os.environ.get('twilio_auth_token')
        
        if not self.account_sid or not self.auth_token:
            raise ValueError("Twilio credentials not found in environment variables")
        
        self.client = Client(self.account_sid, self.auth_token)
        self.from_number = 'whatsapp:+14155238886'  # Twilio Sandbox number
    
    def send_message(self, to_number, message):
        """Send a WhatsApp message"""
        try:
            # Ensure the number is in WhatsApp format
            if not to_number.startswith('whatsapp:'):
                to_number = f'whatsapp:{to_number}'
            
            message = self.client.messages.create(
                body=message,
                from_=self.from_number,
                to=to_number
            )
            
            logger.info(f"Message sent successfully. SID: {message.sid}")
            return {"success": True, "sid": message.sid}
            
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            return {"success": False, "error": str(e)}
    
    def get_message_history(self, limit=20):
        """Get recent message history"""
        try:
            messages = self.client.messages.list(limit=limit)
            return [
                {
                    "sid": msg.sid,
                    "from": msg.from_,
                    "to": msg.to,
                    "body": msg.body,
                    "status": msg.status,
                    "date_sent": msg.date_sent
                }
                for msg in messages
            ]
        except Exception as e:
            logger.error(f"Error fetching messages: {e}")
            return []

def main():
    """Interactive WhatsApp client"""
    try:
        client = WhatsAppClient()
        
        print("WhatsApp Client Ready!")
        print("Commands:")
        print("  send <number> <message> - Send a message")
        print("  history - Show recent messages")
        print("  quit - Exit")
        
        while True:
            command = input("\n> ").strip()
            
            if command.lower() == 'quit':
                break
            elif command.lower() == 'history':
                messages = client.get_message_history()
                for msg in messages[:5]:  # Show last 5 messages
                    print(f"{msg['date_sent']}: {msg['from']} -> {msg['to']}: {msg['body'][:50]}...")
            elif command.startswith('send '):
                parts = command.split(' ', 2)
                if len(parts) >= 3:
                    number = parts[1]
                    message = parts[2]
                    result = client.send_message(number, message)
                    if result['success']:
                        print(f"Message sent! SID: {result['sid']}")
                    else:
                        print(f"Error: {result['error']}")
                else:
                    print("Usage: send <number> <message>")
            else:
                print("Unknown command. Type 'quit' to exit.")
                
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()