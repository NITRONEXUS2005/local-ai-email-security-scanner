import os
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

# The "Scope" tells Google exactly what access your app is requesting.
# We are asking for read-only access to view emails.
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

def authenticate_gmail():
    creds = None
    token_path = 'credentials/token.json'
    secret_path = 'credentials/client_secret.json'

    # Check if a valid token card (token.json) already exists from a previous login
    if os.path.exists(token_path):
        creds = Credentials.from_authorized_user_file(token_path, SCOPES)
    
    # If there are no valid credentials, make the user log in
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("Refreshing expired login token...")
            creds.refresh(Request())
        else:
            print("No valid token found. Launching Google login in your browser...")
            if not os.path.exists(secret_path):
                print(f"[ERROR] Could not find your secret file at: {secret_path}")
                print("Make sure you renamed your downloaded file and put it in the credentials folder!")
                return
            
            # Use our client_secret.json to configure the OAuth process
            flow = InstalledAppFlow.from_client_secrets_file(secret_path, SCOPES)
            creds = flow.run_local_server(port=0)
        
        # Save the secure key card (token.json) so we don't have to log in every single time
        with open(token_path, 'w') as token:
            token.write(creds.to_json())
            print("Success! Secret login token saved to credentials/token.json")

if __name__ == '__main__':
    authenticate_gmail()