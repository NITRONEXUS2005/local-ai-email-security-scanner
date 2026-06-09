import os
import json
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
client = genai.Client(api_key=api_key)

sample_email = "From: boss@company.com | Subject: URGENT: Review Q2 Slides before 3 PM"

prompt = f"""
Analyze this email: "{sample_email}"
Return your response in strict raw JSON format with two keys:
1. "category": Choose either "Action Required", "Newsletters", "Receipts", or "Spam".
2. "urgency": Rate from 1 to 5.

Do not include markdown code blocks like ```json. Return ONLY the raw JSON string.
"""

print("Sending request to Gemini...")

response = client.models.generate_content(
    model='gemini-2.5-flash',
    contents=prompt,
)

print("\n--- Raw Response from AI ---")
raw_text = response.text.strip()
print(raw_text)

# --- THE NEW PARSING CODE ---
try:
    # Convert the text string into a Python dictionary
    data = json.loads(raw_text)
    
    print("\n--- Python Extraction Success! ---")
    print(f"The AI categorized this as: {data['category']}")
    print(f"Urgency score: {data['urgency']}/5")

except json.JSONDecodeError:
    print("\n[Error] The AI response wasn't perfectly formatted JSON. We will fix this prompt engineering later!")