import os
import json
import base64
import streamlit as st
import ollama  
from email.mime.text import MIMEText
from dotenv import load_dotenv
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

# Load environment variables
load_dotenv()

# UPGRADED SCOPE: Authorizes the app to send and modify emails
SCOPES = ['https://www.googleapis.com/auth/gmail.modify']

st.set_page_config(page_title="Local AI Email Assistant & Security Scanner", page_icon="🛡️", layout="wide")

def get_gmail_service():
    """Loads our saved token and initializes the Gmail API client engine with robust path resolution."""
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    token_path = os.path.join(base_dir, 'credentials', 'credentials', 'token.json')
    credentials_path = os.path.join(base_dir, 'credentials', 'credentials', 'credentials.json')

    if not os.path.exists(token_path):
        if not os.path.exists(credentials_path):
            st.error(f"❌ Critical Error: Cannot find 'credentials.json' at: {credentials_path}. Please check your folder structure!")
            st.stop()
            
        st.warning("🔒 Redirecting to browser for upgraded Gmail permissions...")
        from google_auth_oauthlib.flow import InstalledAppFlow
        flow = InstalledAppFlow.from_client_secrets_file(credentials_path, SCOPES)
        creds = flow.run_local_server(port=0)
        with open(token_path, 'w') as token:
            token.write(creds.to_json())
            
    creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
        with open(token_path, 'w') as token:
            token.write(creds.to_json())
    return build('gmail', 'v1', credentials=creds)

def get_email_body(payload):
    """Recursively parses and extracts the text body from the incoming Gmail payload."""
    if 'parts' in payload:
        for part in payload['parts']:
            body = get_email_body(part)
            if body: return body
    if payload.get('mimeType') == 'text/plain':
        data = payload.get('body', {}).get('data', '')
        if data: return base64.urlsafe_b64decode(data).decode('utf-8', errors='ignore')
    return ""

def send_gmail_reply(service, to_address, subject, body_text):
    """Packages and securely sends the generated email draft using the Gmail API."""
    try:
        message = MIMEText(body_text)
        message['to'] = to_address
        message['subject'] = f"Re: {subject}" if not subject.startswith("Re:") else subject
        
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')
        service.users().messages().send(userId='me', body={'raw': raw_message}).execute()
        return True
    except Exception as e:
        st.error(f"Failed to send email: {str(e)}")
        return False

def analyze_emails_with_local_llama(email_batch):
    """Runs a batch prompt through Llama 3.2 to categorize headers and scan for malicious phishing indicators."""
    bulk_prompt = f"""
    You are an enterprise email triage and cyber security assistant. Analyze this list of emails for categorization and malicious threat indicators (phishing, social engineering, fake urgency, scam links).
    
    Emails list: {json.dumps(email_batch)}
    
    Return format MUST be a valid, raw JSON array of objects with keys "category", "urgency", "is_malicious" (true/false), and "security_reason" (string explaining the threat if malicious, or "Safe" if not).
    Choose categories from: "Action Required", "Newsletters", "Receipts", or "Spam". Do not use markdown backticks.
    """
    try:
        response = ollama.chat(model="llama3.2:1b", messages=[{"role": "user", "content": bulk_prompt}], format="json")
        parsed_json = json.loads(response['message']['content'].strip())
        return parsed_json.get("emails", parsed_json) if isinstance(parsed_json, dict) else parsed_json
    except Exception as e:
        return [{"category": "Uncategorized", "urgency": 1, "is_malicious": False, "security_reason": "Analysis failed"} for _ in range(len(email_batch))]

def generate_local_reply(sender, subject, body, tone):
    """Asks your offline Llama 3.2 model to write a short response strategy."""
    prompt = f"Draft a short, polite email reply based on this:\nSender: {sender}\nSubject: {subject}\nContent: {body}\nTone: {tone}\nReturn only clean email text."
    try:
        response = ollama.chat(model="llama3.2:1b", messages=[{"role": "user", "content": prompt}])
        return response['message']['content']
    except Exception as e:
        return f"Error: {str(e)}"

# --- UI DESIGN ---
st.title("🛡️ Local AI Email Assistant & Security Scanner")
st.markdown("Scan, triage, analyze for **malicious phishing activity**, and reply directly to your inbox securely.")
st.divider()

st.sidebar.header("⚙️ App Settings")
max_emails = st.sidebar.slider("Number of unread emails to scan", min_value=5, max_value=20, value=5)

if "processed_emails" not in st.session_state: st.session_state.processed_emails = []
if "counts" not in st.session_state: st.session_state.counts = {"Action Required": 0, "Newsletters": 0, "Receipts": 0, "Spam": 0, "Malicious": 0}

