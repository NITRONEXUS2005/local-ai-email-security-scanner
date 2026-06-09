import os
import json
from dotenv import load_dotenv
from google import genai
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

# Load environment variables (.env)
load_dotenv()

SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

def get_gmail_service():
    """Loads our saved token and initializes the Gmail API client engine."""
    token_path = 'credentials/token.json'
    if not os.path.exists(token_path):
        print("[Error] No token.json found! Run src/auth_gmail.py first.")
        return None
        
    creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(token_path, 'w') as token:
            token.write(creds.to_json())
            
    return build('gmail', 'v1', credentials=creds)

def analyze_email_with_ai(client, sender, subject):
    """Sends a single email header to Gemini to get a structured JSON categorization."""
    prompt = f"""
    Analyze this email:
    From: {sender}
    Subject: {subject}

    Return your response in strict raw JSON format with exactly two keys:
    1. "category": Choose either "Action Required", "Newsletters", "Receipts", or "Spam".
    2. "urgency": Rate from 1 to 5 (5 being extremely urgent, 1 being informational/safe to ignore).

    Do not include markdown code blocks like ```json. Return ONLY the raw JSON string.
    """
    try:
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        # Parse the raw AI text string into a native Python dictionary
        return json.loads(response.text.strip())
    except Exception as e:
        # Fallback dictionary if there's a minor parsing issue
        return {"category": "Uncategorized", "urgency": 1}

def run_ai_email_cleaner():
    # Initialize the Gemini Client
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("[Error] GEMINI_API_KEY not found in .env file!")
        return
    ai_client = genai.Client(api_key=api_key)

    # Initialize Gmail
    gmail_service = get_gmail_service()
    if not gmail_service:
        return

    print("Connecting to Gmail and downloading unread messages...")
    results = gmail_service.users().messages().list(userId='me', q='is:unread', maxResults=5).execute()
    messages = results.get('messages', [])

    if not messages:
        print("Your inbox is completely clean! No unread emails found.")
        return

    print(f"\nProcessing {len(messages)} emails through Gemini AI...\n")
    print("=" * 60)
    print("                AI INBOX CLEANER REPORT                     ")
    print("=" * 60)

    for index, msg in enumerate(messages, 1):
        msg_detail = gmail_service.users().messages().get(userId='me', id=msg['id']).execute()
        headers = msg_detail.get('payload', {}).get('headers', [])
        
        subject = "No Subject"
        sender = "Unknown Sender"
        for header in headers:
            if header['name'] == 'Subject':
                subject = header['value']
            if header['name'] == 'From':
                sender = header['value']

        # Send it to our AI Brain function!
        ai_analysis = analyze_email_with_ai(ai_client, sender, subject)

        # Print the beautiful result
        print(f"\n[{index}] EMAIL DETAILS:")
        print(f"    From:    {sender}")
        print(f"    Subject: {subject}")
        print(f"🤖 AI CLASSIFICATION:")
        print(f"    Category:   ⭐ {ai_analysis['category']}")
        print(f"    Urgency:    🚨 {ai_analysis['urgency']}/5")
        print("-" * 60)

if __name__ == '__main__':
    run_ai_email_cleaner()