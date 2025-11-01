#!/usr/bin/env python3
"""
Test script for Twilio WhatsApp integration
"""

import requests
import json
from dotenv import load_dotenv
import os

load_dotenv()

def test_send_whatsapp():
    """Test sending a WhatsApp message"""
    url = "http://localhost:5000/send_whatsapp"
    
    # Replace with your WhatsApp number
    test_data = {
        "to": "+1234567890",  # Replace with your number
        "message": "Hello! This is a test message from your AI assistant."
    }
    
    try:
        response = requests.post(url, json=test_data)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.json()}")
    except Exception as e:
        print(f"Error: {e}")

def test_webhook_locally():
    """Test the webhook endpoint locally"""
    url = "http://localhost:5000/whatsapp"
    
    # Simulate Twilio webhook data
    test_data = {
        "Body": "What is artificial intelligence?",
        "From": "whatsapp:+1234567890"
    }
    
    try:
        response = requests.post(url, data=test_data)
        print(f"Status Code: {response.status_code}")
        print(f"Response: {response.text}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    print("Testing WhatsApp Integration...")
    print("\n1. Testing webhook endpoint:")
    test_webhook_locally()
    
    print("\n2. Testing send message endpoint:")
    # Uncomment the line below and add your phone number to test
    # test_send_whatsapp()