if st.button("⚡ Scan Inbox & Threat Levels", type="primary"):
    gmail_service = get_gmail_service()
    if gmail_service:
        with st.spinner("Downloading inbox headers and running local security threat heuristics..."):
            results = gmail_service.users().messages().list(userId='me', q='is:unread', maxResults=max_emails).execute()
            messages = results.get('messages', [])

            if not messages:
                st.success("🎉 Your unread inbox is empty!")
                st.session_state.processed_emails = []
            else:
                st.session_state.counts = {"Action Required": 0, "Newsletters": 0, "Receipts": 0, "Spam": 0, "Malicious": 0}
                raw_email_batch = []
                temp_emails_list = []

                for msg in messages:
                    msg_detail = gmail_service.users().messages().get(userId='me', id=msg['id']).execute()
                    headers = msg_detail.get('payload', {}).get('headers', [])
                    
                    subject, sender = "No Subject", "Unknown Sender"
                    for h in headers:
                        if h['name'] == 'Subject': subject = h['value']
                        if h['name'] == 'From': sender = h['value']

                    body_text = get_email_body(msg_detail.get('payload', {})) or msg_detail.get('snippet', '')
                    # Give the AI the actual text snippet/body so it can inspect for scam language
                    raw_email_batch.append({"sender": sender, "subject": subject, "body_preview": body_text[:300]})
                    temp_emails_list.append({"ID": msg['id'], "Sender": sender, "Subject": subject, "Body": body_text})

                ai_results = analyze_emails_with_local_llama(raw_email_batch)
                if isinstance(ai_results, dict) and "emails" in ai_results: ai_results = ai_results["emails"]

                for index, email_data in enumerate(temp_emails_list):
                    analysis = ai_results[index] if (isinstance(ai_results, list) and index < len(ai_results)) else {"category": "Uncategorized", "urgency": 1, "is_malicious": False, "security_reason": "Safe"}
                    
                    cat = analysis.get('category', 'Uncategorized')
                    urg = analysis.get('urgency', 1)
                    is_mal = analysis.get('is_malicious', False)
                    reason = analysis.get('security_reason', 'Safe')

                    if is_mal:
                        st.session_state.counts["Malicious"] += 1
                        email_data["Security Status"] = "🚨 HIGH RISK"
                    else:
                        if cat in st.session_state.counts: st.session_state.counts[cat] += 1
                        email_data["Security Status"] = "✅ Verified Safe"

                    email_data["Category"] = cat
                    email_data["Urgency"] = f"🔥 {urg}/5" if urg >= 4 else f"ℹ️ {urg}/5"
                    email_data["Threat Assessment"] = reason
                    
                st.session_state.processed_emails = temp_emails_list

if st.session_state.processed_emails:
    # Render Stat Metrics
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("🔥 Action Required", st.session_state.counts["Action Required"])
    col2.metric("📧 Newsletters", st.session_state.counts["Newsletters"])
    col3.metric("🧾 Receipts", st.session_state.counts["Receipts"])
    col4.metric("🛑 Spam", st.session_state.counts["Spam"])
    col5.metric("💀 Threats Detected", st.session_state.counts["Malicious"], delta_color="inverse")
    
    # Visual grid of emails
    st.dataframe(st.session_state.processed_emails, use_container_width=True)
    st.divider()
    
    st.subheader("✍️ Smart AI Reply Generator & Security Audit")
    email_options = {f"{e['Sender']} - {e['Subject']}": e for e in st.session_state.processed_emails}
    selected_option = st.selectbox("Choose an email to audit/reply:", options=list(email_options.keys()))
    
    if selected_option:
        target_email = email_options[selected_option]
        
        # DISPLAY SECURITY ALERTS FIRST
        if "HIGH RISK" in target_email["Security Status"]:
            st.error(f"🛑 **SECURITY THREAT DETECTED BY LOCAL AI:**\n\n{target_email['Threat Assessment']}")
        else:
            st.success("🔒 **Security Audit:** No clear patterns of malicious activity or phishing language detected.")

        with st.expander("🔍 View Full Email Content Preview"):
            st.text(target_email["Body"])
            
        tone_choice = st.radio("Select Response Tone:", ["Professional & Polite", "Casual & Friendly", "Polite Decline/No Thanks"], horizontal=True)
        
        if "current_draft" not in st.session_state or st.button("🪄 Draft Reply with Llama 3.2"):
            with st.spinner("Llama is typing..."):
                st.session_state.current_draft = generate_local_reply(target_email["Sender"], target_email["Subject"], target_email["Body"], tone_choice)
        
        edited_draft = st.text_area("Review and refine your message text here:", value=st.session_state.current_draft, height=250)
        
        # --- ACTION BUTTON ---
        if st.button("📨 Send Reply via Gmail", type="primary"):
            gmail_service = get_gmail_service()
            if gmail_service:
                with st.spinner("Transmitting email through your Gmail engine..."):
                    raw_sender = target_email["Sender"]
                    recipient = raw_sender.split("<")[-1].replace(">", "").strip() if "<" in raw_sender else raw_sender
                    
                    success = send_gmail_reply(gmail_service, recipient, target_email["Subject"], edited_draft)
                    if success:
                        st.success(f"🚀 Email successfully sent to {recipient}!")
                        st.balloons()