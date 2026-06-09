# 🛡️ Local AI Email Assistant & Threat Heuristics Engine

A privacy-first, local AI-driven email triage, cyber security threat analysis, and automated response dashboard. This application connects securely to the Gmail API using OAuth 2.0, analyzes unread payloads, and utilizes an offline **Llama 3.2 (1B)** model via Ollama to flags phishing vectors and transmit safe outbound replies directly from the UI.

## 🚀 Core Features
* **Zero-Cost Heuristics:** Runs entirely offline using Llama 3.2 via Ollama, ensuring corporate email data privacy and $0 cloud token bills.
* **Phishing & Scam Isolation:** Instructs local intelligence to analyze body language profiles for social engineering, high-risk urgency, and credential-harvesting indicators.
* **Direct Outbound Transmissions:** Features an integrated reply component that interfaces with OAuth 2.0 user scopes to fire responses directly through Gmail API.
* **Persistent Session State:** Built on Streamlit's state architecture so generated text inputs aren't dropped during dashboard script updates.

## 🛠️ Tech Stack
* **Language:** Python 3.12+
* **Frontend Dashboard UI:** Streamlit
* **Local LLM Infrastructure:** Ollama (Llama 3.2:1b)
* **API Frameworks:** Google Workspace REST API (Gmail Engine)

## 📦 Local Installation & Setup

1. **Clone the Repository:**
   ```bash
   git clone [https://github.com/YOUR_USERNAME/ai-email-cleaner.git](https://github.com/YOUR_USERNAME/ai-email-cleaner.git)
   cd ai-email-cleaner
2. **Set up Virtual Environment & Install Dependencies:**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # On Windows use: .venv\Scripts\activate
   pip install -r requirements.txt
3. Go to the Google Cloud Console and enable the Gmail API.

Configure an OAuth Consent Screen and create Desktop Application credentials.

Download the JSON file, rename it to credentials.json, and place it inside your directory structure matching: credentials/credentials/credentials.json.

4.Launch Application Framework
  streamlit run src/app.py